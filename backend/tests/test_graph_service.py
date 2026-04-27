"""NutriLens AI - Knowledge Graph Service Tests."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest


class TestNutriLensGraphBuilder:
    """Tests for the NutriLensGraphBuilder."""

    def _make_builder(self, mock_driver):
        from knowledge_graph.graphify.builder import NutriLensGraphBuilder
        with patch.object(NutriLensGraphBuilder, "_ensure_indexes"):
            builder = NutriLensGraphBuilder.__new__(NutriLensGraphBuilder)
            builder.driver = mock_driver
            return builder

    def test_create_food_log_graph_calls_write_transaction(self):
        """Test that create_food_log_graph calls execute_write."""
        mock_session = MagicMock()
        mock_driver = MagicMock()
        mock_driver.session.return_value.__enter__.return_value = mock_session

        builder = self._make_builder(mock_driver)
        food_log = {
            "meal_id": "meal-001",
            "food_name": "Oatmeal",
            "health_score": 88,
            "meal_type": "breakfast",
            "timestamp": "2026-04-27T08:00:00",
            "hour": 8,
            "calories": 350,
            "protein": 12,
            "carbs": 60,
            "fat": 7,
        }

        builder.create_food_log_graph("user-001", food_log)
        mock_session.execute_write.assert_called_once()

    def test_find_eating_patterns_returns_dict(self):
        """Test pattern detection returns correct structure."""
        mock_session = MagicMock()
        mock_driver = MagicMock()
        mock_driver.session.return_value.__enter__.return_value = mock_session

        # Mock query results
        mock_session.execute_read.return_value = {
            "combinations": [{"food1": "Oatmeal", "food2": "Coffee", "frequency": 5, "avg_score": 76}],
            "time_patterns": [{"hour": 8, "avg_score": 84, "meal_count": 10}],
            "top_foods": [{"food": "Grilled Chicken", "avg_score": 82, "times_eaten": 8}],
        }

        builder = self._make_builder(mock_driver)
        result = builder.find_eating_patterns("user-001")

        assert "combinations" in result
        assert "time_patterns" in result
        assert "top_foods" in result

    def test_get_food_recommendations_filters_by_time(self):
        """Test recommendations filtered to correct time window."""
        mock_session = MagicMock()
        mock_driver = MagicMock()
        mock_driver.session.return_value.__enter__.return_value = mock_session

        mock_session.run.return_value = [
            {"food": "Greek Yogurt", "avg_score": 85, "frequency": 3}
        ]

        builder = self._make_builder(mock_driver)
        result = builder.get_food_recommendations("user-001", current_time=8)

        # Should have called session.run with hour constraints
        assert mock_session.run.called
        call_args = mock_session.run.call_args[1]
        assert call_args["hour_min"] == 6  # 8 - 2
        assert call_args["hour_max"] == 10  # 8 + 2


class TestGraphPatternAnalyzer:
    """Tests for the higher-level pattern analyzer."""

    def test_generate_insights_with_full_data(self):
        """Test insight generation with rich graph data."""
        from knowledge_graph.graphify.analyzer import GraphPatternAnalyzer

        mock_builder = MagicMock()
        mock_builder.find_eating_patterns.return_value = {
            "combinations": [
                {"food1": "Oatmeal", "food2": "Banana", "frequency": 7, "avg_score": 84}
            ],
            "time_patterns": [
                {"hour": 8, "avg_score": 87, "meal_count": 15},
            ],
            "top_foods": [
                {"food": "Grilled Salmon", "avg_score": 90, "times_eaten": 5}
            ],
        }
        mock_builder.get_trigger_foods.return_value = []

        analyzer = GraphPatternAnalyzer(mock_builder)
        insights = analyzer.generate_insights("user-001")

        assert len(insights) >= 1
        assert any("Oatmeal" in i for i in insights) or any("morning" in i for i in insights)

    def test_generate_insights_empty_graph(self):
        """Test that empty graph data returns empty insights list."""
        from knowledge_graph.graphify.analyzer import GraphPatternAnalyzer

        mock_builder = MagicMock()
        mock_builder.find_eating_patterns.return_value = {
            "combinations": [],
            "time_patterns": [],
            "top_foods": [],
        }
        mock_builder.get_trigger_foods.return_value = []

        analyzer = GraphPatternAnalyzer(mock_builder)
        insights = analyzer.generate_insights("user-001")

        assert insights == []
