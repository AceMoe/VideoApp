from __future__ import annotations

import os
from typing import Any

import httpx

from app.services.cache_manager import CacheManager


class PixabayService:
    BASE_URL = "https://pixabay.com/api/videos/"

    def __init__(self, cache: CacheManager) -> None:
        self.api_key = os.getenv("PIXABAY_API_KEY")
        self.cache = cache

    async def search_videos(self, query: str, per_page: int = 10) -> list[dict[str, Any]]:
        cached = self.cache.get_search_cache("pixabay", query)
        if cached is not None:
            return cached

        if not self.api_key:
            return []

        params = {
            "key": self.api_key,
            "q": query,
            "per_page": per_page,
        }
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.get(self.BASE_URL, params=params)
            response.raise_for_status()
            data = response.json()

        normalized: list[dict[str, Any]] = []
        for item in data.get("hits", []):
            large = item.get("videos", {}).get("large") or item.get("videos", {}).get("medium") or {}
            normalized.append(
                {
                    "source": "pixabay",
                    "clip_id": str(item.get("id", "")),
                    "url": large.get("url", ""),
                    "preview_url": large.get("thumbnail", ""),
                    "duration": float(item.get("duration") or 0),
                    "width": int(item.get("videos", {}).get("large", {}).get("width") or 0),
                    "height": int(item.get("videos", {}).get("large", {}).get("height") or 0),
                    "title": item.get("tags", ""),
                    "description": item.get("tags", ""),
                }
            )

        self.cache.set_search_cache("pixabay", query, normalized)
        return normalized
