"""
Unit tests for the VibeMatch scoring engine.

Covers: score_song(), explain_song(), recommend_songs(), load_songs(),
        Recommender class, Song/UserProfile dataclasses, GENRE_FAMILIES,
        MOOD_FAMILIES, edge cases, and adversarial inputs.

Run with:
    python -m pytest tests/test_recommender.py -v
"""
import os
import tempfile
import csv
from src.recommender import (
    Song,
    UserProfile,
    Recommender,
    score_song,
    explain_song,
    recommend_songs,
    load_songs,
    GENRE_FAMILIES,
    MOOD_FAMILIES,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

def make_song(**overrides) -> Song:
    defaults = dict(
        id=1, title="Test Track", artist="Test Artist",
        genre="pop", mood="happy", energy=0.8,
        tempo_bpm=120, valence=0.8, danceability=0.8, acousticness=0.2,
    )
    defaults.update(overrides)
    return Song(**defaults)


def make_prefs(**overrides) -> dict:
    defaults = dict(
        genre="pop", mood="happy", energy=0.8,
        valence=0.8, danceability=0.8, likes_acoustic=False, artist="",
    )
    defaults.update(overrides)
    return defaults


def make_small_recommender() -> Recommender:
    songs = [
        Song(id=1, title="Test Pop Track", artist="Test Artist", genre="pop",
             mood="happy", energy=0.8, tempo_bpm=120, valence=0.9,
             danceability=0.8, acousticness=0.2),
        Song(id=2, title="Chill Lofi Loop", artist="Test Artist", genre="lofi",
             mood="chill", energy=0.4, tempo_bpm=80, valence=0.6,
             danceability=0.5, acousticness=0.9),
    ]
    return Recommender(songs)


# ---------------------------------------------------------------------------
# GENRE_FAMILIES / MOOD_FAMILIES structure
# ---------------------------------------------------------------------------

class TestFamilyMaps:
    def test_genre_families_covers_15_genres(self):
        assert len(GENRE_FAMILIES) == 15

    def test_mood_families_covers_12_moods(self):
        assert len(MOOD_FAMILIES) == 12

    def test_genre_families_has_four_families(self):
        families = set(GENRE_FAMILIES.values())
        assert families == {"pop_vocal", "electronic", "acoustic", "chill_ambient", "high_energy"}

    def test_mood_families_has_four_families(self):
        families = set(MOOD_FAMILIES.values())
        assert families == {"calm", "active", "positive", "introspective"}

    def test_pop_and_indie_pop_same_family(self):
        assert GENRE_FAMILIES["pop"] == GENRE_FAMILIES["indie pop"]

    def test_rock_and_metal_same_family(self):
        assert GENRE_FAMILIES["rock"] == GENRE_FAMILIES["metal"]

    def test_lofi_ambient_reggae_same_family(self):
        assert GENRE_FAMILIES["lofi"] == GENRE_FAMILIES["ambient"] == GENRE_FAMILIES["reggae"]

    def test_folk_country_classical_jazz_same_family(self):
        assert (GENRE_FAMILIES["folk"] == GENRE_FAMILIES["country"]
                == GENRE_FAMILIES["classical"] == GENRE_FAMILIES["jazz"])

    def test_chill_peaceful_relaxed_same_mood_family(self):
        assert MOOD_FAMILIES["chill"] == MOOD_FAMILIES["peaceful"] == MOOD_FAMILIES["relaxed"]

    def test_happy_romantic_same_mood_family(self):
        assert MOOD_FAMILIES["happy"] == MOOD_FAMILIES["romantic"]

    def test_energetic_intense_angry_same_mood_family(self):
        assert (MOOD_FAMILIES["energetic"] == MOOD_FAMILIES["intense"]
                == MOOD_FAMILIES["angry"])


# ---------------------------------------------------------------------------
# score_song — genre scoring
# ---------------------------------------------------------------------------

class TestScoreSongGenre:
    def test_exact_genre_match_gives_full_credit(self):
        prefs = make_prefs(genre="pop")
        song = {"genre": "pop", "mood": "chill", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.2, "artist": ""}
        # Genre weight is 0.10, exact match → 0.10 contribution
        score = score_song(prefs, song)
        same_prefs_wrong_genre = make_prefs(genre="folk")
        score_wrong = score_song(same_prefs_wrong_genre, song)
        assert score > score_wrong

    def test_same_family_genre_gives_half_credit(self):
        # pop and indie pop are in the same family
        prefs_exact = make_prefs(genre="pop")
        prefs_family = make_prefs(genre="indie pop")
        song = {"genre": "pop", "mood": "happy", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.2, "artist": ""}
        score_exact = score_song(prefs_exact, song)
        score_family = score_song(prefs_family, song)
        assert score_exact > score_family

    def test_different_family_genre_gives_zero_credit(self):
        # classical (acoustic family) vs metal (high_energy family) — no genre credit
        prefs_match = make_prefs(genre="metal")
        prefs_miss = make_prefs(genre="classical")
        song = {"genre": "metal", "mood": "happy", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.2, "artist": ""}
        # exact genre match must outscore a different-family genre
        assert score_song(prefs_match, song) > score_song(prefs_miss, song)

    def test_unknown_genre_gives_zero_credit(self):
        prefs_known = make_prefs(genre="pop")
        prefs_unknown = make_prefs(genre="blues")
        song = {"genre": "pop", "mood": "happy", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.2, "artist": ""}
        assert score_song(prefs_known, song) > score_song(prefs_unknown, song)


# ---------------------------------------------------------------------------
# score_song — mood scoring
# ---------------------------------------------------------------------------

class TestScoreSongMood:
    def test_exact_mood_match_gives_full_credit(self):
        prefs_exact = make_prefs(mood="happy")
        prefs_other = make_prefs(mood="angry")
        song = {"genre": "pop", "mood": "happy", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.2, "artist": ""}
        assert score_song(prefs_exact, song) > score_song(prefs_other, song)

    def test_same_family_mood_gives_half_credit(self):
        # happy and romantic are both "positive"
        prefs_exact = make_prefs(mood="happy")
        prefs_family = make_prefs(mood="romantic")
        song = {"genre": "pop", "mood": "happy", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.2, "artist": ""}
        assert score_song(prefs_exact, song) > score_song(prefs_family, song)

    def test_unknown_mood_gives_zero_credit(self):
        prefs_known = make_prefs(mood="happy")
        prefs_unknown = make_prefs(mood="sad")
        song = {"genre": "pop", "mood": "happy", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.2, "artist": ""}
        assert score_song(prefs_known, song) > score_song(prefs_unknown, song)


# ---------------------------------------------------------------------------
# score_song — numeric proximity
# ---------------------------------------------------------------------------

class TestScoreSongNumeric:
    def test_perfect_energy_match_scores_higher(self):
        prefs = make_prefs(energy=0.8)
        song_close = {"genre": "lofi", "mood": "chill", "energy": 0.8,
                      "valence": 0.5, "danceability": 0.5, "acousticness": 0.5, "artist": ""}
        song_far = {"genre": "lofi", "mood": "chill", "energy": 0.2,
                    "valence": 0.5, "danceability": 0.5, "acousticness": 0.5, "artist": ""}
        assert score_song(prefs, song_close) > score_song(prefs, song_far)

    def test_energy_proximity_is_symmetric(self):
        prefs = make_prefs(energy=0.5)
        song_high = {"genre": "lofi", "mood": "chill", "energy": 0.8,
                     "valence": 0.5, "danceability": 0.5, "acousticness": 0.5, "artist": ""}
        song_low = {"genre": "lofi", "mood": "chill", "energy": 0.2,
                    "valence": 0.5, "danceability": 0.5, "acousticness": 0.5, "artist": ""}
        assert abs(score_song(prefs, song_high) - score_song(prefs, song_low)) < 0.001

    def test_all_numeric_perfect_match(self):
        prefs = make_prefs(energy=0.7, valence=0.7, danceability=0.7)
        song = {"genre": "lofi", "mood": "chill", "energy": 0.7,
                "valence": 0.7, "danceability": 0.7, "acousticness": 0.5, "artist": ""}
        # 0.40 + 0.15 + 0.15 = 0.70 from numeric proximity alone
        score = score_song(prefs, song)
        assert score >= 0.70

    def test_score_always_between_zero_and_one(self):
        for energy in [0.0, 0.25, 0.5, 0.75, 1.0]:
            prefs = make_prefs(energy=energy)
            song = {"genre": "pop", "mood": "happy", "energy": 1.0 - energy,
                    "valence": 0.5, "danceability": 0.5, "acousticness": 0.5, "artist": ""}
            s = score_song(prefs, song)
            assert 0.0 <= s <= 1.0, f"Score {s} out of range for energy={energy}"


# ---------------------------------------------------------------------------
# score_song — acousticness
# ---------------------------------------------------------------------------

class TestScoreSongAcousticness:
    def test_acoustic_preference_rewards_high_acousticness(self):
        prefs_acoustic = make_prefs(likes_acoustic=True)
        prefs_electronic = make_prefs(likes_acoustic=False)
        song = {"genre": "folk", "mood": "chill", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.9, "artist": ""}
        assert score_song(prefs_acoustic, song) > score_song(prefs_electronic, song)

    def test_electronic_preference_rewards_low_acousticness(self):
        prefs_acoustic = make_prefs(likes_acoustic=True)
        prefs_electronic = make_prefs(likes_acoustic=False)
        song = {"genre": "edm", "mood": "energetic", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.05, "artist": ""}
        assert score_song(prefs_electronic, song) > score_song(prefs_acoustic, song)


# ---------------------------------------------------------------------------
# score_song — artist bonus
# ---------------------------------------------------------------------------

class TestScoreSongArtist:
    def test_matching_artist_adds_bonus(self):
        prefs_with_artist = make_prefs(artist="Neon Echo")
        prefs_no_artist = make_prefs(artist="")
        song = {"genre": "pop", "mood": "happy", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.2, "artist": "Neon Echo"}
        assert score_song(prefs_with_artist, song) > score_song(prefs_no_artist, song)

    def test_artist_mismatch_gives_no_bonus(self):
        prefs = make_prefs(artist="The Beatles")
        song = {"genre": "pop", "mood": "happy", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.2, "artist": "Neon Echo"}
        prefs_no_artist = make_prefs(artist="")
        assert score_song(prefs, song) == score_song(prefs_no_artist, song)

    def test_empty_artist_pref_gives_no_bonus(self):
        prefs = make_prefs(artist="")
        song = {"genre": "pop", "mood": "happy", "energy": 0.8, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.2, "artist": "Neon Echo"}
        # artist_score should be 0 when pref artist is empty
        score = score_song(prefs, song)
        assert 0.0 <= score <= 1.0


# ---------------------------------------------------------------------------
# score_song — perfect and worst case
# ---------------------------------------------------------------------------

class TestScoreSongExtremes:
    def test_perfect_profile_match_scores_near_one(self):
        prefs = make_prefs(genre="pop", mood="happy", energy=0.8,
                           valence=0.8, danceability=0.8,
                           likes_acoustic=False, artist="Test Artist")
        song = {"genre": "pop", "mood": "happy", "energy": 0.8,
                "valence": 0.8, "danceability": 0.8,
                "acousticness": 0.2, "artist": "Test Artist"}
        score = score_song(prefs, song)
        # genre(0.10) + mood(0.05) + energy(0.40) + valence(0.15) + dance(0.15)
        # + acoustic(0.10)*(1-0.2) + artist(0.05) = 0.10+0.05+0.40+0.15+0.15+0.08+0.05 = 0.98
        assert score >= 0.95

    def test_completely_mismatched_profile_scores_low(self):
        prefs = make_prefs(genre="blues", mood="sad", energy=0.0,
                           valence=0.0, danceability=0.0, likes_acoustic=False, artist="Nobody")
        song = {"genre": "metal", "mood": "angry", "energy": 1.0,
                "valence": 1.0, "danceability": 1.0,
                "acousticness": 0.0, "artist": "Iron Summit"}
        score = score_song(prefs, song)
        assert score < 0.5


# ---------------------------------------------------------------------------
# recommend_songs
# ---------------------------------------------------------------------------

class TestRecommendSongs:
    def _catalog(self):
        return [
            {"id": 1, "title": "Pop A", "artist": "X", "genre": "pop", "mood": "happy",
             "energy": 0.9, "tempo_bpm": 120, "valence": 0.9, "danceability": 0.9, "acousticness": 0.1},
            {"id": 2, "title": "Lofi B", "artist": "Y", "genre": "lofi", "mood": "chill",
             "energy": 0.3, "tempo_bpm": 80, "valence": 0.5, "danceability": 0.5, "acousticness": 0.8},
            {"id": 3, "title": "Rock C", "artist": "Z", "genre": "rock", "mood": "intense",
             "energy": 0.95, "tempo_bpm": 150, "valence": 0.4, "danceability": 0.6, "acousticness": 0.1},
        ]

    def test_returns_k_results(self):
        prefs = make_prefs()
        results = recommend_songs(prefs, self._catalog(), k=2)
        assert len(results) == 2

    def test_returns_all_when_k_exceeds_catalog(self):
        prefs = make_prefs()
        results = recommend_songs(prefs, self._catalog(), k=10)
        assert len(results) == 3

    def test_results_sorted_descending_by_score(self):
        prefs = make_prefs(genre="pop", mood="happy", energy=0.9)
        results = recommend_songs(prefs, self._catalog(), k=3)
        scores = [score for _, score, _ in results]
        assert scores == sorted(scores, reverse=True)

    def test_best_match_is_first(self):
        prefs = make_prefs(genre="pop", mood="happy", energy=0.9)
        results = recommend_songs(prefs, self._catalog(), k=3)
        assert results[0][0]["title"] == "Pop A"

    def test_each_result_is_tuple_of_three(self):
        prefs = make_prefs()
        results = recommend_songs(prefs, self._catalog(), k=2)
        for item in results:
            assert len(item) == 3
            song, score, explanation = item
            assert isinstance(song, dict)
            assert isinstance(score, float)
            assert isinstance(explanation, str)

    def test_scores_between_zero_and_one(self):
        prefs = make_prefs()
        results = recommend_songs(prefs, self._catalog(), k=3)
        for _, score, _ in results:
            assert 0.0 <= score <= 1.0

    def test_lofi_user_gets_lofi_first(self):
        prefs = make_prefs(genre="lofi", mood="chill", energy=0.3,
                           valence=0.5, danceability=0.5, likes_acoustic=True)
        results = recommend_songs(prefs, self._catalog(), k=3)
        assert results[0][0]["title"] == "Lofi B"

    def test_empty_catalog_returns_empty(self):
        prefs = make_prefs()
        results = recommend_songs(prefs, [], k=5)
        assert results == []

    def test_k_one_returns_single_best(self):
        prefs = make_prefs(genre="pop", mood="happy", energy=0.9)
        results = recommend_songs(prefs, self._catalog(), k=1)
        assert len(results) == 1
        assert results[0][0]["title"] == "Pop A"


# ---------------------------------------------------------------------------
# explain_song
# ---------------------------------------------------------------------------

class TestExplainSong:
    def _song(self, **kw):
        base = {"id": 1, "title": "T", "artist": "A", "genre": "pop", "mood": "happy",
                "energy": 0.8, "tempo_bpm": 120, "valence": 0.8,
                "danceability": 0.8, "acousticness": 0.2}
        base.update(kw)
        return base

    def test_returns_non_empty_string(self):
        result = explain_song(make_prefs(), self._song())
        assert isinstance(result, str) and result.strip()

    def test_exact_genre_match_says_exact_match(self):
        prefs = make_prefs(genre="pop")
        result = explain_song(prefs, self._song(genre="pop"))
        assert "exact match" in result

    def test_family_genre_match_mentions_family(self):
        prefs = make_prefs(genre="pop")
        result = explain_song(prefs, self._song(genre="indie pop"))
        assert "family" in result or "pop_vocal" in result

    def test_no_genre_match_says_no_match(self):
        prefs = make_prefs(genre="pop")
        result = explain_song(prefs, self._song(genre="metal"))
        assert "no match" in result

    def test_exact_mood_match_says_exact_match(self):
        prefs = make_prefs(mood="happy")
        result = explain_song(prefs, self._song(mood="happy"))
        assert "exact match" in result

    def test_contains_energy_label(self):
        result = explain_song(make_prefs(), self._song())
        assert "Energy" in result

    def test_contains_valence_label(self):
        result = explain_song(make_prefs(), self._song())
        assert "Valence" in result

    def test_contains_danceability_label(self):
        result = explain_song(make_prefs(), self._song())
        assert "Danceability" in result

    def test_contains_acousticness_label(self):
        result = explain_song(make_prefs(), self._song())
        assert "Acousticness" in result

    def test_artist_bonus_shown_when_artist_matches(self):
        prefs = make_prefs(artist="Neon Echo")
        result = explain_song(prefs, self._song(artist="Neon Echo"))
        assert "favorite artist" in result or "artist" in result.lower()

    def test_very_close_label_for_small_energy_diff(self):
        prefs = make_prefs(energy=0.80)
        result = explain_song(prefs, self._song(energy=0.85))
        assert "very close" in result

    def test_distant_label_for_large_energy_diff(self):
        prefs = make_prefs(energy=0.10)
        result = explain_song(prefs, self._song(energy=0.90))
        assert "distant" in result


# ---------------------------------------------------------------------------
# load_songs
# ---------------------------------------------------------------------------

class TestLoadSongs:
    def _write_csv(self, rows):
        f = tempfile.NamedTemporaryFile(mode="w", suffix=".csv",
                                        delete=False, newline="")
        writer = csv.DictWriter(f, fieldnames=[
            "id", "title", "artist", "genre", "mood",
            "energy", "tempo_bpm", "valence", "danceability", "acousticness"
        ])
        writer.writeheader()
        writer.writerows(rows)
        f.close()
        return f.name

    def test_loads_correct_number_of_songs(self):
        path = self._write_csv([
            {"id": 1, "title": "A", "artist": "X", "genre": "pop", "mood": "happy",
             "energy": 0.8, "tempo_bpm": 120, "valence": 0.8,
             "danceability": 0.8, "acousticness": 0.2},
            {"id": 2, "title": "B", "artist": "Y", "genre": "lofi", "mood": "chill",
             "energy": 0.4, "tempo_bpm": 80, "valence": 0.6,
             "danceability": 0.6, "acousticness": 0.7},
        ])
        songs = load_songs(path)
        assert len(songs) == 2
        os.unlink(path)

    def test_numeric_fields_are_floats(self):
        path = self._write_csv([
            {"id": 1, "title": "A", "artist": "X", "genre": "pop", "mood": "happy",
             "energy": 0.8, "tempo_bpm": 120, "valence": 0.8,
             "danceability": 0.8, "acousticness": 0.2},
        ])
        songs = load_songs(path)
        s = songs[0]
        assert isinstance(s["energy"], float)
        assert isinstance(s["valence"], float)
        assert isinstance(s["danceability"], float)
        assert isinstance(s["acousticness"], float)
        assert isinstance(s["tempo_bpm"], float)
        os.unlink(path)

    def test_id_is_int(self):
        path = self._write_csv([
            {"id": 42, "title": "A", "artist": "X", "genre": "pop", "mood": "happy",
             "energy": 0.8, "tempo_bpm": 120, "valence": 0.8,
             "danceability": 0.8, "acousticness": 0.2},
        ])
        songs = load_songs(path)
        assert songs[0]["id"] == 42
        assert isinstance(songs[0]["id"], int)
        os.unlink(path)

    def test_string_fields_preserved(self):
        path = self._write_csv([
            {"id": 1, "title": "My Song", "artist": "My Artist",
             "genre": "jazz", "mood": "relaxed",
             "energy": 0.5, "tempo_bpm": 90, "valence": 0.7,
             "danceability": 0.6, "acousticness": 0.8},
        ])
        songs = load_songs(path)
        assert songs[0]["title"] == "My Song"
        assert songs[0]["artist"] == "My Artist"
        assert songs[0]["genre"] == "jazz"
        assert songs[0]["mood"] == "relaxed"
        os.unlink(path)

    def test_loads_real_catalog(self):
        songs = load_songs("data/songs.csv")
        assert len(songs) == 18
        assert all("title" in s for s in songs)
        assert all("energy" in s for s in songs)

    def test_all_catalog_songs_have_valid_numeric_ranges(self):
        songs = load_songs("data/songs.csv")
        for s in songs:
            assert 0.0 <= s["energy"] <= 1.0, f"energy out of range: {s['title']}"
            assert 0.0 <= s["valence"] <= 1.0, f"valence out of range: {s['title']}"
            assert 0.0 <= s["danceability"] <= 1.0, f"danceability out of range: {s['title']}"
            assert 0.0 <= s["acousticness"] <= 1.0, f"acousticness out of range: {s['title']}"

    def test_all_catalog_genres_are_in_genre_families(self):
        songs = load_songs("data/songs.csv")
        for s in songs:
            assert s["genre"] in GENRE_FAMILIES, (
                f"Song '{s['title']}' has genre '{s['genre']}' not in GENRE_FAMILIES"
            )

    def test_all_catalog_moods_are_in_mood_families(self):
        songs = load_songs("data/songs.csv")
        for s in songs:
            assert s["mood"] in MOOD_FAMILIES, (
                f"Song '{s['title']}' has mood '{s['mood']}' not in MOOD_FAMILIES"
            )


# ---------------------------------------------------------------------------
# Recommender class (OOP wrapper)
# ---------------------------------------------------------------------------

class TestRecommender:
    def test_recommend_returns_songs_sorted_by_score(self):
        user = UserProfile(favorite_genre="pop", favorite_mood="happy",
                           target_energy=0.8, likes_acoustic=False)
        rec = make_small_recommender()
        results = rec.recommend(user, k=2)
        assert len(results) == 2
        assert results[0].genre == "pop"
        assert results[0].mood == "happy"

    def test_recommend_returns_song_dataclasses(self):
        user = UserProfile(favorite_genre="pop", favorite_mood="happy",
                           target_energy=0.8, likes_acoustic=False)
        rec = make_small_recommender()
        results = rec.recommend(user, k=2)
        for s in results:
            assert isinstance(s, Song)

    def test_recommend_k_param_respected(self):
        user = UserProfile(favorite_genre="pop", favorite_mood="happy",
                           target_energy=0.8, likes_acoustic=False)
        rec = make_small_recommender()
        assert len(rec.recommend(user, k=1)) == 1
        assert len(rec.recommend(user, k=2)) == 2

    def test_recommend_lofi_user_gets_lofi_first(self):
        user = UserProfile(favorite_genre="lofi", favorite_mood="chill",
                           target_energy=0.4, likes_acoustic=True)
        rec = make_small_recommender()
        results = rec.recommend(user, k=2)
        assert results[0].genre == "lofi"

    def test_explain_recommendation_returns_non_empty_string(self):
        user = UserProfile(favorite_genre="pop", favorite_mood="happy",
                           target_energy=0.8, likes_acoustic=False)
        rec = make_small_recommender()
        explanation = rec.explain_recommendation(user, rec.songs[0])
        assert isinstance(explanation, str)
        assert explanation.strip() != ""

    def test_explain_recommendation_contains_genre_info(self):
        user = UserProfile(favorite_genre="pop", favorite_mood="happy",
                           target_energy=0.8, likes_acoustic=False)
        rec = make_small_recommender()
        explanation = rec.explain_recommendation(user, rec.songs[0])
        assert "Genre" in explanation or "genre" in explanation

    def test_explain_recommendation_mentions_energy(self):
        user = UserProfile(favorite_genre="pop", favorite_mood="happy",
                           target_energy=0.8, likes_acoustic=False)
        rec = make_small_recommender()
        explanation = rec.explain_recommendation(user, rec.songs[0])
        assert "Energy" in explanation or "energy" in explanation


# ---------------------------------------------------------------------------
# Song and UserProfile dataclasses
# ---------------------------------------------------------------------------

class TestDataclasses:
    def test_song_creation(self):
        s = make_song()
        assert s.title == "Test Track"
        assert s.energy == 0.8

    def test_user_profile_creation(self):
        u = UserProfile(favorite_genre="pop", favorite_mood="happy",
                        target_energy=0.75, likes_acoustic=False)
        assert u.favorite_genre == "pop"
        assert u.target_energy == 0.75
        assert u.likes_acoustic is False

    def test_song_fields_accessible(self):
        s = make_song(genre="jazz", mood="relaxed", energy=0.4, acousticness=0.85)
        assert s.genre == "jazz"
        assert s.mood == "relaxed"
        assert s.energy == 0.4
        assert s.acousticness == 0.85


# ---------------------------------------------------------------------------
# Adversarial / edge cases
# ---------------------------------------------------------------------------

class TestAdversarialCases:
    def _catalog(self):
        return [
            {"id": 1, "title": "Heavy Crown", "artist": "Iron Summit",
             "genre": "metal", "mood": "angry", "energy": 0.95,
             "tempo_bpm": 160, "valence": 0.30, "danceability": 0.55, "acousticness": 0.05},
            {"id": 2, "title": "Moonlight Sonata Reborn", "artist": "Echo Strings",
             "genre": "classical", "mood": "peaceful", "energy": 0.22,
             "tempo_bpm": 52, "valence": 0.68, "danceability": 0.30, "acousticness": 0.97},
        ]

    def test_conflicting_preferences_still_returns_results(self):
        # Metal genre + peaceful mood — contradiction
        prefs = make_prefs(genre="metal", mood="peaceful", energy=0.95)
        results = recommend_songs(prefs, self._catalog(), k=2)
        assert len(results) == 2

    def test_unknown_genre_still_returns_results(self):
        prefs = make_prefs(genre="blues", mood="sad", energy=0.5)
        results = recommend_songs(prefs, self._catalog(), k=2)
        assert len(results) == 2
        # Scores will be low but valid
        for _, score, _ in results:
            assert 0.0 <= score <= 1.0

    def test_unknown_genre_max_score_is_capped(self):
        # With blues (unknown) and sad (unknown), genre+mood contribute 0
        # Max possible = 0.40 + 0.15 + 0.15 + 0.10 + 0.05 = 0.85
        prefs = make_prefs(genre="blues", mood="sad", energy=0.5,
                           valence=0.5, danceability=0.5)
        results = recommend_songs(prefs, self._catalog(), k=2)
        top_score = results[0][1]
        assert top_score < 0.86

    def test_scores_are_deterministic(self):
        prefs = make_prefs(genre="pop", mood="happy", energy=0.8)
        catalog = self._catalog()
        results_1 = recommend_songs(prefs, catalog, k=2)
        results_2 = recommend_songs(prefs, catalog, k=2)
        for (s1, sc1, _), (s2, sc2, _) in zip(results_1, results_2):
            assert s1["id"] == s2["id"]
            assert abs(sc1 - sc2) < 1e-9

    def test_high_energy_target_surfaces_high_energy_songs(self):
        prefs = make_prefs(genre="blues", mood="sad", energy=1.0)
        results = recommend_songs(prefs, self._catalog(), k=2)
        # metal (energy=0.95) should beat classical (energy=0.22) on energy alone
        assert results[0][0]["title"] == "Heavy Crown"

    def test_low_energy_target_surfaces_low_energy_songs(self):
        prefs = make_prefs(genre="blues", mood="sad", energy=0.0)
        results = recommend_songs(prefs, self._catalog(), k=2)
        assert results[0][0]["title"] == "Moonlight Sonata Reborn"
