"""NutriLens AI - Gemini 2.0 Flash AI Service.

Provides food nutrition analysis and streaming conversational coaching.
"""

from __future__ import annotations

import json
from typing import AsyncGenerator, Optional

import google.generativeai as genai

from src.config.settings import get_settings
from src.models.food_log import MealContext, Nutrition, Recommendation
from src.utils.logger import get_logger

logger = get_logger(__name__)
_model: Optional[genai.GenerativeModel] = None


def get_gemini_model() -> genai.GenerativeModel:
    """Lazy-init Gemini model with system instructions."""
    global _model
    if _model is None:
        settings = get_settings()
        genai.configure(api_key=settings.gemini_api_key)
        _model = genai.GenerativeModel(
            model_name=settings.gemini_model,
            system_instruction=(
                "You are NutriLens AI, an expert nutritionist and health coach. "
                "Provide accurate, evidence-based nutritional information. "
                "Be concise, empathetic, and motivating. "
                "Always consider the user's health goals and dietary restrictions. "
                "Format structured data as valid JSON when requested."
            ),
        )
        logger.info("Gemini model initialized", model=settings.gemini_model)
    return _model


async def analyze_food_nutrition(
    food_name: str,
    context: MealContext,
    user_goals: Optional[dict] = None,
) -> dict:
    """
    Use Gemini to estimate nutrition facts and calculate health score.

    Returns structured dict with nutrition, health_score, insights,
    and recommendations.
    """
    model = get_gemini_model()

    goal_context = ""
    if user_goals:
        goal_context = f"User goals: {json.dumps(user_goals)}. "

    prompt = f"""Analyze this food item and provide nutritional information.

Food: {food_name}
Meal type: {context.meal_type.value}
{f"Mood: {context.mood.value}" if context.mood else ""}
{goal_context}

Respond with ONLY valid JSON in this exact format:
{{
  "nutrition": {{
    "calories": <number>,
    "protein": <number in grams>,
    "carbohydrates": <number in grams>,
    "fat": <number in grams>,
    "fiber": <number in grams>,
    "sugar": <number in grams>,
    "sodium": <number in mg>,
    "vitamins": {{"vitamin_c": <mg>, "vitamin_d": <mcg>}}
  }},
  "health_score": <0-100 integer>,
  "ai_insights": [<3 short insight strings>],
  "recommendations": [
    {{
      "type": "alternative|addition|portion|timing",
      "message": "<recommendation>",
      "impact": "high|medium|low"
    }}
  ]
}}

Health score rubric:
- 90-100: Excellent (whole foods, balanced macros, high fiber)
- 70-89: Good (mostly healthy, minor concerns)
- 50-69: Moderate (processed foods, excess sugar or fat)
- 30-49: Poor (high calorie, low nutrition density)
- 0-29: Very poor (highly processed, excessive sodium/sugar/fat)"""

    response = model.generate_content(prompt)
    raw = response.text.strip()

    # Strip markdown code fences if present
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    return json.loads(raw)


async def stream_coaching_response(
    user_message: str,
    food_history: list[dict],
    user_profile: dict,
) -> AsyncGenerator[str, None]:
    """
    Stream a personalized coaching response from Gemini.

    Yields text chunks as they arrive (SSE-compatible).
    """
    model = get_gemini_model()

    history_summary = _summarize_food_history(food_history)
    goals_text = ", ".join(
        g.get("type", "") for g in user_profile.get("goals", [])
    ) or "general health"

    prompt = f"""User context:
- Goals: {goals_text}
- Diet type: {user_profile.get("preferences", {}).get("diet_type", "omnivore")}
- Recent food history (7 days): {history_summary}

User message: {user_message}

Respond as a supportive, knowledgeable nutrition coach. Be conversational,
specific to their history, and always actionable. Max 3 paragraphs."""

    response = model.generate_content(prompt, stream=True)

    for chunk in response:
        if chunk.text:
            yield chunk.text


def _summarize_food_history(food_history: list[dict]) -> str:
    """Create a brief text summary of recent food logs for Gemini context."""
    if not food_history:
        return "No food logged yet"

    recent = food_history[:10]
    items = []
    for log in recent:
        name = log.get("recognized_food", {}).get("name", "unknown")
        score = log.get("health_score", "?")
        cal = log.get("nutrition", {}).get("calories", "?")
        items.append(f"{name} (score:{score}, {cal}kcal)")

    return "; ".join(items)


async def generate_food_alternatives(
    food_name: str,
    health_score: float,
    user_goals: Optional[dict] = None,
) -> list[dict]:
    """Generate healthier alternative suggestions for low-scoring foods."""
    if health_score >= 75:
        return []

    model = get_gemini_model()
    goal_text = json.dumps(user_goals) if user_goals else "general health"

    prompt = f"""The user ate '{food_name}' with health score {health_score}/100.
Goals: {goal_text}

Suggest 3 healthier alternatives. Respond with ONLY valid JSON array:
[
  {{
    "name": "<alternative food>",
    "reason": "<why it's better>",
    "calories_saved": <number>,
    "health_score": <estimated 0-100>
  }}
]"""

    response = model.generate_content(prompt)
    raw = response.text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    return json.loads(raw)
