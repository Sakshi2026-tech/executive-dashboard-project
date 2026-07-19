-- schema.sql
-- Star-schema warehouse for the Executive Overview dashboard.
-- Engine: SQLite for local/demo use; DDL is portable to PostgreSQL/SQL Server
-- with minimal changes (SERIAL/IDENTITY instead of AUTOINCREMENT, etc).

DROP TABLE IF EXISTS fact_reviews;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_department;
DROP TABLE IF EXISTS dim_date;

CREATE TABLE dim_department (
    department_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    department_name TEXT UNIQUE NOT NULL,
    division_name    TEXT
);

CREATE TABLE dim_product (
    clothing_id     INTEGER PRIMARY KEY,
    class_name      TEXT,
    department_id   INTEGER REFERENCES dim_department(department_id)
);

CREATE TABLE dim_date (
    date_id     INTEGER PRIMARY KEY,       -- YYYYMMDD
    full_date   TEXT NOT NULL,
    year        INTEGER,
    month       INTEGER,
    month_name  TEXT,
    quarter     INTEGER
);

CREATE TABLE fact_reviews (
    review_id                 INTEGER PRIMARY KEY,
    clothing_id               INTEGER REFERENCES dim_product(clothing_id),
    date_id                    INTEGER REFERENCES dim_date(date_id),
    reviewer_age               INTEGER,
    title                      TEXT,
    review_text                TEXT,
    rating                     INTEGER CHECK (rating BETWEEN 1 AND 5),
    recommended_ind            INTEGER CHECK (recommended_ind IN (0, 1)),
    positive_feedback_count    INTEGER,
    nlp_compound_score         REAL,
    nlp_sentiment_label        TEXT CHECK (nlp_sentiment_label IN ('Positive', 'Neutral', 'Negative'))
);

-- Indexes that speed up the exact slices the dashboard filters on
CREATE INDEX idx_fact_reviews_date ON fact_reviews(date_id);
CREATE INDEX idx_fact_reviews_product ON fact_reviews(clothing_id);
CREATE INDEX idx_fact_reviews_sentiment ON fact_reviews(nlp_sentiment_label);

-- Convenience view: mirrors exactly what the "Top 5 Products by Average
-- Rating" and "Reviews by Department" panels compute in Power BI, useful
-- for validating the DAX measures against raw SQL.
CREATE VIEW vw_department_summary AS
SELECT
    d.department_name,
    COUNT(*)                                            AS review_count,
    ROUND(AVG(f.rating), 2)                             AS avg_rating,
    ROUND(100.0 * SUM(f.recommended_ind) / COUNT(*), 1) AS recommendation_rate_pct
FROM fact_reviews f
JOIN dim_product p ON p.clothing_id = f.clothing_id
JOIN dim_department d ON d.department_id = p.department_id
GROUP BY d.department_name;

CREATE VIEW vw_product_top_rated AS
SELECT
    clothing_id,
    COUNT(*)               AS review_count,
    ROUND(AVG(rating), 2)  AS avg_rating
FROM fact_reviews
GROUP BY clothing_id
HAVING COUNT(*) >= 20
ORDER BY avg_rating DESC;
