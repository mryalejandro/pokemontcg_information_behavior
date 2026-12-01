"""
activity_classifier.py
======================
Trains a TF-IDF + Logistic Regression classifier on the 550 hand-coded posts
to classify activity: exchange / publish / doesnt_fit / other.

Three modes:

  validate    — classifies the 220-post validation sample; outputs predictions
                for kappa comparison against your hand-codes.

  full_corpus — classifies all 688k clean posts from the database; outputs
                CSV with post_id + predicted activity for downstream analysis.

  train_only  — trains and reports cross-validation accuracy only.

Usage:
  python3 activity_classifier.py validate
  python3 activity_classifier.py full_corpus
  python3 activity_classifier.py train_only

Why sklearn instead of LLM:
  Exchange vs publish is a binary text classification problem. A bag-of-words
  classifier trained on 550 hand-coded posts captures the signal well
  (question words, help-seeking language → exchange; sharing language → publish).
  Validated the same way as LLM coding: Cohen's kappa against hand-coded
  validation sample. Cost: $0 vs ~$600 for LLM on 688k posts.

Cite as: sklearn LogisticRegression with TF-IDF features, trained on 550
  hand-coded posts (seeds 42/43), validated on held-out 220-post sample.
"""

import sys
import csv
import sqlite3
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.metrics import cohen_kappa_score, classification_report

# ── Paths ─────────────────────────────────────────────────────────────────────
TRAINING_CSV     = "/Users/mary-annealejandro/Downloads/Coding_1113 - coding (4).csv"
VALIDATION_CSV   = "/Users/mary-annealejandro/Downloads/Coding_1113 - Validation Coding.csv"
VALIDATION_OUT   = "/Users/mary-annealejandro/Downloads/classifier_activity_validation.csv"
FULLCORPUS_OUT   = "/Users/mary-annealejandro/Downloads/classifier_activity_fullcorpus.csv"
DB_PATH          = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"

LABELS = ['exchange', 'publish', 'doesnt_fit', 'other']

# ── Feature engineering ───────────────────────────────────────────────────────

def make_text(title, body):
    """Combine title (weighted 3x) and body into one string."""
    title = str(title or '').strip()
    body  = str(body  or '').strip()[:500]
    # repeat title to give it more weight in TF-IDF
    return f"{title} {title} {title} {body}".strip()

# ── Data loading ──────────────────────────────────────────────────────────────

