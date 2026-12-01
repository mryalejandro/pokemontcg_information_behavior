"""
rq3_analysis.py
===============
RQ3 — Which themes are growing? Is market orientation increasing over time?

Inputs:  haiku_topic_results_stratified.csv
Outputs: rq3_market_by_year.csv
         rq3_theme_by_year.csv
         rq3_trend_chart.png
         rq3_regression_results.txt

Method:
  - Per post: sum topic shares within each theme → theme shares (sum to 1.0)
  - Market orientation binary: market_share > 0.5 → 1, else 0
  - Logistic regression: market_binary ~ year (continuous)
  - Also: theme shares by year (line chart, all three themes)
"""

import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import defaultdict
import statistics

INPUT_CSV        = "data/results/qwen3_8-flash_production_sample_6601_results.csv"
OUT_MARKET_YEAR  = "data/results/rq3_market_by_year.csv"
OUT_THEME_YEAR   = "data/results/rq3_theme_by_year.csv"
OUT_TREND_CHART  = "data/results/rq3_trend_chart.png"
OUT_REGRESSION   = "data/results/rq3_regression_results.txt"

TOPIC_KEYS = [
    "1_deck_strategy", "2_game_rules", "3_card_set_knowledge",
    "4_card_value", "5_card_grading", "6_card_authenticity",
    "7_investment_advice", "8_platform_marketplace", "9_market_conditions",
    "10_reseller_scalper", "11_card_physical_care", "12_card_aesthetics",
    "13_collecting_practice"
]

MARKET_KEYS    = {"4","5","6","7","8","9","10"}
GAMEPLAY_KEYS  = {"1","2"}
COLLECTING_KEYS= {"3","11","12","13"}


def get_theme_shares(post):
    """Soft-label: sum probabilities within each orientation, normalise."""
    shares = {}
    for k in TOPIC_KEYS:
        try:
            shares[k] = float(post.get(k, 0) or 0)
        except ValueError:
            shares[k] = 0.0

    market     = sum(shares[k] for k in TOPIC_KEYS if k.split('_')[0] in MARKET_KEYS)
    gameplay   = sum(shares[k] for k in TOPIC_KEYS if k.split('_')[0] in GAMEPLAY_KEYS)
    collecting = sum(shares[k] for k in TOPIC_KEYS if k.split('_')[0] in COLLECTING_KEYS)
    total = market + gameplay + collecting
    if total == 0:
        return 0.0, 0.0, 0.0
    return market/total, gameplay/total, collecting/total


def get_hard_label(post):
    """Hard-label: assign post to orientation of highest-probability topic (argmax)."""
    best_topic = None
    best_prob  = -1.0
    for k in TOPIC_KEYS:
        try:
            p = float(post.get(k, 0) or 0)
        except ValueError:
            p = 0.0
        if p > best_prob:
            best_prob  = p
            best_topic = k

    if best_topic is None:
        return 0.0, 0.0, 0.0
    tid = best_topic.split('_')[0]
    if tid in MARKET_KEYS:
        return 1.0, 0.0, 0.0
    elif tid in GAMEPLAY_KEYS:
        return 0.0, 1.0, 0.0
    else:
        return 0.0, 0.0, 1.0


def logistic_regression(x, y):
    """Simple logistic regression via scipy."""
    try:
        from scipy import stats
        from scipy.optimize import minimize
        import math

        def neg_log_likelihood(params):
            b0, b1 = params
            ll = 0
            for xi, yi in zip(x, y):
                p = 1 / (1 + math.exp(-(b0 + b1*xi)))
                p = max(min(p, 1-1e-10), 1e-10)
                ll += yi * math.log(p) + (1-yi) * math.log(1-p)
            return -ll

        result = minimize(neg_log_likelihood, [0, 0], method='Nelder-Mead')
        b0, b1 = result.x

        # predicted probabilities at min/max year
        import math
        pred_min = 1 / (1 + math.exp(-(b0 + b1*min(x))))
        pred_max = 1 / (1 + math.exp(-(b0 + b1*max(x))))

        # odds ratio per year
        odds_ratio = math.exp(b1)

        return b0, b1, odds_ratio, pred_min, pred_max

    except ImportError:
        return None, None, None, None, None


