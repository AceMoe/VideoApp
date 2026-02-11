from __future__ import annotations

import os
from typing import Any

import httpx

from app.services.cache_manager import CacheManager


class PexelsService:
    BASE_URL = "https://api.pexels.com/videos/search"

    def __init__(self, cache: CacheManager) -> None:
        self.api_key = os.getenv("PEXELS_API_KEY")
        self.cache = cache

    async def search_videos(self, query: str, per_page: int = 10) -> list[dict[str, Any]]:
        cached = self.cache.get_search_cache("pexels", query)
        if cached is not None:
            return cached

        if not self.api_key:
            return []

        headers = {"Authorization": self.api_key}
        params = {"query": query, "per_page": per_page}

        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(self.BASE_URL, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()

        normalized: list[dict[str, Any]] = []
        for item in data.get("videos", []):
            files = sorted(item.get("video_files", []), key=lambda f: f.get("width", 0), reverse=True)
            best = files[0] if files else {}
            normalized.append(
                {
                    "source": "pexels",
                    "clip_id": str(item.get("id", "")),
                    "url": best.get("link", ""),
                    "preview_url": item.get("image", ""),
                    "duration": float(item.get("duration") or 0),
                    "width": int(best.get("width") or 0),
                    "height": int(best.get("height") or 0),
                    "title": query,
                    "description": " ".join((item.get("url", ""), query)),
                }
            )

        self.cache.set_search_cache("pexels", query, normalized)
        return normalized
