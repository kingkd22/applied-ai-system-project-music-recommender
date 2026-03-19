"""
Command line runner for the Music Recommender Simulation.

This file helps you quickly run and test your recommender.

You will implement the functions in recommender.py:
- load_songs
- score_song
- recommend_songs
"""

from .recommender import load_songs, recommend_songs

DIVIDER = "-" * 44


def main() -> None:
    songs = load_songs("data/songs.csv")

    user_prefs = {
        "genre":         "pop",
        "mood":          "happy",
        "energy":        0.8,
        "valence":       0.75,
        "danceability":  0.80,
        "likes_acoustic": False,
        "artist":        "",
    }

    recommendations = recommend_songs(user_prefs, songs, k=5)

    profile_line = (
        f"genre={user_prefs['genre']}  mood={user_prefs['mood']}  "
        f"energy={user_prefs['energy']}  valence={user_prefs['valence']}  "
        f"danceability={user_prefs['danceability']}"
    )
    print(f"\nTop {len(recommendations)} recommendations")
    print(f"Profile: {profile_line}")
    print(DIVIDER)

    for i, (song, score, explanation) in enumerate(recommendations, 1):
        print(f"{i}. {song['title']}  (by {song['artist']})")
        print(f"   Score: {score:.2f}")
        print(explanation)
        print(DIVIDER)


if __name__ == "__main__":
    main()
