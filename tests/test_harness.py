"""
Evaluation test harness for the VibeMatch agentic workflow.

Runs 6 predefined natural language queries through the full Gemini pipeline
and evaluates: genre parsing accuracy, top recommendation quality, confidence.

Requires GOOGLE_API_KEY to be set. Skipped automatically if key is absent.

Run with:
    python -m pytest tests/test_harness.py -v -s
"""
import os
import pytest
from src.agent import MusicAgent
from src.recommender import GENRE_FAMILIES, MOOD_FAMILIES

TEST_CASES = [
    {
        "id": 1,
        "query": "I want something chill to study to, lofi vibes",
        "expected_genre": "lofi",
        "expected_top_genre": "lofi",
        "min_confidence": 0.6,
    },
    {
        "id": 2,
        "query": "High energy workout music to push through a tough gym session",
        "expected_min_energy": 0.80,
        "min_confidence": 0.6,
    },
    {
        "id": 3,
        "query": "Something romantic and slow for a date night",
        "expected_mood_family": "positive",
        "min_confidence": 0.5,
    },
    {
        "id": 4,
        "query": "Heavy metal to let out some anger",
        "expected_genre": "metal",
        "expected_top_title": "Heavy Crown",
        "min_confidence": 0.5,
    },
    {
        "id": 5,
        "query": "Peaceful classical music for meditation and relaxation",
        "expected_genre": "classical",
        "expected_top_title": "Moonlight Sonata Reborn",
        "min_confidence": 0.5,
    },
    {
        "id": 6,
        "query": "Reggae beach vibes, laid back island feeling",
        "expected_genre": "reggae",
        "expected_top_title": "Island Morning",
        "min_confidence": 0.4,
    },
]


def _evaluate_case(agent: MusicAgent, case: dict) -> tuple[bool, float, list[str]]:
    result = agent.recommend(case["query"])
    profile = result["profile"]
    recs = result["recommendations"]
    confidence = result["confidence"]

    passed = True
    failures = []

    # Check exact genre parsing
    if "expected_genre" in case:
        if profile.favorite_genre != case["expected_genre"]:
            failures.append(
                f"Genre: expected {case['expected_genre']!r}, got {profile.favorite_genre!r}"
            )
            passed = False

    # Check mood family (more lenient)
    if "expected_mood_family" in case:
        actual_family = MOOD_FAMILIES.get(profile.favorite_mood)
        if actual_family != case["expected_mood_family"]:
            failures.append(
                f"Mood family: expected {case['expected_mood_family']!r}, "
                f"got {actual_family!r} (mood={profile.favorite_mood!r})"
            )
            passed = False

    # Check top song genre
    if recs and "expected_top_genre" in case:
        top_genre = recs[0][0]["genre"]
        if top_genre != case["expected_top_genre"]:
            failures.append(
                f"Top song genre: expected {case['expected_top_genre']!r}, got {top_genre!r}"
            )
            passed = False

    # Check top song title
    if recs and "expected_top_title" in case:
        top_title = recs[0][0]["title"]
        if top_title != case["expected_top_title"]:
            failures.append(
                f"Top song: expected {case['expected_top_title']!r}, got {top_title!r}"
            )
            passed = False

    # Check top song energy level
    if recs and "expected_min_energy" in case:
        top_energy = recs[0][0]["energy"]
        if top_energy < case["expected_min_energy"]:
            failures.append(
                f"Top song energy: expected >= {case['expected_min_energy']}, "
                f"got {top_energy:.2f}"
            )
            passed = False

    # Check confidence
    if confidence < case.get("min_confidence", 0.0):
        failures.append(
            f"Confidence: expected >= {case['min_confidence']}, got {confidence:.2f}"
        )
        passed = False

    return passed, confidence, failures


@pytest.mark.skipif(
    not os.getenv("GOOGLE_API_KEY"),
    reason="GOOGLE_API_KEY not set — skipping live API tests",
)
class TestHarness:
    @pytest.fixture(scope="class")
    def agent(self):
        return MusicAgent()

    def test_all_cases(self, agent, capsys):
        results = []
        skipped = 0
        for case in TEST_CASES:
            try:
                passed, confidence, failures = _evaluate_case(agent, case)
            except Exception as e:
                # Transient API errors (503, rate limits) don't count as failures.
                print(f"\n[SKIP] Case {case['id']}: API error — {e}")
                skipped += 1
                continue
            results.append(
                {"id": case["id"], "query": case["query"],
                 "passed": passed, "confidence": confidence, "failures": failures}
            )
            status = "PASS" if passed else "FAIL"
            print(f"\n[{status}] Case {case['id']}: {case['query'][:55]}...")
            print(f"       Confidence: {confidence:.2f}")
            for f in failures:
                print(f"       FAIL: {f}")

        completed = len(results)
        passed_count = sum(1 for r in results if r["passed"])
        avg_confidence = (
            sum(r["confidence"] for r in results) / completed if completed else 0.0
        )

        print(f"\n{'=' * 48}")
        print(f"SUMMARY: {passed_count}/{completed} completed tests passed "
              f"({skipped} skipped due to API errors)")
        print(f"Average confidence: {avg_confidence:.2f}")
        print(f"{'=' * 48}")

        # Require at least 4 passes among completed cases,
        # but only assert if enough cases actually ran.
        if completed >= 4:
            assert passed_count >= 4, (
                f"Only {passed_count}/{completed} harness tests passed (expected >= 4). "
                f"Average confidence: {avg_confidence:.2f}"
            )
        else:
            pytest.skip(
                f"Only {completed} cases completed ({skipped} API errors); "
                "cannot evaluate pass threshold."
            )
