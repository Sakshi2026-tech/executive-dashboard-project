# Power BI Build Guide — Executive Overview Dashboard

This guide reproduces every panel in the Executive Overview screenshot,
sourced from `outputs/cleaned_reviews_for_powerbi.csv` (or connect live
to `outputs/executive_dashboard.db` via the SQLite ODBC driver for a
refreshable model).

## 1. Get Data
- **Simplest**: Get Data → Text/CSV → `outputs/cleaned_reviews_for_powerbi.csv`
- **Refreshable**: Get Data → ODBC → SQLite DSN pointed at `outputs/executive_dashboard.db`,
  import `fact_reviews`, `dim_product`, `dim_department`, `dim_date`, and
  build relationships (fact_reviews[clothing_id] → dim_product[clothing_id], etc.)

## 2. Core DAX Measures

```dax
Total Reviews = COUNTROWS(fact_reviews)

Average Rating = AVERAGE(fact_reviews[rating])

Recommendation Rate =
DIVIDE(SUM(fact_reviews[recommended_ind]), [Total Reviews])

Positive Sentiment % =
DIVIDE(
    CALCULATE([Total Reviews], fact_reviews[nlp_sentiment_label] = "Positive"),
    [Total Reviews]
)

Negative Sentiment % =
DIVIDE(
    CALCULATE([Total Reviews], fact_reviews[nlp_sentiment_label] = "Negative"),
    [Total Reviews]
)

Neutral Sentiment % = 1 - [Positive Sentiment %] - [Negative Sentiment %]

Avg Feedback Count = AVERAGE(fact_reviews[positive_feedback_count])
```

## 3. Panel-by-panel mapping

| Dashboard panel | Visual type | Fields |
|---|---|---|
| KPI cards (top row) | Card | one measure each: `[Total Reviews]`, `[Average Rating]`, `[Recommendation Rate]`, `[Positive Sentiment %]`, `[Negative Sentiment %]`, `[Avg Feedback Count]` |
| Sentiment Distribution | Donut chart | Legend = `nlp_sentiment_label`, Values = `[Total Reviews]` |
| Rating Distribution | Clustered column | Axis = `rating`, Values = `[Total Reviews]` |
| Sentiment Trend | Line chart | Axis = `dim_date[month_name]` (sorted by `dim_date[date_id]`), Values = `[Positive Sentiment %]`, `[Neutral Sentiment %]`, `[Negative Sentiment %]` as 3 series |
| Top 5 Products by Avg Rating | Bar chart | Axis = `clothing_id`, Values = `[Average Rating]`, Filter = Top N 5 by `[Average Rating]`, with a visual-level filter `[Total Reviews] >= 20` to avoid single-review outliers |
| Reviews by Department | Donut chart | Legend = `dim_department[department_name]`, Values = `[Total Reviews]` |
| Recommendation Rate by Department | Clustered column | Axis = `dim_department[department_name]`, Values = `[Recommendation Rate]` |
| Word Cloud | Word Cloud custom visual (import from AppSource) | Category = tokenized `review_text` (see note below), Values = word frequency |
| Avg Rating vs Sentiment | Scatter/bubble | X = `[Total Reviews]` per sentiment, Y = `[Average Rating]` per sentiment, Size = `[Total Reviews]`, Legend = `nlp_sentiment_label` |

### Word cloud data prep
Power BI's word cloud visual wants one row per word. Add a Power Query
step (or a small pre-processing script) that splits `review_text` into
tokens, lowercases, strips stopwords/punctuation, and outputs a
`word` / `frequency` table — this mirrors what `nlp_sentiment.py`'s
tokenizer already does, so you can reuse that logic in Python before
loading, or replicate it with an M query `Text.Split` + `Table.ExpandListColumn`.

## 4. Filters (Date Range / Department / Class / Division)
Add slicers bound to `dim_date[month_name]`, `dim_department[department_name]`,
`dim_product[class_name]`, `dim_department[division_name]` — Power BI's
built-in cross-filtering handles the "All" default state shown in the
screenshot automatically once relationships are set.

## 5. Refresh cadence
For a "live" feel matching the "Data Last Refreshed" timestamp, schedule
a Power BI Gateway refresh against the SQLite/warehouse export on
whatever cadence `pipeline.py` is scheduled to run (e.g. nightly cron
or an Airflow DAG — see README "Productionizing" section).
