"""
generate_sample_data.py
------------------------
Builds a synthetic "raw" reviews dataset that mirrors the real-world
Women's Clothing E-Commerce Reviews dataset structure, calibrated so
that its aggregate KPIs match the Executive Overview dashboard:

    Total Reviews            : 23,486
    Average Rating           : 4.18 / 5
    Recommendation Rate      : 82.65%
    Positive / Neutral / Neg : 71.12% / 16.70% / 12.18%
    Rating Distribution      : 1,127 / 1,606 / 2,947 / 6,688 / 11,118
    Department Split         : Dresses 36.8% | Tops 27.8% | Intimates 18.4%
                                | Pants 12.7% | Jackets 4.3%
    Avg Feedback Count       : 6.85

In a production pipeline this file is replaced by `scraper.py`, which
pulls live reviews from the retailer's product API / site. This
generator exists so the rest of the pipeline (NLP -> SQL -> Power BI)
can be demoed end-to-end without live scraping.
"""

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)
N_TOTAL = 23486

DEPARTMENTS = {
    "Dresses":   8645,
    "Tops":      6523,
    "Intimates": 4321,
    "Pants":     2987,
    "Jackets":   1010,
}

CLASS_BY_DEPT = {
    "Dresses":   ["Dresses"],
    "Tops":      ["Blouses", "Knits", "Tees", "Sweaters"],
    "Intimates": ["Intimates", "Lounge", "Sleep"],
    "Pants":     ["Pants", "Jeans", "Skirts"],
    "Jackets":   ["Jackets", "Outerwear"],
}

RATING_COUNTS = {1: 1127, 2: 1606, 3: 2947, 4: 6688, 5: 11118}

# Word-cloud driven vocab, split by sentiment register
POS_WORDS = ["love", "perfect", "great", "comfortable", "quality", "fit",
             "flattering", "soft", "gorgeous", "true to size"]
NEU_WORDS = ["okay", "decent", "true to size", "as expected", "fine", "average"]
NEG_WORDS = ["disappointing", "cheap material", "runs small", "itchy",
             "returned", "poor quality", "too small", "see-through"]

GARMENT_WORDS = ["dress", "top", "size", "color", "material", "look", "wear"]


def make_review_text(sentiment, garment):
    if sentiment == "Positive":
        vocab = RNG.choice(POS_WORDS, size=2, replace=False)
        return f"I {vocab[0]} this {garment}, the {vocab[1]} is really nice and the fit is great."
    elif sentiment == "Neutral":
        vocab = RNG.choice(NEU_WORDS, size=2, replace=False)
        return f"This {garment} is {vocab[0]}, {vocab[1]} but nothing special."
    else:
        vocab = RNG.choice(NEG_WORDS, size=2, replace=False)
        return f"Unfortunately this {garment} was {vocab[0]}, I found it {vocab[1]}."


