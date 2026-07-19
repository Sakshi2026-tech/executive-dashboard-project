-- analysis_queries.sql
-- Each query below reproduces one panel from the Executive Overview
-- dashboard directly against the SQLite warehouse (outputs/executive_dashboard.db).
-- Useful for QA'ing the Power BI DAX measures against ground-truth SQL.

-- 1) KPI cards -------------------------------------------------------
SELECT
    COUNT(*)                                              AS total_reviews,
    ROUND(AVG(rating), 2)                                 AS avg_rating,
    ROUND(100.0 * SUM(recommended_ind) / COUNT(*), 2)     AS recommendation_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN nlp_sentiment_label = 'Positive' THEN 1 ELSE 0 END) / COUNT(*), 2) AS positive_pct,
    ROUND(100.0 * SUM(CASE WHEN nlp_sentiment_label = 'Negative' THEN 1 ELSE 0 END) / COUNT(*), 2) AS negative_pct,
    ROUND(AVG(positive_feedback_count), 2)                AS avg_feedback_count
FROM fact_reviews;

-- 2) Sentiment Distribution (donut) -----------------------------------
SELECT nlp_sentiment_label, COUNT(*) AS review_count,
       ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM fact_reviews), 2) AS pct
FROM fact_reviews
GROUP BY nlp_sentiment_label;

-- 3) Rating Distribution (bar) -----------------------------------------
SELECT rating, COUNT(*) AS review_count
FROM fact_reviews
GROUP BY rating
ORDER BY rating;

-- 4) Sentiment Trend (line, by month) -----------------------------------
SELECT dd.month_name,
       ROUND(100.0 * SUM(CASE WHEN nlp_sentiment_label = 'Positive' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_positive,
       ROUND(100.0 * SUM(CASE WHEN nlp_sentiment_label = 'Neutral'  THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_neutral,
       ROUND(100.0 * SUM(CASE WHEN nlp_sentiment_label = 'Negative' THEN 1 ELSE 0 END) / COUNT(*), 1) AS pct_negative
FROM fact_reviews f
JOIN dim_date dd ON dd.date_id = f.date_id
GROUP BY dd.year, dd.month
ORDER BY dd.year, dd.month;

-- 5) Top 5 Products by Average Rating ------------------------------------
SELECT clothing_id, COUNT(*) AS review_count, ROUND(AVG(rating), 2) AS avg_rating
FROM fact_reviews
GROUP BY clothing_id
HAVING COUNT(*) >= 20
ORDER BY avg_rating DESC
LIMIT 5;

-- 6) Reviews by Department (donut) + Recommendation Rate by Department (bar)
SELECT * FROM vw_department_summary ORDER BY review_count DESC;

-- 7) Average Rating vs Sentiment (bubble) ---------------------------------
SELECT nlp_sentiment_label,
       COUNT(*) AS num_reviews,
       ROUND(AVG(rating), 2) AS avg_rating
FROM fact_reviews
GROUP BY nlp_sentiment_label;
