"""
build_production_sample.py
==========================
Builds the stratified production input CSV for the Qwen topic classification run.

Source: fullcorpus_exchange_posts.csv — 268k exchange posts identified by the
        activity classifier (exchange/publish text classifier, not flair-based).

Sampling: stratified by year, n per year calculated using the finite population
correction (FPC) for 99% CI ± 5% margin of error on topic proportions.

Output: production_sample_NNNN.csv (N = total sample size) with columns:
  post_id, year, title, body, hand_topic

Feed into llm_topic_together.py via --input flag:
  TOGETHER_API_KEY=... python3 llm_topic_together.py --model qwen \\
      --input data/results/production_sample_5947.csv

Usage:
    python3 build_production_sample.py
    python3 build_production_sample.py --seed 42 --margin 0.05 --conf 0.99
"""

import argparse
import csv
import math
import os
import random
import sqlite3
from collections import defaultdict

# ── paths ──────────────────────────────────────────────────────────────────────
# Full merged corpus: 740,039 posts, 292,024 exchange (38.9%) across 2016–2026
EXCHANGE_CSV = "/Users/mary-annealejandro/Downloads/classifier_activity_merged.csv"
DB_PATH      = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
OUT_DIR      = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results"

YEARS_INCLUDE = set(range(2016, 2027))   # 2016–2026 inclusive


def sample_size_fpc(N: int, z: float, p: float, e: float) -> int:
    """
    Cochran (1977) formula with finite population correction.
    n = z² p(1-p) / e²,  then adjusted for N.
    """
    n_inf = z ** 2 * p * (1 - p) / e ** 2
    n_adj = math.ceil(n_inf / (1 + (n_inf - 1) / N))
    return min(n_adj, N)   # never sample more than population


def fetch_bodies(con: sqlite3.Connection, post_ids: list[str]) -> dict[str, tuple[str, str]]:
    """Return {post_id: (title, selftext)} from posts then posts_extended."""
    result: dict[str, tuple[str, str]] = {}
    batch_size = 500
    for table in ("posts", "posts_extended"):
        for i in range(0, len(post_ids), batch_size):
            batch = post_ids[i : i + batch_size]
            placeholders = ",".join(["?"] * len(batch))
            rows = con.execute(
                f"SELECT id, title, selftext FROM {table} WHERE id IN ({placeholders})",
                batch,
            ).fetchall()
            for pid, title, body in rows:
                if pid not in result:          # posts table takes priority
                    result[pid] = (title or "", body or "")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Build stratified production sample CSV")
    parser.add_argument("--seed",         type=int,   default=42,   help="Random seed (default 42)")
    parser.add_argument("--margin",       type=float, default=0.05, help="Margin of error (default 0.05 = ±5%%)")
    parser.add_argument("--conf",         type=float, default=0.99, help="Confidence level (default 0.99)")
    parser.add_argument("--exchange-csv", type=str,   default=None, help="Override exchange CSV path")
    args = parser.parse_args()

    # z-score lookup (approximate; covers 90/95/99)
    z_map = {0.90: 1.645, 0.95: 1.960, 0.99: 2.576}
    z = z_map.get(args.conf, 2.576)
    e = args.margin
    p = 0.5   # maximum variance assumption

    rng = random.Random(args.seed)
    exchange_csv = args.exchange_csv or EXCHANGE_CSV

    # ── 1. Load exchange post IDs per year ─────────────────────────────────────
    per_year: dict[int, list[str]] = defaultdict(list)
    with open(exchange_csv, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("classifier_activity", "") != "exchange":
                continue
            yr = int(row.get("year", 0) or 0)
            if yr in YEARS_INCLUDE:
                per_year[yr].append(row["post_id"])

    print(f"Exchange posts loaded (2016–2025):")
    print(f"  {'Year':<6}  {'N_pop':>7}  {'n_sample':>8}  {'CI_half':>8}")
    print(f"  {'-'*6}  {'-'*7}  {'-'*8}  {'-'*8}")

    sampled_ids: list[tuple[str, int]] = []   # (post_id, year)
    year_plan: dict[int, int] = {}

    for yr in sorted(per_year.keys()):
        pool = per_year[yr]
        N    = len(pool)
        n    = sample_size_fpc(N, z, p, e)
        ci   = z * math.sqrt(p * (1 - p) / n) * math.sqrt(1 - n / N) * 100
        year_plan[yr] = n
        chosen = rng.sample(pool, n)
        for pid in chosen:
            sampled_ids.append((pid, yr))
        print(f"  {yr}  {N:>7,}  {n:>8,}  ±{ci:>5.1f}%")

    total_n = len(sampled_ids)
    print(f"\n  Total sample: {total_n:,} posts")

    # ── 2. Fetch title + body from DB ──────────────────────────────────────────
    print(f"\nFetching post text from DB...")
    con     = sqlite3.connect(DB_PATH)
    all_ids = [pid for pid, _ in sampled_ids]
    bodies  = fetch_bodies(con, all_ids)
    con.close()

    found = sum(1 for pid in all_ids if pid in bodies)
    print(f"  Found {found:,}/{total_n:,} in DB")

    if found < total_n:
        missing = [pid for pid in all_ids if pid not in bodies]
        print(f"  Missing {len(missing)} post IDs (will have empty title/body)")

    # ── 3. Write output CSV ────────────────────────────────────────────────────
    out_path = os.path.join(OUT_DIR, f"production_sample_{total_n}.csv")
    year_lookup = {pid: yr for pid, yr in sampled_ids}

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["post_id", "year", "title", "body", "hand_topic"])
        w.writeheader()
        for pid in all_ids:
            title, body = bodies.get(pid, ("", ""))
            w.writerow({
                "post_id":    pid,
                "year":       year_lookup[pid],
                "title":      title,
                "body":       body,
                "hand_topic": "",
            })

    print(f"\nOutput: {out_path}")
    print(f"Ready to classify — run:")
    print(f"  TOGETHER_API_KEY=... python3 coding/llm_topic_together.py \\")
    print(f"      --model qwen --input {out_path}")


if __name__ == "__main__":
    main()
