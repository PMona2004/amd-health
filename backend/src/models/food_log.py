"""NutriLens AI - Pydantic Models: Food Logs."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class MealType(str, Enum):
    BREAKFAST = "breakfast"
    LUNCH = "lunch"
    DINNER = "dinner"
    SNACK = "snack"


class LocationType(str, Enum):
    HOME = "home"
    RESTAURANT = "restaurant"
    WORK = "work"
    OTHER = "other"


class MoodType(str, Enum):
    HAPPY = "happy"
    STRESSED = "stressed"
    TIRED = "tired"
    NEUTRAL = "neutral"


class CompanionsType(str, Enum):
    ALONE = "alone"
    FAMILY = "family"
    FRIENDS = "friends"
    COLLEAGUES = "colleagues"


class RecommendationType(str, Enum):
    ALTERNATIVE = "alternative"
    ADDITION = "addition"
    PORTION = "portion"
    TIMING = "timing"


class ImageProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSED = "processed"
    FAILED = "failed"


class RecognizedFoodAlternative(BaseModel):
    name: str
    confidence: float = Field(ge=0.0, le=1.0)


class RecognizedFood(BaseModel):
    name: str
    confidence: float = Field(ge=0.0, le=1.0)
    alternatives: list[RecognizedFoodAlternative] = Field(default_factory=list)


class Nutrition(BaseModel):
    calories: float = Field(ge=0, description="kcal")
    protein: float = Field(ge=0, description="grams")
    carbohydrates: float = Field(ge=0, description="grams")
    fat: float = Field(ge=0, description="grams")
    fiber: float = Field(ge=0, description="grams")
    sugar: float = Field(ge=0, description="grams")
    sodium: float = Field(ge=0, description="mg")
    vitamins: dict[str, float] = Field(default_factory=dict)


class MealLocation(BaseModel):
    type: LocationType = LocationType.OTHER
    name: Optional[str] = None


class MealContext(BaseModel):
    meal_type: MealType = MealType.LUNCH
    location: Optional[MealLocation] = None
    mood: Optional[MoodType] = None
    companions: Optional[CompanionsType] = None
    hunger_level: Optional[int] = Field(default=None, ge=1, le=10)


class Recommendation(BaseModel):
    type: RecommendationType
    message: str
    impact: str  # "high" | "medium" | "low"


class FoodLog(BaseModel):
    id: str
    user_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    image_url: Optional[str] = None
    image_processing_status: ImageProcessingStatus = ImageProcessingStatus.PENDING
    recognized_food: Optional[RecognizedFood] = None
    nutrition: Optional[Nutrition] = None
    context: MealContext = Field(default_factory=MealContext)
    health_score: Optional[float] = Field(default=None, ge=0, le=100)
    ai_insights: list[str] = Field(default_factory=list)
    recommendations: list[Recommendation] = Field(default_factory=list)
    user_rating: Optional[int] = Field(default=None, ge=1, le=5)
    user_notes: Optional[str] = Field(default=None, max_length=500)


class AnalyzeFoodRequest(BaseModel):
    """Request body for food analysis (image URL after upload)."""
    image_url: str
    context: MealContext = Field(default_factory=MealContext)
    manual_food_name: Optional[str] = Field(
        default=None,
        description="User-provided food name when confidence < 85%",
    )


class FoodLogResponse(BaseModel):
    """API response for food log operations."""
    success: bool
    food_log: Optional[FoodLog] = None
    message: str = ""
