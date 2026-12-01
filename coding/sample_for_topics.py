"""
sample_for_topics.py
====================
Draws a stratified sample from fullcorpus_exchange_posts.csv for topic
and orientation classification. Stratified by year, N per year.

Why stratified by year:
  RQ3 requires yearly trends. Equal representation per year ensures each
  year contributes equally to trend analysis regardless of corpus volume.
  (High-volume years like 2021-2024 would otherwise dominate.)

Default: 500 per year × 11 years = 5,500 posts (~$2 LLM cost if needed)

Usage:
  python3 sample_for_topics.py          # 500/year default
  python3 sample_for_topics.py 1000     # 1000/year
"""

import csv
import random
import sys
from collections import defaultdict

INPUT   = "/Users/mary-annealejandro/Downloads/fullcorpus_exchange_posts.csv"
OUTPUT  = "/Users/mary-annealejandro/Downloads/topic_sample_stratified.csv"
SEED    = 42
N_YEAR  = int(sys.argv[1]) if len(sys.argv) > 1 else 500

random.seed(SEED)

by_year = defaultdict(list)
with open(INPUT, encoding='utf-8') as f:
    for r in csv.DictReader(f):
        yr = r.get('year', '')
        if yr:
            by_year[yr].append(r)

sample = []
for yr in sorted(by_year.keys()):
    pool  = by_year[yr]
    n     = min(N_YEAR, len(pool))
    drawn = random.sample(pool, n)
    sample.extend(drawn)
    print(f"  {yr}: drew {n} from {len(pool)} available")

print(f"\nTotal sample: {len(sample)} posts")

with open(OUTPUT, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['post_id','year','title','body'])
    w.writeheader()
    w.writerows(sample)

print(f"Saved: {OUTPUT}")
