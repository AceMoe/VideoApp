from app.services.matching_service import MatchingService


class FakeModel:
    def encode(self, text: str):
        val = len(text)
        return [val, val / 2, 1.0]


def test_similarity_scoring_prefers_resolution_and_duration() -> None:
    service = MatchingService(model=FakeModel())
    sentence = "A scenic mountain landscape during sunrise"

    low_clip = {
        "title": "mountain sunrise",
        "description": "scenic nature",
        "width": 640,
        "height": 360,
        "duration": 2,
    }
    high_clip = {
        "title": "mountain sunrise",
        "description": "scenic nature",
        "width": 1920,
        "height": 1080,
        "duration": 8,
    }

    assert service.score_clip(sentence, high_clip, min_duration_sec=3) > service.score_clip(
        sentence, low_clip, min_duration_sec=3
    )


def test_select_best_clip_orders_by_score() -> None:
    service = MatchingService(model=FakeModel())
    sentence = "City traffic at night"
    clips = [
        {"title": "city", "description": "night traffic", "width": 1280, "height": 720, "duration": 6},
        {"title": "forest", "description": "trees", "width": 640, "height": 360, "duration": 6},
    ]

    best, alternatives = service.select_best_clip(sentence, clips)
    assert best is not None
    assert len(alternatives) == 2
    assert alternatives[0]["score"] >= alternatives[1]["score"]
