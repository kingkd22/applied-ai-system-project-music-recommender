# 🎵 Music Recommender Simulation

## Project Summary

In this project you will build and explain a small music recommender system.

Your goal is to:

- Represent songs and a user "taste profile" as data
- Design a scoring rule that turns that data into recommendations
- Evaluate what your system gets right and wrong
- Reflect on how this mirrors real world AI recommenders

Replace this paragraph with your own summary of what your version does.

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

Use this section to document the experiments you ran. For example:

- What happened when you changed the weight on genre from 2.0 to 0.5
- What happened when you added tempo or valence to the score
- How did your system behave for different types of users

---

## Limitations and Risks

Summarize some limitations of your recommender.

Examples:

- It only works on a tiny catalog
- It does not understand lyrics or language
- It might over favor one genre or mood

You will go deeper on this in your model card.

---

## Reflection

Read and complete `model_card.md`:

[**Model Card**](model_card.md)

Write 1 to 2 paragraphs here about what you learned:

- about how recommenders turn data into predictions
- about where bias or unfairness could show up in systems like this


---

## 7. `model_card_template.md`

Combines reflection and model card framing from the Module 3 guidance. :contentReference[oaicite:2]{index=2}  

```markdown
# 🎧 Model Card - Music Recommender Simulation

## 1. Model Name

Give your recommender a name, for example:

> VibeFinder 1.0

---

## 2. Intended Use

- What is this system trying to do
- Who is it for

Example:

> This model suggests 3 to 5 songs from a small catalog based on a user's preferred genre, mood, and energy level. It is for classroom exploration only, not for real users.

---

## 3. How It Works (Short Explanation)

Describe your scoring logic in plain language.

- What features of each song does it consider
- What information about the user does it use
- How does it turn those into a number

Try to avoid code in this section, treat it like an explanation to a non programmer.

---

## 4. Data

Describe your dataset.

- How many songs are in `data/songs.csv`
- Did you add or remove any songs
- What kinds of genres or moods are represented
- Whose taste does this data mostly reflect

---

## 5. Strengths

Where does your recommender work well

You can think about:
- Situations where the top results "felt right"
- Particular user profiles it served well
- Simplicity or transparency benefits

---

## 6. Limitations and Bias

Where does your recommender struggle

Some prompts:
- Does it ignore some genres or moods
- Does it treat all users as if they have the same taste shape
- Is it biased toward high energy or one genre by default
- How could this be unfair if used in a real product

---

## 7. Evaluation

How did you check your system

Examples:
- You tried multiple user profiles and wrote down whether the results matched your expectations
- You compared your simulation to what a real app like Spotify or YouTube tends to recommend
- You wrote tests for your scoring logic

You do not need a numeric metric, but if you used one, explain what it measures.

---

## 8. Future Work

If you had more time, how would you improve this recommender

Examples:

- Add support for multiple users and "group vibe" recommendations
- Balance diversity of songs instead of always picking the closest match
- Use more features, like tempo ranges or lyric themes

---

## 9. Personal Reflection

A few sentences about what you learned:

- What surprised you about how your system behaved
- How did building this change how you think about real music recommenders
- Where do you think human judgment still matters, even if the model seems "smart"

