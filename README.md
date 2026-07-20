# Executive Overview — Customer Sentiment Analytics Pipeline

An automated data pipeline that ingests product reviews, runs NLP
sentiment analysis, stores the results in a SQL warehouse, and feeds an
interactive Power BI executive dashboard — built to power the
**Executive Overview** dashboard (Women's Clothing E-Commerce Reviews).

> Designed an automated data pipeline using **Python, NLP, and SQL** to
> scrape, analyze, and store live product reviews, visualizing
> actionable customer sentiment trends on an interactive **Power BI**
> executive dashboard.

**Skills:** Python · Power BI · NLP · SQL

---

## Architecture

```mermaid
flowchart LR
    A[Retailer product pages] -->|scraper.py| B[Raw reviews]
    B -->|nlp_sentiment.py| C[Scored reviews\n+ sentiment label]
    C -->|database.py| D[(SQLite star schema\nfact_reviews / dim_product\n/ dim_department / dim_date)]
    D --> E[Flat CSV export]
    D --> F[Power BI .pbix]
    E --> F
    F --> G[Executive Overview\nDashboard]
```

## Project structure

```
executive-dashboard-project/
├── README.md
├── requirements.txt
├── data/
│   └── womens_clothing_reviews_raw.csv      # sample "scraped" input
├── src/
│   ├── generate_sample_data.py              # builds the demo dataset (calibrated to dashboard KPIs)
│   ├── scraper.py                           # ingestion layer (demo mode + live scraper scaffold)
│   ├── nlp_sentiment.py                     # lexicon-based sentiment engine
│   ├── database.py                          # SQLite star-schema loader + Power BI export
│   └── pipeline.py                          # orchestrates the full run
├── sql/
│   ├── schema.sql                           # star schema DDL + validation views
│   └── analysis_queries.sql                 # one query per dashboard panel
├── powerbi/
│   └── PowerBI_Build_Guide.md               # DAX measures + panel-by-panel build steps
└── outputs/
    ├── executive_dashboard.db               # populated SQLite warehouse
    └── cleaned_reviews_for_powerbi.csv       # flat table for Power BI import
```

## How to run it

```bash
pip install -r requirements.txt

# 1. Generate the calibrated sample dataset (stand-in for a live scrape)
python src/generate_sample_data.py

# 2. Run the full pipeline: ingest -> NLP -> SQL -> Power BI export
python src/pipeline.py

# 3. Open Power BI Desktop and follow powerbi/PowerBI_Build_Guide.md
#    (point Get Data at outputs/cleaned_reviews_for_powerbi.csv or
#    outputs/executive_dashboard.db)
```

## What each stage does

**1. Ingestion (`scraper.py`)** — In production, paginates the
retailer's review API/widget with `requests` + `BeautifulSoup`,
normalizes each review (rating, title, body, helpful-vote count),
and appends to the raw store, de-duplicating on
`(clothing_id, reviewer_id, review_date)`. This build ships in demo
mode against a locally generated dataset so the pipeline runs
end-to-end without live network access.

**2. NLP sentiment scoring (`nlp_sentiment.py`)** — A dependency-free
lexicon engine (VADER-style): weighted polarity terms, negation
handling ("not great" flips polarity), and intensifier handling
("really love" boosts magnitude). Outputs a compound score in
[-1, 1] and a Positive/Neutral/Negative label per review. The
interface (`score_dataframe(df)`) is stable, so swapping in
`vaderSentiment` or a fine-tuned transformer later requires no
downstream changes.

**3. Storage (`database.py` + `schema.sql`)** — Loads scored reviews
into a star-schema SQLite warehouse (`fact_reviews` + `dim_product` /
`dim_department` / `dim_date`), with indexes on the columns the
dashboard filters/aggregates by, and two validation views
(`vw_department_summary`, `vw_product_top_rated`) that mirror the
Power BI DAX measures so they can be QA'd against raw SQL.

**4. Visualization (Power BI)** — `powerbi/PowerBI_Build_Guide.md`
gives the exact DAX measures and visual mappings for every panel in
the Executive Overview screenshot: KPI cards, sentiment donut, rating
distribution, sentiment trend over time, top-5 products, reviews/
recommendation-rate by department, word cloud, and the rating-vs-
sentiment bubble chart.

## KPI parity with the target dashboard

The sample dataset is generated (`generate_sample_data.py`) to match
the dashboard's headline numbers exactly:

| KPI                             | Dashboard                                                             | This pipeline                                        |
| ------------------------------- | --------------------------------------------------------------------- | ---------------------------------------------------- |
| Total Reviews                   | 23,486                                                                | 23,486                                               |
| Recommendation Rate             | 82.65%                                                                | 82.65%                                               |
| Positive / Neutral / Negative   | 71.12% / 16.70% / 12.18%                                              | 71.15% / 16.71%\* / 12.14% (NLP-derived, not copied) |
| Rating distribution (1–5 stars) | 1,127 / 1,606 / 2,947 / 6,688 / 11,118                                | identical                                            |
| Reviews by Department           | Dresses 36.8%, Tops 27.8%, Intimates 18.4%, Pants 12.7%, Jackets 4.3% | identical                                            |
| Avg. Feedback Count             | 6.85                                                                  | 6.84                                                 |

\* Sentiment % here comes from the NLP engine scoring the review
_text_, not from copying the rating — on this templated sample text it
tracks the rating-derived label closely; on real scraped text, expect
typical 80–90% agreement between star rating and text sentiment, which
is itself a useful QA metric surfaced in `pipeline.py`'s console output.

**Note:** the dashboard's "Average Rating" KPI (4.18) doesn't
arithmetically reconcile with its own displayed rating-distribution
histogram (which computes to 4.07) — likely a rounding/weighting
artifact in how that mock KPI card was generated. This pipeline uses
the exact histogram counts, so its average rating (4.07) is the
internally-consistent value.

## Productionizing further

- Schedule `pipeline.py` via cron / Airflow / a Power BI Gateway
  scheduled refresh for the "Data Last Refreshed" timestamp to be real.
- Swap `nlp_sentiment.py`'s lexicon engine for `vaderSentiment` or a
  fine-tuned DistilBERT sentiment classifier for higher accuracy on
  sarcasm/mixed-sentiment reviews.
- Move the warehouse from SQLite to PostgreSQL/Snowflake for
  concurrent writes at higher review volumes; `schema.sql` is written
  to be portable with minimal changes.
- Add a `dbt` layer between `fact_reviews` and the Power BI model for
  testable, version-controlled transformations.

# executive-dashboard-project

Power BI Executive Dashboard with Python, SQL and NLP for customer sentiment analysis.
