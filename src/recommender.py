import csv
import dataclasses
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass

GENRE_FAMILIES = {
    "pop":       "pop_vocal",
    "indie pop": "pop_vocal",
    "r&b":       "pop_vocal",
    "hip-hop":   "pop_vocal",
    "edm":       "electronic",
    "synthwave": "electronic",
    "folk":      "acoustic",
    "country":   "acoustic",
    "classical": "acoustic",
    "jazz":      "acoustic",
    "lofi":      "chill_ambient",
    "ambient":   "chill_ambient",
    "reggae":    "chill_ambient",
    "rock":      "high_energy",
    "metal":     "high_energy",
}

MOOD_FAMILIES = {
    "chill":       "calm",
    "peaceful":    "calm",
    "relaxed":     "calm",
    "energetic":   "active",
    "intense":     "active",
    "angry":       "active",
    "happy":       "positive",
    "romantic":    "positive",
    "melancholic": "introspective",
    "moody":       "introspective",
    "nostalgic":   "introspective",
    "focused":     "introspective",
}

@dataclass
class Song:
    """
    Represents a song and its attributes.
    Required by tests/test_recommender.py
    """
    id: int
    title: str
    artist: str
    genre: str
    mood: str
    energy: float
    tempo_bpm: float
    valence: float
    danceability: float
    acousticness: float

@dataclass
class UserProfile:
    """
    Represents a user's taste preferences.
    Required by tests/test_recommender.py
    """
    favorite_genre: str
    favorite_mood: str
    target_energy: float
    likes_acoustic: bool

class Recommender:
    """
    OOP implementation of the recommendation logic.
    Required by tests/test_recommender.py
    """
    def __init__(self, songs: List[Song]):
        self.songs = songs

    def recommend(self, user: UserProfile, k: int = 5) -> List[Song]:
        user_prefs = {
            "genre": user.favorite_genre,
            "mood": user.favorite_mood,
            "energy": user.target_energy,
            "valence": 0.5,
            "danceability": 0.5,
            "likes_acoustic": user.likes_acoustic,
            "artist": "",
        }
        songs_as_dicts = [dataclasses.asdict(s) for s in self.songs]
        results = recommend_songs(user_prefs, songs_as_dicts, k=k)
        return [Song(**song_dict) for song_dict, score, explanation in results]

    def explain_recommendation(self, user: UserProfile, song: Song) -> str:
        user_prefs = {
            "genre": user.favorite_genre,
            "mood": user.favorite_mood,
            "energy": user.target_energy,
            "valence": 0.5,
            "danceability": 0.5,
            "likes_acoustic": user.likes_acoustic,
            "artist": "",
        }
        return explain_song(user_prefs, dataclasses.asdict(song))

def score_song(user_prefs: Dict, song: Dict) -> float:
    """
    Computes a match score in [0, 1] between a user preference dict and a song dict.

    Scoring formula (weights sum to 1.0):
      0.20 * genre_score        (1.0 exact, 0.5 same family, 0.0 different)
      0.15 * mood_score         (1.0 exact, 0.5 same family, 0.0 different)
      0.20 * energy proximity   (1 - |target - value|)
      0.15 * valence proximity  (1 - |target - value|)
      0.15 * danceability proximity
      0.10 * acousticness score (directional: high if likes_acoustic, low if not)
      0.05 * artist match       (1.0 exact, 0.0 otherwise)
    """
    # --- genre (partial credit via family lookup) ---
    user_genre  = user_prefs.get("genre", "")
    song_genre  = song["genre"]
    if user_genre == song_genre:
        genre_score = 1.0
    elif GENRE_FAMILIES.get(user_genre) == GENRE_FAMILIES.get(song_genre) and user_genre in GENRE_FAMILIES:
        genre_score = 0.5
    else:
        genre_score = 0.0

    # --- mood (partial credit via family lookup) ---
    user_mood  = user_prefs.get("mood", "")
    song_mood  = song["mood"]
    if user_mood == song_mood:
        mood_score = 1.0
    elif MOOD_FAMILIES.get(user_mood) == MOOD_FAMILIES.get(song_mood) and user_mood in MOOD_FAMILIES:
        mood_score = 0.5
    else:
        mood_score = 0.0

    # --- numeric proximity scores ---
    energy_score      = 1.0 - abs(user_prefs.get("energy", 0.5)      - song["energy"])
    valence_score     = 1.0 - abs(user_prefs.get("valence", 0.5)     - song["valence"])
    danceability_score= 1.0 - abs(user_prefs.get("danceability", 0.5)- song["danceability"])

    # --- acousticness (directional) ---
    if user_prefs.get("likes_acoustic", False):
        acousticness_score = song["acousticness"]
    else:
        acousticness_score = 1.0 - song["acousticness"]

    # --- artist (exact match bonus) ---
    artist_score = 1.0 if user_prefs.get("artist", "") == song["artist"] and user_prefs.get("artist", "") != "" else 0.0

    # EXPERIMENT: doubled energy weight (0.20→0.40), halved genre (0.20→0.10),
    # reduced mood (0.15→0.05) to keep sum = 1.0
    return (
        0.10 * genre_score          # was 0.20
      + 0.05 * mood_score           # was 0.15
      + 0.40 * energy_score         # was 0.20
      + 0.15 * valence_score
      + 0.15 * danceability_score
      + 0.10 * acousticness_score
      + 0.05 * artist_score
    )


