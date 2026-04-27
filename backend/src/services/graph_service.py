"""NutriLens AI - Knowledge Graph Service (Neo4j).

Wraps the NutriLensGraphBuilder for use in FastAPI routes.
Provides async-friendly interface with connection pooling.
"""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from src.config.settings import get_settings
from src.utils.logger import get_logger

logger = get_logger(__name__)
_executor = ThreadPoolExecutor(max_workers=4)


class GraphService:
    """Async wrapper around the synchronous Neo4j graph builder."""

    def __init__(self) -> None:
        self._builder: Optional[object] = None
        self._lock = asyncio.Lock()

    async def _get_builder(self):
        """Lazy-init the graph builder with connection pooling."""
        async with self._lock:
            if self._builder is None:
                from knowledge_graph.graphify.builder import NutriLensGraphBuilder
                settings = get_settings()
                self._builder = NutriLensGraphBuilder(
                    uri=settings.neo4j_uri,
                    user=settings.neo4j_user,
                    password=settings.neo4j_password,
                )
                logger.info("Neo4j graph builder initialized", uri=settings.neo4j_uri)
        return self._builder

    async def log_food_to_graph(self, user_id: str, food_log: dict) -> None:
        """Add food log to the knowledge graph (async)."""
        builder = await self._get_builder()

        def _sync_write():
            builder.create_food_log_graph(user_id, food_log)

        loop = asyncio.get_event_loop()
        try:
            await loop.run_in_executor(_executor, _sync_write)
            logger.debug("Food logged to graph", user_id=user_id)
        except Exception as exc:
            # Graph failures are non-critical — log and continue
            logger.error("Graph write failed", error=str(exc), user_id=user_id)

    async def get_user_insights(self, user_id: str) -> dict:
        """
        Get personalized eating pattern insights.

        Returns human-readable insights derived from graph patterns.
        """
        builder = await self._get_builder()

        def _sync_read():
            return builder.find_eating_patterns(user_id)

        loop = asyncio.get_event_loop()
        try:
            patterns = await loop.run_in_executor(_executor, _sync_read)
            return _format_insights(patterns)
        except Exception as exc:
            logger.error("Graph read failed", error=str(exc), user_id=user_id)
            return {"insights": [], "raw_patterns": {}}

    async def get_food_recommendations(
        self,
        user_id: str,
        current_hour: int,
    ) -> list[str]:
        """Get time-based food recommendations from graph patterns."""
        builder = await self._get_builder()

        def _sync_read():
            return builder.get_food_recommendations(user_id, current_hour)

        loop = asyncio.get_event_loop()
        try:
            recs = await loop.run_in_executor(_executor, _sync_read)
            return [r.get("food", "") for r in recs if r.get("food")]
        except Exception as exc:
            logger.error("Graph recommendation failed", error=str(exc))
            return []

    async def close(self) -> None:
        """Close Neo4j driver connection."""
        if self._builder is not None:
            try:
                self._builder.close()
            except Exception:
                pass


def _format_insights(patterns: dict) -> dict:
    """Convert raw graph patterns into human-readable insight strings."""
    insights = []

    combos = patterns.get("combinations", [])
    for combo in combos[:3]:
        food1 = combo.get("food1", "")
        food2 = combo.get("food2", "")
        avg_score = combo.get("avg_score", 0)
        if food1 and food2:
            quality = "healthy" if avg_score >= 70 else "lower-quality"
            insights.append(
                f"You often eat {food1} followed by {food2} "
                f"(avg health score: {avg_score:.0f}/100 — {quality} combo)"
            )

    time_patterns = patterns.get("time_patterns", [])
    if time_patterns:
        best = max(time_patterns, key=lambda x: x.get("avg_score", 0))
        hour = best.get("hour", 12)
        avg = best.get("avg_score", 0)
        period = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
        insights.append(
            f"Your healthiest meals tend to be in the {period} "
            f"(around {hour}:00, avg score {avg:.0f}/100)"
        )

    return {
        "insights": insights,
        "raw_patterns": patterns,
    }


# Singleton instance for dependency injection
graph_service = GraphService()
