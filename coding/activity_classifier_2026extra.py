"""
activity_classifier_2026extra.py
=================================
Classifies ONLY the 2026 posts (Jan–Apr from posts, May–Oct from posts_extended)
using the same TF-IDF + LogisticRegression model trained on the 550 hand-coded
posts as activity_classifier.py.

Does NOT touch or re-run the full corpus. Saves output to:
  classifier_activity_2026extra.csv

Output format matches classifier_activity_fullcorpus.csv exactly so the two
CSVs can be merged downstream.
"""

import csv
import sqlite3
import sys
import os

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.pipeline import Pipeline

# ── Paths ─────────────────────────────────────────────────────────────────────
TRAINING_CSV = "/Users/mary-annealejandro/Downloads/Coding_1113 - coding (4).csv"
DB_PATH      = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
OUTPUT_CSV   = "/Users/mary-annealejandro/Downloads/classifier_activity_2026extra.csv"

LABELS = ['exchange', 'publish', 'doesnt_fit', 'other']


def make_text(title, body):
    title = str(title or '').strip()
    body  = str(body  or '').strip()[:500]
    return f"{title} {title} {title} {body}".strip()


def load_training_data():
    rows = []
    with open(TRAINING_CSV, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            label = r.get('activity', '').strip().lower()
            if label in LABELS:
                rows.append({
                    'text':  make_text(r.get('title', ''), r.get('body', '')),
                    'label': label,
                })
    return rows


def load_2026_posts():
    """Load all clean, non-megathread 2026 posts from both tables."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("""
        SELECT id, title, selftext,
               strftime('%Y-%m', datetime(created_utc, 'unixepoch')) AS month
        FROM posts
        WHERE is_clean = 1 AND is_megathread = 0
          AND strftime('%Y', datetime(created_utc, 'unixepoch')) = '2026'
        UNION ALL
        SELECT id, title, selftext,
               strftime('%Y-%m', datetime(created_utc, 'unixepoch')) AS month
        FROM posts_extended
        WHERE is_clean = 1 AND is_megathread = 0
          AND strftime('%Y', datetime(created_utc, 'unixepoch')) = '2026'
    """)
    rows = []
    for r in cur.fetchall():
        rows.append({
            'post_id': r['id'],
            'year':    '2026',
            'month':   r['month'],
            'title':   (r['title'] or '')[:80],
            'text':    make_text(r['title'], r['selftext']),
        })
    conn.close()
    print(f"Loaded {len(rows):,} clean 2026 posts")
    return rows


def train(training_data):
    texts  = [r['text']  for r in training_data]
    labels = [r['label'] for r in training_data]

    pipeline = Pipeline([
        ('tfidf', TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=15000,
            sublinear_tf=True,
            min_df=2,
        )),
        ('clf', LogisticRegression(
            max_iter=1000,
            C=1.0,
            class_weight='balanced',
            random_state=42,
        )),
    ])

    cv     = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(pipeline, texts, labels, cv=cv, scoring='accuracy')
    print(f"Training data: {len(texts)} posts")
    print(f"Label distribution: { {l: labels.count(l) for l in LABELS} }")
    print(f"5-fold CV accuracy: {scores.mean():.1%} ± {scores.std():.1%}")

    pipeline.fit(texts, labels)
    return pipeline


def main():
    print("=== Activity Classifier — 2026 extra ===\n")

    training_data = load_training_data()
    pipeline      = train(training_data)

    posts = load_2026_posts()
    print(f"\nClassifying {len(posts):,} 2026 posts...")

    texts   = [r['text'] for r in posts]
    classes = list(pipeline.classes_)
    BATCH   = 10000

    all_preds = []
    all_confs = []
    for i in range(0, len(texts), BATCH):
        batch = texts[i:i+BATCH]
        preds = pipeline.predict(batch)
        probs = pipeline.predict_proba(batch)
        confs = [round(float(p[classes.index(pred)]), 3)
                 for pred, p in zip(preds, probs)]
        all_preds.extend(preds)
        all_confs.extend(confs)
        print(f"  {i+len(batch):,} / {len(texts):,}")

    results = []
    for r, pred, conf in zip(posts, all_preds, all_confs):
        results.append({
            'post_id':             r['post_id'],
            'year':                r['year'],
            'month':               r['month'],
            'title':               r['title'],
            'classifier_activity': pred,
            'confidence':          conf,
        })

    with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)

    from collections import Counter
    counts = Counter(r['classifier_activity'] for r in results)
    print(f"\nSaved: {OUTPUT_CSV}")
    print(f"\n2026 activity breakdown ({len(results):,} posts):")
    for lbl in LABELS:
        n = counts.get(lbl, 0)
        print(f"  {lbl:15s}: {n:7,}  ({n/len(results):.1%})")

    by_month = {}
    for r in results:
        m = r['month']
        if m not in by_month:
            by_month[m] = Counter()
        by_month[m][r['classifier_activity']] += 1
    print("\nBy month:")
    for m in sorted(by_month):
        total = sum(by_month[m].values())
        ex = by_month[m].get('exchange', 0)
        pub = by_month[m].get('publish', 0)
        print(f"  {m}: {total:,} posts  exchange={ex:,} ({ex/total:.0%})  publish={pub:,} ({pub/total:.0%})")


if __name__ == "__main__":
    main()
