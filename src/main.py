import argparse
import logging
import sys
from .recommender import load_songs, recommend_songs

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

DIVIDER = "=" * 48

PROFILES = {
    "pop": {
        "label":          "High-Energy Pop",
        "genre":          "pop",
        "mood":           "happy",
        "energy":         0.90,
        "valence":        0.80,
        "danceability":   0.85,
        "likes_acoustic": False,
        "artist":         "Neon Echo",        # artist in catalog
    },
    "lofi": {
        "label":          "Chill Lofi Study",
        "genre":          "lofi",
        "mood":           "chill",
        "energy":         0.35,
        "valence":        0.60,
        "danceability":   0.55,
        "likes_acoustic": True,
        "artist":         "",
    },
    "rock": {
        "label":          "Deep Intense Rock",
        "genre":          "rock",
        "mood":           "intense",
        "energy":         0.92,
        "valence":        0.35,
        "danceability":   0.60,
        "likes_acoustic": False,
        "artist":         "The Beatles",      # artist not in catalog
    },
    "conflict": {
        "label":          "Adversarial: metal genre + peaceful mood + high energy",
        "genre":          "metal",
        "mood":           "peaceful",
        "energy":         0.95,
        "valence":        0.85,
        "danceability":   0.90,
        "likes_acoustic": False,
        "artist":         "",
    },
    "unknown_genre": {
        "label":          "Edge Case: genre and mood outside the catalog (blues / sad)",
        "genre":          "blues",
        "mood":           "sad",
        "energy":         0.50,
        "valence":        0.30,
        "danceability":   0.45,
        "likes_acoustic": True,
        "artist":         "",
    },
    "acoustic_intense": {
        "label":          "Adversarial: acoustic preference + high-energy intense mood",
        "genre":          "folk",
        "mood":           "intense",
        "energy":         0.92,
        "valence":        0.40,
        "danceability":   0.65,
        "likes_acoustic": True,
        "artist":         "",
    },
}


def run_profile(label: str, user_prefs: dict, songs: list) -> None:
    recommendations = recommend_songs(user_prefs, songs, k=5)
    print(f"\n{DIVIDER}")
    print(f"  {label}")
    print(f"  genre={user_prefs['genre']}  mood={user_prefs['mood']}  "
          f"energy={user_prefs['energy']}  valence={user_prefs['valence']}  "
          f"danceability={user_prefs['danceability']}  "
          f"acoustic={user_prefs['likes_acoustic']}  "
          f"artist={user_prefs['artist'] or 'none'}")
    print(DIVIDER)
    for i, (song, score, explanation) in enumerate(recommendations, 1):
        print(f"{i}. {song['title']}  (by {song['artist']})  Score: {score:.2f}")
        print(explanation)
        print("-" * 48)


def _print_agent_result(result: dict) -> None:
    p = result["profile"]
    print(f"\n{DIVIDER}")
    print(f"Query:  {result['query']}")
    print(f"Parsed: genre={p.favorite_genre}  mood={p.favorite_mood}  "
          f"energy={p.target_energy:.2f}  acoustic={p.likes_acoustic}")
    print(DIVIDER)
    print("\nRecommendations:")
    for i, (song, score, _) in enumerate(result["recommendations"], 1):
        print(f"  {i}. {song['title']} by {song['artist']}  (score: {score:.2f})")
    print(f"\nExplanation:\n{result['explanation']}")
    print(f"\nConfidence: {result['confidence']:.0%}")
    if "disclaimer" in result:
        print(f"\n[!] {result['disclaimer']}")
    print(DIVIDER)


def _run_agent_mode(query: str) -> None:
    from .agent import MusicAgent
    agent = MusicAgent()
    result = agent.recommend(query)
    _print_agent_result(result)


def _run_interactive_mode() -> None:
    from .agent import MusicAgent
    agent = MusicAgent()
    print("VibeMatch Interactive Mode — type 'quit' to exit")
    print(DIVIDER)
    while True:
        try:
            query = input("\nWhat music do you want? > ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break
        if query.lower() in ("quit", "exit", "q"):
            break
        if not query:
            continue
        try:
            result = agent.recommend(query)
            _print_agent_result(result)
        except Exception as e:
            print(f"Error: {e}")


def main() -> None:
    parser = argparse.ArgumentParser(description="VibeMatch Music Recommender")
    parser.add_argument(
        "profile",
        nargs="?",
        help=f"Profile key to run: {', '.join(PROFILES)}",
    )
    parser.add_argument(
        "--agent",
        metavar="QUERY",
        help="Run the Gemini agentic workflow with a natural language query",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Enter interactive REPL mode for typing queries",
    )
    args = parser.parse_args()

    if args.agent:
        _run_agent_mode(args.agent)
    elif args.interactive:
        _run_interactive_mode()
    else:
        songs = load_songs("data/songs.csv")
        key = args.profile
        if key:
            if key not in PROFILES:
                print(f"Unknown profile '{key}'. Available: {', '.join(PROFILES)}")
                sys.exit(1)
            p = PROFILES[key]
            run_profile(p["label"], {k: v for k, v in p.items() if k != "label"}, songs)
        else:
            for p in PROFILES.values():
                run_profile(p["label"], {k: v for k, v in p.items() if k != "label"}, songs)


if __name__ == "__main__":
    main()
