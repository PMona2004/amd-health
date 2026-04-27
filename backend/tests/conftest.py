"""NutriLens AI - Pytest Configuration & Shared Fixtures."""

from __future__ import annotations

import json
from datetime import datetime
from typing import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient

# ── App factory import ────────────────────────────────────────────────────────
@pytest.fixture(scope="session")
def test_settings(monkeypatch_session):
    """Inject test environment variables before importing settings."""
    env = {
        "GOOGLE_CLOUD_PROJECT": "test-project",
        "PROJECT_ID": "test-project",
        "GEMINI_API_KEY": "test-gemini-key",
        "FIREBASE_PROJECT_ID": "test-firebase-project",
        "FIREBASE_PRIVATE_KEY": "test-private-key",
        "FIREBASE_CLIENT_EMAIL": "test@test.iam.gserviceaccount.com",
        "STORAGE_BUCKET": "test-bucket",
        "NEO4J_URI": "bolt://localhost:7687",
        "NEO4J_USER": "neo4j",
        "NEO4J_PASSWORD": "test-password",
        "JWT_SECRET": "test-jwt-secret-minimum-32-characters-long",
        "ENVIRONMENT": "development",
    }
    for k, v in env.items():
        monkeypatch_session.setenv(k, v)


@pytest.fixture(scope="module")
def mock_firebase():
    """Mock Firebase Admin initialization and token verification."""
    with patch("firebase_admin.initialize_app"), \
         patch("firebase_admin.auth.verify_id_token") as mock_verify:
        mock_verify.return_value = {
            "uid": "test-user-123",
            "email": "test@nutrilens.ai",
            "name": "Test User",
        }
        yield mock_verify


@pytest.fixture(scope="module")
def client(mock_firebase):
    """Synchronous FastAPI test client with mocked Firebase."""
    import os
    os.environ.update({
        "GOOGLE_CLOUD_PROJECT": "test-project",
        "PROJECT_ID": "test-project",
        "GEMINI_API_KEY": "test-key",
        "FIREBASE_PROJECT_ID": "test-project",
        "FIREBASE_PRIVATE_KEY": "fake-key",
        "FIREBASE_CLIENT_EMAIL": "test@test.com",
        "STORAGE_BUCKET": "test-bucket",
        "NEO4J_PASSWORD": "test-pass",
        "JWT_SECRET": "test-jwt-secret-minimum-32-chars!",
        "ENVIRONMENT": "development",
    })
    from src.api.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers():
    """Bearer token header for authenticated requests."""
    return {"Authorization": "Bearer test-token-valid"}


@pytest.fixture
def sample_food_log():
    """Sample food log fixture."""
    return {
        "id": "log-001",
        "user_id": "test-user-123",
        "timestamp": datetime.utcnow().isoformat(),
        "image_url": "https://storage.googleapis.com/test-bucket/food.webp",
        "image_processing_status": "processed",
        "recognized_food": {
            "name": "Grilled Chicken Salad",
            "confidence": 0.92,
            "alternatives": [{"name": "Caesar Salad", "confidence": 0.76}],
        },
        "nutrition": {
            "calories": 420.0,
            "protein": 35.0,
            "carbohydrates": 28.0,
            "fat": 18.0,
            "fiber": 6.0,
            "sugar": 4.0,
            "sodium": 540.0,
            "vitamins": {"vitamin_c": 25.0},
        },
        "context": {"meal_type": "lunch"},
        "health_score": 82.0,
        "ai_insights": ["High protein content", "Good fiber", "Moderate sodium"],
        "recommendations": [],
    }


@pytest.fixture
def sample_vision_response():
    """Mock Google Vision API response."""
    return {
        "name": "Grilled Chicken Salad",
        "confidence": 0.92,
        "alternatives": [{"name": "Caesar Salad", "confidence": 0.76}],
    }


@pytest.fixture
def sample_gemini_response():
    """Mock Gemini nutrition analysis response."""
    return {
        "nutrition": {
            "calories": 420,
            "protein": 35,
            "carbohydrates": 28,
            "fat": 18,
            "fiber": 6,
            "sugar": 4,
            "sodium": 540,
            "vitamins": {"vitamin_c": 25},
        },
        "health_score": 82,
        "ai_insights": ["High protein content", "Good fiber", "Moderate sodium"],
        "recommendations": [
            {"type": "addition", "message": "Add some whole grain bread", "impact": "medium"}
        ],
    }
