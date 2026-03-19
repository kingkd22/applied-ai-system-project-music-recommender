# Model Card: Music Recommender Simulation

## 1. Model Name

**VibeMatch 1.0**

---

## 2. Intended Use

VibeMatch recommends songs from a small catalog based on a user's stated taste preferences. It is designed for classroom exploration, not for real-world deployment.

The system assumes the user can describe what they want using genre, mood, and numeric preferences like energy level and how acoustic or electronic they want the music to feel. It does not track listening history or learn over time. Every recommendation is based entirely on what the user says they want, not on what they have actually listened to.

---

## 3. How the Model Works

Each song in the catalog gets a score between 0 and 1. The score reflects how closely the song matches the user's preferences.

Genre and mood are compared as labels. An exact match gets full credit. A match within the same musical family, like folk and country, gets partial credit. A mismatch gets no credit. This partial credit system was added to avoid punishing songs that are close in feel but not identical in label.

Features like energy, valence, and danceability are compared by distance. The closer a song's value is to the user's target, the higher it scores on that feature. A song with energy 0.82 scores higher for a user who wants 0.80 than a song with energy 0.40 does.

All the individual feature scores are added together using fixed weights. Energy counts the most among numeric features. Genre counts the most overall. The song with the highest total score is recommended first.

---

## 4. Data

The catalog contains 18 songs across 15 genres and 12 moods. It started with 10 songs from the project starter and 8 more were added to fill gaps in genre and mood coverage.

Genres represented: pop, indie pop, lofi, rock, jazz, ambient, synthwave, hip-hop, r&b, edm, folk, country, classical, metal, and reggae. Moods represented: happy, chill, intense, focused, moody, relaxed, angry, nostalgic, peaceful, energetic, romantic, and melancholic.

The dataset has real gaps. There is no blues, soul, funk, or world music beyond reggae. All songs are English-language Western genres. Any user whose taste falls outside these categories will get lower-quality recommendations because the system cannot award genre or mood credit for labels it has never seen.

---

## 5. Strengths

The system works best for users whose preferences fall within the genres and moods the catalog covers well. The happy pop profile and the chill lofi profile both produced top results that matched intuition on the first run.

The partial credit system adds flexibility that a simple exact-match approach would not have. A lofi user gets reasonable results even when no lofi song is a perfect fit, because ambient and reggae are in the same family and earn partial credit.

The explanation output makes the system transparent. Each recommendation shows exactly which features matched, which were close, and which missed. This makes it easy to understand why a specific song was chosen, which is something most real recommenders do not offer.

---

## 6. Limitations and Bias

Where the system struggles or behaves unfairly.

The most significant bias is that some genre preferences are better supported than others. The pop_vocal family groups four genres together (pop, indie pop, r&b, hip-hop), so a pop user receives partial credit from five songs in the catalog through family overlap. A rock user only shares a family with metal, giving partial credit from just one other song. Pop-adjacent users will almost always see higher scores and more varied top-5 results, not because the music is better suited to them but because the system was built around more of their preferences.

The blues/sad stress test made this concrete. When both genre and mood fall outside the catalog vocabulary, the scoring formula assigns zero to 35 percent of the total weight. The highest score any song could achieve in that test was 0.54. In a real product, users with niche or underrepresented tastes would consistently receive worse recommendations through no fault of their own.

The system also does not consider lyrics, language, tempo ranges, or cultural context. Two songs can have identical numeric feature values and still feel nothing alike to a real listener.

---

## 7. Evaluation

How you checked whether the recommender behaved as expected.

Six profiles were tested: a high-energy pop listener, a chill lofi study listener, a deep intense rock listener, and three adversarial cases. The adversarial cases were a metal fan who wants peaceful music, a listener whose genre and mood do not exist anywhere in the catalog, and a folk fan who wants high-energy intense songs. For each profile the goal was to check whether the top five results felt like what a real person with those preferences would want to hear.

The most useful test was the simplest one: the happy pop profile. The top result, Sunrise City, made perfect sense. What was surprising was that Gym Hero kept appearing in the top three even though its mood is labeled intense, not happy. To a non-programmer this feels like a bug, but it is actually the system working as designed. The recommender does not understand what happy means the way a person does. It checks whether the word happy matches the word intense and awards zero points for mood. But it gives a large amount of credit to energy level, valence, and danceability, and Gym Hero scores very close to the target on all three. The numbers agreed even when the words did not.

The adversarial profiles confirmed a real weakness. When the blues/sad profile ran, every song returned zero for both genre and mood because neither label exists in the system's vocabulary. The recommender had no choice but to guess based entirely on audio features. The best score it could produce was 0.54 out of 1.0.

---

## 8. Future Work

The most important improvement would be adding listening history. Right now the system only knows what the user says they want. A real recommender learns from what the user actually plays, skips, or replays, and that behavioral signal is far more accurate than a self-reported preference.

Adding a diversity rule would also help. The current system always picks the five closest matches, which means the top results can feel repetitive. A rule that forces at least two different genres into the top five would make recommendations feel more exploratory.

Expanding the genre and mood vocabulary is necessary before the system could serve a wider audience. Any label outside the current 15 genres and 12 moods gets zero credit, which is a hard ceiling on quality for those users.

Finally, it would be worth experimenting with letting users rate results and using that feedback to adjust their profile over time. Even a simple thumbs up or thumbs down could help the system improve without requiring any behavior tracking.

---

## 9. Personal Reflection

The biggest learning moment in this project was realizing how much work a label does. When the system assigned zero credit to the blues/sad profile, it was not because the songs were wrong. It was because the word blues did not appear in a dictionary I wrote. That felt like an important lesson about how AI systems can fail people quietly, without any error message, just a worse result.

Using AI tools helped me move faster on parts I understood well, like structuring the scoring formula and formatting the output. The moments where I had to double-check were the ones involving design choices, like choosing the genre families or setting the weights. The tool could generate a formula, but it could not tell me whether folk and country should be in the same family. That decision required judgment about music, not code.

What surprised me most was how convincing a simple weighted average can feel. The system has no understanding of music at all. It adds up seven numbers and sorts a list. But when Sunrise City appeared at the top for the pop/happy profile with a 0.95 score, it felt like a real recommendation. That gap between what the system is actually doing and what it feels like it is doing is something I did not expect.

If I extended this project, I would want to try replacing the hand-written genre families with a similarity score learned from the audio features themselves. Instead of deciding that folk and country are related, the system would figure that out by noticing that folk and country songs tend to have similar energy, acousticness, and valence values. That would remove one of the biggest sources of human bias in the current design.
