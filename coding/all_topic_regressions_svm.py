"""
all_topic_regressions_svm.py
============================
Logistic regressions for all 13 topics and all three orientations.
Uses hard-label llm_top_topic from the SVM production run.

Outcomes:
  Per topic : 1 if llm_top_topic == that topic key, else 0
  Per orient: 1 if topic maps to that orientation, else 0

Models:
  A  Year centred on 2016 (continuous)
  B  Period (quiet 2016-2019 = reference; boom1, plateau, boom2)

2026 (partial year Jan-Nov 1) is included in boom2, consistent with registry.
Rows with no orientation mapping are excluded.

Usage:
  python3 coding/all_topic_regressions_svm.py
"""

import csv
import sys
import numpy as np
import pandas as pd
import statsmodels.api as sm

INPUT_CSV = "data/results/qwen3_8-flash_production_sample_6564_svm_results.csv"
YEAR_MIN  = 2016

PERIOD_MAP = {
    2016: "quiet", 2017: "quiet", 2018: "quiet", 2019: "quiet",
    2020: "boom1", 2021: "boom1",
    2022: "plateau", 2023: "plateau", 2024: "plateau",
    2025: "boom2", 2026: "boom2",
}
PERIOD_ORDER = ["boom1", "plateau", "boom2"]   # quiet is reference

TOPIC_KEYS = [
    "1_deck_strategy",
    "2_game_rules",
    "3_card_set_knowledge",
    "4_card_value",
    "5_card_grading",
    "6_card_authenticity",
    "7_investment_advice",
    "8_platform_marketplace",
    "9_market_conditions",
    "10_reseller_scalper",
    "11_card_physical_care",
    "12_card_aesthetics",
    "13_collecting_practice",
]

TOPIC_LABELS = {
    "1_deck_strategy":       "Deck Construction & Strategy",
    "2_game_rules":          "Game Rules & Getting Started",
    "3_card_set_knowledge":  "Card & Set Knowledge",
    "4_card_value":          "Card Value",
    "5_card_grading":        "Card Grading",
    "6_card_authenticity":   "Card Authenticity",
    "7_investment_advice":   "Investment Advice",
    "8_platform_marketplace":"Platform & Marketplace",
    "9_market_conditions":   "Market Conditions",
    "10_reseller_scalper":   "Reseller & Scalper",
    "11_card_physical_care": "Card Physical Care",
    "12_card_aesthetics":    "Card Aesthetics",
    "13_collecting_practice":"Collecting Practice",
}

# Topics 1-2 = gameplay; 3,11,12,13 = collecting; 4-10 = market
# (topic 6 card_authenticity is market — matches registry §3.3)
ORIENT_MAP = {
    "1_deck_strategy":       "gameplay",
    "2_game_rules":          "gameplay",
    "3_card_set_knowledge":  "collecting",
    "4_card_value":          "market",
    "5_card_grading":        "market",
    "6_card_authenticity":   "market",
    "7_investment_advice":   "market",
    "8_platform_marketplace":"market",
    "9_market_conditions":   "market",
    "10_reseller_scalper":   "market",
    "11_card_physical_care": "collecting",
    "12_card_aesthetics":    "collecting",
    "13_collecting_practice":"collecting",
}


# ── load data ──────────────────────────────────────────────────────────────────

rows = []
with open(INPUT_CSV, encoding="utf-8") as f:
    for r in csv.DictReader(f):
        year = int(r["year"])
        top  = r["llm_top_topic"].strip()
        if year not in PERIOD_MAP:
            continue
        if top not in ORIENT_MAP:
            continue
        rows.append({
            "year":    year,
            "year_c":  year - YEAR_MIN,
            "period":  PERIOD_MAP[year],
            "topic":   top,
            "orient":  ORIENT_MAP[top],
        })

df = pd.DataFrame(rows)
print(f"Loaded {len(df)} posts (2016-2026, orientation-mapped)")
print(f"Year range: {df['year'].min()}-{df['year'].max()}")
print()

# period dummies (quiet = reference)
for p in PERIOD_ORDER:
    df[f"d_{p}"] = (df["period"] == p).astype(int)


# ── regression helper ──────────────────────────────────────────────────────────

