"""
rq3_topic_regressions.py
========================
Supplementary RQ3 analysis:
  1. Blur zone 95% CIs per period + chi-square (period × blur in/out)
  2. Logistic regressions for Card Grading, Card Value, Reseller & Scalper
     Outcome: topic share >= 0.3 (binary)
     Models: (a) year centred, (b) period (quiet = reference)
"""

import csv
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import chi2_contingency

INPUT_CSV = "data/results/qwen3_8-flash_production_sample_6601_results.csv"
THRESHOLD = 0.30

PERIOD_MAP = {
    2016: "quiet", 2017: "quiet", 2018: "quiet", 2019: "quiet",
    2020: "boom1", 2021: "boom1",
    2022: "plateau", 2023: "plateau", 2024: "plateau",
    2025: "boom2",
    # 2026 excluded — partial year
}
PERIOD_ORDER = ["quiet", "boom1", "plateau", "boom2"]
YEAR_MIN = 2016

# ── load data ─────────────────────────────────────────────────────────────────
rows = []
with open(INPUT_CSV) as f:
    for row in csv.DictReader(f):
        year = int(row["year"])
        if year not in PERIOD_MAP:
            continue
        rows.append({
            "year":        year,
            "year_c":      year - YEAR_MIN,
            "period":      PERIOD_MAP[year],
            "market":      float(row.get("4_card_value", 0)) +
                           float(row.get("5_card_grading", 0)) +
                           float(row.get("6_card_authenticity", 0)) +
                           float(row.get("7_investment_advice", 0)) +
                           float(row.get("8_platform_marketplace", 0)) +
                           float(row.get("9_market_conditions", 0)) +
                           float(row.get("10_reseller_scalper", 0)),
            "collecting":  float(row.get("3_card_set_knowledge", 0)) +
                           float(row.get("11_card_physical_care", 0)) +
                           float(row.get("12_card_aesthetics", 0)) +
                           float(row.get("13_collecting_practice", 0)),
            "grading":     float(row.get("5_card_grading", 0)),
            "card_value":  float(row.get("4_card_value", 0)),
            "reseller":    float(row.get("10_reseller_scalper", 0)),
        })

df = pd.DataFrame(rows)
df["blur"]     = ((df["market"] > 0.30) & (df["collecting"] > 0.30)).astype(int)
df["grading_b"]    = (df["grading"]    >= THRESHOLD).astype(int)
df["card_value_b"] = (df["card_value"] >= THRESHOLD).astype(int)
df["reseller_b"]   = (df["reseller"]   >= THRESHOLD).astype(int)

# period dummies (quiet = reference)
for p in ["boom1", "plateau", "boom2"]:
    df[f"{p}_d"] = (df["period"] == p).astype(int)


# ── helper: logistic regression ───────────────────────────────────────────────
def run_logit(df, outcome, predictors, label):
    X = sm.add_constant(df[predictors])
    y = df[outcome]
    model = sm.Logit(y, X).fit(disp=0)
    print(f"\n--- {label} ---")
    print(f"n={len(y)}, positives={y.sum()} ({y.mean():.1%})")
    for var in predictors:
        coef = model.params[var]
        ci_lo, ci_hi = model.conf_int().loc[var]
        p = model.pvalues[var]
        OR = np.exp(coef)
        OR_lo = np.exp(ci_lo)
        OR_hi = np.exp(ci_hi)
        sig = "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""
        print(f"  {var:<14}: OR={OR:.3f} (95% CI {OR_lo:.3f}–{OR_hi:.3f}), p={p:.4f} {sig}")
    return model


# ── 1. BLUR ZONE CIs per period ───────────────────────────────────────────────
print("=" * 70)
print("1. BLUR ZONE — 95% BOOTSTRAP CIs PER PERIOD")
print("=" * 70)
print(f"\nOutcome: market_share > 0.30 AND collecting_share > 0.30")
print(f"{'Period':<12} {'n':>6} {'% blur':>8} {'95% CI':>18}")
print("-" * 48)

rng = np.random.default_rng(42)
period_blur = {}
for p in PERIOD_ORDER:
    sub = df[df["period"] == p]["blur"].values
    n   = len(sub)
    obs = sub.mean()
    # bootstrap
    boots = rng.choice(sub, size=(2000, n), replace=True).mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    period_blur[p] = (n, obs, lo, hi)
    print(f"  {p:<10} {n:>6} {obs:>7.1%}   [{lo:.1%}–{hi:.1%}]")

# chi-square: period × blur in/out
print("\nChi-square: period × blur zone membership")
ct = pd.crosstab(df["period"], df["blur"])
ct = ct.reindex(PERIOD_ORDER)
print(ct.to_string())
chi2, p_val, dof, _ = chi2_contingency(ct)
n_chi = ct.values.sum()
cramers_v = np.sqrt(chi2 / (n_chi * (min(ct.shape) - 1)))
print(f"\nchi2({dof}) = {chi2:.2f}, p = {p_val:.4e}, Cramér's V = {cramers_v:.3f}, n = {n_chi}")


# ── 2. TOPIC REGRESSIONS ──────────────────────────────────────────────────────
print("\n" + "=" * 70)
print(f"2. TOPIC LOGISTIC REGRESSIONS (outcome: share >= {THRESHOLD})")
print("=" * 70)

for topic_b, label in [
    ("grading_b",    "Card Grading"),
    ("card_value_b", "Card Value"),
    ("reseller_b",   "Reseller & Scalper"),
]:
    print(f"\n{'━'*70}")
    print(f"TOPIC: {label}")
    print(f"{'━'*70}")
    run_logit(df, topic_b, ["year_c"],                   f"{label} ~ year_centred")
    run_logit(df, topic_b, ["boom1_d","plateau_d","boom2_d"], f"{label} ~ period (quiet=ref)")
