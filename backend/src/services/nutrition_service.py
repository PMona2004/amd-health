"""NutriLens AI - Nutrition Calculator Service.

Pure calculation utilities — no external API calls.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from src.models.food_log import Nutrition
from src.models.user import ActivityLevel, GoalType, UserMetrics


@dataclass
class DailyTarget:
    """Calculated daily nutrition targets for a user."""
    calories: float
    protein: float  # g
    carbs: float    # g
    fat: float      # g
    fiber: float    # g


# MET-based activity multipliers
ACTIVITY_MULTIPLIERS: dict[ActivityLevel, float] = {
    ActivityLevel.SEDENTARY: 1.2,
    ActivityLevel.LIGHT: 1.375,
    ActivityLevel.MODERATE: 1.55,
    ActivityLevel.ACTIVE: 1.725,
    ActivityLevel.VERY_ACTIVE: 1.9,
}


def calculate_bmr(metrics: UserMetrics, is_female: bool = False) -> float:
    """
    Calculate Basal Metabolic Rate using Mifflin–St Jeor equation.

    Args:
        metrics: User body metrics.
        is_female: Sex for formula adjustment.

    Returns:
        BMR in kcal/day.
    """
    weight = metrics.current_weight or 70.0  # kg
    height = metrics.height or 170.0         # cm
    age = metrics.age or 25

    bmr = (10 * weight) + (6.25 * height) - (5 * age)
    return bmr - 161 if is_female else bmr + 5


def calculate_tdee(metrics: UserMetrics, is_female: bool = False) -> float:
    """Total Daily Energy Expenditure = BMR × activity multiplier."""
    bmr = calculate_bmr(metrics, is_female)
    multiplier = ACTIVITY_MULTIPLIERS.get(metrics.activity_level, 1.55)
    return bmr * multiplier


def calculate_daily_targets(
    metrics: UserMetrics,
    goal_type: GoalType = GoalType.MAINTENANCE,
    is_female: bool = False,
) -> DailyTarget:
    """
    Calculate personalized daily nutrition targets.

    Applies calorie adjustments based on goal:
    - Weight loss: -500 kcal/day (~0.5kg/week)
    - Muscle gain: +300 kcal/day
    - Maintenance: TDEE
    """
    tdee = calculate_tdee(metrics, is_female)

    if goal_type == GoalType.WEIGHT_LOSS:
        calories = max(tdee - 500, 1200)
    elif goal_type == GoalType.MUSCLE_GAIN:
        calories = tdee + 300
    else:
        calories = tdee

    # Macro ratios
    protein_g = (metrics.current_weight or 70) * 1.6  # 1.6g/kg body weight
    fat_g = (calories * 0.25) / 9
    carb_g = (calories - (protein_g * 4) - (fat_g * 9)) / 4
    fiber_g = 14 * (calories / 1000)  # 14g per 1000 kcal

    return DailyTarget(
        calories=round(calories, 1),
        protein=round(max(protein_g, 0), 1),
        carbs=round(max(carb_g, 0), 1),
        fat=round(max(fat_g, 0), 1),
        fiber=round(fiber_g, 1),
    )


def calculate_daily_progress(
    logs: list[Nutrition],
    target: DailyTarget,
) -> dict:
    """
    Aggregate nutrition from a day's food logs and calculate progress %.

    Returns dict with totals and progress percentages.
    """
    totals = Nutrition(
        calories=sum(n.calories for n in logs),
        protein=sum(n.protein for n in logs),
        carbohydrates=sum(n.carbohydrates for n in logs),
        fat=sum(n.fat for n in logs),
        fiber=sum(n.fiber for n in logs),
        sugar=sum(n.sugar for n in logs),
        sodium=sum(n.sodium for n in logs),
    )

    def pct(actual: float, goal: float) -> float:
        return round((actual / goal * 100) if goal > 0 else 0, 1)

    return {
        "totals": totals.model_dump(),
        "targets": {
            "calories": target.calories,
            "protein": target.protein,
            "carbs": target.carbs,
            "fat": target.fat,
            "fiber": target.fiber,
        },
        "progress": {
            "calories": pct(totals.calories, target.calories),
            "protein": pct(totals.protein, target.protein),
            "carbs": pct(totals.carbohydrates, target.carbs),
            "fat": pct(totals.fat, target.fat),
        },
        "remaining_calories": max(target.calories - totals.calories, 0),
    }
