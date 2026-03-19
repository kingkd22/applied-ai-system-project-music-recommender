# 🎵 Music Recommender Simulation

## Project Summary

This project builds a content-based music recommender in Python. It reads a catalog of 18 songs from a CSV file, scores each one against a user preference profile, and returns the top five matches ranked by score. The scoring uses seven features: genre, mood, energy, valence, danceability, acousticness, and artist. Genre and mood use partial credit based on musical families so similar genres still earn points even without an exact match.

---

## How The System Works

Explain your design in plain language.

Some prompts to answer:

- What features does each `Song` use in your system
  - For example: genre, mood, energy, tempo
- What information does your `UserProfile` store
- How does your `Recommender` compute a score for each song
- How do you choose which songs to recommend

You can include a simple diagram or bullet list if helpful.

Real-world recommenders like Spotify or YouTube work by turning both content and user behavior into numbers, then finding the closest match. They track what you skip, replay, and save to build a hidden taste profile. My version simulates this idea at a small scale using only content-based matching with no listening history, just a hand-written user profile compared directly against song attributes. The system prioritizes genre and mood as the strongest signals of intent (the way a user choosing a playlist already knows what they want), then uses energy proximity to reward songs that feel the right intensity, acousticness to match texture preference, and artist as a small bonus for familiarity.

**Song features used:**
- `genre` — the broad musical category (pop, lofi, rock, jazz, ambient, synthwave, indie pop, metal, country, classical, hip-hop, r&b, edm, folk, reggae)
- `mood` — the emotional tone of the track (happy, chill, intense, focused, moody, relaxed, angry, nostalgic, peaceful, energetic, romantic, melancholic)
- `energy` — a 0-1 value for how high-intensity the track feels
- `valence` — a 0-1 value for how positive or uplifting the track feels
- `danceability` — a 0-1 value for how suited the track is for dancing
- `acousticness` — a 0-1 value for how acoustic vs. electronic the track sounds
- `artist` — the performing artist, used as a familiarity signal

**UserProfile stores:**
- `favorite_genre` — the genre the user most wants to hear
- `favorite_mood` — the mood or vibe they are looking for
- `target_energy` — their preferred energy level on a 0-1 scale
- `target_valence` — their preferred positivity level on a 0-1 scale
- `target_danceability` — their preferred danceability level on a 0-1 scale
- `likes_acoustic` — whether they prefer acoustic or electronic sounds
- `favorite_artist` — an optional artist they already enjoy

**Scoring:** For each song, the `Recommender` computes a weighted score across seven features. Genre and mood use partial credit based on genre and mood families, so similar genres like folk and country still earn points even without an exact label match. Three numeric proximity scores (energy, valence, danceability) make up 50% of the total, so a song that sounds right can rank well based on feel alone. Acousticness is scored directionally based on `likes_acoustic`. Artist adds a small bonus for familiarity. All components produce a value between 0 and 1 and the weights sum to 1.0.

**Selection:** Once every song in the catalog has a score, the system sorts all songs by score in descending order and returns the top k results. The song with the highest overall match to the user profile is recommended first.

**Data Flow:**

```mermaid
flowchart TD
    A[songs.csv] -->|csv.DictReader| B[load_songs\nreturns List of Dicts]
    B --> C{For each song\nin catalog}
    D[UserProfile\ngenre · mood · energy\nvalence · danceability\nacousticness · artist] --> C
    C --> E[genre_score\n1.0 exact · 0.5 same family · 0.0 different]
    C --> F[mood_score\n1.0 exact · 0.5 same family · 0.0 different]
    C --> G[energy proximity\n1 minus abs difference]
    C --> H[valence proximity\n1 minus abs difference]
    C --> I[danceability proximity\n1 minus abs difference]
    C --> J[acousticness score\ndirectional based on likes_acoustic]
    C --> K[artist match\n1.0 or 0.0]
    E & F & G & H & I & J & K --> L[Weighted sum\nscore in 0 to 1]
    L --> M[List of scored songs\nsong · score · explanation]
    M -->|sort descending| N[Top k songs\nreturned as recommendations]
```

**Algorithm Recipe (Scoring Formula):**

```
score = 0.20 x genre_score
      + 0.15 x mood_score
      + 0.20 x (1 - |target_energy - song.energy|)
      + 0.15 x (1 - |target_valence - song.valence|)
      + 0.15 x (1 - |target_danceability - song.danceability|)
      + 0.10 x acousticness_score
      + 0.05 x artist_match
```

**Genre families (partial credit):**

