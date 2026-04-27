"""NutriLens AI - Pydantic Models: Users and Health Goals."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class DietType(str, Enum):
    OMNIVORE = "omnivore"
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    KETO = "keto"
    PALEO = "paleo"


class ActivityLevel(str, Enum):
    SEDENTARY = "sedentary"
    LIGHT = "light"
    MODERATE = "moderate"
    ACTIVE = "active"
    VERY_ACTIVE = "very_active"


class GoalType(str, Enum):
    WEIGHT_LOSS = "weight_loss"
    MUSCLE_GAIN = "muscle_gain"
    MAINTENANCE = "maintenance"
    HEALTH_CONDITION = "health_condition"


class GoalStatus(str, Enum):
    ACTIVE = "active"
    ACHIEVED = "achieved"
    ABANDONED = "abandoned"


class MacroTargets(BaseModel):
    protein: float = Field(ge=0, le=500, description="Target protein in grams")
    carbs: float = Field(ge=0, le=1000, description="Target carbohydrates in grams")
    fat: float = Field(ge=0, le=300, description="Target fat in grams")


class UserPreferences(BaseModel):
    diet_type: DietType = DietType.OMNIVORE
    allergies: list[str] = Field(default_factory=list)
    dislikes: list[str] = Field(default_factory=list)
    calorie_target: Optional[float] = Field(default=None, ge=500, le=5000)
    macro_targets: Optional[MacroTargets] = None


class UserMetrics(BaseModel):
    current_weight: Optional[float] = Field(default=None, ge=20, le=500)
    target_weight: Optional[float] = Field(default=None, ge=20, le=500)
    height: Optional[float] = Field(default=None, ge=50, le=300, description="cm")
    age: Optional[int] = Field(default=None, ge=13, le=120)
    activity_level: ActivityLevel = ActivityLevel.MODERATE


class HealthGoal(BaseModel):
    id: str
    type: GoalType
    target: float
    deadline: Optional[datetime] = None
    progress: float = Field(default=0.0, ge=0, le=100)
    status: GoalStatus = GoalStatus.ACTIVE


class UserProfile(BaseModel):
    uid: str
    email: EmailStr
    display_name: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    goals: list[HealthGoal] = Field(default_factory=list)
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    metrics: UserMetrics = Field(default_factory=UserMetrics)


class UpdateUserProfileRequest(BaseModel):
    display_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    preferences: Optional[UserPreferences] = None
    metrics: Optional[UserMetrics] = None


class CreateGoalRequest(BaseModel):
    type: GoalType
    target: float
    deadline: Optional[datetime] = None
