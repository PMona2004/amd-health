"""NutriLens AI - FastAPI Main Application."""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from src.api.middleware.auth import init_firebase
from src.api.middleware.cors import get_cors_middleware_args
from src.api.middleware.rate_limit import limiter
from src.api.routes import chat, food, insights, user
from src.config.settings import get_settings
from src.utils.logger import configure_logging, get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: startup → serve → shutdown."""
    settings = get_settings()
    configure_logging(debug=settings.debug)
    init_firebase()
    logger.info(
        "NutriLens AI starting",
        version=settings.app_version,
        environment=settings.environment,
    )
    yield
    logger.info("NutriLens AI shutting down")


def create_app() -> FastAPI:
    """Application factory — returns configured FastAPI instance."""
    settings = get_settings()

    app = FastAPI(
        title="NutriLens AI",
        description=(
            "Smart food choice & healthy eating habit builder powered by "
            "Google Cloud Vision, Gemini AI, and knowledge graphs."
        ),
        version=settings.app_version,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        lifespan=lifespan,
    )

    # ── Middleware ────────────────────────────────────────────────────────────
    app.add_middleware(CORSMiddleware, **get_cors_middleware_args())
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # ── Request ID middleware ─────────────────────────────────────────────────
    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        structlog.contextvars.bind_contextvars(request_id=request_id)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # ── Security headers ──────────────────────────────────────────────────────
    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
        return response

    # ── Routers ───────────────────────────────────────────────────────────────
    app.include_router(food.router, prefix="/api/v1/food", tags=["Food"])
    app.include_router(chat.router, prefix="/api/v1/chat", tags=["AI Coach"])
    app.include_router(user.router, prefix="/api/v1/user", tags=["User"])
    app.include_router(insights.router, prefix="/api/v1/insights", tags=["Insights"])

    # ── Health check ──────────────────────────────────────────────────────────
    @app.get("/health", tags=["Health"])
    async def health_check():
        """Liveness probe for Cloud Run."""
        return {
            "status": "healthy",
            "version": settings.app_version,
            "environment": settings.environment,
        }

    # ── Global error handler ──────────────────────────────────────────────────
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        logger.error(
            "Unhandled exception",
            path=str(request.url),
            error=str(exc),
            exc_info=True,
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error. Please try again later."},
        )

    return app


app = create_app()