| Family | Genres in this family |
|---|---|
| pop_vocal | pop, indie pop, r&b, hip-hop |
| electronic | edm, synthwave |
| acoustic | folk, country, classical, jazz |
| chill_ambient | lofi, ambient, reggae |
| high_energy | rock, metal |

An exact genre match scores 1.0. A song in the same family as the user's favorite genre scores 0.5. A song in a different family scores 0.0.

**Mood families (partial credit):**

| Family | Moods in this family |
|---|---|
| calm | chill, peaceful, relaxed |
| active | energetic, intense, angry |
| positive | happy, romantic |
| introspective | melancholic, moody, nostalgic, focused |

An exact mood match scores 1.0. A song in the same family scores 0.5. A song in a different family scores 0.0.

**Potential Biases:**
- Genre and mood together account for 35% of the score. A song that misses both is capped at 0.65 even with perfect numeric feature scores.
- The artist bonus (0.05) rarely fires because most artists appear only once in the catalog.
- Genre families are hand-defined and reflect one person's view of musical similarity. A listener who hears reggae as closer to folk than to ambient would disagree with the groupings used here.
- The catalog was curated by one person and skews toward English-language Western genres. Users whose tastes fall outside these styles will consistently receive lower-confidence recommendations.

**Sample Output:**

![Recommendation results](results.png)

---

## Getting Started

### Setup

1. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python -m src.main
```

### Running Tests

Run the starter tests with:

```bash
pytest
```

You can add more tests in `tests/test_recommender.py`.

---

## Stress Test with Diverse Profiles

![](stresstest1.png)

![](stresstest2.png)

![](stresstest3.png)

![](stresstest4.png)

![](stresstest5.png)

---

## Experiments You Tried

**Weight shift:** The energy weight was doubled from 0.20 to 0.40 and the genre weight was halved from 0.20 to 0.10. Mood was reduced from 0.15 to 0.05 to keep the weights summing to 1.0. Gym Hero and Ultraviolet Drop climbed the rankings because their energy values were close to the target. Rooftop Lights dropped because mood mattered less and its energy was slightly off. The results were different but not more accurate. Prioritizing energy over mood surfaced songs that felt physically similar but emotionally wrong for a happy pop listener.

**Unknown genre and mood:** A profile was tested with genre set to blues and mood set to sad. Neither label exists in the catalog. Every song scored zero on both genre and mood. The best total score any song could reach was 0.54. This confirmed the system cannot serve users whose tastes fall outside its vocabulary.

**Artist not in catalog:** A profile was set with favorite artist as The Beatles. No song matched. The artist field returned zero with no error and the rankings were driven entirely by the other features. The fallback worked correctly.

---

## Limitations and Risks

The catalog only has 18 songs. Any result at this size is illustrative, not meaningful.

The system does not understand lyrics, language, cultural context, or tempo feel. Two songs can score identically and still sound nothing alike to a real listener.

Genre and mood families are hand-written by one person. Someone else might group the genres differently and get different results.

A pop user has more songs earning partial genre credit than a rock user does. This structural imbalance means some users consistently get better results than others, not because the music fits them better but because the catalog was built around more of their preferences.

Users with a genre or mood outside the 15 and 12 labels the system knows will always receive lower scores. There is no way to earn full credit if your taste is not already in the vocabulary.

---

## Reflection

Read and complete `model_card.md`:

[**Model Card**](model_card.md)

A recommender does not need to understand music to produce results that feel right. It just needs consistent numbers and a scoring rule. The most surprising moment in this project was realizing that Gym Hero kept showing up for happy pop listeners not because of a bug, but because the numbers for energy, valence, and danceability all agreed. The mood label said one thing and the feature scores said another, and the system had no way to know which one a real person would trust.

Bias in this kind of system is hard to see from the outside. A blues listener and a pop listener would both get a list of five results. The blues listener might not know their recommendations were lower quality because the system had no vocabulary for their taste. That invisible penalty is what makes fairness in AI systems difficult to evaluate without deliberately designing tests to look for it.

---

## Model Card

### 1. Model Name

**VibeMatch 1.0**

---

### 2. Intended Use

VibeMatch recommends songs from a small catalog based on a user's stated taste preferences. It is designed for classroom exploration, not for real-world deployment.

The system assumes the user can describe what they want using genre, mood, and numeric preferences like energy level and how acoustic or electronic they want the music to feel. It does not track listening history or learn over time. Every recommendation is based entirely on what the user says they want, not on what they have actually listened to.

---

### 3. How It Works

Each song in the catalog gets a score between 0 and 1. The score reflects how closely the song matches the user's preferences.

Genre and mood are compared as labels. An exact match gets full credit. A match within the same musical family, like folk and country, gets partial credit. A mismatch gets no credit. This partial credit system was added to avoid punishing songs that are close in feel but not identical in label.

Features like energy, valence, and danceability are compared by distance. The closer a song's value is to the user's target, the higher it scores on that feature. All the individual feature scores are added together using fixed weights. The song with the highest total score is recommended first.

---

### 4. Data

The catalog contains 18 songs across 15 genres and 12 moods. It started with 10 songs from the project starter and 8 more were added to fill gaps in genre and mood coverage.

Genres represented: pop, indie pop, lofi, rock, jazz, ambient, synthwave, hip-hop, r&b, edm, folk, country, classical, metal, and reggae. Moods represented: happy, chill, intense, focused, moody, relaxed, angry, nostalgic, peaceful, energetic, romantic, and melancholic.

The dataset has real gaps. There is no blues, soul, funk, or world music beyond reggae. All songs are English-language Western genres. Any user whose taste falls outside these categories will get lower-quality recommendations.

---

### 5. Strengths

The system works best for users whose preferences fall within the genres and moods the catalog covers well. The happy pop profile and the chill lofi profile both produced top results that matched intuition on the first run.

The partial credit system adds flexibility that a simple exact-match approach would not have. A lofi user gets reasonable results even when no lofi song is a perfect fit, because ambient and reggae are in the same family and earn partial credit.

The explanation output makes the system transparent. Each recommendation shows exactly which features matched, which were close, and which missed.

---

### 6. Limitations and Bias

The most significant bias is that some genre preferences are better supported than others. The pop_vocal family groups four genres together (pop, indie pop, r&b, hip-hop), so a pop user receives partial credit from five songs in the catalog through family overlap. A rock user only shares a family with metal, giving partial credit from just one other song. Pop-adjacent users will almost always see higher scores and more varied top-5 results, not because the music is better suited to them but because the system was built around more of their preferences.

The blues/sad stress test made this concrete. When both genre and mood fall outside the catalog vocabulary, the scoring formula assigns zero to 35 percent of the total weight. The highest score any song could achieve in that test was 0.54. In a real product, users with niche or underrepresented tastes would consistently receive worse recommendations through no fault of their own.

The system also does not consider lyrics, language, tempo ranges, or cultural context. Two songs can have identical numeric feature values and still feel nothing alike to a real listener.

---

### 7. Evaluation

Six profiles were tested: a high-energy pop listener, a chill lofi study listener, a deep intense rock listener, and three adversarial cases. The adversarial cases were a metal fan who wants peaceful music, a listener whose genre and mood do not exist anywhere in the catalog, and a folk fan who wants high-energy intense songs.

The most useful test was the simplest one: the happy pop profile. The top result, Sunrise City, made perfect sense. What was surprising was that Gym Hero kept appearing in the top three even though its mood is labeled intense, not happy. The recommender does not understand what happy means the way a person does. The numbers agreed even when the words did not.

The adversarial profiles confirmed a real weakness. When the blues/sad profile ran, every song returned zero for both genre and mood. The best score it could produce was 0.54 out of 1.0.

---

### 8. Future Work

The most important improvement would be adding listening history so the system learns from what a user actually plays or skips.

Adding a diversity rule would help the top results feel less repetitive. A rule that forces at least two different genres into the top five would make recommendations more exploratory.

Expanding the genre and mood vocabulary is necessary before the system could serve a wider audience. Any label outside the current 15 genres and 12 moods gets zero credit.

It would also be worth experimenting with learning genre similarity from audio features instead of writing the families by hand. That would remove one of the biggest sources of human bias in the current design.

---

### 9. Personal Reflection

The biggest learning moment was realizing how much work a label does. When the system assigned zero credit to the blues/sad profile, it was not because the songs were wrong. It was because the word blues did not appear in a dictionary I wrote. That felt like an important lesson about how AI systems can fail people quietly, without any error message.

Using AI tools helped me move faster on parts I understood well, like structuring the scoring formula and formatting the output. The moments where I had to double-check were the design choices, like choosing the genre families or setting the weights. The tool could generate a formula but it could not tell me whether folk and country should be in the same family. That required judgment about music, not code.

What surprised me most was how convincing a simple weighted average can feel. The system has no understanding of music at all. It adds up seven numbers and sorts a list. But when Sunrise City appeared at the top for the pop/happy profile with a 0.95 score, it felt like a real recommendation.

If I extended this project, I would want to try replacing the hand-written genre families with a similarity score learned from the audio features themselves. Instead of deciding that folk and country are related, the system would figure that out by noticing that folk and country songs tend to have similar energy, acousticness, and valence values.
