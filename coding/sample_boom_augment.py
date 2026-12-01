"""
sample_boom_augment.py
======================
Draws additional posts for 2020–2025 to augment the existing 400/year sample.

Rationale: the 2020–2021 TCG market boom is externally documented; the post-boom
period (2022–2025) has the largest post volumes. Augmenting to ~866/year for
2020–2025 gives ±3.3pp CIs vs ±4.9pp for the quiet baseline (2016–2019).

Logic:
  - Load already-classified post IDs from the existing results CSV
  - For each year 2020–2025, sample EXTRA_PER_YEAR additional posts
    that are NOT already classified
  - Save to a new CSV ready for llm_topic_batch.py

Outputs:
  AUGMENT_CSV  — posts to classify (same format as topic_sample_400peryear.csv)
"""

import csv
import random

FULLCORPUS_CSV = "/Users/mary-annealejandro/Downloads/fullcorpus_exchange_posts.csv"
EXISTING_CSV   = "/Users/mary-annealejandro/Downloads/haiku_topic_results_stratified.csv"
AUGMENT_CSV    = "/Users/mary-annealejandro/Downloads/topic_augment_boom.csv"

BOOM_YEARS     = [2020, 2021, 2022, 2023, 2024, 2025]
EXTRA_PER_YEAR = 466   # ~$4 / $0.00143 per post / 6 years
SEED           = 99    # different seed from original (42) to ensure fresh draws

random.seed(SEED)

# ── load already-classified post IDs ─────────────────────────────────────────
done_ids = set()
with open(EXISTING_CSV) as f:
    for row in csv.DictReader(f):
        done_ids.add(row['post_id'])
print(f"Already classified: {len(done_ids):,} posts")

# ── pool available posts per boom year ───────────────────────────────────────
pool = {y: [] for y in BOOM_YEARS}
with open(FULLCORPUS_CSV) as f:
    for row in csv.DictReader(f):
        y = int(row['year'])
        if y in BOOM_YEARS and row['post_id'] not in done_ids:
            pool[y].append(row)

print("\nAvailable pool (excluding already classified):")
for y in BOOM_YEARS:
    print(f"  {y}: {len(pool[y]):,} available → sampling {EXTRA_PER_YEAR}")

# ── sample ────────────────────────────────────────────────────────────────────
sampled = []
for y in BOOM_YEARS:
    available = pool[y]
    n = min(EXTRA_PER_YEAR, len(available))
    drawn = random.sample(available, n)
    for row in drawn:
        sampled.append({
            'post_id': row['post_id'],
            'year':    row['year'],
            'title':   row['title'],
            'body':    row.get('body', ''),
        })
    print(f"  {y}: drew {n} posts")

# ── save ──────────────────────────────────────────────────────────────────────
with open(AUGMENT_CSV, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['post_id','year','title','body'])
    w.writeheader()
    w.writerows(sampled)

total = len(sampled)
est_cost = total * 0.00143
print(f"\nSaved {total:,} posts → {AUGMENT_CSV}")
print(f"Estimated cost: ${est_cost:.2f}")
print(f"\nNext step: update llm_topic_batch.py INPUT_CSV to {AUGMENT_CSV}")
print(f"and OUTPUT_CSV to a new file, then merge results with existing CSV.")
