"""
bootstrap_topic_cis.py
======================
Bootstrap confidence intervals on topic proportions per year.

What it does:
  - For each year, takes all classified posts
  - Resamples them 1,000 times with replacement (bootstrap)
  - Each resample: compute mean share of each topic across posts
  - 95% CI = 2.5th to 97.5th percentile across the 1,000 resamples
  - Saves: year × topic table with mean + CI
  - Prints: a summary showing how stable each topic's proportion is

Why: shows that findings aren't a quirk of which specific posts were sampled.
If CIs are narrow and don't overlap much across years, the trends are real.

Outputs:
  BOOTSTRAP_CSV  — year × topic with mean, ci_lo, ci_hi
"""

import csv
import numpy as np
import pandas as pd

# ── inputs ────────────────────────────────────────────────────────────────────
PRIMARY_CSV   = "/Users/mary-annealejandro/Downloads/haiku_topic_results_stratified.csv"
AUGMENT_CSV   = "/Users/mary-annealejandro/Downloads/haiku_topic_results_augment.csv"
BOOTSTRAP_CSV = "/Users/mary-annealejandro/Downloads/bootstrap_topic_cis.csv"

N_BOOT = 1000
SEED   = 42

TOPIC_KEYS = [
    "1_deck_strategy", "2_game_rules", "3_card_set_knowledge",
    "4_card_value", "5_card_grading", "6_card_authenticity",
    "7_purchase_worth", "8_platform_marketplace", "9_market_dynamics",
    "10_reseller_scalper", "11_card_physical_care", "12_card_art",
    "13_collecting_practice"
]

TOPIC_LABELS = {
    "1_deck_strategy":          "Deck Strategy",
    "2_game_rules":             "Game Rules",
    "3_card_set_knowledge":     "Card & Set Knowledge",
    "4_card_value":             "Card Value",
    "5_card_grading":           "Card Grading",
    "6_card_authenticity":      "Card Authenticity",
    "7_purchase_worth":         "Purchase & Worth",
    "8_platform_marketplace":   "Platform & Marketplace",
    "9_market_dynamics":        "Market Dynamics",
    "10_reseller_scalper":      "Reseller & Scalper",
    "11_card_physical_care":    "Card Physical Care",
    "12_card_art":              "Card Art",
    "13_collecting_practice":   "Collecting Practice",
}

# ── load & merge ──────────────────────────────────────────────────────────────
rows = []
seen = set()

for path in [PRIMARY_CSV, AUGMENT_CSV]:
    try:
        with open(path, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                pid = row['post_id']
                if pid in seen:
                    continue   # deduplicate (augment posts are fresh draws, but be safe)
                seen.add(pid)
                try:
                    year = int(row['year'])
                    rows.append({
                        'post_id': pid,
                        'year':    year,
                        **{k: float(row.get(k, 0) or 0) for k in TOPIC_KEYS}
                    })
                except (ValueError, KeyError):
                    continue
    except FileNotFoundError:
        print(f"Warning: {path} not found, skipping.")

df = pd.DataFrame(rows)
print(f"Loaded {len(df):,} posts across {df['year'].nunique()} years")
print(f"Years: {sorted(df['year'].unique())}")
print()

# ── bootstrap per year ────────────────────────────────────────────────────────
rng = np.random.default_rng(SEED)

results = []
for year in sorted(df['year'].unique()):
    sub = df[df['year'] == year][TOPIC_KEYS].values
    n   = len(sub)

    # 1,000 resamples: each is mean topic share across n posts
    boot_means = np.zeros((N_BOOT, len(TOPIC_KEYS)))
    for i in range(N_BOOT):
        idx = rng.integers(0, n, size=n)
        boot_means[i] = sub[idx].mean(axis=0)

    obs_mean = sub.mean(axis=0)
    ci_lo    = np.percentile(boot_means, 2.5,  axis=0)
    ci_hi    = np.percentile(boot_means, 97.5, axis=0)

    for j, topic in enumerate(TOPIC_KEYS):
        results.append({
            'year':    year,
            'topic':   topic,
            'label':   TOPIC_LABELS[topic],
            'n':       n,
            'mean':    round(obs_mean[j], 4),
            'ci_lo':   round(ci_lo[j], 4),
            'ci_hi':   round(ci_hi[j], 4),
            'ci_width': round(ci_hi[j] - ci_lo[j], 4),
        })

# ── save ──────────────────────────────────────────────────────────────────────
out_df = pd.DataFrame(results)
out_df.to_csv(BOOTSTRAP_CSV, index=False)
print(f"Saved → {BOOTSTRAP_CSV}")
print()

# ── print summary: mean share ± CI for key topics across years ────────────────
KEY_TOPICS = [
    "4_card_value", "5_card_grading", "10_reseller_scalper",
    "1_deck_strategy", "13_collecting_practice"
]

for topic in KEY_TOPICS:
    sub = out_df[out_df['topic'] == topic].sort_values('year')
    label = TOPIC_LABELS[topic]
    print(f"{'─'*60}")
    print(f"{label}")
    print(f"  {'Year':>6}  {'n':>5}  {'Mean':>7}  {'95% CI':>18}")
    for _, row in sub.iterrows():
        print(f"  {int(row['year']):>6}  {int(row['n']):>5}  "
              f"{row['mean']:>6.1%}  "
              f"[{row['ci_lo']:.1%} – {row['ci_hi']:.1%}]")
print()

# ── stability check: how wide are the CIs on average? ────────────────────────
print("=" * 60)
print("Average CI width per topic (narrower = more stable)")
print("=" * 60)
avg_width = out_df.groupby('label')['ci_width'].mean().sort_values()
for label, w in avg_width.items():
    bar = "█" * int(w * 500)
    print(f"  {label:<30} ±{w/2:.1%}  {bar}")
