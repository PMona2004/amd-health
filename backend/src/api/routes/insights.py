"""NutriLens AI - Insights API Routes.

GET /insights/patterns    - Knowledge graph eating pattern insights
GET /insights/weekly      - Weekly nutrition trend analysis
GET /insights/recommend   - Time-based food recommendations
"""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from src.api.middleware.auth import extract_uid
from src.services.firestore_service import get_food_logs
from src.services.graph_service import graph_service
from src.utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/patterns", summary="Get knowledge graph pattern insights")
async def get_pattern_insights(uid: str = Depends(extract_uid)) -> dict:
    """
    Query the Neo4j knowledge graph for personalized eating pattern insights.

    Returns 3-5 human-readable insights derived from graph traversal algorithms.
    """
    insights_data = await graph_service.get_user_insights(uid)
    return insights_data


@router.get("/weekly", summary="Weekly nutrition trend analysis")
async def get_weekly_trends(uid: str = Depends(extract_uid)) -> dict:
    """
    Analyze food logs from the past 7 days and return per-day nutrition aggregates
    suitable for chart rendering in the dashboard.
    """
    logs = await get_food_logs(uid, days=7, limit=200)

    # Group by day
    day_map: dict[str, dict] = {}
    for log in logs:
        ts = log.get("timestamp")
        if ts:
            day_key = ts[:10] if isinstance(ts, str) else ts.date().isoformat()
            if day_key not in day_map:
                day_map[day_key] = {
                    "date": day_key,
                    "calories": 0.0,
                    "protein": 0.0,
                    "carbs": 0.0,
                    "fat": 0.0,
                    "health_scores": [],
                    "log_count": 0,
                }
            nutrition = log.get("nutrition") or {}
            day_map[day_key]["calories"] += nutrition.get("calories", 0)
            day_map[day_key]["protein"] += nutrition.get("protein", 0)
            day_map[day_key]["carbs"] += nutrition.get("carbohydrates", 0)
            day_map[day_key]["fat"] += nutrition.get("fat", 0)
            if log.get("health_score") is not None:
                day_map[day_key]["health_scores"].append(log["health_score"])
            day_map[day_key]["log_count"] += 1

    # Compute averages
    result = []
    for day_data in sorted(day_map.values(), key=lambda x: x["date"]):
        scores = day_data.pop("health_scores")
        day_data["avg_health_score"] = (
            round(sum(scores) / len(scores), 1) if scores else None
        )
        result.append(day_data)

    return {"weekly_trends": result}


@router.get("/recommend", summary="Time-based food recommendations")
async def get_recommendations(uid: str = Depends(extract_uid)) -> dict:
    """
    Get food recommendations based on what the user typically eats at this
    time of day and which foods correlated with better health scores.
    """
    current_hour = datetime.now(timezone.utc).hour
    recommendations = await graph_service.get_food_recommendations(uid, current_hour)

    # Fallback to generic healthy suggestions if graph has no data yet
    if not recommendations:
        hour = current_hour
        if hour < 10:
            recommendations = ["Oatmeal with berries", "Greek yogurt", "Boiled eggs"]
        elif hour < 14:
            recommendations = ["Grilled chicken salad", "Lentil soup", "Quinoa bowl"]
        elif hour < 18:
            recommendations = ["Apple with almond butter", "Trail mix", "Fruit smoothie"]
        else:
            recommendations = ["Salmon with vegetables", "Stir-fry tofu", "Lentil curry"]

    return {
        "time_of_day": current_hour,
        "recommendations": recommendations,
        "source": "knowledge_graph" if recommendations else "default",
    }
