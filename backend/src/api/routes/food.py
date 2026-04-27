"""NutriLens AI - Food API Routes.

POST /food/analyze   - Analyze uploaded food image
GET  /food/logs      - Get user food logs
PUT  /food/logs/{id} - Update a food log
GET  /food/daily     - Daily nutrition summary
GET  /food/streak    - Current healthy day streak
"""

from __future__ import annotations

import io
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import JSONResponse

from src.api.middleware.auth import extract_uid
from src.api.middleware.rate_limit import limiter
from src.models.food_log import AnalyzeFoodRequest, FoodLog, MealContext
from src.services import firestore_service, graph_service as gs, storage_service
from src.services.gemini_service import analyze_food_nutrition, generate_food_alternatives
from src.services.vision_service import detect_food_labels
from src.utils.logger import get_logger
from src.utils.validators import validate_image_size, validate_image_type

logger = get_logger(__name__)
router = APIRouter()


@router.post("/upload", summary="Upload food image and get signed URL")
async def upload_food_image(
    file: UploadFile = File(...),
    uid: str = Depends(extract_uid),
) -> dict:
    """
    Upload a food image to Cloud Storage.

    Returns the public URL for subsequent analysis.
    Max 5MB. Accepted: JPEG, PNG, WebP.
    """
    content = await file.read()

    try:
        validate_image_size(len(content))
        validate_image_type(content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))

    url = await storage_service.upload_food_image(uid, content, file.filename or "food")
    return {"image_url": url, "message": "Image uploaded successfully"}


@router.post("/analyze", summary="Analyze food image with Vision API + Gemini")
async def analyze_food(
    image_url: str = Form(...),
    meal_type: str = Form(default="lunch"),
    uid: str = Depends(extract_uid),
) -> dict:
    """
    Full food analysis pipeline:
    1. Google Vision API → food detection
    2. Gemini AI → nutrition facts + health score
    3. Store in Firestore + Neo4j knowledge graph
    4. Return complete food log entry
    """
    context = MealContext(meal_type=meal_type)

    # Step 1: Download image for Vision API
    import httpx
    async with httpx.AsyncClient() as client:
        img_response = await client.get(image_url)
        if img_response.status_code != 200:
            raise HTTPException(status_code=400, detail="Cannot fetch image from URL")
        image_bytes = img_response.content

    # Step 2: Vision API — food detection
    try:
        vision_result = await detect_food_labels(image_bytes)
    except Exception as exc:
        logger.error("Vision API failed", error=str(exc))
        raise HTTPException(status_code=502, detail="Food recognition service unavailable")

    food_name = vision_result.get("name", "Unknown Food")

    # Step 3: Gemini — nutrition + health score
    try:
        user_profile = await firestore_service.get_user_profile(uid)
        goals = user_profile.get("goals", []) if user_profile else []
        gemini_result = await analyze_food_nutrition(food_name, context, goals)
    except Exception as exc:
        logger.error("Gemini analysis failed", error=str(exc))
        raise HTTPException(status_code=502, detail="AI analysis service unavailable")

    # Step 4: Build food log
    health_score = gemini_result.get("health_score", 50)
    alternatives = await generate_food_alternatives(food_name, health_score, goals)

    food_log_data = {
        "image_url": image_url,
        "image_processing_status": "processed",
        "recognized_food": vision_result,
        "nutrition": gemini_result.get("nutrition", {}),
        "context": context.model_dump(),
        "health_score": health_score,
        "ai_insights": gemini_result.get("ai_insights", []),
        "recommendations": gemini_result.get("recommendations", []),
        "alternatives": alternatives,
    }

    # Step 5: Persist to Firestore
    food_log = await firestore_service.create_food_log(uid, food_log_data)

    # Step 6: Log to knowledge graph (non-blocking, failures tolerated)
    await gs.graph_service.log_food_to_graph(uid, {
        "meal_id": food_log.id,
        "food_name": food_name,
        "health_score": health_score,
        "meal_type": meal_type,
        "timestamp": datetime.utcnow().isoformat(),
        "calories": gemini_result.get("nutrition", {}).get("calories", 0),
        "protein": gemini_result.get("nutrition", {}).get("protein", 0),
        "carbs": gemini_result.get("nutrition", {}).get("carbohydrates", 0),
        "fat": gemini_result.get("nutrition", {}).get("fat", 0),
        "hour": datetime.utcnow().hour,
    })

    logger.info("Food analyzed", user_id=uid, food=food_name, score=health_score)
    return food_log.model_dump()


@router.get("/logs", summary="Get user food logs")
async def get_food_logs(
    days: int = 7,
    limit: int = 50,
    uid: str = Depends(extract_uid),
) -> dict:
    """Retrieve food logs for the past N days (default: 7)."""
    if days < 1 or days > 90:
        raise HTTPException(status_code=400, detail="days must be between 1 and 90")
    if limit < 1 or limit > 200:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 200")

    logs = await firestore_service.get_food_logs(uid, days=days, limit=limit)
    return {"logs": logs, "count": len(logs)}


@router.get("/daily", summary="Daily nutrition summary")
async def get_daily_summary(uid: str = Depends(extract_uid)) -> dict:
    """Aggregate today's calories, macros, and average health score."""
    return await firestore_service.get_daily_summary(uid)


@router.get("/streak", summary="Get healthy eating streak")
async def get_streak(uid: str = Depends(extract_uid)) -> dict:
    """Return the current consecutive healthy-day streak."""
    streak = await firestore_service.calculate_streak(uid)
    return {"streak_days": streak}
