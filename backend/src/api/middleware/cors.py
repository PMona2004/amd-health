"""NutriLens AI - CORS Middleware Configuration."""

from __future__ import annotations

from fastapi.middleware.cors import CORSMiddleware

from src.config.settings import get_settings


def get_cors_middleware_args() -> dict:
    """Return CORS configuration dict for FastAPI app."""
    settings = get_settings()
    return {
        "allow_origins": settings.allowed_origins,
        "allow_credentials": True,
        "allow_methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        "allow_headers": [
            "Authorization",
            "Content-Type",
            "X-Request-ID",
            "Accept",
        ],
        "max_age": 600,  # Pre-flight cache 10 minutes
    }
