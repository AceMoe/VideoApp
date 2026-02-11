from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Protocol


class EncoderProtocol(Protocol):
    def encode(self, text: str): ...


class MatchingService:
    def __init__(self, model: EncoderProtocol | None = None) -> None:
        if model is not None:
            self.model = model
        else:
            from sentence_transformers import SentenceTransformer

            self.model = SentenceTransformer("all-MiniLM-L6-v2")

    @staticmethod
    def extract_keywords(sentence: str, max_keywords: int = 5) -> list[str]:
        tokens = re.findall(r"[a-zA-Z0-9]+", sentence.lower())
        stop_words = {"the", "a", "an", "and", "or", "to", "of", "in", "for", "on", "with", "is", "are"}
        filtered = [tok for tok in tokens if tok not in stop_words and len(tok) > 2]
        ranked = [word for word, _ in Counter(filtered).most_common(max_keywords)]
        return ranked or tokens[:max_keywords]

    def build_queries(self, sentence: str) -> list[str]:
        keywords = self.extract_keywords(sentence)
        if not keywords:
            return [sentence]
        full = " ".join(keywords)
        simplified = " ".join(keywords[:2]) if len(keywords) > 2 else full
        return [full, simplified, sentence]

    @staticmethod
    def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))
        denom = norm_a * norm_b
        if denom == 0:
            return 0.0
        return float(dot / denom)

    def score_clip(self, sentence: str, clip: dict[str, Any], min_duration_sec: float = 3.0) -> float:
        sentence_embedding = [float(x) for x in self.model.encode(sentence)]
        metadata = " ".join([clip.get("title", ""), clip.get("description", "")]).strip()
        metadata_embedding = [float(x) for x in self.model.encode(metadata or "generic stock footage")]

        semantic = self.cosine_similarity(sentence_embedding, metadata_embedding)
        sentence_keywords = set(self.extract_keywords(sentence))
        clip_keywords = set(self.extract_keywords(metadata))
        overlap = len(sentence_keywords & clip_keywords)
        keyword_bonus = min(0.2, overlap * 0.05)

        resolution = math.sqrt(max(0, clip.get("width", 0)) * max(0, clip.get("height", 0)))
        resolution_bonus = min(0.15, resolution / math.sqrt(1920 * 1080) * 0.15)

        duration = float(clip.get("duration", 0.0))
        duration_penalty = -0.2 if duration < min_duration_sec else 0.0

        return semantic + keyword_bonus + resolution_bonus + duration_penalty

    def select_best_clip(
        self, sentence: str, clips: list[dict[str, Any]], min_duration_sec: float = 3.0
    ) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
        scored = []
        for clip in clips:
            score = self.score_clip(sentence, clip, min_duration_sec=min_duration_sec)
            item = dict(clip)
            item["score"] = score
            scored.append(item)

        scored.sort(key=lambda c: c.get("score", 0.0), reverse=True)
        return (scored[0] if scored else None, scored[:5])