def load_training_data():
    rows = []
    with open(TRAINING_CSV, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            label = r.get('activity', '').strip().lower()
            if label in LABELS:
                rows.append({
                    'post_id': r.get('post_id', ''),
                    'text':    make_text(r.get('title', ''), r.get('body', '')),
                    'label':   label,
                })
    return rows

def load_validation_csv():
    rows = []
    with open(VALIDATION_CSV, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r.get('post_id'):
                rows.append({
                    'post_id':       r['post_id'],
                    'year':          r.get('year', ''),
                    'title':         r.get('title', '') or '',
                    'text':          make_text(r.get('title', ''), r.get('body', '')),
                    'hand_activity': str(r.get('hand_activity', '') or '').strip().lower(),
                })
    return rows

def load_full_corpus():
    """Stream all clean non-megathread posts from the database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("""
        SELECT id, title, selftext,
               strftime('%Y', datetime(created_utc, 'unixepoch')) AS year
        FROM posts
        WHERE is_clean = 1 AND is_megathread = 0
        UNION ALL
        SELECT id, title, selftext,
               strftime('%Y', datetime(created_utc, 'unixepoch')) AS year
        FROM posts_extended
        WHERE is_clean = 1 AND is_megathread = 0
    """)
    rows = []
    for r in cur.fetchall():
        rows.append({
            'post_id': r['id'],
            'year':    r['year'],
            'title':   r['title'] or '',
            'text':    make_text(r['title'], r['selftext']),
        })
    conn.close()
    print(f"Loaded {len(rows):,} posts from database")
    return rows

# ── Model ─────────────────────────────────────────────────────────────────────

def build_pipeline():
    return Pipeline([
        ('tfidf', TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=15000,
            sublinear_tf=True,
            min_df=2,
        )),
        ('clf', LogisticRegression(
            max_iter=1000,
            C=1.0,
            class_weight='balanced',  # handles label imbalance
            random_state=42,
        )),
    ])

def train(training_data):
    texts  = [r['text']  for r in training_data]
    labels = [r['label'] for r in training_data]

    pipeline = build_pipeline()

    # 5-fold stratified cross-validation on training data
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(pipeline, texts, labels, cv=cv, scoring='accuracy')
    print(f"Training data: {len(texts)} posts")
    print(f"Label distribution: { {l: labels.count(l) for l in LABELS} }")
    print(f"5-fold CV accuracy: {scores.mean():.1%} ± {scores.std():.1%}")

    pipeline.fit(texts, labels)
    return pipeline

def interpret_kappa(k):
    if k >= 0.80: return "almost perfect"
    if k >= 0.60: return "substantial"
    if k >= 0.40: return "moderate"
    if k >= 0.20: return "fair"
    return "slight"

# ── Modes ─────────────────────────────────────────────────────────────────────

def mode_train_only():
    training_data = load_training_data()
    train(training_data)

def mode_validate():
    training_data   = load_training_data()
    pipeline        = train(training_data)
    validation_data = load_validation_csv()

    texts = [r['text'] for r in validation_data]
    preds = pipeline.predict(texts)
    probs = pipeline.predict_proba(texts)
    classes = list(pipeline.classes_)

    results = []
    for r, pred, prob in zip(validation_data, preds, probs):
        confidence = round(float(prob[classes.index(pred)]), 3)
        results.append({
            'post_id':              r['post_id'],
            'year':                 r['year'],
            'title':                r['title'][:80],
            'hand_activity':        r['hand_activity'],
            'classifier_activity':  pred,
            'confidence':           confidence,
            'match':                'yes' if pred == r['hand_activity'] else 'no' if r['hand_activity'] else '',
        })

    with open(VALIDATION_OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)
    print(f"\nSaved: {VALIDATION_OUT}")

    # kappa + accuracy against hand-codes (only where hand_activity is filled in)
    coded = [r for r in results if r['hand_activity'] in LABELS]
    if coded:
        y_true = [r['hand_activity']        for r in coded]
        y_pred = [r['classifier_activity']  for r in coded]
        acc    = sum(a == b for a, b in zip(y_true, y_pred)) / len(coded)
        kappa  = cohen_kappa_score(y_true, y_pred)
        print(f"\nValidation results (n={len(coded)} hand-coded posts):")
        print(f"  Accuracy: {acc:.1%}")
        print(f"  Cohen's kappa: {kappa:.3f} ({interpret_kappa(kappa)})")
        print()
        print(classification_report(y_true, y_pred, labels=LABELS, zero_division=0))
    else:
        print("\nNo hand-codes found yet — run after you've coded the validation sample.")
        print(f"Predictions saved to {VALIDATION_OUT} for when you're ready.")

def mode_full_corpus():
    training_data = load_training_data()
    pipeline      = train(training_data)
    corpus        = load_full_corpus()

    print("Classifying full corpus...")
    texts = [r['text'] for r in corpus]

    # predict in batches to avoid memory issues
    BATCH = 10000
    all_preds = []
    all_confs = []
    classes   = list(pipeline.classes_)

    for i in range(0, len(texts), BATCH):
        batch_texts = texts[i:i+BATCH]
        preds = pipeline.predict(batch_texts)
        probs = pipeline.predict_proba(batch_texts)
        confs = [round(float(p[classes.index(pred)]), 3) for pred, p in zip(preds, probs)]
        all_preds.extend(preds)
        all_confs.extend(confs)
        if (i // BATCH) % 10 == 0:
            print(f"  {i+len(batch_texts):,} / {len(texts):,}")

    results = []
    for r, pred, conf in zip(corpus, all_preds, all_confs):
        results.append({
            'post_id':              r['post_id'],
            'year':                 r['year'],
            'title':                r['title'][:80],
            'classifier_activity':  pred,
            'confidence':           conf,
        })

    with open(FULLCORPUS_OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)

    # summary
    from collections import Counter
    counts = Counter(r['classifier_activity'] for r in results)
    print(f"\nSaved: {FULLCORPUS_OUT}")
    print(f"\nFull corpus activity breakdown ({len(results):,} posts):")
    for lbl in LABELS:
        n = counts.get(lbl, 0)
        print(f"  {lbl:15s}: {n:7,}  ({n/len(results):.1%})")

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else 'validate'
    if mode == 'train_only':
        mode_train_only()
    elif mode == 'validate':
        mode_validate()
    elif mode == 'full_corpus':
        mode_full_corpus()
    else:
        print(f"Unknown mode: {mode}. Use train_only / validate / full_corpus.")
        sys.exit(1)
