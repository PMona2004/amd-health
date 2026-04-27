"""NutriLens AI - Rate Limiting Middleware using SlowAPI."""

from __future__ import annotations

from slowapi import Limiter
from slowapi.util import get_remote_address

from src.utils.logger import get_logger

logger = get_logger(__name__)

# Global limiter instance — keyed by Firebase UID when available, else IP
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["1000/day", "60/minute"],
    storage_uri="memory://",
)
