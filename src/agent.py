import json
import logging
import os
from typing import List, Tuple

import anthropic
from dotenv import load_dotenv

from .recommender import (
    UserProfile,
    load_songs,
    recommend_songs,
    GENRE_FAMILIES,
    MOOD_FAMILIES,
)

load_dotenv()

logger = logging.getLogger(__name__)

MODEL = "claude-sonnet-4-6"
CONFIDENCE_THRESHOLD = 0.5

_PARSE_TOOL = {
    "name": "extract_music_preferences",
    "description": (
        "Extract structured music preferences from a natural language request. "
        "Map the user's intent to the closest available genre and mood from the catalog."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "favorite_genre": {
                "type": "string",
                "description": "Closest matching genre from the known genres list",
            },
            "favorite_mood": {
                "type": "string",
                "description": "Closest matching mood from the known moods list",
            },
            "target_energy": {
                "type": "number",
                "description": "Energy level 0.0 (very calm) to 1.0 (very intense)",
            },
            "likes_acoustic": {
                "type": "boolean",
                "description": "True for acoustic/organic sound, False for electronic/produced",
            },
        },
        "required": ["favorite_genre", "favorite_mood", "target_energy", "likes_acoustic"],
    },
}


class MusicAgent:
    """
    Claude-powered agentic workflow for music recommendations.

    Workflow:
      1. parse_query()        — Claude parses NL query into structured UserProfile
      2. recommend_songs()    — Existing scoring algorithm retrieves top-K songs (RAG)
      3. explain_with_context() — Claude explains recommendations using retrieved song data
      4. evaluate_confidence()  — Claude self-evaluates recommendation quality
    """

    def __init__(self, data_path: str = "data/songs.csv"):
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "ANTHROPIC_API_KEY is not set. "
                "Copy .env.example to .env and fill in your key. "
                "See GETTING_STARTED.md for instructions."
            )
        self.client = anthropic.Anthropic(api_key=api_key)
        self.songs: List[dict] = load_songs(data_path)
        self._catalog_context: str = self._build_catalog_context()
        logger.info("MusicAgent initialized with %d songs", len(self.songs))

    def _build_catalog_context(self) -> str:
        known_genres = ", ".join(sorted(GENRE_FAMILIES.keys()))
        known_moods = ", ".join(sorted(MOOD_FAMILIES.keys()))
        lines = [
            f"Known genres: {known_genres}",
            f"Known moods: {known_moods}",
            "",
            "Song catalog:",
            "ID | Title | Artist | Genre | Mood | Energy | Valence | Dance | Acoustic",
        ]
        for s in self.songs:
            lines.append(
                f"{s['id']:>2} | {s['title']:<30} | {s['artist']:<18} | "
                f"{s['genre']:<10} | {s['mood']:<12} | "
                f"{s['energy']:.2f} | {s['valence']:.2f} | "
                f"{s['danceability']:.2f} | {s['acousticness']:.2f}"
            )
        return "\n".join(lines)

    def parse_query(self, user_query: str) -> UserProfile:
        """Step 1: Parse a natural language music request into a structured UserProfile."""
        logger.info("Parsing query: %r", user_query)

        system_prompt = (
            "You are a music preference parser. Given a natural language description of "
            "what music someone wants, extract structured preferences. "
            "Always map to the closest available genre and mood from the catalog.\n\n"
            + self._catalog_context
        )

        try:
            response = self.client.messages.create(
                model=MODEL,
                max_tokens=512,
                system=[
                    {
                        "type": "text",
                        "text": system_prompt,
                        "cache_control": {"type": "ephemeral"},
                    }
                ],
                tools=[_PARSE_TOOL],
                tool_choice={"type": "any"},
                messages=[
                    {
                        "role": "user",
                        "content": f"Parse this music request into structured preferences: {user_query}",
                    }
                ],
            )

            tool_use = next(b for b in response.content if b.type == "tool_use")
            data = tool_use.input

            profile = UserProfile(
                favorite_genre=str(data["favorite_genre"]),
                favorite_mood=str(data["favorite_mood"]),
                target_energy=float(data["target_energy"]),
                likes_acoustic=bool(data["likes_acoustic"]),
            )

            if profile.favorite_genre not in GENRE_FAMILIES:
                logger.warning(
                    "Parsed genre %r is outside catalog vocabulary — scores may be low.",
                    profile.favorite_genre,
                )
            if profile.favorite_mood not in MOOD_FAMILIES:
                logger.warning(
                    "Parsed mood %r is outside catalog vocabulary — scores may be low.",
                    profile.favorite_mood,
                )

            logger.info(
                "Parsed profile: genre=%s mood=%s energy=%.2f acoustic=%s",
                profile.favorite_genre,
                profile.favorite_mood,
                profile.target_energy,
                profile.likes_acoustic,
            )
            return profile

        except anthropic.AuthenticationError:
            logger.error("Invalid ANTHROPIC_API_KEY")
            raise
        except anthropic.RateLimitError as e:
            logger.warning("Rate limited: %s", e)
            raise
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            logger.error("API error during parse_query: %s", e)
            raise
        except (StopIteration, KeyError, TypeError, ValueError) as e:
            logger.error("Failed to extract structured output from Claude: %s", e)
            raise ValueError(f"Claude returned unparseable output: {e}") from e

    def explain_with_context(
        self,
        query: str,
        profile: UserProfile,
        recommendations: List[Tuple[dict, float, str]],
    ) -> str:
        """Step 3: Generate a natural language explanation using retrieved song data (RAG)."""
        rec_lines = []
        for i, (song, score, _) in enumerate(recommendations, 1):
            rec_lines.append(
                f"{i}. \"{song['title']}\" by {song['artist']} "
                f"(genre: {song['genre']}, mood: {song['mood']}, "
                f"energy: {song['energy']:.2f}, score: {score:.2f})"
            )
        retrieved_context = "\n".join(rec_lines)

        user_message = (
            f"User requested: \"{query}\"\n\n"
            f"Parsed preferences: genre={profile.favorite_genre}, "
            f"mood={profile.favorite_mood}, energy={profile.target_energy:.1f}, "
            f"acoustic={profile.likes_acoustic}\n\n"
            f"Retrieved top songs:\n{retrieved_context}\n\n"
            "In 2-4 sentences, explain why these songs match the user's request. "
            "Be specific about which musical qualities made these good matches."
        )

        try:
            response = self.client.messages.create(
                model=MODEL,
                max_tokens=400,
                system=(
                    "You are VibeMatch, a friendly music recommendation assistant. "
                    "Explain recommendations using only the song data provided. "
                    "Do not invent details not present in the data."
                ),
                messages=[{"role": "user", "content": user_message}],
            )
            explanation = next(b.text for b in response.content if b.type == "text")
            logger.info("Generated explanation (%d chars)", len(explanation))
            return explanation
        except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
            logger.error("API error during explain_with_context: %s", e)
            return "[Explanation unavailable due to API error]"

    def evaluate_confidence(
        self,
        query: str,
        profile: UserProfile,
        recommendations: List[Tuple[dict, float, str]],
    ) -> float:
        """Step 4: Ask Claude to self-evaluate confidence in the recommendations (0.0–1.0)."""
        avg_score = (
            sum(score for _, score, _ in recommendations) / len(recommendations)
            if recommendations
            else 0.0
        )
        top_score = recommendations[0][1] if recommendations else 0.0

        genre_status = "in catalog" if profile.favorite_genre in GENRE_FAMILIES else "NOT in catalog"
        mood_status = "in catalog" if profile.favorite_mood in MOOD_FAMILIES else "NOT in catalog"

        user_message = (
            f"Original request: \"{query}\"\n"
            f"Parsed genre: {profile.favorite_genre} ({genre_status})\n"
            f"Parsed mood: {profile.favorite_mood} ({mood_status})\n"
            f"Top recommendation score: {top_score:.2f}\n"
            f"Average score of top results: {avg_score:.2f}\n\n"
            "Rate your confidence (0.0–1.0) that these recommendations satisfy the user's request. "
            "Respond with only a JSON object: {\"confidence\": <number>, \"reasoning\": \"<one sentence>\"}"
        )

        try:
            response = self.client.messages.create(
                model=MODEL,
                max_tokens=150,
                system=(
                    "You are evaluating music recommendation quality. "
                    "Score near 1.0 = genre and mood matched well from the catalog. "
                    "Score near 0.0 = genre/mood were outside catalog vocabulary or scores were very low. "
                    "Respond only with valid JSON."
                ),
                messages=[{"role": "user", "content": user_message}],
            )
            raw = next(b.text for b in response.content if b.type == "text")
            data = json.loads(raw)
            confidence = float(data["confidence"])
            confidence = max(0.0, min(1.0, confidence))
            logger.info("Confidence: %.2f — %s", confidence, data.get("reasoning", ""))

            if confidence < CONFIDENCE_THRESHOLD:
                logger.warning(
                    "Low confidence (%.2f) for query %r. Genre/mood may be outside catalog.",
                    confidence,
                    query,
                )
            return confidence

        except (anthropic.APIStatusError, anthropic.APIConnectionError, json.JSONDecodeError, KeyError) as e:
            logger.error("Error during evaluate_confidence: %s", e)
            return 0.0

    def recommend(self, user_query: str, k: int = 5) -> dict:
        """
        Full 4-step agentic workflow:
          1. Claude parses NL query → UserProfile
          2. Scoring algorithm retrieves top-K songs (RAG retrieval)
          3. Claude explains using retrieved song context
          4. Claude self-evaluates confidence

        Returns dict with keys: query, profile, recommendations, explanation, confidence,
        and optionally disclaimer (if confidence is low).
        """
        logger.info("=== Agentic workflow starting for: %r ===", user_query)

        # Step 1: Parse
        profile = self.parse_query(user_query)

        # Step 2: Retrieve (the scoring algorithm IS the retrieval step)
        user_prefs = {
            "genre": profile.favorite_genre,
            "mood": profile.favorite_mood,
            "energy": profile.target_energy,
            "valence": 0.5,
            "danceability": 0.5,
            "likes_acoustic": profile.likes_acoustic,
            "artist": "",
        }
        recommendations = recommend_songs(user_prefs, self.songs, k=k)
        logger.info("Retrieved %d songs via scoring algorithm", len(recommendations))

        # Step 3: Explain with retrieved context
        explanation = self.explain_with_context(user_query, profile, recommendations)

        # Step 4: Evaluate confidence
        confidence = self.evaluate_confidence(user_query, profile, recommendations)

        result = {
            "query": user_query,
            "profile": profile,
            "recommendations": recommendations,
            "explanation": explanation,
            "confidence": confidence,
        }

        if confidence < CONFIDENCE_THRESHOLD:
            result["disclaimer"] = (
                f"Note: Confidence is low ({confidence:.0%}). "
                "Your genre or mood may be outside this catalog's vocabulary."
            )

        logger.info("=== Agentic workflow complete. Confidence: %.2f ===", confidence)
        return result
