"""
extract_exchange_posts.py
=========================
Extracts exchange posts for LLM topic classification.

TWO MODES:

  validation  — extracts posts where hand_activity = exchange from your
                hand-coded validation_sample_A.xlsx. Used BEFORE the full
                corpus run to validate llm_topic_test.py against ground truth.

  full_corpus — extracts posts where llm_activity = exchange from the
                LLM activity results CSV. This is the real pipeline:
                LLM determines activity → LLM determines topic on those posts.

Usage:
  python3 extract_exchange_posts.py validation
  python3 extract_exchange_posts.py full_corpus
"""

import sys
import csv
import openpyxl

# ── Validation mode ───────────────────────────────────────────────────────────
VALIDATION_CSV  = "/Users/mary-annealejandro/Downloads/Coding_1113 - Validation Coding.csv"
VALIDATION_OUT  = "/Users/mary-annealejandro/Downloads/validation_exchange_posts.csv"

# ── Full corpus mode ──────────────────────────────────────────────────────────
# INPUT: classifier_activity_fullcorpus.csv (run activity_classifier.py full_corpus first)
FULLCORPUS_ACTIVITY_CSV = "/Users/mary-annealejandro/Downloads/classifier_activity_fullcorpus.csv"
FULLCORPUS_OUT          = "/Users/mary-annealejandro/Downloads/fullcorpus_exchange_posts.csv"
ACTIVITY_COL            = 'classifier_activity'  # column name in classifier output

FIELDNAMES = ['post_id', 'year', 'title', 'body']

def extract_validation():
    rows = []
    with open(VALIDATION_CSV, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if str(r.get('hand_activity', '') or '').strip().lower() == 'exchange':
                rows.append({
                    'post_id': r['post_id'],
                    'year':    r.get('year', ''),
                    'title':   r.get('title', '') or '',
                    'body':    r.get('body', '') or '',
                })

    with open(VALIDATION_OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDNAMES)
        w.writeheader()
        w.writerows(rows)

    print(f"Validation: extracted {len(rows)} exchange posts → {VALIDATION_OUT}")
    print("Note: based on YOUR hand_activity labels — ground truth for topic validation.")

def extract_full_corpus():
    rows = []
    with open(FULLCORPUS_ACTIVITY_CSV, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            if r.get(ACTIVITY_COL, '').strip().lower() == 'exchange':
                rows.append({
                    'post_id': r['post_id'],
                    'year':    r.get('year', ''),
                    'title':   r.get('title', ''),
                    'body':    r.get('body', '') or '',
                })

    with open(FULLCORPUS_OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDNAMES)
        w.writeheader()
        w.writerows(rows)

    print(f"Full corpus: extracted {len(rows)} exchange posts → {FULLCORPUS_OUT}")
    print("Note: based on LLM activity labels — real pipeline input for topic classification.")

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else 'validation'
    if mode == 'validation':
        extract_validation()
    elif mode == 'full_corpus':
        extract_full_corpus()
    else:
        print(f"Unknown mode: {mode}. Use 'validation' or 'full_corpus'.")
        sys.exit(1)
