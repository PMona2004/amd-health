"""NutriLens AI - Cloud Storage Service.

Handles secure image upload with signed URL generation.
"""

from __future__ import annotations

import uuid
from datetime import timedelta

from google.cloud import storage
from PIL import Image
import io

from src.config.settings import get_settings
from src.utils.logger import get_logger
from src.utils.validators import validate_image_size, validate_image_type

logger = get_logger(__name__)
_storage_client = None


def get_storage_client() -> storage.Client:
    """Lazy-init Cloud Storage client."""
    global _storage_client
    if _storage_client is None:
        _storage_client = storage.Client()
        logger.info("Cloud Storage client initialized")
    return _storage_client


async def upload_food_image(
    user_id: str,
    image_content: bytes,
    original_filename: str = "food.jpg",
) -> str:
    """
    Upload a food image to Cloud Storage.

    - Validates size and type (magic bytes, not extension)
    - Compresses to WebP for storage efficiency
    - Returns the public GCS URL

    Args:
        user_id: Firebase UID (used for path namespacing).
        image_content: Raw image bytes.
        original_filename: Original file name (for logging only).

    Returns:
        GCS blob URL string.
    """
    settings = get_settings()

    # Validate
    validate_image_size(len(image_content))
    validate_image_type(image_content)

    # Compress to WebP
    compressed = _compress_to_webp(image_content)

    # Build storage path
    file_id = str(uuid.uuid4())
    blob_path = f"food-images/{user_id}/{file_id}.webp"

    client = get_storage_client()
    bucket = client.bucket(settings.storage_bucket)
    blob = bucket.blob(blob_path)

    blob.upload_from_string(compressed, content_type="image/webp")
    blob.make_public()

    url = blob.public_url
    logger.info("Image uploaded", user_id=user_id, blob=blob_path, bytes=len(compressed))
    return url


def generate_signed_upload_url(user_id: str, file_id: str) -> str:
    """
    Generate a signed URL for direct client-side upload to Cloud Storage.

    Expires in 1 hour. Clients PUT directly — backend never handles bytes.
    """
    settings = get_settings()
    client = get_storage_client()
    blob_path = f"food-images/{user_id}/{file_id}.webp"
    bucket = client.bucket(settings.storage_bucket)
    blob = bucket.blob(blob_path)

    url = blob.generate_signed_url(
        version="v4",
        expiration=timedelta(hours=settings.signed_url_expiry_hours),
        method="PUT",
        content_type="image/webp",
    )
    return url


def _compress_to_webp(image_content: bytes, quality: int = 85) -> bytes:
    """Convert any image to WebP at quality 85 for storage efficiency."""
    try:
        img = Image.open(io.BytesIO(image_content))
        if img.mode in ("RGBA", "LA"):
            img = img.convert("RGB")

        # Cap at 1920px width while preserving aspect ratio
        if img.width > 1920:
            ratio = 1920 / img.width
            new_size = (1920, int(img.height * ratio))
            img = img.resize(new_size, Image.LANCZOS)

        buf = io.BytesIO()
        img.save(buf, format="WebP", quality=quality, optimize=True)
        return buf.getvalue()
    except Exception as exc:
        logger.warning("WebP compression failed, using original", error=str(exc))
        return image_content
