"""NutriLens AI - Firestore Service.

All Firestore CRUD operations for food logs, user profiles, and analytics.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from google.cloud import firestore

from src.config.settings import get_settings
from src.models.food_log import FoodLog
from src.models.user import UserProfile
from src.utils.logger import get_logger

logger = get_logger(__name__)
_db: Optional[firestore.AsyncClient] = None

# Collection names
USERS_COL = "users"
FOOD_LOGS_COL = "food_logs"
INSIGHTS_COL = "insights"


def get_db() -> firestore.AsyncClient:
    """Lazy-init Firestore async client."""
    global _db
    if _db is None:
        settings = get_settings()
        _db = firestore.AsyncClient(project=settings.firebase_project_id)
        logger.info("Firestore client initialized")
    return _db


# ── Food Logs ─────────────────────────────────────────────────────────────────

async def create_food_log(user_id: str, food_log_data: dict) -> FoodLog:
    """Persist a new food log entry to Firestore."""
    db = get_db()
    log_id = str(uuid.uuid4())

    doc_data = {
        **food_log_data,
        "id": log_id,
        "user_id": user_id,
        "timestamp": firestore.SERVER_TIMESTAMP,
    }

    await db.collection(FOOD_LOGS_COL).document(log_id).set(doc_data)
    logger.info("Food log created", log_id=log_id, user_id=user_id)

    return FoodLog(id=log_id, user_id=user_id, **food_log_data)


async def get_food_logs(
    user_id: str,
    days: int = 7,
    limit: int = 50,
) -> list[dict]:
    """
    Fetch user's food logs for the past N days.

    Args:
        user_id: Firebase UID.
        days: Number of days to look back.
        limit: Maximum number of records.

    Returns:
        List of food log dicts ordered by timestamp desc.
    """
    db = get_db()
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    query = (
        db.collection(FOOD_LOGS_COL)
        .where("user_id", "==", user_id)
        .where("timestamp", ">=", cutoff)
        .order_by("timestamp", direction=firestore.Query.DESCENDING)
        .limit(limit)
    )

    docs = query.stream()
    logs = []
    async for doc in docs:
        logs.append(doc.to_dict())

    return logs


async def update_food_log(log_id: str, user_id: str, updates: dict) -> None:
    """Update specific fields of a food log (ownership verified by user_id)."""
    db = get_db()
    doc_ref = db.collection(FOOD_LOGS_COL).document(log_id)
    doc = await doc_ref.get()

    if not doc.exists:
        raise ValueError(f"Food log {log_id} not found")

    if doc.to_dict().get("user_id") != user_id:
        raise PermissionError("Cannot update another user's food log")

    await doc_ref.update({**updates, "updated_at": firestore.SERVER_TIMESTAMP})


async def get_daily_summary(user_id: str, date: Optional[datetime] = None) -> dict:
    """Aggregate today's nutrition totals from all food logs."""
    if date is None:
        date = datetime.now(timezone.utc)

    start = date.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)

    db = get_db()
    query = (
        db.collection(FOOD_LOGS_COL)
        .where("user_id", "==", user_id)
        .where("timestamp", ">=", start)
        .where("timestamp", "<", end)
    )

    total_calories = 0.0
    total_protein = 0.0
    total_carbs = 0.0
    total_fat = 0.0
    log_count = 0
    scores = []

    async for doc in query.stream():
        data = doc.to_dict()
        nutrition = data.get("nutrition") or {}
        total_calories += nutrition.get("calories", 0)
        total_protein += nutrition.get("protein", 0)
        total_carbs += nutrition.get("carbohydrates", 0)
        total_fat += nutrition.get("fat", 0)
        if data.get("health_score") is not None:
            scores.append(data["health_score"])
        log_count += 1

    avg_score = sum(scores) / len(scores) if scores else None

    return {
        "date": date.date().isoformat(),
        "log_count": log_count,
        "nutrition": {
            "calories": round(total_calories, 1),
            "protein": round(total_protein, 1),
            "carbohydrates": round(total_carbs, 1),
            "fat": round(total_fat, 1),
        },
        "average_health_score": round(avg_score, 1) if avg_score else None,
    }


# ── User Profiles ─────────────────────────────────────────────────────────────

async def get_user_profile(user_id: str) -> Optional[dict]:
    """Fetch user profile from Firestore."""
    db = get_db()
    doc = await db.collection(USERS_COL).document(user_id).get()
    return doc.to_dict() if doc.exists else None


async def upsert_user_profile(user_id: str, profile_data: dict) -> None:
    """Create or update user profile (merge semantics)."""
    db = get_db()
    await db.collection(USERS_COL).document(user_id).set(
        {**profile_data, "updated_at": firestore.SERVER_TIMESTAMP},
        merge=True,
    )
    logger.info("User profile upserted", user_id=user_id)


# ── Health Streak ─────────────────────────────────────────────────────────────

async def calculate_streak(user_id: str) -> int:
    """
    Calculate current consecutive healthy-day streak.

    A 'healthy day' = at least 1 food log with health_score >= 60.
    """
    db = get_db()
    streak = 0
    check_date = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    for _ in range(90):  # Look back max 90 days
        start = check_date
        end = start + timedelta(days=1)

        query = (
            db.collection(FOOD_LOGS_COL)
            .where("user_id", "==", user_id)
            .where("timestamp", ">=", start)
            .where("timestamp", "<", end)
            .where("health_score", ">=", 60)
            .limit(1)
        )

        docs = [doc async for doc in query.stream()]
        if docs:
            streak += 1
            check_date -= timedelta(days=1)
        else:
            break

    return streak
