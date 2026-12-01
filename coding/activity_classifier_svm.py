"""
activity_classifier_svm.py
==========================
SVM version of activity_classifier.py for method comparison.
Swaps LogisticRegression → LinearSVC; everything else identical.

Run validate mode only — we just want the kappa for comparison.

Usage:
  python3 activity_classifier_svm.py

Output:
  classifier_activity_validation_svm.csv
"""

import csv
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.model_selection import cross_val_score, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.metrics import cohen_kappa_score, classification_report

TRAINING_CSV   = "/Volumes/Mary's Passport/thesis_pokemontcg/data/hand_coding/Coding_1113 - coding (4).csv"
VALIDATION_CSV = "/Volumes/Mary's Passport/thesis_pokemontcg/data/hand_coding/Coding_1113 - Validation Coding.csv"
VALIDATION_OUT = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/classifier_activity_validation_svm.csv"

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


def build_pipeline():
    return Pipeline([
        ('tfidf', TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=15000,
            sublinear_tf=True,
            min_df=2,
        )),
        ('clf', LinearSVC(
            C=1.0,
            class_weight='balanced',
            random_state=42,
            max_iter=2000,
        )),
    ])


def interpret_kappa(k):
    if k >= 0.80: return "almost perfect"
    if k >= 0.60: return "substantial"
    if k >= 0.40: return "moderate"
    if k >= 0.20: return "fair"
    return "slight"


def main():
    training_data = load_training_data()
    texts  = [r['text']  for r in training_data]
    labels = [r['label'] for r in training_data]

    pipeline = build_pipeline()

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(pipeline, texts, labels, cv=cv, scoring='accuracy')
    print(f"Training data: {len(texts)} posts")
    print(f"Label distribution: { {l: labels.count(l) for l in LABELS} }")
    print(f"5-fold CV accuracy: {scores.mean():.1%} ± {scores.std():.1%}")

    pipeline.fit(texts, labels)

    validation_data = load_validation_csv()
    val_texts = [r['text'] for r in validation_data]
    preds = pipeline.predict(val_texts)

    results = []
    for r, pred in zip(validation_data, preds):
        results.append({
            'post_id':             r['post_id'],
            'year':                r['year'],
            'title':               r['title'][:80],
            'hand_activity':       r['hand_activity'],
            'classifier_activity': pred,
            'match':               'yes' if pred == r['hand_activity'] else 'no' if r['hand_activity'] else '',
        })

    with open(VALIDATION_OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)
    print(f"\nSaved: {VALIDATION_OUT}")

    coded = [r for r in results if r['hand_activity'] in LABELS]
    if coded:
        y_true = [r['hand_activity']        for r in coded]
        y_pred = [r['classifier_activity']  for r in coded]
        acc    = sum(a == b for a, b in zip(y_true, y_pred)) / len(coded)
        kappa  = cohen_kappa_score(y_true, y_pred)
        print(f"\n── SVM validation results (n={len(coded)}) ──")
        print(f"  Accuracy:      {acc:.1%}")
        print(f"  Cohen's kappa: {kappa:.3f} ({interpret_kappa(kappa)})")
        print()
        print(classification_report(y_true, y_pred, labels=LABELS, zero_division=0))
    else:
        print("No hand-codes found in validation file.")


if __name__ == "__main__":
    main()