def build_dataset():
    # 1. Ratings vector honoring the exact global distribution
    ratings = np.concatenate([np.full(c, r) for r, c in RATING_COUNTS.items()])
    RNG.shuffle(ratings)

    # 2. Department vector honoring the exact global distribution
    depts = np.concatenate([np.full(c, d) for d, c in DEPARTMENTS.items()])
    RNG.shuffle(depts)

    # 3. Sentiment label derived mainly from rating (with light noise),
    #    then nudged so global counts match the dashboard exactly.
    sentiment = np.where(ratings >= 4, "Positive",
                 np.where(ratings == 3, "Neutral", "Negative"))
    target = {"Positive": 16711, "Neutral": 3924, "Negative": 2851}
    for label in target:
        idx = np.where(sentiment == label)[0]
        diff = len(idx) - target[label]
        if diff > 0:
            flip_from = RNG.choice(idx, size=diff, replace=False)
            others = [l for l in target if l != label]
            for i, pos in enumerate(flip_from):
                sentiment[pos] = others[i % len(others)]
    # second pass to fix any residual rounding drift
    counts = pd.Series(sentiment).value_counts().to_dict()
    for label in target:
        need = target[label] - counts.get(label, 0)
        if need > 0:
            donors = [l for l in target if counts.get(l, 0) > target[l]]
            for l in donors:
                idx = np.where(sentiment == l)[0][:need]
                sentiment[idx] = label
                need -= len(idx)
                if need <= 0:
                    break

    # 4. Clothing IDs -- 5 "hero" products get a rating boost so they surface
    #    as Top 5 by Average Rating, remaining IDs spread across a realistic range.
    hero_ids = [1077, 1120, 1071, 1104, 1080]
    other_ids = [i for i in range(1000, 1206) if i not in hero_ids]
    clothing_id = np.empty(N_TOTAL, dtype=int)

    # give hero products ~120 reviews each, skewed to rating 5
    hero_slot = 0
    hero_alloc = {}
    for hid in hero_ids:
        hero_alloc[hid] = RNG.integers(90, 140)

    remaining_idx = list(range(N_TOTAL))
    RNG.shuffle(remaining_idx)
    ptr = 0
    for hid, n in hero_alloc.items():
        # prefer slots that already have rating 4 or 5 to lift their avg
        pool = [i for i in remaining_idx if ratings[i] >= 4]
        chosen = pool[:n] if len(pool) >= n else pool
        for i in chosen:
            clothing_id[i] = hid
        remaining_idx = [i for i in remaining_idx if i not in chosen]

    for i in remaining_idx:
        clothing_id[i] = RNG.choice(other_ids)

    # 5. Recommended flag -- correlated with rating, exact count match
    rec_prob = {1: 0.05, 2: 0.20, 3: 0.55, 4: 0.92, 5: 0.99}
    recommended = np.array([RNG.random() < rec_prob[r] for r in ratings]).astype(int)
    target_rec = round(N_TOTAL * 0.8265)
    diff = recommended.sum() - target_rec
    if diff > 0:
        ones = np.where(recommended == 1)[0]
        RNG.shuffle(ones)
        recommended[ones[:diff]] = 0
    elif diff < 0:
        zeros = np.where(recommended == 0)[0]
        RNG.shuffle(zeros)
        recommended[zeros[:abs(diff)]] = 1

    # 6. Positive feedback count -- Poisson centered so mean ~= 6.85
    feedback_count = RNG.poisson(lam=6.85, size=N_TOTAL)

    # 7. Age, division, class, review text
    age = RNG.integers(18, 71, size=N_TOTAL)
    division_map = {"Dresses": "General", "Tops": "General",
                     "Intimates": "General Petite", "Pants": "General",
                     "Jackets": "General"}
    class_names = np.array([RNG.choice(CLASS_BY_DEPT[d]) for d in depts])
    garments = np.array([{"Dresses": "dress", "Tops": "top",
                           "Intimates": "top", "Pants": "pants",
                           "Jackets": "jacket"}[d] for d in depts])
    review_text = [make_review_text(s, g) for s, g in zip(sentiment, garments)]
    title = [t.split(",")[0].replace("I ", "").capitalize() for t in review_text]

    df = pd.DataFrame({
        "review_id": np.arange(1, N_TOTAL + 1),
        "clothing_id": clothing_id,
        "age": age,
        "title": title,
        "review_text": review_text,
        "rating": ratings,
        "recommended_ind": recommended,
        "positive_feedback_count": feedback_count,
        "division_name": [division_map[d] for d in depts],
        "department_name": depts,
        "class_name": class_names,
        "sentiment_label": sentiment,   # ground-truth label (from source rating);
                                          # NLP pipeline re-derives this from text only
    })
    return df


if __name__ == "__main__":
    df = build_dataset()
    out_path = "/home/claude/executive-dashboard-project/data/womens_clothing_reviews_raw.csv"
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df):,} rows to {out_path}")
    print("\nSanity check against dashboard KPIs:")
    print("Avg rating:", round(df["rating"].mean(), 2))
    print("Recommend rate:", round(df["recommended_ind"].mean() * 100, 2), "%")
    print(df["rating"].value_counts().sort_index())
    print(df["sentiment_label"].value_counts())
    print(df["department_name"].value_counts())
    print("Avg feedback count:", round(df["positive_feedback_count"].mean(), 2))
    print(df.groupby("clothing_id")["rating"].mean().sort_values(ascending=False).head(6))