def run_logit(outcome_series, predictors, label):
    """
    Run logistic regression. Returns a dict with OR, CI, p per predictor.
    Returns None on convergence failure or complete separation.
    """
    X = sm.add_constant(df[predictors])
    y = outcome_series
    n_pos = int(y.sum())
    n     = len(y)
    if n_pos == 0:
        print(f"  [SKIP] {label} — no positive cases")
        return None
    try:
        model = sm.Logit(y, X).fit(disp=0, maxiter=200)
    except Exception as exc:
        print(f"  [FAIL] {label} — {exc}")
        return None

    if not model.mle_retvals.get("converged", True):
        print(f"  [WARN] {label} — did not converge (n={n}, pos={n_pos})")

    result = {"n": n, "n_pos": n_pos}
    for var in predictors:
        coef    = model.params[var]
        ci      = model.conf_int().loc[var]
        p       = model.pvalues[var]
        result[var] = {
            "OR":    round(float(np.exp(coef)),    3),
            "CI_lo": round(float(np.exp(ci[0])),   3),
            "CI_hi": round(float(np.exp(ci[1])),   3),
            "p":     float(p),
        }
    return result


def sig_star(p):
    if p < 0.001: return "***"
    if p < 0.01:  return "**"
    if p < 0.05:  return "*"
    return "ns"


def print_logit(label, result, predictors):
    if result is None:
        return
    print(f"  n={result['n']}, positives={result['n_pos']} ({result['n_pos']/result['n']:.1%})")
    for var in predictors:
        r = result[var]
        print(f"    {var:<18}: OR={r['OR']:.3f}  95%CI [{r['CI_lo']:.3f}-{r['CI_hi']:.3f}]  "
              f"p={r['p']:.4f} {sig_star(r['p'])}")


# ── run all regressions ────────────────────────────────────────────────────────

print("=" * 72)
print("TOPIC-LEVEL REGRESSIONS  (outcome: llm_top_topic == topic)")
print("=" * 72)

topic_results = {}
for key in TOPIC_KEYS:
    label = TOPIC_LABELS[key]
    df[f"is_{key}"] = (df["topic"] == key).astype(int)
    outcome = df[f"is_{key}"]

    print(f"\n{'━'*72}")
    print(f"TOPIC {key}  —  {label}")
    print(f"{'━'*72}")

    r_year   = run_logit(outcome, ["year_c"],                     f"{label} ~ year_c")
    r_period = run_logit(outcome, ["d_boom1","d_plateau","d_boom2"], f"{label} ~ period")

    print(f"  Model A — year centred on {YEAR_MIN}")
    print_logit(label, r_year, ["year_c"])
    print(f"  Model B — period (quiet = reference)")
    print_logit(label, r_period, ["d_boom1","d_plateau","d_boom2"])

    topic_results[key] = {"year": r_year, "period": r_period}


print()
print("=" * 72)
print("ORIENTATION REGRESSIONS  (outcome: orient == X)")
print("=" * 72)

orient_results = {}
for orient in ["market", "collecting", "gameplay"]:
    df[f"is_{orient}"] = (df["orient"] == orient).astype(int)
    outcome = df[f"is_{orient}"]

    print(f"\n{'━'*72}")
    print(f"ORIENTATION: {orient.upper()}")
    print(f"{'━'*72}")

    r_year   = run_logit(outcome, ["year_c"],                     f"{orient} ~ year_c")
    r_period = run_logit(outcome, ["d_boom1","d_plateau","d_boom2"], f"{orient} ~ period")

    print(f"  Model A — year centred on {YEAR_MIN}")
    print_logit(orient, r_year, ["year_c"])
    print(f"  Model B — period (quiet = reference)")
    print_logit(orient, r_period, ["d_boom1","d_plateau","d_boom2"])

    orient_results[orient] = {"year": r_year, "period": r_period}


# ── summary table ──────────────────────────────────────────────────────────────

print()
print("=" * 72)
print("SUMMARY TABLE — Year model (Model A) for all topics")
print("=" * 72)
print(f"{'Topic':<40} {'OR':>7}  {'95% CI':>18}  {'p':>8}  {'sig'}")
print("-" * 72)
for key in TOPIC_KEYS:
    r = topic_results[key].get("year")
    if r is None:
        print(f"  {TOPIC_LABELS[key]:<38}  —")
        continue
    rv = r["year_c"]
    print(f"  {TOPIC_LABELS[key]:<38}  {rv['OR']:>7.3f}  "
          f"[{rv['CI_lo']:.3f}-{rv['CI_hi']:.3f}]  {rv['p']:>8.4f}  {sig_star(rv['p'])}")

print()
print("=" * 72)
print("SUMMARY TABLE — Year model (Model A) for orientations")
print("=" * 72)
for orient in ["market", "collecting", "gameplay"]:
    r = orient_results[orient].get("year")
    if r is None:
        print(f"  {orient.upper():<38}  —")
        continue
    rv = r["year_c"]
    print(f"  {orient.upper():<38}  {rv['OR']:>7.3f}  "
          f"[{rv['CI_lo']:.3f}-{rv['CI_hi']:.3f}]  {rv['p']:>8.4f}  {sig_star(rv['p'])}")

print()
print("DONE.")
