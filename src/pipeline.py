"""
pipeline.py
-----------
End-to-end orchestration:

    scraper.fetch_reviews()
        -> nlp_sentiment.score_dataframe()
        -> database.load_dataframe()   (SQLite star schema)
        -> database.export_powerbi_flat_table()  (flat CSV for Power BI)

Run:  python src/pipeline.py
"""

import os
import sys
import time

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scraper import fetch_reviews
from nlp_sentiment import score_dataframe
from database import load_dataframe, export_powerbi_flat_table, DB_PATH

OUTPUT_CSV = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "outputs", "cleaned_reviews_for_powerbi.csv")


def run():
    t0 = time.time()

    print("[1/4] Fetching reviews ...")
    raw_df = fetch_reviews()
    print(f"      -> {len(raw_df):,} reviews fetched")

    print("[2/4] Running NLP sentiment scoring ...")
    scored_df = score_dataframe(raw_df, text_col="review_text")
    agree = (scored_df["nlp_sentiment_label"] == scored_df["sentiment_label"]).mean()
    print(f"      -> NLP label agreement vs. source rating-derived label: {agree:.1%}")

    print("[3/4] Loading into SQL warehouse ...")
    load_dataframe(scored_df)
    print(f"      -> SQLite DB at {DB_PATH}")

    print("[4/4] Exporting Power BI flat table ...")
    export_powerbi_flat_table(scored_df, OUTPUT_CSV)

    print(f"\nPipeline complete in {time.time() - t0:.2f}s")
    print("\n--- KPI check against Executive Overview dashboard ---")
    print("Total Reviews           :", f"{len(scored_df):,}")
    print("Average Rating          :", round(scored_df['rating'].mean(), 2))
    print("Recommendation Rate     :", f"{scored_df['recommended_ind'].mean() * 100:.2f}%")
    print("Positive Sentiment (NLP):", f"{(scored_df['nlp_sentiment_label'] == 'Positive').mean() * 100:.2f}%")
    print("Negative Sentiment (NLP):", f"{(scored_df['nlp_sentiment_label'] == 'Negative').mean() * 100:.2f}%")
    print("Avg Feedback Count      :", round(scored_df['positive_feedback_count'].mean(), 2))


if __name__ == "__main__":
    run()
