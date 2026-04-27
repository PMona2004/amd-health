"""NutriLens AI - In-Memory Cache with TTL."""

from __future__ import annotations

import time
from typing import Any, Optional


class TTLCache:
    """Thread-safe in-memory cache with time-to-live expiry."""

    def __init__(self, default_ttl: int = 300) -> None:
        self._store: dict[str, tuple[Any, float]] = {}
        self.default_ttl = default_ttl

    def get(self, key: str) -> Optional[Any]:
        """Retrieve a cached value; returns None if missing or expired."""
        if key not in self._store:
            return None
        value, expiry = self._store[key]
        if time.monotonic() > expiry:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Store a value with optional custom TTL."""
        ttl = ttl if ttl is not None else self.default_ttl
        self._store[key] = (value, time.monotonic() + ttl)

    def delete(self, key: str) -> None:
        """Explicitly remove a cached key."""
        self._store.pop(key, None)

    def clear(self) -> None:
        """Flush all cached entries."""
        self._store.clear()

    def __len__(self) -> int:
        return len(self._store)


# Shared application cache instances
vision_cache = TTLCache(default_ttl=3600)   # 1hr — Vision API results are stable
gemini_cache = TTLCache(default_ttl=300)    # 5min — AI responses
nutrition_cache = TTLCache(default_ttl=86400)  # 24hr — Nutrition data
