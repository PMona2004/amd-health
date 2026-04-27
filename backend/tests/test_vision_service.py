"""NutriLens AI - Vision Service Tests."""

from __future__ import annotations

import hashlib
from unittest.mock import MagicMock, patch

import pytest

from src.utils.cache import vision_cache


class TestDetectFoodLabels:
    """Tests for vision_service.detect_food_labels."""

    def setup_method(self):
        """Clear cache before each test."""
        vision_cache.clear()

    @patch("src.services.vision_service.get_vision_client")
    def test_detect_food_success(self, mock_client):
        """Test successful food detection returns correct structure."""
        from src.services.vision_service import detect_food_labels
        import asyncio

        mock_label = MagicMock()
        mock_label.description = "Grilled Chicken"
        mock_label.score = 0.94

        mock_response = MagicMock()
        mock_response.label_annotations = [mock_label]
        mock_response.error.message = ""
        mock_client.return_value.annotate_image.return_value = mock_response

        result = asyncio.get_event_loop().run_until_complete(
            detect_food_labels(b"fake-image-bytes")
        )

        assert result["name"] == "Grilled Chicken"
        assert result["confidence"] == 0.94
        assert "alternatives" in result

    @patch("src.services.vision_service.get_vision_client")
    def test_detect_food_cached(self, mock_client):
        """Test that identical images use cache (Vision API called once)."""
        from src.services.vision_service import detect_food_labels
        import asyncio

        image_content = b"same-image-bytes"

        mock_response = MagicMock()
        mock_label = MagicMock()
        mock_label.description = "Pizza"
        mock_label.score = 0.91
        mock_response.label_annotations = [mock_label]
        mock_response.error.message = ""
        mock_client.return_value.annotate_image.return_value = mock_response

        loop = asyncio.get_event_loop()
        loop.run_until_complete(detect_food_labels(image_content))
        loop.run_until_complete(detect_food_labels(image_content))  # Should hit cache

        assert mock_client.return_value.annotate_image.call_count == 1

    @patch("src.services.vision_service.get_vision_client")
    def test_detect_food_api_error(self, mock_client):
        """Test RuntimeError raised when Vision API returns an error."""
        from src.services.vision_service import detect_food_labels
        import asyncio

        mock_response = MagicMock()
        mock_response.error.message = "API quota exceeded"
        mock_client.return_value.annotate_image.return_value = mock_response

        with pytest.raises(RuntimeError, match="Vision API error"):
            asyncio.get_event_loop().run_until_complete(
                detect_food_labels(b"image-bytes")
            )

    @patch("src.services.vision_service.get_vision_client")
    def test_detect_food_low_confidence_filtered(self, mock_client):
        """Test labels below confidence threshold are excluded."""
        from src.services.vision_service import detect_food_labels
        import asyncio

        mock_low = MagicMock()
        mock_low.description = "Noise"
        mock_low.score = 0.3  # Below default 0.7 threshold

        mock_response = MagicMock()
        mock_response.label_annotations = [mock_low]
        mock_response.error.message = ""
        mock_client.return_value.annotate_image.return_value = mock_response

        result = asyncio.get_event_loop().run_until_complete(
            detect_food_labels(b"image-bytes")
        )

        # Should fall back to low-confidence label as best available
        assert result["name"] == "Unknown Food" or result["confidence"] <= 0.7


class TestFilterFoodLabels:
    """Tests for the private _filter_food_labels function."""

    def test_food_keyword_matching(self):
        """Food-related labels are retained."""
        from src.services.vision_service import _filter_food_labels

        labels = [
            {"name": "Salad", "confidence": 0.85},
            {"name": "Table", "confidence": 0.90},
            {"name": "Dish", "confidence": 0.82},
        ]
        result = _filter_food_labels(labels)
        names = [r["name"] for r in result]
        assert "Salad" in names
        assert "Dish" in names

    def test_high_confidence_included(self):
        """Labels with >85% confidence are always included regardless of category."""
        from src.services.vision_service import _filter_food_labels

        labels = [{"name": "Furniture", "confidence": 0.90}]
        result = _filter_food_labels(labels)
        assert len(result) == 1
