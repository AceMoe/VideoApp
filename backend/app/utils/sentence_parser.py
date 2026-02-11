from __future__ import annotations


def split_sentences(script_text: str) -> list[str]:
    """Split script text into sentences using '.' delimiter only."""
    if not script_text:
        return []

    return [segment.strip() for segment in script_text.split('.') if segment.strip()]
