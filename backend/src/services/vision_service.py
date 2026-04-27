"""NutriLens AI - Google Cloud Vision API Service.

Wraps Vision API food label detection with caching and fallback handling.
"""

from __future__ import annotations

import base64
import hashlib
from typing import Optional

import google.generativeai as genai
from google.cloud import vision

from src.config.settings import get_settings
from src.utils.cache import vision_cache
from src.utils.logger import get_logger

logger = get_logger(__name__)
_vision_client: Optional[vision.ImageAnnotatorClient] = None


def get_vision_client() -> vision.ImageAnnotatorClient:
    """Lazy-init singleton Vision API client."""
    global _vision_client
    if _vision_client is None:
        _vision_client = vision.ImageAnnotatorClient()
        logger.info("Google Cloud Vision client initialized")
    return _vision_client


async def detect_food_labels(
    image_content: bytes,
    confidence_threshold: float = 0.7,
) -> dict:
    """
    Detect food items in an image using Google Cloud Vision API.

    Args:
        image_content: Raw image bytes.
        confidence_threshold: Minimum confidence to include a label.

    Returns:
        dict with 'name', 'confidence', 'alternatives' keys.
    """
    # Cache by content hash — same image → same result
    content_hash = hashlib.sha256(image_content).hexdigest()
    cached = vision_cache.get(f"vision:{content_hash}")
    if cached:
        logger.debug("Vision cache hit", hash=content_hash[:16])
        return cached

    client = get_vision_client()
    image = vision.Image(content=image_content)

    # Request label detection + object localization
    features = [
        vision.Feature(type_=vision.Feature.Type.LABEL_DETECTION, max_results=10),
        vision.Feature(type_=vision.Feature.Type.OBJECT_LOCALIZATION, max_results=5),
    ]
    request = vision.AnnotateImageRequest(image=image, features=features)
    response = client.annotate_image(request)

    if response.error.message:
        logger.error("Vision API error", error=response.error.message)
        raise RuntimeError(f"Vision API error: {response.error.message}")

    # Parse label annotations
    labels = [
        {"name": label.description, "confidence": label.score}
        for label in response.label_annotations
        if label.score >= confidence_threshold
    ]

    # Attempt to identify the primary food item
    food_labels = _filter_food_labels(labels)

    if not food_labels:
        result = {"name": "Unknown Food", "confidence": 0.0, "alternatives": []}
    else:
        primary = food_labels[0]
        alternatives = [
            {"name": item["name"], "confidence": item["confidence"]}
            for item in food_labels[1:4]
        ]
        result = {
            "name": primary["name"],
            "confidence": primary["confidence"],
            "alternatives": alternatives,
        }

    vision_cache.set(f"vision:{content_hash}", result)
    logger.info(
        "Food detected",
        name=result["name"],
        confidence=result["confidence"],
    )
    return result


def _filter_food_labels(labels: list[dict]) -> list[dict]:
    """
    Heuristically retain labels that are likely food items.
    Uses a curated list of food-related parent categories.
    """
    food_keywords = {
        "food", "dish", "cuisine", "meal", "drink", "beverage", "fruit",
        "vegetable", "meat", "bread", "rice", "pasta", "salad", "soup",
        "dessert", "snack", "breakfast", "lunch", "dinner",
    }
    return [
        lbl for lbl in labels
        if any(kw in lbl["name"].lower() for kw in food_keywords)
        or lbl["confidence"] > 0.85  # High-confidence labels are likely correct
    ] or labels  # Fallback: return all labels if none match food keywords
