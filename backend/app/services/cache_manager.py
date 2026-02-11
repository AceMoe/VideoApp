from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


class CacheManager:
    def __init__(self, cache_root: Path | str = "cache") -> None:
        self.cache_root = Path(cache_root)
        self.search_cache_dir = self.cache_root / "search"
        self.download_cache_dir = self.cache_root / "downloads"
        self.search_cache_dir.mkdir(parents=True, exist_ok=True)
        self.download_cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_key(self, namespace: str, data: str) -> Path:
        digest = hashlib.sha256(f"{namespace}:{data}".encode("utf-8")).hexdigest()
        return self.search_cache_dir / f"{digest}.json"

    def get_search_cache(self, namespace: str, query: str) -> list[dict[str, Any]] | None:
        path = self._cache_key(namespace, query)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def set_search_cache(self, namespace: str, query: str, payload: list[dict[str, Any]]) -> None:
        path = self._cache_key(namespace, query)
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def get_download_path(self, url: str, extension: str = "mp4") -> Path:
        digest = hashlib.sha256(url.encode("utf-8")).hexdigest()
        return self.download_cache_dir / f"{digest}.{extension}"
