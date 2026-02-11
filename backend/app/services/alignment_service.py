from __future__ import annotations


class AlignmentService:
    def estimate_durations(
        self, sentences: list[str], transcript_text: str | None = None, narration_audio_path: str | None = None
    ) -> list[float]:
        if transcript_text:
            # Placeholder for Whisper/alignment integration.
            words = [len(s.split()) for s in sentences]
            total_words = sum(words) or 1
            base = max(1.0, total_words / 2.5)
            return [round(base * (w / total_words), 2) for w in words]

        if narration_audio_path:
            wpm = 140
            return [max(2.0, round(len(sentence.split()) / wpm * 60, 2)) for sentence in sentences]

        durations = []
        for sentence in sentences:
            words = len(sentence.split())
            durations.append(4.0 if words < 10 else 5.0 if words < 18 else 6.0)
        return durations
