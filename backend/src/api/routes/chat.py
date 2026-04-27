"""NutriLens AI - Chat API Routes.

POST /chat          - Streaming Gemini coaching response
POST /chat/context  - Get context summary for current session
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from src.api.middleware.auth import extract_uid
from src.services.firestore_service import get_food_logs, get_user_profile
from src.services.gemini_service import stream_coaching_response
from src.utils.logger import get_logger
from src.utils.validators import sanitize_text_input

logger = get_logger(__name__)
router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000)
    include_history: bool = True


@router.post("", summary="Stream AI coaching response from Gemini")
async def chat(
    request: ChatRequest,
    uid: str = Depends(extract_uid),
) -> StreamingResponse:
    """
    Send a message to NutriLens AI coach and receive a streaming response.

    Includes the user's food history and health goals as context
    for personalized, accurate recommendations.
    """
    # Sanitize input
    clean_message = sanitize_text_input(request.message, max_length=1000)
    if not clean_message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Load context
    user_profile = await get_user_profile(uid) or {}
    food_history = []
    if request.include_history:
        food_history = await get_food_logs(uid, days=7, limit=20)

    logger.info("Chat request", user_id=uid, message_len=len(clean_message))

    async def sse_generator():
        """Yield SSE-formatted chunks."""
        try:
            async for chunk in stream_coaching_response(
                clean_message, food_history, user_profile
            ):
                # SSE format: data: <chunk>\n\n
                yield f"data: {chunk}\n\n"
            yield "data: [DONE]\n\n"
        except Exception as exc:
            logger.error("Streaming error", error=str(exc))
            yield f"data: [ERROR] {str(exc)}\n\n"

    return StreamingResponse(
        sse_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/context", summary="Get user context for chat")
async def get_chat_context(uid: str = Depends(extract_uid)) -> dict:
    """
    Return a brief summary of the user's recent food logs and goals
    to pre-load the chat interface context panel.
    """
    profile = await get_user_profile(uid) or {}
    recent_logs = await get_food_logs(uid, days=3, limit=10)

    recent_foods = [
        log.get("recognized_food", {}).get("name", "unknown")
        for log in recent_logs[:5]
    ]
    goals = [g.get("type") for g in profile.get("goals", [])]

    return {
        "user_name": profile.get("display_name", "there"),
        "goals": goals,
        "recent_foods": recent_foods,
        "diet_type": profile.get("preferences", {}).get("diet_type", "omnivore"),
    }
