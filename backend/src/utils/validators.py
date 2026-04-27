"""NutriLens AI - Input Validators."""

from __future__ import annotations

import imghdr
import re
from typing import Optional


MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024  # 5MB
ALLOWED_IMAGE_TYPES = {"jpeg", "jpg", "png", "webp", "gif"}
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


def validate_image_size(size_bytes: int) -> None:
    """Raise ValueError if image exceeds 5MB."""
    if size_bytes > MAX_IMAGE_SIZE_BYTES:
        raise ValueError(
            f"Image size {size_bytes / 1024 / 1024:.1f}MB exceeds the 5MB limit."
        )


def validate_image_type(content: bytes) -> str:
    """
    Return detected MIME type. Raise ValueError if not an allowed image type.

    Uses magic bytes (not filename extension) to prevent spoofing.
    """
    detected = imghdr.what(None, content)
    if detected is None or detected not in ALLOWED_IMAGE_TYPES:
        raise ValueError(
            f"Unsupported image type '{detected}'. "
            f"Allowed: {', '.join(ALLOWED_IMAGE_TYPES)}"
        )
    return f"image/{detected}"


def sanitize_text_input(text: str, max_length: int = 1000) -> str:
    """Strip HTML/script tags and enforce max length."""
    # Remove potential XSS vectors
    clean = re.sub(r"<[^>]+>", "", text)
    # Remove null bytes
    clean = clean.replace("\x00", "")
    return clean[:max_length].strip()


def validate_uid(uid: str) -> None:
    """Validate Firebase UID format."""
    if not uid or not re.match(r"^[a-zA-Z0-9_-]{1,128}$", uid):
        raise ValueError("Invalid user ID format.")


def validate_health_score(score: Optional[float]) -> None:
    """Ensure health score is in 0-100 range."""
    if score is not None and not (0 <= score <= 100):
        raise ValueError(f"Health score {score} must be between 0 and 100.")
