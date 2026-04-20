# Model Card: VibeMatch — AI Music Recommender

## 1. Model Name

**VibeMatch 2.0**
Extended from VibeMatch 1.0 (AI110 Module 1–3 base project). The original system used a pure Python weighted-average scoring algorithm with no AI. Version 2.0 integrates Gemini (`gemini-2.5-flash`) as an agentic reasoning layer on top of the same scoring engine.

---

## 2. Intended Use

VibeMatch recommends songs from a small catalog in response to natural language requests. It is designed for classroom exploration of agentic AI systems, not for real-world deployment.

The system accepts plain English queries ("I want something chill to study to") and translates them into structured musical preferences using Gemini. It then uses a content-based scoring algorithm to retrieve the best-matching songs, asks Gemini to explain the results using that retrieved data (RAG), and asks Gemini to self-evaluate confidence so users know when the system is guessing.

---

## 3. How the System Works

**Step 1 — Intent Parsing (Gemini, JSON mode):**
Gemini receives the user's query along with the full song catalog and the list of known genres and moods. It returns a structured JSON object `{favorite_genre, favorite_mood, target_energy, likes_acoustic}` using `response_mime_type="application/json"`, which forces valid JSON output.

**Step 2 — Retrieval (content-based scoring, RAG):**
The existing weighted scoring algorithm scores all 18 songs against the parsed UserProfile. Genre and mood use partial credit based on musical families. Energy, valence, and danceability use proximity scoring. Acousticness is directional. This is the retrieval step: the algorithm finds relevant context before Gemini writes anything.

**Step 3 — Explanation (Gemini, RAG-grounded):**
Gemini receives the top-5 retrieved songs as context and writes a 2–4 sentence explanation of why they match the request. It can only reference song attributes provided in the retrieved data — it has no access to the catalog beyond what was passed, so it cannot hallucinate song details.

**Step 4 — Confidence Evaluation (Gemini, self-evaluation):**
Gemini is shown the parsed genre and mood (and whether they are in the catalog vocabulary), the top recommendation score, and the average score. It returns a confidence rating from 0.0 to 1.0 with a one-sentence justification. If confidence is below 0.5, the system adds a disclaimer to the output.

---

## 4. Data

The catalog contains 18 songs across 15 genres and 12 moods. All are fictional titles with manually assigned audio features (energy, valence, danceability, acousticness). The dataset was designed to cover diverse genre and mood combinations, not to represent real listener populations.

**Catalog gaps:** No blues, soul, funk, gospel, K-pop, Afrobeats, or world music beyond reggae. All genres are Western and English-language. Any user whose taste falls outside the 15 genres and 12 moods in the catalog will receive lower-quality recommendations, and the confidence evaluator should flag this.

---

## 5. Strengths

- **Natural language input:** Users do not need to fill in a form. Any description of a musical mood or genre is parsed into structured preferences.
- **Transparent explanations:** The system explains which musical qualities matched, using only the data retrieved from the catalog.
- **Honest confidence scoring:** The system explicitly tells users when it is uncertain, which is rare in consumer recommendation systems.
- **Graceful degradation:** Out-of-vocabulary genres are mapped to the nearest neighbor rather than crashing. The confidence score communicates the reduced reliability.
- **Separation of concerns:** Gemini handles language understanding; the scoring algorithm handles retrieval. Neither step does the other's job.

---

## 6. Limitations and Bias

**Vocabulary ceiling:** The scoring engine awards zero genre credit for any label outside 15 known genres. A blues listener mapped to jazz still loses the 10% genre weight that an exact-match listener earns. This is invisible to the user unless they read the confidence score.

**Genre family imbalance (inherited from v1.0):** The `pop_vocal` family groups 4 genres (pop, indie pop, r&b, hip-hop) covering 5 catalog songs. The `high_energy` family covers only 2 genres (rock, metal) with 2 songs. Pop-adjacent users receive more partial-credit overlap through no merit of their own.

**Gemini nondeterminism:** The same natural language query may be parsed to different genres on different runs. "Blues music" might map to jazz on one run and r&b on another. The test harness allows 2 failures out of 6 to account for this.

