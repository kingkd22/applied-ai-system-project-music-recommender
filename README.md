# VibeMatch — AI Music Recommender

> **Base project:** Music Recommender Simulation (AI110 Module 1–3)
> The original project built a content-based music recommender in Python. It read 18 songs from a CSV, scored each one against a hand-written user profile using seven weighted features (genre, mood, energy, valence, danceability, acousticness, artist), and printed the top five matches. It had no AI — just a weighted average and a sort.

---

## What This Project Does

VibeMatch is a Gemini-powered music recommendation system. You describe what you want in plain English — *"something chill to study to"* or *"heavy metal to release some anger"* — and the system:

1. Uses Gemini to parse your natural language request into structured musical preferences
2. Retrieves the best-matching songs from the catalog using a content-based scoring algorithm (the RAG step)
3. Uses Gemini to explain why those songs match your request, grounded in the retrieved song data
4. Uses Gemini to self-evaluate confidence in the recommendations and warn you when your taste is outside the catalog's vocabulary

The system demonstrates an **Agentic Workflow** with **Retrieval-Augmented Generation (RAG)** and includes a **Test Harness** for reliability evaluation.

---

## System Architecture

```
User Natural Language Query
  ("I want chill study music")
          |
          v
 ┌─────────────────────────────┐
 │  Step 1: parse_query()      │
 │  Gemini 2.5 Flash           │
 │  JSON mode → structured obj │
 │  → UserProfile              │
 │    {genre, mood, energy,    │
 │     likes_acoustic}         │
 └────────────┬────────────────┘
              |
              v
 ┌─────────────────────────────┐
 │  Step 2: recommend_songs()  │  ← RAG RETRIEVAL
 │  Weighted scoring algorithm │
 │  scores all 18 songs against│
 │  UserProfile                │
 │  → Top-5 songs with scores  │
 └────────────┬────────────────┘
              |
              v
 ┌─────────────────────────────┐
 │  Step 3: explain_with_      │
 │  context()                  │
 │  Gemini receives retrieved  │
 │  songs as context (RAG)     │
 │  → 2-4 sentence explanation │
 └────────────┬────────────────┘
              |
              v
 ┌─────────────────────────────┐
 │  Step 4: evaluate_          │
 │  confidence()               │
 │  Gemini self-evaluates      │
 │  → Confidence score 0.0–1.0 │
 │  → Disclaimer if < 50%      │
 └────────────┬────────────────┘
              |
              v
 Final Output: songs + AI explanation + confidence
```

**Components:**
- `src/recommender.py` — Content-based scoring engine (the retrieval layer)
- `src/agent.py` — Gemini-powered `MusicAgent` class (parse, explain, evaluate)
- `src/main.py` — CLI entry point with profile mode, `--agent`, and `--interactive` modes
- `data/songs.csv` — 18-song catalog with 10 features per song
- `tests/test_recommender.py` — Unit tests for the scoring engine
- `tests/test_harness.py` — End-to-end evaluation harness (requires API key)

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone <repo-url>
cd applied-ai-system-project-music-recommender
```

### 2. Create and activate a virtual environment (recommended)

```bash
python -m venv .venv
source .venv/bin/activate      # Mac / Linux
.venv\Scripts\activate         # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up your Google API key

