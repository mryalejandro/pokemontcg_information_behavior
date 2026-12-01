"""
merge_2026extra.py
==================
Merges the 2026 extra results into the existing combined files.

Inputs (read-only — originals never modified):
  classifier_activity_fullcorpus.csv   (2016–April 2026)
  classifier_activity_2026extra.csv    (all 2026, Jan–Oct)
  haiku_topic_results_combined.csv     (2016–2025 topic sample)
  haiku_topic_results_2026extra.csv    (2026 topic sample)

Outputs (new files):
  classifier_activity_merged.csv       — activity labels for 2016–2026
  haiku_topic_results_merged.csv       — topic/orientation for 2016–2026

Logic:
  - Activity: take fullcorpus as base, add 2026extra rows that are NOT
    already in fullcorpus (i.e. May–Oct 2026 and any Jan–Apr not covered).
    Dedup on post_id.
  - Topic: append 2026extra rows to combined. Dedup on post_id.
"""

import csv
from collections import OrderedDict

ACTIVITY_FULLCORPUS = "/Users/mary-annealejandro/Downloads/classifier_activity_fullcorpus.csv"
ACTIVITY_2026EXTRA  = "/Users/mary-annealejandro/Downloads/classifier_activity_2026extra.csv"
ACTIVITY_MERGED     = "/Users/mary-annealejandro/Downloads/classifier_activity_merged.csv"

TOPIC_COMBINED      = "/Users/mary-annealejandro/Downloads/haiku_topic_results_combined.csv"
TOPIC_2026EXTRA     = "/Users/mary-annealejandro/Downloads/haiku_topic_results_2026extra.csv"
TOPIC_MERGED        = "/Users/mary-annealejandro/Downloads/haiku_topic_results_merged.csv"


def load_csv(path):
    with open(path, encoding='utf-8') as f:
        return list(csv.DictReader(f))


def merge_activity():
    base  = load_csv(ACTIVITY_FULLCORPUS)
    extra = load_csv(ACTIVITY_2026EXTRA)

    # index base by post_id
    seen = {r['post_id'] for r in base}

    # extra has a 'month' column not in base — keep only matching columns
    base_fields = list(base[0].keys())
    added = 0
    for r in extra:
        if r['post_id'] not in seen:
            # map to base fieldnames (drop 'month' if not in base)
            row = {k: r.get(k, '') for k in base_fields}
            base.append(row)
            seen.add(r['post_id'])
            added += 1

    with open(ACTIVITY_MERGED, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=base_fields)
        w.writeheader()
        w.writerows(base)

    from collections import Counter
    years = Counter(r['year'] for r in base)
    print(f"Activity merged: {len(base):,} rows ({added} new from 2026extra)")
    print(f"  Saved → {ACTIVITY_MERGED}")
    print("  By year:", {y: years[y] for y in sorted(years)})


def merge_topics():
    base  = load_csv(TOPIC_COMBINED)
    extra = load_csv(TOPIC_2026EXTRA)

    base_fields = list(base[0].keys())
    seen  = {r['post_id'] for r in base}
    added = 0

    for r in extra:
        if r['post_id'] not in seen:
            row = {k: r.get(k, '') for k in base_fields}
            base.append(row)
            seen.add(r['post_id'])
            added += 1

    with open(TOPIC_MERGED, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=base_fields)
        w.writeheader()
        w.writerows(base)

    from collections import Counter
    years = Counter(r['year'] for r in base)
    print(f"\nTopic merged: {len(base):,} rows ({added} new from 2026extra)")
    print(f"  Saved → {TOPIC_MERGED}")
    print("  By year:", {y: years[y] for y in sorted(years)})


if __name__ == "__main__":
    import os
    missing = [p for p in [ACTIVITY_FULLCORPUS, ACTIVITY_2026EXTRA,
                            TOPIC_COMBINED, TOPIC_2026EXTRA]
               if not os.path.exists(p)]
    if missing:
        print("Missing input files — run the classifiers first:")
        for p in missing:
            print(f"  {p}")
    else:
        merge_activity()
        merge_topics()
        print("\nDone. Use *_merged.csv files for analysis.")
        print("Originals untouched.")
