// Food combination patterns
MATCH (u:User {uid: $user_id})-[:LOGGED]->(m1:Meal)-[:CONTAINS]->(f1:Food)
MATCH (m1)-[:FOLLOWED_BY]->(m2:Meal)-[:CONTAINS]->(f2:Food)
WHERE f1.name <> f2.name
RETURN f1.name AS food1, f2.name AS food2,
       count(*) AS frequency,
       avg(m2.health_score) AS avg_health_score
ORDER BY frequency DESC
LIMIT 10;

// Best time of day for healthy eating
MATCH (u:User {uid: $user_id})-[:LOGGED]->(m:Meal)-[:EATEN_AT]->(t:TimeOfDay)
RETURN t.hour AS hour,
       avg(m.health_score) AS avg_score,
       count(m) AS total_meals
ORDER BY avg_score DESC;

// Top performing foods for user
MATCH (u:User {uid: $user_id})-[:LOGGED]->(m:Meal)-[:CONTAINS]->(f:Food)
RETURN f.name AS food,
       avg(m.health_score) AS avg_score,
       count(m) AS times_logged,
       sum(m.health_score) AS total_score
ORDER BY avg_score DESC, times_logged DESC
LIMIT 10;

// Trigger food detection (precede low-score meals)
MATCH (u:User {uid: $user_id})-[:LOGGED]->(m1:Meal)-[:CONTAINS]->(f:Food)
MATCH (m1)-[:FOLLOWED_BY]->(m2:Meal)
WHERE m2.health_score < 50
RETURN f.name AS trigger_food,
       count(*) AS times_preceded_unhealthy,
       avg(m2.health_score) AS avg_next_score
ORDER BY times_preceded_unhealthy DESC
LIMIT 5;

// 7-day health score trend
MATCH (u:User {uid: $user_id})-[:LOGGED]->(m:Meal)
WHERE m.timestamp >= datetime() - duration({days: 7})
RETURN date(m.timestamp) AS day,
       avg(m.health_score) AS avg_score,
       count(m) AS meal_count
ORDER BY day ASC;