def load_songs(csv_path: str) -> List[Dict]:
    """
    Loads songs from a CSV file.
    Required by src/main.py
    """
    songs = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            songs.append({
                "id":           int(row["id"]),
                "title":        row["title"],
                "artist":       row["artist"],
                "genre":        row["genre"],
                "mood":         row["mood"],
                "energy":       float(row["energy"]),
                "tempo_bpm":    float(row["tempo_bpm"]),
                "valence":      float(row["valence"]),
                "danceability": float(row["danceability"]),
                "acousticness": float(row["acousticness"]),
            })
    print(f"Loaded songs: {len(songs)}")
    return songs

def explain_song(user_prefs: Dict, song: Dict) -> str:
    """
    Returns a human-readable, multi-line breakdown of why a song scored the way it did.
    """
    lines = []

    # genre
    user_genre = user_prefs.get("genre", "")
    song_genre = song["genre"]
    if user_genre == song_genre:
        lines.append(f"  Genre:        {song_genre} (exact match)")
    elif GENRE_FAMILIES.get(user_genre) == GENRE_FAMILIES.get(song_genre) and user_genre in GENRE_FAMILIES:
        family = GENRE_FAMILIES[song_genre]
        lines.append(f"  Genre:        {song_genre} (same {family} family as {user_genre})")
    else:
        lines.append(f"  Genre:        {song_genre} (no match with {user_genre})")

    # mood
    user_mood = user_prefs.get("mood", "")
    song_mood = song["mood"]
    if user_mood == song_mood:
        lines.append(f"  Mood:         {song_mood} (exact match)")
    elif MOOD_FAMILIES.get(user_mood) == MOOD_FAMILIES.get(song_mood) and user_mood in MOOD_FAMILIES:
        family = MOOD_FAMILIES[song_mood]
        lines.append(f"  Mood:         {song_mood} (same {family} family as {user_mood})")
    else:
        lines.append(f"  Mood:         {song_mood} (no match with {user_mood})")

    # numeric proximity
    for key, label in [("energy", "Energy"), ("valence", "Valence"), ("danceability", "Danceability")]:
        target = user_prefs.get(key, 0.5)
        value  = song[key]
        diff   = abs(target - value)
        closeness = "very close" if diff <= 0.10 else "close" if diff <= 0.25 else "distant"
        lines.append(f"  {label:<13} {value:.2f} vs target {target:.2f} ({closeness})")

    # acousticness
    prefers = "acoustic" if user_prefs.get("likes_acoustic", False) else "electronic"
    lines.append(f"  Acousticness: {song['acousticness']:.2f} (prefers {prefers})")

    # artist bonus
    fav_artist = user_prefs.get("artist", "")
    if fav_artist and fav_artist == song["artist"]:
        lines.append(f"  Artist:       {song['artist']} (favorite artist bonus)")

    return "\n".join(lines)


def recommend_songs(user_prefs: Dict, songs: List[Dict], k: int = 5) -> List[Tuple[Dict, float, str]]:
    """
    Functional implementation of the recommendation logic.
    Required by src/main.py
    """
    scored = sorted(
        ((song, score_song(user_prefs, song)) for song in songs),
        key=lambda item: item[1],
        reverse=True,
    )
    return [(song, score, explain_song(user_prefs, song)) for song, score in scored[:k]]
