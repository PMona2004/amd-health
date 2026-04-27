"""NutriLens AI - Food Routes Tests."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestFoodAnalyze:
    """Tests for POST /api/v1/food/analyze."""

    @patch("src.api.routes.food.detect_food_labels")
    @patch("src.api.routes.food.analyze_food_nutrition")
    @patch("src.api.routes.food.firestore_service")
    @patch("src.api.routes.food.gs")
    def test_analyze_food_success(
        self,
        mock_gs,
        mock_firestore,
        mock_gemini,
        mock_vision,
        client,
        auth_headers,
        sample_vision_response,
        sample_gemini_response,
        sample_food_log,
    ):
        """Test successful food image analysis returns complete food log."""
        mock_vision.return_value = sample_vision_response
        mock_gemini.return_value = sample_gemini_response
        mock_firestore.get_user_profile = AsyncMock(return_value={"goals": []})
        mock_firestore.create_food_log = AsyncMock(return_value=MagicMock(
            **sample_food_log, model_dump=lambda: sample_food_log
        ))
        mock_gs.graph_service.log_food_to_graph = AsyncMock()

        with patch("httpx.AsyncClient") as mock_http:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.content = b"fake-image-bytes"
            mock_http.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            response = client.post(
                "/api/v1/food/analyze",
                data={
                    "image_url": "https://storage.googleapis.com/test/food.webp",
                    "meal_type": "lunch",
                },
                headers=auth_headers,
            )

        assert response.status_code == 200
        data = response.json()
        assert data["health_score"] == 82.0
        assert data["recognized_food"]["name"] == "Grilled Chicken Salad"

    @patch("src.api.routes.food.detect_food_labels")
    def test_analyze_food_vision_api_failure(
        self, mock_vision, client, auth_headers
    ):
        """Test graceful error when Vision API is unavailable."""
        mock_vision.side_effect = RuntimeError("Vision API down")

        with patch("httpx.AsyncClient") as mock_http:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.content = b"fake-bytes"
            mock_http.return_value.__aenter__.return_value.get = AsyncMock(
                return_value=mock_response
            )

            with patch("src.api.routes.food.firestore_service") as mock_fs:
                mock_fs.get_user_profile = AsyncMock(return_value={})
                response = client.post(
                    "/api/v1/food/analyze",
                    data={"image_url": "https://example.com/img.jpg", "meal_type": "lunch"},
                    headers=auth_headers,
                )

        assert response.status_code == 502
        assert "recognition" in response.json()["detail"].lower()

    def test_analyze_food_unauthenticated(self, client):
        """Test that unauthenticated requests return 403."""
        response = client.post(
            "/api/v1/food/analyze",
            data={"image_url": "https://example.com/img.jpg"},
        )
        assert response.status_code in (401, 403)

    @patch("src.api.routes.food.firestore_service")
    def test_get_food_logs_success(self, mock_fs, client, auth_headers, sample_food_log):
        """Test fetching user food logs returns correct structure."""
        mock_fs.get_food_logs = AsyncMock(return_value=[sample_food_log])

        response = client.get("/api/v1/food/logs?days=7&limit=10", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert "logs" in data
        assert data["count"] == 1

    def test_get_food_logs_invalid_days(self, client, auth_headers):
        """Test that invalid days parameter returns 400."""
        response = client.get("/api/v1/food/logs?days=200", headers=auth_headers)
        assert response.status_code == 400

    @patch("src.api.routes.food.firestore_service")
    def test_get_daily_summary(self, mock_fs, client, auth_headers):
        """Test daily nutrition summary endpoint."""
        mock_fs.get_daily_summary = AsyncMock(return_value={
            "date": "2026-04-27",
            "log_count": 3,
            "nutrition": {"calories": 1500, "protein": 80, "carbohydrates": 150, "fat": 55},
            "average_health_score": 74.5,
        })
        response = client.get("/api/v1/food/daily", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["log_count"] == 3

    @patch("src.api.routes.food.firestore_service")
    def test_get_streak(self, mock_fs, client, auth_headers):
        """Test healthy eating streak endpoint."""
        mock_fs.calculate_streak = AsyncMock(return_value=7)
        response = client.get("/api/v1/food/streak", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["streak_days"] == 7


class TestFoodUpload:
    """Tests for POST /api/v1/food/upload."""

    def test_upload_too_large(self, client, auth_headers):
        """Test that images over 5MB are rejected."""
        large_content = b"x" * (6 * 1024 * 1024)
        response = client.post(
            "/api/v1/food/upload",
            files={"file": ("large.jpg", large_content, "image/jpeg")},
            headers=auth_headers,
        )
        assert response.status_code == 400

    def test_upload_unauthenticated(self, client):
        """Test upload requires authentication."""
        response = client.post(
            "/api/v1/food/upload",
            files={"file": ("food.jpg", b"data", "image/jpeg")},
        )
        assert response.status_code in (401, 403)
