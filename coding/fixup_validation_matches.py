"""
fixup_validation_matches.py
===========================
Normalises hand_topic in already-saved validation CSVs and recomputes match_topic.

The validation CSVs were saved with hand_topic in the format "1 - Deck Construction & Strategy"
but llm_top_topic uses the canonical key format "1_deck_strategy".
match_topic was therefore always 'no' even for correct classifications.

This script:
  1. Reads each CSV
  2. Normalises hand_topic to canonical key (e.g. "1_deck_strategy")
  3. Recomputes match_topic ('yes'/'no'/'')
  4. Overwrites the CSV in place

Usage:
    python3 fixup_validation_matches.py
"""

import csv
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from llm_topic_batch import TOPIC_KEYS  # noqa: E402

RESULTS_DIR = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results"

CSVS = [
    os.path.join(RESULTS_DIR, "gpt-oss-120b_topic_results_validation.csv"),
    os.path.join(RESULTS_DIR, "qwen3_8-flash_topic_results_validation.csv"),
]

FIELDNAMES = [
    'post_id', 'year', 'title',
    'hand_topic', 'llm_top_topic', 'llm_top_share', 'match_topic',
    'hand_orient', 'llm_orient', 'match_orient', 'low_conf',
] + TOPIC_KEYS


def normalise_hand_topic(raw: str) -> str:
    """
    "1 - Deck Construction & Strategy" → "1_deck_strategy"
    Already-normalised keys pass through unchanged.
    """
    if not raw or raw in ('m', 'no_topic'):
        return raw
    # already normalised (e.g. "1_deck_strategy")
    if '_' in raw and not ' ' in raw:
        return raw
    # format: "N - Some Label" or "N" alone
    num = raw.split('-')[0].strip().split('_')[0].strip()
    matched = next((k for k in TOPIC_KEYS if k.startswith(num + '_')), raw)
    return matched


def fix_csv(path: str) -> None:
    if not os.path.exists(path):
        print(f"SKIP (not found): {path}")
        return

    with open(path, encoding='utf-8') as f:
        rows = list(csv.DictReader(f))

    fixed = 0
    for row in rows:
        norm = normalise_hand_topic(row.get('hand_topic', ''))
        if norm != row.get('hand_topic', ''):
            row['hand_topic'] = norm
            fixed += 1

        # recompute match_topic
        hand  = row.get('hand_topic', '')
        top   = row.get('llm_top_topic', '')
        if hand and hand not in ('m', 'no_topic', ''):
            row['match_topic'] = 'yes' if hand == top else 'no'
        else:
            row['match_topic'] = ''

    # write back — keep only known fieldnames, in order
    out_fields = [f for f in FIELDNAMES if f in rows[0]] if rows else FIELDNAMES
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=out_fields, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)

    # summary
    coded   = [r for r in rows if r.get('hand_topic') and r['hand_topic'] not in ('m', 'no_topic', '')]
    matched = [r for r in coded if r.get('match_topic') == 'yes']
    print(f"\n{os.path.basename(path)}")
    print(f"  hand_topic normalised: {fixed} rows updated")
    print(f"  Topic accuracy: {len(matched)}/{len(coded)} = {100*len(matched)/len(coded):.1f}%")


if __name__ == "__main__":
    for csv_path in CSVS:
        fix_csv(csv_path)
    print("\nDone.")