You need a free Google API key to use the Gemini-powered features (`--agent` and `--interactive` modes). Get one at [aistudio.google.com](https://aistudio.google.com) — **no credit card required**.

```bash
# Create a .env file in the project root with your key:
echo "GOOGLE_API_KEY=your-key-here" > .env
```

### 5. Run the recommender

**Original profile mode (no API key needed):**
```bash
python -m src.main             # runs all 6 test profiles
python -m src.main pop         # runs one profile
```

**Agentic mode with natural language (requires API key):**
```bash
python -m src.main --agent "I want something chill to study to"
```

**Interactive REPL (requires API key):**
```bash
python -m src.main --interactive
```

**Run tests:**
```bash
python -m pytest tests/test_recommender.py -v    # unit tests, no API key needed
python -m pytest tests/test_harness.py -v -s     # end-to-end harness, requires API key
```

---

## Sample Interactions

### Example 1 — Chill Study Music

```
$ python -m src.main --agent "I want something chill to study to, lofi vibes"

================================================
Query:  I want something chill to study to, lofi vibes
Parsed: genre=lofi  mood=chill  energy=0.35  acoustic=True
================================================

Recommendations:
  1. Library Rain by Paper Lanterns  (score: 0.91)
  2. Midnight Coding by LoRoom  (score: 0.88)
  3. Focus Flow by LoRoom  (score: 0.86)
  4. Spacewalk Thoughts by Orbit Bloom  (score: 0.76)
  5. Coffee Shop Stories by Slow Stereo  (score: 0.73)

Explanation:
These songs match your request for chill, low-energy study music. Library Rain
and Midnight Coding both have low energy scores (0.35–0.42) that align precisely
with your target, and their high acousticness values (0.71–0.86) suit your
preference for an organic, non-electronic sound. Focus Flow adds variety as
another lofi track with a "focused" mood — perfect for concentration.

Confidence: 92%
================================================
```

### Example 2 — High Energy Workout

```
$ python -m src.main --agent "High energy workout music to push through a tough gym session"

================================================
Query:  High energy workout music to push through a tough gym session
Parsed: genre=edm  mood=energetic  energy=0.95  acoustic=False
================================================

Recommendations:
  1. Ultraviolet Drop by Phase Reactor  (score: 0.92)
  2. Gym Hero by Max Pulse  (score: 0.88)
  3. Heavy Crown by Iron Summit  (score: 0.82)
  4. Block Party by Verse Theory  (score: 0.79)
  5. Storm Runner by Voltline  (score: 0.77)

Explanation:
Your request for intense gym energy maps well to the high-BPM, high-energy songs
in this catalog. Ultraviolet Drop leads with an energy of 0.97 and danceability
of 0.95 — the closest match to your target of 0.95 energy. Gym Hero follows as
a pop track with energy 0.93, specifically labeled "intense" in mood. These songs
share the low acousticness your electronic preference requires.

Confidence: 87%
================================================
```

### Example 3 — Unknown Genre (Low Confidence Guardrail)

```
$ python -m src.main --agent "I want some blues music, something sad and soulful"

================================================
Query:  I want some blues music, something sad and soulful
Parsed: genre=jazz  mood=melancholic  energy=0.35  acoustic=True
================================================

Recommendations:
  1. Coffee Shop Stories by Slow Stereo  (score: 0.72)
  2. Driftwood Fire by The Hollow Pines  (score: 0.69)
  3. Library Rain by Paper Lanterns  (score: 0.67)
  4. Golden Fields by Dusty Roads  (score: 0.63)
  5. Moonlight Sonata Reborn by Echo Strings  (score: 0.61)

Explanation:
Blues isn't directly in this catalog, so Gemini mapped your request to jazz and
melancholic — the closest available vocabulary. Coffee Shop Stories offers the
acoustic, relaxed feel closest to a blues atmosphere. Driftwood Fire's folk and
melancholic mood captures the emotional tone you described.

Confidence: 48%

[!] Note: Confidence is low (48%). Your genre or mood may be outside this
    catalog's vocabulary.
================================================
```

---

## Design Decisions

**Why Gemini 2.5 Flash?**
It's on the free tier (no credit card), fast, and capable enough for all three agentic steps. JSON mode (`response_mime_type="application/json"`) forces structured output reliably.

**Why is the scoring algorithm the "retrieval" step?**
In RAG, retrieval means finding relevant context before calling the LLM. Here, the weighted scoring algorithm finds the most relevant songs before Gemini writes the explanation. Gemini never hallucinates song data — it only reasons about what the retriever returned.

**Why stateless interactions?**
Each query is independent. Multi-turn context would complicate the structured-output parse step and is unnecessary for demonstrating the agentic workflow.

**Why neutral defaults (0.5) for valence and danceability in agent mode?**
The `UserProfile` dataclass has no valence or danceability fields. Natural language queries rarely specify these precisely, so neutral defaults let the energy signal dominate while avoiding bias from guessed values.

**Why ≥ 4/6 as the harness pass threshold?**
Gemini's output is nondeterministic. Allowing two failures tolerates minor variation (e.g., "heavy metal" parsed as "rock" on one run) without weakening the diagnostic value of the test.

---

## Testing Summary

**Unit tests (`tests/test_recommender.py`):** 74 tests across 9 classes. Cover `score_song()`, `recommend_songs()`, `explain_song()`, `load_songs()`, the `Recommender` OOP class, `Song`/`UserProfile` dataclasses, family maps, and adversarial edge cases. All pass without an API key.

**Test harness (`tests/test_harness.py`):** 6 predefined natural language queries evaluated against expected genre parsing, top song quality, and confidence thresholds. Passes if ≥ 4/6 succeed. Run with `GOOGLE_API_KEY` set.

**Manual adversarial tests:** Profiles for blues/sad (outside vocabulary), metal+peaceful (conflicting preferences), and folk+intense+high-energy confirmed the system degrades gracefully: low confidence, disclaimer shown, but no crash or silent failure.

**What worked:** Genre parsing was accurate for well-represented genres (lofi, pop, metal, classical). Confidence scoring correctly identified low-quality matches. The explanation step produced grounded, specific responses rather than generic filler.

**What didn't:** Niche genres (blues, soul) were mapped to nearby neighbors (jazz, r&b) rather than refused. The system could be more explicit about vocabulary limits in the explanation.

---

## Limitations and Risks

- The catalog has only 18 songs. Results are illustrative, not production-quality.
- The system cannot serve users whose preferred genre or mood falls outside the 15 genres and 12 moods in the catalog. They receive lower-confidence, neighbor-mapped results without realizing it.
- Gemini's genre/mood parsing is nondeterministic — the same query may produce slightly different profiles on different runs.
- The system does not understand lyrics, language, cultural context, or tempo feel.
- Could be misused to generate large volumes of API calls cheaply. Rate limits from Google mitigate this.

---

## Reflection

See [model_card.md](model_card.md) for a full reflection on AI collaboration, biases, testing results, and what this project taught me about responsible AI design.

---

## Video Walkthrough

> **Loom video link:** _[Add your Loom link here before submission]_
>
> The walkthrough demonstrates:
> - End-to-end system run with 3 different queries
> - Gemini agentic workflow behavior (step-by-step parsing, explanation, confidence)
> - Low-confidence guardrail triggering for an out-of-vocabulary query
> - Test harness output

---

## Stress Test Screenshots

![Stress test 1](stresstest1.png)
![Stress test 2](stresstest2.png)
![Stress test 3](stresstest3.png)
![Stress test 4](stresstest4.png)
![Stress test 5](stresstest5.png)
