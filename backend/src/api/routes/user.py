"""NutriLens AI - User Profile API Routes.

GET  /user/profile      - Get user profile
PUT  /user/profile      - Update user profile
POST /user/goals        - Add a health goal
DELETE /user/goals/{id} - Remove a health goal
"""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.middleware.auth import extract_uid, get_current_user
from src.models.user import CreateGoalRequest, HealthGoal, UpdateUserProfileRequest
from src.services.firestore_service import get_user_profile, upsert_user_profile
from src.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/profile", summary="Get user profile")
async def get_profile(uid: str = Depends(extract_uid)) -> dict:
    """Retrieve the authenticated user's profile from Firestore."""
    profile = await get_user_profile(uid)
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found. Please complete setup.")
    return profile


@router.put("/profile", summary="Update user profile")
async def update_profile(
    updates: UpdateUserProfileRequest,
    uid: str = Depends(extract_uid),
) -> dict:
    """Update display name, preferences, or physical metrics."""
    update_data = updates.model_dump(exclude_none=True)
    await upsert_user_profile(uid, update_data)
    logger.info("Profile updated", user_id=uid)
    return {"message": "Profile updated successfully"}


@router.post("/profile/init", summary="Initialize new user profile")
async def init_profile(
    user: dict = Depends(get_current_user),
) -> dict:
    """
    Create a profile for a newly registered user.

    Called automatically after Firebase sign-up.
    """
    uid = user["uid"]
    email = user.get("email", "")
    name = user.get("name", email.split("@")[0] if email else "User")

    existing = await get_user_profile(uid)
    if existing:
        return {"message": "Profile already exists", "uid": uid}

    profile_data = {
        "uid": uid,
        "email": email,
        "display_name": name,
        "created_at": datetime.utcnow().isoformat(),
        "goals": [],
        "preferences": {"diet_type": "omnivore", "allergies": [], "dislikes": []},
        "metrics": {"activity_level": "moderate"},
    }

    await upsert_user_profile(uid, profile_data)
    logger.info("Profile initialized", user_id=uid)
    return {"message": "Profile created", "uid": uid}


@router.post("/goals", summary="Add a health goal")
async def add_goal(
    goal_request: CreateGoalRequest,
    uid: str = Depends(extract_uid),
) -> dict:
    """Add a new health goal to the user's profile."""
    profile = await get_user_profile(uid) or {}
    goals = profile.get("goals", [])

    new_goal = HealthGoal(
        id=str(uuid.uuid4()),
        type=goal_request.type,
        target=goal_request.target,
        deadline=goal_request.deadline,
    )

    goals.append(new_goal.model_dump())
    await upsert_user_profile(uid, {"goals": goals})

    logger.info("Goal added", user_id=uid, goal_type=goal_request.type.value)
    return {"goal": new_goal.model_dump()}


@router.delete("/goals/{goal_id}", summary="Remove a health goal")
async def remove_goal(
    goal_id: str,
    uid: str = Depends(extract_uid),
) -> dict:
    """Remove a health goal by ID."""
    profile = await get_user_profile(uid) or {}
    goals = profile.get("goals", [])
    updated = [g for g in goals if g.get("id") != goal_id]

    if len(updated) == len(goals):
        raise HTTPException(status_code=404, detail="Goal not found")

    await upsert_user_profile(uid, {"goals": updated})
    return {"message": "Goal removed"}
