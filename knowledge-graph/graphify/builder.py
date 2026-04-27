"""NutriLens AI - Knowledge Graph Builder.

Builds and queries a Neo4j graph representing user food-health relationships.

Node Types: User, Food, Meal, HealthMetric, TimeOfDay
Relationships: LOGGED, CONTAINS, EATEN_AT, HAS_NUTRITION, FOLLOWED_BY
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Optional

from neo4j import GraphDatabase, Session


class NutriLensGraphBuilder:
    """
    Build and maintain the NutriLens food-health knowledge graph in Neo4j.

    Designed for Neo4j Aura Free Tier (200MB).
    All queries use indexes for O(log n) performance.
    """

    def __init__(self, uri: str, user: str, password: str) -> None:
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self._ensure_indexes()

    def _ensure_indexes(self) -> None:
        """Create indexes on frequently queried properties."""
        with self.driver.session() as session:
            indexes = [
                "CREATE INDEX user_uid IF NOT EXISTS FOR (u:User) ON (u.uid)",
                "CREATE INDEX food_name IF NOT EXISTS FOR (f:Food) ON (f.name)",
                "CREATE INDEX meal_id IF NOT EXISTS FOR (m:Meal) ON (m.id)",
                "CREATE INDEX meal_timestamp IF NOT EXISTS FOR (m:Meal) ON (m.timestamp)",
            ]
            for idx in indexes:
                try:
                    session.run(idx)
                except Exception:
                    pass  # Indexes may already exist

    # ── Write Operations ──────────────────────────────────────────────────────

    def create_food_log_graph(self, user_id: str, food_log: dict) -> None:
        """
        Create graph nodes and relationships from a food log entry.

        Creates/merges: User → Meal → Food → TimeOfDay → HealthMetric
        """
        with self.driver.session() as session:
            session.execute_write(self._create_food_log_tx, user_id, food_log)

    @staticmethod
    def _create_food_log_tx(tx: Any, user_id: str, log: dict) -> None:
        meal_id = log.get("meal_id", str(uuid.uuid4()))
        query = """
        // Merge User node
        MERGE (u:User {uid: $user_id})
        ON CREATE SET u.joined_at = datetime()

        // Merge Food node (shared across users)
        MERGE (f:Food {name: $food_name})
        ON CREATE SET f.category = $food_name

        // Create Meal node (always new)
        CREATE (m:Meal {
            id: $meal_id,
            timestamp: datetime($timestamp),
            type: $meal_type,
            health_score: $health_score
        })

        // User → Meal relationship
        CREATE (u)-[:LOGGED]->(m)
        // Meal → Food relationship
        CREATE (m)-[:CONTAINS]->(f)

        // TimeOfDay node for temporal patterns
        MERGE (t:TimeOfDay {hour: $hour})
        CREATE (m)-[:EATEN_AT]->(t)

        // HealthMetric node
        CREATE (hm:HealthMetric {
            calories: $calories,
            protein: $protein,
            carbs: $carbs,
            fat: $fat
        })
        CREATE (m)-[:HAS_NUTRITION]->(hm)
        """

        tx.run(
            query,
            user_id=user_id,
            food_name=log.get("food_name", "Unknown"),
            meal_id=meal_id,
            timestamp=log.get("timestamp", datetime.utcnow().isoformat()),
            meal_type=log.get("meal_type", "lunch"),
            health_score=float(log.get("health_score", 50)),
            hour=int(log.get("hour", 12)),
            calories=float(log.get("calories", 0)),
            protein=float(log.get("protein", 0)),
            carbs=float(log.get("carbs", 0)),
            fat=float(log.get("fat", 0)),
        )

        # FOLLOWED_BY relationship — link to user's previous meal
        link_query = """
        MATCH (u:User {uid: $user_id})-[:LOGGED]->(prev:Meal)
        WHERE prev.id <> $meal_id
        WITH prev ORDER BY prev.timestamp DESC LIMIT 1
        MATCH (m:Meal {id: $meal_id})
        WHERE NOT (prev)-[:FOLLOWED_BY]->(m)
        CREATE (prev)-[:FOLLOWED_BY]->(m)
        """
        try:
            tx.run(link_query, user_id=user_id, meal_id=meal_id)
        except Exception:
            pass  # Non-critical if linking fails

    # ── Read / Pattern Detection ──────────────────────────────────────────────

    def find_eating_patterns(self, user_id: str) -> dict:
        """
        Detect eating patterns using graph traversal.

        Queries:
        1. Food combinations (meal sequences)
        2. Time-of-day patterns (when user eats healthiest)
        3. Top foods by frequency and health score
        """
        with self.driver.session() as session:
            return session.execute_read(self._find_patterns_tx, user_id)

    @staticmethod
    def _find_patterns_tx(tx: Any, user_id: str) -> dict:
        # Pattern 1: Food combinations (what follows what)
        combo_query = """
        MATCH (u:User {uid: $user_id})-[:LOGGED]->(m1:Meal)-[:CONTAINS]->(f1:Food)
        MATCH (m1)-[:FOLLOWED_BY]->(m2:Meal)-[:CONTAINS]->(f2:Food)
        WHERE f1.name <> f2.name
        RETURN f1.name AS food1, f2.name AS food2,
               count(*) AS frequency,
               avg(m2.health_score) AS avg_score
        ORDER BY frequency DESC
        LIMIT 5
        """

        # Pattern 2: Time-of-day analysis
        time_query = """
        MATCH (u:User {uid: $user_id})-[:LOGGED]->(m:Meal)-[:EATEN_AT]->(t:TimeOfDay)
        RETURN t.hour AS hour,
               avg(m.health_score) AS avg_score,
               count(m) AS meal_count
        ORDER BY avg_score DESC
        LIMIT 5
        """

        # Pattern 3: Top foods by combined score & frequency
        top_foods_query = """
        MATCH (u:User {uid: $user_id})-[:LOGGED]->(m:Meal)-[:CONTAINS]->(f:Food)
        RETURN f.name AS food,
               avg(m.health_score) AS avg_score,
               count(m) AS times_eaten
        ORDER BY avg_score DESC, times_eaten DESC
        LIMIT 5
        """

        combos = [dict(r) for r in tx.run(combo_query, user_id=user_id)]
        time_patterns = [dict(r) for r in tx.run(time_query, user_id=user_id)]
        top_foods = [dict(r) for r in tx.run(top_foods_query, user_id=user_id)]

        return {
            "combinations": combos,
            "time_patterns": time_patterns,
            "top_foods": top_foods,
        }

    def get_food_recommendations(
        self,
        user_id: str,
        current_time: int,
    ) -> list[dict]:
        """
        Recommend foods based on:
        - What user eats at this time of day
        - Foods that led to high health scores
        - Variety (foods not eaten recently)
        """
        with self.driver.session() as session:
            query = """
            MATCH (u:User {uid: $user_id})-[:LOGGED]->(m:Meal)-[:EATEN_AT]->(t:TimeOfDay)
            WHERE t.hour >= $hour_min AND t.hour <= $hour_max
            MATCH (m)-[:CONTAINS]->(f:Food)
            WHERE m.health_score >= 65
            RETURN f.name AS food,
                   avg(m.health_score) AS avg_score,
                   count(m) AS frequency
            ORDER BY avg_score DESC, frequency ASC
            LIMIT 5
            """
            results = session.run(
                query,
                user_id=user_id,
                hour_min=max(0, current_time - 2),
                hour_max=min(23, current_time + 2),
            )
            return [dict(r) for r in results]

    def get_trigger_foods(self, user_id: str) -> list[dict]:
        """
        Identify 'trigger' foods — eaten before low-score meals.

        These are foods that tend to precede unhealthy eating patterns.
        """
        with self.driver.session() as session:
            query = """
            MATCH (u:User {uid: $user_id})-[:LOGGED]->(m1:Meal)-[:CONTAINS]->(f:Food)
            MATCH (m1)-[:FOLLOWED_BY]->(m2:Meal)
            WHERE m2.health_score < 50
            RETURN f.name AS trigger_food,
                   count(*) AS times_preceded_unhealthy,
                   avg(m2.health_score) AS avg_next_meal_score
            ORDER BY times_preceded_unhealthy DESC
            LIMIT 3
            """
            return [dict(r) for r in session.run(query, user_id=user_id)]

    def close(self) -> None:
        """Close the Neo4j driver connection."""
        self.driver.close()