**Confidence scores are subjective:** Gemini's self-evaluation is based on reasoning about catalog coverage, not on ground truth. A high confidence score does not guarantee the user will like the results.

**No listening history:** The system cannot learn from what users actually play or skip. Every recommendation starts from scratch.

**Misuse potential:** The API-based mode could be used to generate large volumes of calls cheaply. Rate limiting from Anthropic and keeping the system CLI-only (no public endpoint) mitigates this.

---

## 7. Evaluation and Testing

**Unit tests (2/2 pass):** `test_recommend_returns_songs_sorted_by_score` and `test_explain_recommendation_returns_non_empty_string` verify the core scoring and explanation engine.

**Test harness (6 cases, pass threshold ≥ 4/6):** Six predefined natural language queries are run through the full agentic pipeline. Each case checks genre parsing accuracy, top recommendation quality, and confidence threshold. Cases include well-supported genres (lofi, metal, classical, reggae) and one gym/workout case checking energy level rather than a specific song title. The 4/6 threshold tolerates Gemini's nondeterminism without making the evaluation meaningless.

**Manual adversarial testing:**
- blues/sad: mapped to jazz/melancholic, confidence ~48%, disclaimer shown
- metal+peaceful: conflicting preferences, system returned heavy songs (energy signal dominated), confidence ~55%
- folk+intense+high energy: unexpected results but no errors; confidence flagged the contradiction

**What surprised me:** Confidence scoring worked better than expected. On the first run with "blues" input, Gemini returned a confidence of 0.45 and included reasoning like "blues is not in the catalog vocabulary, so the genre match is approximate." That is exactly the right behavior, and I did not have to hard-code it — Gemini inferred it from the catalog context.

**What didn't work as expected:** The explanation step occasionally over-explained, adding filler sentences like "I hope you enjoy these recommendations." This is not harmful but makes the output slightly less professional. Tightening the system prompt helped but didn't eliminate it entirely.

---

## 8. AI Collaboration Reflection

**One instance where AI was genuinely helpful:**
When designing the `parse_query` function, I was initially going to use a plain text prompt asking Gemini to "respond with JSON". Claude Code pointed out that this is fragile — the model might include preamble text, use different key names, or add formatting that breaks `json.loads()` — and suggested using Gemini's JSON mode (`response_mime_type="application/json"`) instead. That change made the parsing step reliable across all test runs with no manual string cleaning required.

**One instance where AI's suggestion was flawed:**
During planning, Claude Code initially designed the agentic workflow around the Anthropic API, which requires a paid key. When asked to switch to a free alternative, the migration plan referenced an `output_config` parameter that does not exist in the `google-generativeai` SDK. The correct approach (`response_mime_type` inside `GenerationConfig`) had to be verified against the actual SDK documentation — a reminder that AI-generated code referencing specific SDK APIs always needs to be checked against the real docs before use.

---

## 9. Reflection

The most important thing I learned building VibeMatch 2.0 is that Gemini is most useful when it is given a well-defined role with clear inputs and outputs. The `parse_query` step works reliably because the JSON mode constraint tells Gemini exactly what shape to return. The `explain_with_context` step works well because Gemini is given the actual song data and told not to invent anything. When boundaries are unclear — as in early experiments where the confidence step had no output format — the output was inconsistent.

The RAG design also taught me something about what retrieval actually means. I initially thought "RAG" meant "using a vector database." But the core idea is simpler: find relevant context before calling the LLM so it can reason about specific data rather than training knowledge. The weighted scoring algorithm is retrieval. Gemini is generation. The architecture pattern holds even without a vector store.

The biggest remaining limitation is the vocabulary ceiling. A system that serves blues listeners as second-class citizens without telling them is not trustworthy. The confidence score is a partial fix — it surfaces the problem — but the real fix would be a larger, more diverse catalog or a way to map genre descriptions to audio features rather than string labels.

What this project says about me as an AI engineer: I am interested in the boundary between rule-based systems and language models — in finding the right job for each. The scoring algorithm is deterministic, auditable, and fast. Gemini is flexible, expressive, and contextual. Neither would work as well doing the other's job. Learning when to use which tool is the skill I am most proud of developing in this project.
