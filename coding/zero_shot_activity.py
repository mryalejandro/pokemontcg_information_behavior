"""
zero_shot_activity.py
=====================
Classifies Reddit posts into exchange / publish / doesnt_fit / other
using zero-shot classification (HuggingFace). Free, runs locally.

Use this alongside activity_classifier.py (sklearn) to compare approaches
on the validation sample. Whichever gets better kappa against your
hand-codes is what you use for the full corpus.

Install once:
  pip install transformers torch

Modes:
  python3 zero_shot_activity.py validate      — runs on 220-post validation sample
  python3 zero_shot_activity.py full_corpus   — runs on all 688k posts
"""

import sys
import csv
import openpyxl
from transformers import pipeline

VALIDATION_CSV  = "/Users/mary-annealejandro/Downloads/Coding_1113 - Validation Coding.csv"
VALIDATION_OUT  = "/Users/mary-annealejandro/Downloads/zero_shot_activity_validation.csv"
FULLCORPUS_IN   = "/Users/mary-annealejandro/Downloads/fullcorpus_exchange_posts.csv"
FULLCORPUS_OUT  = "/Users/mary-annealejandro/Downloads/zero_shot_activity_fullcorpus.csv"

MODEL = "facebook/bart-large-mnli"

ACTIVITY_LABELS = {
    "exchange":    "asking for help, advice, a valuation, or any kind of response from the community",
    "publish":     "sharing something without needing a reply — showing off pulls, collections, memes, or news",
    "doesnt_fit":  "a moderator post, subreddit announcement, or completely off-topic content",
    "other":       "does not clearly fit any of the above categories",
}

LABEL_KEYS  = list(ACTIVITY_LABELS.keys())
LABEL_DESCS = list(ACTIVITY_LABELS.values())

def make_text(title, body):
    title = str(title or '').strip()
    body  = str(body  or '').strip()[:400]
    return f"{title}. {body}".strip()

def interpret_kappa(k):
    if k >= 0.80: return "almost perfect"
    if k >= 0.60: return "substantial"
    if k >= 0.40: return "moderate"
    if k >= 0.20: return "fair"
    return "slight"

def cohen_kappa(y1, y2):
    from sklearn.metrics import cohen_kappa_score
    return round(cohen_kappa_score(y1, y2), 3)

def load_validation():
    posts = []
    with open(VALIDATION_CSV, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r.get('post_id'):
                posts.append(r)
    return posts

def classify_posts(posts, text_key_title, text_key_body, out_path,
                   hand_key=None, id_key='post_id', year_key='year'):
    print(f"Loading model: {MODEL}")
    classifier = pipeline("zero-shot-classification", model=MODEL, multi_label=False)
    print(f"Classifying {len(posts)} posts...")

    results = []
    for i, post in enumerate(posts):
        text = make_text(post.get(text_key_title, ''), post.get(text_key_body, ''))
        out  = classifier(text, LABEL_DESCS)

        # map back to keys
        pred_desc  = out['labels'][0]
        pred_key   = LABEL_KEYS[LABEL_DESCS.index(pred_desc)]
        confidence = round(out['scores'][0], 3)
        hand       = str(post.get(hand_key, '') or '').strip().lower() if hand_key else ''

        results.append({
            'post_id':              post.get(id_key, ''),
            'year':                 post.get(year_key, ''),
            'title':                str(post.get(text_key_title, '') or '')[:80],
            'hand_activity':        hand,
            'classifier_activity':  pred_key,
            'confidence':           confidence,
            'match':                'yes' if pred_key == hand else 'no' if hand else '',
        })

        if (i + 1) % 20 == 0 or i == 0:
            match_str = f" match={results[-1]['match']}" if hand else ''
            print(f"  [{i+1}/{len(posts)}] pred={pred_key} ({confidence:.2f}){match_str}")

    with open(out_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
        w.writeheader()
        w.writerows(results)
    print(f"\nSaved: {out_path}")

    coded = [r for r in results if r['hand_activity'] in LABEL_KEYS]
    if coded:
        from sklearn.metrics import cohen_kappa_score, classification_report
        y_true = [r['hand_activity']       for r in coded]
        y_pred = [r['classifier_activity'] for r in coded]
        acc    = sum(a == b for a, b in zip(y_true, y_pred)) / len(coded)
        kappa  = cohen_kappa_score(y_true, y_pred)
        print(f"\nValidation (n={len(coded)}):")
        print(f"  Accuracy: {acc:.1%}")
        print(f"  Cohen's kappa: {kappa:.3f} ({interpret_kappa(kappa)})")
        print()
        print(classification_report(y_true, y_pred, labels=LABEL_KEYS, zero_division=0))

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else 'validate'
    if mode == 'validate':
        posts = load_validation()
        classify_posts(posts,
                       text_key_title='title', text_key_body='body',
                       out_path=VALIDATION_OUT,
                       hand_key='hand_activity')
    elif mode == 'full_corpus':
        with open(FULLCORPUS_IN, encoding='utf-8') as f:
            posts = list(csv.DictReader(f))
        classify_posts(posts,
                       text_key_title='title', text_key_body='body',
                       out_path=FULLCORPUS_OUT)
    else:
        print(f"Unknown mode: {mode}. Use validate or full_corpus.")
        sys.exit(1)