def main():
    posts = []
    with open(INPUT_CSV, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            posts.append(r)

    # exclude 2026 — partial year
    posts = [p for p in posts if p.get('year','') != '2026']
    print(f"Loaded {len(posts)} posts (2026 excluded)")

    # --- per-year theme shares ---
    by_year = defaultdict(lambda: {
        'market':[], 'gameplay':[], 'collecting':[], 'market_binary':[],
        'hl_market':[], 'hl_gameplay':[], 'hl_collecting':[]
    })

    for post in posts:
        yr = post.get('year','')
        if not yr:
            continue
        ms, gs, cs = get_theme_shares(post)
        by_year[yr]['market'].append(ms)
        by_year[yr]['gameplay'].append(gs)
        by_year[yr]['collecting'].append(cs)
        by_year[yr]['market_binary'].append(1 if ms > 0.5 else 0)
        hm, hg, hc = get_hard_label(post)
        by_year[yr]['hl_market'].append(hm)
        by_year[yr]['hl_gameplay'].append(hg)
        by_year[yr]['hl_collecting'].append(hc)

    years = sorted(by_year.keys())

    print(f"\n{'Year':6} {'n':>6} {'Market%':>9} {'Gameplay%':>10} {'Collecting%':>12} {'MarketBin%':>11} {'HL_Mkt%':>9} {'HL_Gp%':>8} {'HL_Col%':>9} {'Δ_Mkt':>7}")
    theme_rows  = []
    market_rows = []

    for yr in years:
        d = by_year[yr]
        n       = len(d['market'])
        mkt_avg = statistics.mean(d['market']) * 100
        gp_avg  = statistics.mean(d['gameplay']) * 100
        col_avg = statistics.mean(d['collecting']) * 100
        mkt_bin = sum(d['market_binary']) / n * 100
        hl_mkt = statistics.mean(d['hl_market']) * 100
        hl_gp  = statistics.mean(d['hl_gameplay']) * 100
        hl_col = statistics.mean(d['hl_collecting']) * 100
        delta  = mkt_avg - hl_mkt
        print(f"{yr:6} {n:>6} {mkt_avg:>9.1f}% {gp_avg:>9.1f}% {col_avg:>11.1f}% {mkt_bin:>10.1f}% {hl_mkt:>8.1f}% {hl_gp:>7.1f}% {hl_col:>8.1f}% {delta:>+7.1f}%")

        theme_rows.append({'year': yr, 'n': n,
                           'market_pct': round(mkt_avg,2),
                           'gameplay_pct': round(gp_avg,2),
                           'collecting_pct': round(col_avg,2)})
        market_rows.append({'year': yr, 'n': n,
                            'market_share_pct': round(mkt_avg,2),
                            'market_binary_pct': round(mkt_bin,2)})

    with open(OUT_THEME_YEAR, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['year','n','market_pct','gameplay_pct','collecting_pct'])
        w.writeheader()
        w.writerows(theme_rows)

    with open(OUT_MARKET_YEAR, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['year','n','market_share_pct','market_binary_pct'])
        w.writeheader()
        w.writerows(market_rows)

    print(f"\nSaved: {OUT_THEME_YEAR}")
    print(f"Saved: {OUT_MARKET_YEAR}")

    # --- logistic regression ---
    all_years  = []
    all_binary = []
    for yr in years:
        for b in by_year[yr]['market_binary']:
            all_years.append(int(yr))
            all_binary.append(b)

    b0, b1, or_, pred_min, pred_max = logistic_regression(all_years, all_binary)

    reg_text = []
    if b1 is not None:
        reg_text.append("LOGISTIC REGRESSION — Market orientation ~ Year")
        reg_text.append(f"  Intercept (b0):       {b0:.4f}")
        reg_text.append(f"  Coefficient (b1):     {b1:.4f}")
        reg_text.append(f"  Odds ratio per year:  {or_:.4f}")
        reg_text.append(f"  Predicted P(market) in {min(all_years)}: {pred_min:.3f}")
        reg_text.append(f"  Predicted P(market) in {max(all_years)}: {pred_max:.3f}")
        for line in reg_text:
            print(line)
        with open(OUT_REGRESSION, 'w') as f:
            f.write('\n'.join(reg_text))
        print(f"\nSaved: {OUT_REGRESSION}")
    else:
        print("scipy not available — skipping regression. Install with: pip install scipy")

    # --- trend chart ---
    mkt_vals = [statistics.mean(by_year[yr]['market'])*100     for yr in years]
    gp_vals  = [statistics.mean(by_year[yr]['gameplay'])*100   for yr in years]
    col_vals = [statistics.mean(by_year[yr]['collecting'])*100 for yr in years]

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 9))

    # top: all three themes
    ax1.plot(years, mkt_vals, 'o-', color='#FF9800', linewidth=2.5, markersize=7, label='Market')
    ax1.plot(years, col_vals, 's-', color='#2196F3', linewidth=2.5, markersize=7, label='Collecting')
    ax1.plot(years, gp_vals,  '^-', color='#4CAF50', linewidth=2.5, markersize=7, label='Gameplay')
    ax1.axvline('2021', color='red', linestyle='--', alpha=0.4, label='2021 Pokemon boom')
    ax1.set_ylabel('Mean theme share per post (%)', fontsize=11)
    ax1.set_title('RQ3 — Orientation of Exchange Posts by Year\n(r/PokemonTCG 2016–2025)',
                  fontsize=13, fontweight='bold')
    ax1.legend()
    ax1.grid(axis='y', alpha=0.3)
    ax1.set_ylim(0, 80)
    for yr, v in zip(years, mkt_vals):
        ax1.annotate(f'{v:.0f}%', (yr, v), textcoords='offset points',
                     xytext=(0, 8), ha='center', fontsize=8, color='#FF9800')

    # bottom: market share only + regression line
    ax2.bar(years, mkt_vals, color='#FF9800', alpha=0.75, label='Market share')
    if b1 is not None:
        import math
        reg_line = [1/(1+math.exp(-(b0+b1*int(yr))))*100 for yr in years]
        ax2.plot(years, reg_line, 'k--', linewidth=2, label=f'Logistic trend (OR={or_:.2f}/yr)')
    ax2.axvline('2021', color='red', linestyle='--', alpha=0.4)
    ax2.set_ylabel('Market theme share (%)', fontsize=11)
    ax2.set_title('Market orientation trend with logistic regression', fontsize=11)
    ax2.legend()
    ax2.grid(axis='y', alpha=0.3)

    plt.tight_layout()
    plt.savefig(OUT_TREND_CHART, dpi=150, bbox_inches='tight')
    print(f"Saved: {OUT_TREND_CHART}")
    plt.close('all')


if __name__ == "__main__":
    main()
