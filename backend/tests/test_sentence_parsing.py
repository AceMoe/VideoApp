from app.utils.sentence_parser import split_sentences


def test_split_sentences_uses_period_only() -> None:
    text = "First sentence. Second sentence .  Third sentence..."
    assert split_sentences(text) == ["First sentence", "Second sentence", "Third sentence"]


def test_split_sentences_removes_empty_segments() -> None:
    assert split_sentences(" . .One.") == ["One"]
