"""
build_validation_sample_svm.py
==============================
Draws a stratified validation sample from the SVM extended production sample
(production_sample_6564_svm.csv) for hand-coding and κ computation.

Sample size: 363 posts (95% CI ±5%, FPC-adjusted for N=6,564)
Stratified by year to ensure temporal coverage.

Output: data/validation/validation_sample_svm_363.csv
Columns: post_id, year, title, body, hand_topic, hand_orientation

Usage:
    python3 coding/build_validation_sample_svm.py
"""

import csv
import math
import os
import random
from collections import defaultdict

PRODUCTION_CSV = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/production_sample_6564_svm.csv"
OUT_DIR        = "/Volumes/Mary's Passport/thesis_pokemontcg/data/validation"
SEED           = 99   # different from production seed (42)
TARGET_N       = 363  # 95% CI ±5%, FPC-adjusted for N=6564


def sample_size_fpc(N: int, z: float, p: float, e: float) -> int:
    n_inf = z ** 2 * p * (1 - p) / e ** 2
    n_adj = math.ceil(n_inf / (1 + (n_inf - 1) / N))
    return min(n_adj, N)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)

    # ── 1. Load production sample ──────────────────────────────────────────────
    rows_by_year: dict[int, list[dict]] = defaultdict(list)
    all_rows: list[dict] = []

    with open(PRODUCTION_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            yr = int(row.get("year", 0) or 0)
            rows_by_year[yr].append(row)
            all_rows.append(row)

    N_total = len(all_rows)
    print(f"Production sample loaded: {N_total:,} posts")

    # ── 2. Stratified sample proportional to year size ─────────────────────────
    rng = random.Random(SEED)

    # Proportional allocation: n_yr = TARGET_N * (N_yr / N_total), min 1 per year
    sampled: list[dict] = []
    year_alloc: dict[int, int] = {}

    for yr in sorted(rows_by_year.keys()):
        pool = rows_by_year[yr]
        n_yr = max(1, round(TARGET_N * len(pool) / N_total))
        n_yr = min(n_yr, len(pool))
        year_alloc[yr] = n_yr
        sampled.extend(rng.sample(pool, n_yr))

    # Trim or top-up to exactly TARGET_N
    rng.shuffle(sampled)
    sampled = sampled[:TARGET_N]

    print(f"\nYear breakdown:")
    print(f"  {'Year':<6}  {'Pool':>6}  {'Sampled':>8}")
    print(f"  {'-'*6}  {'-'*6}  {'-'*8}")
    counts = defaultdict(int)
    for row in sampled:
        counts[int(row["year"])] += 1
    for yr in sorted(counts):
        print(f"  {yr}  {len(rows_by_year[yr]):>6,}  {counts[yr]:>8,}")
    print(f"\n  Total: {len(sampled):,} posts")

    # ── 3. Write output ────────────────────────────────────────────────────────
    out_path = os.path.join(OUT_DIR, f"validation_sample_svm_{len(sampled)}.csv")
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["post_id", "year", "title", "body",
                                          "hand_topic", "hand_orientation"])
        w.writeheader()
        for row in sampled:
            w.writerow({
                "post_id":          row["post_id"],
                "year":             row["year"],
                "title":            row["title"],
                "body":             row["body"],
                "hand_topic":       "",
                "hand_orientation": "",
            })

    print(f"\nOutput: {out_path}")
    print(f"\nNext steps:")
    print(f"  1. Hand-code hand_topic and hand_orientation columns")
    print(f"  2. Once Qwen run finishes, merge with results CSV on post_id")
    print(f"  3. Run compute_kappa.py to get κ at topic and orientation levels")


if __name__ == "__main__":
    main()
