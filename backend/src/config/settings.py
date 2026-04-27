"""NutriLens AI - Configuration Settings.

Uses Pydantic Settings for type-safe environment variable management
with validation and clear defaults.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────────────────────
    app_name: str = "NutriLens AI"
    app_version: str = "1.0.0"
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    port: int = 8080
    host: str = "0.0.0.0"

    # ── Google Cloud ──────────────────────────────────────────────────────────
    google_cloud_project: str = Field(..., alias="GOOGLE_CLOUD_PROJECT")
    project_id: str = Field(..., alias="PROJECT_ID")

    # ── Gemini API ────────────────────────────────────────────────────────────
    gemini_api_key: str = Field(..., alias="GEMINI_API_KEY")
    gemini_model: str = "gemini-2.0-flash-exp"

    # ── Firebase / Firestore ──────────────────────────────────────────────────
    firebase_project_id: str = Field(..., alias="FIREBASE_PROJECT_ID")
    firebase_private_key: str = Field(..., alias="FIREBASE_PRIVATE_KEY")
    firebase_client_email: str = Field(..., alias="FIREBASE_CLIENT_EMAIL")

    # ── Cloud Storage ─────────────────────────────────────────────────────────
    storage_bucket: str = Field(..., alias="STORAGE_BUCKET")
    max_image_size_mb: int = 5
    signed_url_expiry_hours: int = 1

    # ── Neo4j Aura ────────────────────────────────────────────────────────────
    neo4j_uri: str = Field(default="bolt://localhost:7687", alias="NEO4J_URI")
    neo4j_user: str = Field(default="neo4j", alias="NEO4J_USER")
    neo4j_password: str = Field(..., alias="NEO4J_PASSWORD")

    # ── Security ──────────────────────────────────────────────────────────────
    jwt_secret: str = Field(..., alias="JWT_SECRET")
    jwt_algorithm: str = "HS256"
    jwt_expiry_hours: int = 1
    rate_limit_per_day: int = 1000

    # ── CORS ──────────────────────────────────────────────────────────────────
    allowed_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
        "https://nutrilens-ai.web.app",
        "https://nutrilens-ai.firebaseapp.com",
    ]

    # ── Cache ─────────────────────────────────────────────────────────────────
    cache_ttl_seconds: int = 300  # 5 minutes

    @field_validator("firebase_private_key")
    @classmethod
    def fix_private_key_newlines(cls, v: str) -> str:
        """Cloud Run env vars flatten newlines — restore them."""
        return v.replace("\\n", "\n")

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached singleton settings instance."""
    return Settings()  # type: ignore[call-arg]
