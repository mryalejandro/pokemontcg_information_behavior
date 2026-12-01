"""
sample_2026extra.py
===================
Draws a stratified random sample of 2026 exchange posts for topic/orientation
classification, matching the ~891/year density used for 2020–2025.

Source: classifier_activity_2026extra.csv (output of activity_classifier_2026extra.py)
Output: topic_sample_2026extra.csv  — ready to feed into llm_topic_batch.py

Stratified by month so all 10 months (Jan–Oct) are represented proportionally.
Seed: 2026 (distinct from prior seeds 42, 43, 99).
"""

import csv
import random
import sqlite3
from collections import defaultdict

ACTIVITY_CSV = "/Users/mary-annealejandro/Downloads/classifier_activity_2026extra.csv"
OUTPUT_CSV   = "/Users/mary-annealejandro/Downloads/topic_sample_2026extra.csv"
DB_PATH      = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"

N_SAMPLE = 891   # matches 2020–2025 density
SEED     = 2026

random.seed(SEED)

# ── Load exchange post IDs from activity CSV, grouped by month ────────────────
pool_by_month = defaultdict(list)
with open(ACTIVITY_CSV, encoding='utf-8') as f:
    for row in csv.DictReader(f):
        if row['classifier_activity'] == 'exchange':
            pool_by_month[row['month']].append(row['post_id'])

total_exchange = sum(len(v) for v in pool_by_month.values())
print(f"Total 2026 exchange posts: {total_exchange:,}")
print(f"Target sample: {N_SAMPLE}")
print()

# ── Stratified sample proportional to month size ──────────────────────────────
sampled_ids = []
months_sorted = sorted(pool_by_month.keys())
# allocate proportionally, then top up to hit exactly N_SAMPLE
alloc = {}
for m in months_sorted:
    alloc[m] = max(1, round(N_SAMPLE * len(pool_by_month[m]) / total_exchange))

# adjust for rounding drift
diff = N_SAMPLE - sum(alloc.values())
if diff != 0:
    # add/remove from the largest month
    biggest = max(months_sorted, key=lambda m: len(pool_by_month[m]))
    alloc[biggest] += diff

print("Month allocation:")
for m in months_sorted:
    print(f"  {m}: pool={len(pool_by_month[m]):,}  sample={alloc[m]}")

for m in months_sorted:
    n = min(alloc[m], len(pool_by_month[m]))
    sampled_ids.extend(random.sample(pool_by_month[m], n))

print(f"\nSampled {len(sampled_ids):,} post IDs total")

# ── Fetch title + body from DB ────────────────────────────────────────────────
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

id_set = set(sampled_ids)
posts = {}

for table in ('posts', 'posts_extended'):
    placeholders = ','.join('?' * len(sampled_ids))
    cur.execute(f"""
        SELECT id, title, selftext
        FROM {table}
        WHERE id IN ({placeholders})
    """, sampled_ids)
    for r in cur.fetchall():
        posts[r['id']] = {
            'post_id': r['id'],
            'year':    '2026',
            'title':   (r['title'] or '').strip(),
            'body':    (r['selftext'] or '').strip()[:1500],
        }

conn.close()
print(f"Fetched {len(posts):,} posts from DB")

# ── Write output ──────────────────────────────────────────────────────────────
rows = [posts[pid] for pid in sampled_ids if pid in posts]
with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['post_id', 'year', 'title', 'body'])
    w.writeheader()
    w.writerows(rows)

print(f"Saved: {OUTPUT_CSV}  ({len(rows):,} rows)")
print(f"\nNext: update llm_topic_batch.py INPUT_CSV to {OUTPUT_CSV}")
print(f"      update OUTPUT_CSV to /Users/mary-annealejandro/Downloads/haiku_topic_results_2026extra.csv")
print(f"      update BATCH_ID_FILE to /Users/mary-annealejandro/Downloads/haiku_batch_id_2026extra.txt")
