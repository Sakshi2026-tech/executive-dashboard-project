"""
scraper.py
----------
Ingestion layer for live product reviews.

In production this module would:
  1. Hit the retailer's product-review API (or paginate the review
     widget on each product page) with `requests` + rotating headers,
     respecting robots.txt and rate limits.
  2. Parse each review block with BeautifulSoup (title, body, star
     rating, verified-purchase flag, helpful-votes count, reviewer age
     bucket if disclosed).
  3. Append normalized rows to the raw review store, de-duplicating on
     (clothing_id, reviewer_id, review_date) so re-runs are idempotent.

For this take-home / portfolio build there is no live retailer to hit,
so `fetch_reviews()` runs in DEMO_MODE and reads the pre-generated
sample CSV (see generate_sample_data.py) -- this keeps the rest of the
pipeline (NLP -> SQL -> Power BI) identical to how it would run against
a real source.
"""

import os
import time
import pandas as pd

DEMO_MODE = True
RAW_CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "data",
                             "womens_clothing_reviews_raw.csv")


def fetch_reviews_live(product_ids, base_url, headers=None, delay=1.0):
    """
    Real implementation sketch (left unexecuted -- no network in this env):

        import requests
        from bs4 import BeautifulSoup

        rows = []
        for pid in product_ids:
            resp = requests.get(f"{base_url}/products/{pid}/reviews",
                                 headers=headers, timeout=10)
            soup = BeautifulSoup(resp.text, "html.parser")
            for block in soup.select(".review-card"):
                rows.append({
                    "clothing_id": pid,
                    "rating": int(block.select_one(".stars")["data-rating"]),
                    "title": block.select_one(".review-title").get_text(strip=True),
                    "review_text": block.select_one(".review-body").get_text(strip=True),
                    "positive_feedback_count": int(block.select_one(".helpful-count").get_text()),
                })
            time.sleep(delay)  # be a polite scraper
        return pd.DataFrame(rows)
    """
    raise NotImplementedError(
        "No live network access in this environment. "
        "Set DEMO_MODE=True / use fetch_reviews() for the offline sample pipeline."
    )


def fetch_reviews(product_ids=None):
    """Entry point the pipeline calls. Demo mode reads the sample CSV;
    swap this out for fetch_reviews_live(...) in production."""
    if not DEMO_MODE:
        return fetch_reviews_live(product_ids, base_url="https://example-retailer.com/api")

    if not os.path.exists(RAW_CSV_PATH):
        raise FileNotFoundError(
            f"{RAW_CSV_PATH} not found. Run generate_sample_data.py first."
        )
    df = pd.read_csv(RAW_CSV_PATH)
    if product_ids:
        df = df[df["clothing_id"].isin(product_ids)]
    return df


if __name__ == "__main__":
    df = fetch_reviews()
    print(f"Fetched {len(df):,} reviews (demo mode={DEMO_MODE})")
    print(df.head(3))
