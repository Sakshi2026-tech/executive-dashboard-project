"""
database.py
-----------
Loads the NLP-scored review dataframe into the star-schema SQLite
warehouse defined in sql/schema.sql, then exports the flattened,
Power-BI-ready table that the .pbix connects to.
"""

import os
import sqlite3
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "outputs", "executive_dashboard.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "sql", "schema.sql")


def init_schema(conn):
    with open(SCHEMA_PATH, "r") as f:
        conn.executescript(f.read())


def load_dataframe(df: pd.DataFrame, db_path: str = DB_PATH):
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    init_schema(conn)
    cur = conn.cursor()

    # dim_department (+ division)
    dept_df = df[["department_name", "division_name"]].drop_duplicates()
    for _, row in dept_df.iterrows():
        cur.execute(
            "INSERT OR IGNORE INTO dim_department (department_name, division_name) VALUES (?, ?)",
            (row["department_name"], row["division_name"]),
        )
    conn.commit()
    dept_id_map = dict(cur.execute("SELECT department_name, department_id FROM dim_department").fetchall())

    # dim_product
    prod_df = df[["clothing_id", "class_name", "department_name"]].drop_duplicates("clothing_id")
    for _, row in prod_df.iterrows():
        cur.execute(
            "INSERT OR IGNORE INTO dim_product (clothing_id, class_name, department_id) VALUES (?, ?, ?)",
            (int(row["clothing_id"]), row["class_name"], dept_id_map[row["department_name"]]),
        )
    conn.commit()

    # dim_date -- synthetic 7-month window (Jan-Jul 2026) to match the
    # "Sentiment Trend" panel; reviews are spread across it deterministically.
    dates = pd.date_range("2026-01-01", "2026-07-18", freq="D")
    for d in dates:
        date_id = int(d.strftime("%Y%m%d"))
        cur.execute(
            "INSERT OR IGNORE INTO dim_date (date_id, full_date, year, month, month_name, quarter) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (date_id, d.strftime("%Y-%m-%d"), d.year, d.month, d.strftime("%b %Y"), (d.month - 1) // 3 + 1),
        )
    conn.commit()

    # assign each review a date_id spread across the window (deterministic hash)
    df = df.copy()
    df["date_id"] = [int(dates[i % len(dates)].strftime("%Y%m%d")) for i in range(len(df))]

    # fact_reviews (bulk insert via pandas for speed)
    fact_cols = ["review_id", "clothing_id", "date_id", "age", "title", "review_text",
                 "rating", "recommended_ind", "positive_feedback_count",
                 "nlp_compound_score", "nlp_sentiment_label"]
    fact_df = df[fact_cols].rename(columns={"age": "reviewer_age"})
    fact_df.to_sql("fact_reviews", conn, if_exists="append", index=False)
    conn.commit()
    conn.close()
    print(f"Loaded {len(fact_df):,} rows into {db_path}")


def export_powerbi_flat_table(df: pd.DataFrame, out_csv: str):
    """Denormalized single table -- simplest possible Power BI import
    if the analyst prefers a flat CSV over connecting live to SQLite."""
    df.to_csv(out_csv, index=False)
    print(f"Exported Power BI flat table -> {out_csv} ({len(df):,} rows)")
