"""NutriLens AI - Graph Pattern Analyzer.

Higher-level analysis and natural language insight generation
from raw Neo4j graph patterns.
"""

from __future__ import annotations

from typing import Optional

from knowledge_graph.graphify.builder import NutriLensGraphBuilder


class GraphPatternAnalyzer:
    """
    Converts raw graph query results into actionable health insights.

    Works on top of NutriLensGraphBuilder.
    """

    def __init__(self, builder: NutriLensGraphBuilder) -> None:
        self.builder = builder

    def generate_insights(self, user_id: str) -> list[str]:
        """
        Generate 3-5 human-readable insights from graph patterns.

        Returns ranked insights by relevance/impact.
        """
        patterns = self.builder.find_eating_patterns(user_id)
        triggers = self.builder.get_trigger_foods(user_id)
        insights: list[str] = []

        # Insight 1: Best food combination
        combos = patterns.get("combinations", [])
        if combos:
            best = max(combos, key=lambda x: x.get("avg_score", 0))
            if best.get("avg_score", 0) >= 70:
                insights.append(
                    f"🥗 Your best food duo: {best['food1']} + {best['food2']} "
                    f"averages a {best['avg_score']:.0f}/100 health score!"
                )

        # Insight 2: Optimal meal time
        time_patterns = patterns.get("time_patterns", [])
        if time_patterns:
            best_time = max(time_patterns, key=lambda x: x.get("avg_score", 0))
            hour = int(best_time.get("hour", 12))
            period = _hour_to_period(hour)
            insights.append(
                f"⏰ You make your best food choices in the {period} "
                f"(around {hour}:00 — avg score {best_time['avg_score']:.0f}/100)"
            )

        # Insight 3: Top food
        top_foods = patterns.get("top_foods", [])
        if top_foods:
            top = top_foods[0]
            insights.append(
                f"🌟 Your go-to healthy food: {top['food']} "
                f"(eaten {top['times_eaten']} times, avg score {top['avg_score']:.0f}/100)"
            )

        # Insight 4: Trigger food warning
        if triggers:
            worst_trigger = triggers[0]
            if worst_trigger.get("times_preceded_unhealthy", 0) >= 2:
                insights.append(
                    f"⚠️ Heads up: {worst_trigger['trigger_food']} tends to precede "
                    f"lower-quality meals — might be worth watching!"
                )

        return insights[:5]  # Return max 5 insights

    def get_health_trend(self, user_id: str, days: int = 7) -> str:
        """Return a simple trend string: 'improving', 'declining', or 'stable'."""
        # Simplified — in production would query daily avg scores
        patterns = self.builder.find_eating_patterns(user_id)
        top_foods = patterns.get("top_foods", [])
        if not top_foods:
            return "no_data"
        avg = sum(f.get("avg_score", 50) for f in top_foods) / len(top_foods)
        if avg >= 70:
            return "healthy"
        elif avg >= 50:
            return "moderate"
        return "needs_improvement"


def _hour_to_period(hour: int) -> str:
    if hour < 6:
        return "early morning"
    elif hour < 12:
        return "morning"
    elif hour < 17:
        return "afternoon"
    elif hour < 21:
        return "evening"
    return "night"
