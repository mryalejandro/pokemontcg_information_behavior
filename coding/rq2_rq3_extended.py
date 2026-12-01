"""
rq2_rq3_extended.py
===================
Extended RQ2/RQ3 analysis:
1. Sample description per year
2. Theme shares + 95% bootstrap CI per year
3. Logistic regression: market ~ year_centered (statsmodels)
4. Logistic regression: market ~ period (categorical, quiet=ref)
5. Chi-square: period × dominant orientation + Cramér's V
6. Weighted RQ2 topic/theme shares + bar chart
7. Gameplay logistic regression
"""

import argparse
import csv, math, sqlite3
from collections import defaultdict
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import chi2_contingency
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# ── Corpus selector ───────────────────────────────────────────────────────────
# Pass --corpus original | 2026extra | merged  (default: merged)
# Never edit paths by hand — just change the flag.
_CORPORA = {
    "original": {
        "results":  "/Users/mary-annealejandro/Downloads/haiku_topic_results_combined.csv",
        "activity": "/Users/mary-annealejandro/Downloads/classifier_activity_fullcorpus.csv",
    },
    "2026extra": {
        "results":  "/Users/mary-annealejandro/Downloads/haiku_topic_results_2026extra.csv",
        "activity": "/Users/mary-annealejandro/Downloads/classifier_activity_2026extra.csv",
    },
    "merged": {
        "results":  "/Users/mary-annealejandro/Downloads/haiku_topic_results_merged.csv",
        "activity": "/Users/mary-annealejandro/Downloads/classifier_activity_merged.csv",
    },
}

_parser = argparse.ArgumentParser(add_help=False)
_parser.add_argument("--corpus", choices=_CORPORA.keys(), default="merged")
_args, _ = _parser.parse_known_args()

RESULTS_CSV  = _CORPORA[_args.corpus]["results"]
ACTIVITY_CSV = _CORPORA[_args.corpus]["activity"]
print(f"[corpus={_args.corpus}]  results={RESULTS_CSV.split('/')[-1]}  activity={ACTIVITY_CSV.split('/')[-1]}")

DB  = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
OUT = "/Users/mary-annealejandro/Downloads/"

TOPIC_KEYS = [
    "1_deck_strategy","2_game_rules","3_card_set_knowledge",
    "4_card_value","5_card_grading","6_card_authenticity",
    "7_purchase_worth","8_platform_marketplace","9_market_dynamics",
    "10_reseller_scalper","11_card_physical_care","12_card_art",
    "13_collecting_practice"
]
TOPIC_LABELS = {
    "1_deck_strategy":"Deck Strategy","2_game_rules":"Game Rules",
    "3_card_set_knowledge":"Card & Set Knowledge","4_card_value":"Card Value",
    "5_card_grading":"Card Grading","6_card_authenticity":"Card Authenticity",
    "7_purchase_worth":"Purchase & Worth","8_platform_marketplace":"Platform & Marketplace",
    "9_market_dynamics":"Market Dynamics","10_reseller_scalper":"Reseller & Scalper",
    "11_card_physical_care":"Card Physical Care","12_card_art":"Card Art",
    "13_collecting_practice":"Collecting Practice",
}
MARKET_NUMS     = {4,5,7,8,9,10}
GAMEPLAY_NUMS   = {1,2}
COLLECTING_NUMS = {3,6,11,12,13}
THEME_COLOUR    = {'market':'#FF9800','collecting':'#2196F3','gameplay':'#4CAF50'}
TOPIC_COLOUR    = {
    '1':'#4CAF50','2':'#4CAF50',
    '3':'#2196F3','6':'#2196F3','11':'#2196F3','12':'#2196F3','13':'#2196F3',
    '4':'#FF9800','5':'#FF9800','7':'#FF9800','8':'#FF9800','9':'#FF9800','10':'#FF9800',
}
THEME_MAP = {
    '1':'gameplay','2':'gameplay',
    '3':'collecting','6':'collecting','11':'collecting','12':'collecting','13':'collecting',
    '4':'market','5':'market','7':'market','8':'market','9':'market','10':'market',
}

# ── helpers ──────────────────────────────────────────────────────────────────

def get_theme_shares(post):
    shares = {}
    for k in TOPIC_KEYS:
        try:    shares[k] = float(post.get(k, 0) or 0)
        except: shares[k] = 0.0
    market     = sum(v for k, v in shares.items() if int(k.split('_')[0]) in MARKET_NUMS)
    gameplay   = sum(v for k, v in shares.items() if int(k.split('_')[0]) in GAMEPLAY_NUMS)
    collecting = sum(v for k, v in shares.items() if int(k.split('_')[0]) in COLLECTING_NUMS)
    total = market + gameplay + collecting
    if total == 0:
        return 0.0, 0.0, 0.0, 'unclear'
    ms, gs, cs = market/total, gameplay/total, collecting/total
    dominant = max([('market',ms),('gameplay',gs),('collecting',cs)], key=lambda x:x[1])[0]
    return ms, gs, cs, dominant

def assign_period(post_id, year_str, ts_map):
    utc = ts_map.get(post_id)
    if utc:
        try:
            dt = datetime.fromtimestamp(int(utc), tz=timezone.utc)
            ym = dt.year * 100 + dt.month
            if ym < 202010:  return 'quiet'
            if ym <= 202112: return 'boom1'
            if ym < 202410:  return 'plateau'
            return 'boom2'
        except:
            pass
    # year-only fallback
    try: yr = int(year_str)
    except: return 'unknown'
    if yr <= 2019: return 'quiet'
    if yr == 2020: return 'quiet'   # most of 2020 is pre-Oct
    if yr == 2021: return 'boom1'
    if yr <= 2023: return 'plateau'
    if yr == 2024: return 'plateau' # most of 2024 is pre-Oct
    return 'boom2'

def bootstrap_ci(vals, n_boot=2000, ci=95):
    vals = np.array(vals)
    if len(vals) == 0: return 0.0, 0.0, 0.0
    rng = np.random.default_rng(42)
    means = [np.mean(rng.choice(vals, len(vals), replace=True)) for _ in range(n_boot)]
    lo = np.percentile(means, (100-ci)/2)
    hi = np.percentile(means, 100-(100-ci)/2)
    return float(np.mean(vals)), float(lo), float(hi)

def cramers_v(chi2_val, n, r, c):
    return math.sqrt(chi2_val / (n * (min(r, c) - 1)))

def report_logit(model, coef_name, year_lo=None, year_hi=None, b0=None, b1=None):
    b    = model.params[coef_name]
    ci   = model.conf_int()
    OR   = math.exp(b)
    lo   = math.exp(ci.loc[coef_name, 0])
    hi   = math.exp(ci.loc[coef_name, 1])
    pv   = model.pvalues[coef_name]
    print(f"  {coef_name}: β={b:.4f}, OR={OR:.4f} (95% CI {lo:.4f}–{hi:.4f}), p={pv:.4f}")
    if year_lo is not None and b0 is not None:
        pred_lo = 1/(1+math.exp(-(b0+b*year_lo)))
        pred_hi = 1/(1+math.exp(-(b0+b*year_hi)))
        print(f"  Predicted P at year_c={year_lo}: {pred_lo:.3f}")
        print(f"  Predicted P at year_c={year_hi}: {pred_hi:.3f}")

# ── load data ─────────────────────────────────────────────────────────────────

print("Loading timestamps from DB...")
con = sqlite3.connect(DB)
ts_map = {r[0]: r[1] for r in con.execute("SELECT id, created_utc FROM posts").fetchall()}
ts_map.update({r[0]: r[1] for r in con.execute("SELECT id, created_utc FROM posts_extended").fetchall()})
print(f"  {len(ts_map):,} timestamps loaded")

print("Loading LLM topic results...")
posts = []
with open(RESULTS_CSV, encoding='utf-8') as f:
    for r in csv.DictReader(f):
        if r.get('year','') == '':
            continue
        posts.append(r)
print(f"  {len(posts)} posts")

print("Loading real exchange counts per year from activity corpus...")
real_exch = defaultdict(int)
with open(ACTIVITY_CSV, encoding='utf-8') as f:
    for r in csv.DictReader(f):
        if r.get('classifier_activity') == 'exchange':
            yr = r.get('year','')
            if yr:
                real_exch[yr] += 1

years = sorted(set(p['year'] for p in posts))

# ── STEP 1: sample description ────────────────────────────────────────────────

print("\n" + "="*65)
print("STEP 1 — SAMPLE DESCRIPTION")
print("="*65)
sample_n = defaultdict(int)
for p in posts:
    sample_n[p['year']] += 1

print(f"\n{'Year':6} {'Sample n':>10} {'Real exchange n':>16} {'Coverage':>10}")
for yr in years:
    n_s  = sample_n[yr]
    n_r  = real_exch[yr]
    cov  = n_s/n_r*100 if n_r else 0
    print(f"{yr:6} {n_s:>10,} {n_r:>16,} {cov:>9.2f}%")
print(f"\nNote: stratified random sample (100/yr, seed=42); LLM = claude-haiku-4-5")

# ── STEP 2: theme shares + CI per year ───────────────────────────────────────

print("\n" + "="*65)
print("STEP 2 — THEME SHARES + 95% BOOTSTRAP CI")
print("="*65)

by_year = defaultdict(lambda: {'market':[],'gameplay':[],'collecting':[],'dominant':[]})
reg_rows = []

for p in posts:
    yr  = p['year']
    pid = p.get('post_id','')
    ms, gs, cs, dom = get_theme_shares(p)
    by_year[yr]['market'].append(ms)
    by_year[yr]['gameplay'].append(gs)
    by_year[yr]['collecting'].append(cs)
    by_year[yr]['dominant'].append(dom)
    period = assign_period(pid, yr, ts_map)
    try: yr_int = int(yr)
    except: continue
    reg_rows.append({
        'year': yr_int, 'year_c': yr_int - 2016,
        'market_bin': 1 if dom=='market' else 0,
        'gameplay_bin': 1 if dom=='gameplay' else 0,
        'period': period, 'dominant': dom,
    })

print(f"\n{'Year':6} {'n':>5}  {'Market':>8} [95% CI]{'':12}  {'Collecting':>10} [95% CI]{'':12}  {'Gameplay':>8} [95% CI]")
ci_rows = []
for yr in years:
    n = len(by_year[yr]['market'])
    mm, mlo, mhi = bootstrap_ci(by_year[yr]['market'])
    gm, glo, ghi = bootstrap_ci(by_year[yr]['gameplay'])
    cm, clo, chi_ = bootstrap_ci(by_year[yr]['collecting'])
    print(f"{yr:6} {n:>5}  {mm*100:>7.1f}% [{mlo*100:.1f}–{mhi*100:.1f}]  "
          f"{cm*100:>9.1f}% [{clo*100:.1f}–{chi_*100:.1f}]  "
          f"{gm*100:>7.1f}% [{glo*100:.1f}–{ghi*100:.1f}]")
    ci_rows.append({'year':yr,'n':n,
                    'market':mm,'market_lo':mlo,'market_hi':mhi,
                    'collecting':cm,'collecting_lo':clo,'collecting_hi':chi_,
                    'gameplay':gm,'gameplay_lo':glo,'gameplay_hi':ghi})

with open(OUT+'rq3_theme_ci_by_year.csv','w',newline='',encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(ci_rows[0].keys()))
    w.writeheader(); w.writerows(ci_rows)
print(f"\nSaved: rq3_theme_ci_by_year.csv")

# ── STEP 3: logistic regression market ~ year_c ───────────────────────────────

print("\n" + "="*65)
print("STEP 3 — LOGISTIC REGRESSION: market ~ year_centered")
print("="*65)

df = pd.DataFrame(reg_rows)
X1 = sm.add_constant(df['year_c'])
m1 = sm.Logit(df['market_bin'], X1).fit(disp=0)
print(m1.summary())
b0_m, b1_m = m1.params['const'], m1.params['year_c']
report_logit(m1, 'year_c', year_lo=0, year_hi=9, b0=b0_m, b1=b1_m)

# ── STEP 4: period categorical regression ─────────────────────────────────────

print("\n" + "="*65)
print("STEP 4 — LOGISTIC REGRESSION: market ~ period (quiet = reference)")
print("="*65)

df_p = df[df['period'].isin(['quiet','boom1','plateau','boom2'])].copy()
df_p['boom1_d']   = (df_p['period']=='boom1').astype(int)
df_p['plateau_d'] = (df_p['period']=='plateau').astype(int)
df_p['boom2_d']   = (df_p['period']=='boom2').astype(int)
X2 = sm.add_constant(df_p[['boom1_d','plateau_d','boom2_d']])
m2 = sm.Logit(df_p['market_bin'], X2).fit(disp=0)
print(m2.summary())
print("\nOdds ratios vs quiet (reference):")
for coef in ['boom1_d','plateau_d','boom2_d']:
    b    = m2.params[coef]
    ci2  = m2.conf_int()
    OR   = math.exp(b)
    lo   = math.exp(ci2.loc[coef, 0])
    hi   = math.exp(ci2.loc[coef, 1])
    pv   = m2.pvalues[coef]
    print(f"  {coef:<12}: OR={OR:.3f} (95% CI {lo:.3f}–{hi:.3f}), p={pv:.4f}")

period_counts = df_p.groupby('period')['market_bin'].agg(['sum','count'])
print("\nMarket dominant counts per period:")
print(period_counts)

# ── STEP 5: chi-square period × dominant orientation ─────────────────────────

print("\n" + "="*65)
print("STEP 5 — CHI-SQUARE: period × dominant orientation")
print("="*65)

PERIODS = ['quiet','boom1','plateau','boom2']
ORIENTS = ['market','collecting','gameplay']
ct = pd.crosstab(df_p['period'], df_p['dominant'])
ct = ct.reindex(index=PERIODS, columns=ORIENTS, fill_value=0)
print(ct)
chi2_v, p_v, dof, _ = chi2_contingency(ct)
n_ct = ct.values.sum()
v = cramers_v(chi2_v, n_ct, len(PERIODS), len(ORIENTS))
print(f"\nchi2({dof}) = {chi2_v:.2f}, p = {p_v:.4e}, Cramér's V = {v:.4f}")
print(f"n = {n_ct}")

# ── STEP 6: weighted RQ2 ──────────────────────────────────────────────────────

print("\n" + "="*65)
print("STEP 6 — WEIGHTED RQ2 (weighted by real exchange post counts)")
print("="*65)

total_real = sum(real_exch[yr] for yr in years)
# mean topic share per year, then weighted average across years
topic_means_by_year = {}
for yr in years:
    yr_posts = [p for p in posts if p['year']==yr]
    if not yr_posts: continue
    means = {}
    for k in TOPIC_KEYS:
        try:    vals = [float(p.get(k,0) or 0) for p in yr_posts]
        except: vals = [0.0]
        means[k] = sum(vals)/len(vals)
    topic_means_by_year[yr] = means

topic_weighted = defaultdict(float)
for yr in years:
    if yr not in topic_means_by_year: continue
    w = real_exch[yr] / total_real
    for k in TOPIC_KEYS:
        topic_weighted[k] += topic_means_by_year[yr][k] * w

grand = sum(topic_weighted.values())
ranked = sorted(TOPIC_KEYS, key=lambda k: topic_weighted[k], reverse=True)

print(f"\n{'Rank':>4}  {'Topic':<30} {'Weighted %':>12}  Theme")
wtopic_rows = []
for i, k in enumerate(ranked, 1):
    pct  = topic_weighted[k]/grand*100
    thm  = THEME_MAP.get(k.split('_')[0],'?')
    print(f"{i:>4}  {TOPIC_LABELS[k]:<30} {pct:>11.1f}%  {thm}")
    wtopic_rows.append({'rank':i,'topic':k,'label':TOPIC_LABELS[k],
                        'theme':thm,'weighted_pct':round(pct,2)})

with open(OUT+'rq2_topic_table_weighted.csv','w',newline='',encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=['rank','topic','label','theme','weighted_pct'])
    w.writeheader(); w.writerows(wtopic_rows)
print(f"\nSaved: rq2_topic_table_weighted.csv")

theme_w = defaultdict(float)
for k in TOPIC_KEYS:
    thm = THEME_MAP.get(k.split('_')[0],'other')
    theme_w[thm] += topic_weighted[k]
print("\nWeighted theme breakdown:")
for t in ['market','collecting','gameplay']:
    print(f"  {t:<12}: {theme_w[t]/grand*100:.1f}%")

# ── STEP 7: gameplay logistic regression ──────────────────────────────────────

print("\n" + "="*65)
print("STEP 7 — LOGISTIC REGRESSION: gameplay ~ year_centered")
print("="*65)

X3 = sm.add_constant(df['year_c'])
m3 = sm.Logit(df['gameplay_bin'], X3).fit(disp=0)
print(m3.summary())
b0_g, b1_g = m3.params['const'], m3.params['year_c']
report_logit(m3, 'year_c', year_lo=0, year_hi=9, b0=b0_g, b1=b1_g)

# ── CHARTS ────────────────────────────────────────────────────────────────────

print("\nDrawing charts...")

# RQ3 line chart with error bars
fig, ax = plt.subplots(figsize=(12, 7))
markers = {'market':'o','collecting':'s','gameplay':'^'}
for theme in ['market','collecting','gameplay']:
    ms, los, his = [], [], []
    for row in ci_rows:
        ms.append(row[theme]*100)
        los.append(row[f'{theme}_lo']*100)
        his.append(row[f'{theme}_hi']*100)
    yerr = [[m-lo for m,lo in zip(ms,los)], [hi-m for m,hi in zip(ms,his)]]
    ax.errorbar(years, ms, yerr=yerr,
                fmt=f"{markers[theme]}-", color=THEME_COLOUR[theme],
                linewidth=2.5, markersize=7, capsize=4, capthick=1.5,
                label=theme.capitalize())

ax.axvline('2021', color='red', linestyle='--', alpha=0.4, label='2021 Pokemon boom')
ax.set_ylabel('Mean theme share per post (%)', fontsize=12)
ax.set_title('RQ3 — Orientation of Exchange Posts by Year (95% bootstrap CI)\n(r/PokemonTCG 2016–2025, stratified sample n≈100/yr)',
             fontsize=13, fontweight='bold')
ax.legend(fontsize=11)
ax.grid(axis='y', alpha=0.3)
ax.set_ylim(0, 80)
plt.tight_layout()
plt.savefig(OUT+'rq3_trend_ci.png', dpi=150, bbox_inches='tight')
print("Saved: rq3_trend_ci.png")

# RQ2 weighted bar chart
fig2, ax2 = plt.subplots(figsize=(12, 7))
vals_r   = [topic_weighted[k]/grand*100 for k in ranked]
colors_r = [TOPIC_COLOUR.get(k.split('_')[0],'#999') for k in ranked]
labels_r = [TOPIC_LABELS[k] for k in ranked]

ax2.barh(labels_r[::-1], vals_r[::-1], color=colors_r[::-1], edgecolor='white')
ax2.set_xlabel('Weighted share of exchange posts (%)', fontsize=12)
ax2.set_title('RQ2 — Topic Distribution (weighted by real exchange post counts per year)\n(r/PokemonTCG 2016–2025)',
              fontsize=13, fontweight='bold')
legend_h = [Patch(color='#FF9800',label='Market'),
            Patch(color='#2196F3',label='Collecting'),
            Patch(color='#4CAF50',label='Gameplay')]
ax2.legend(handles=legend_h, loc='lower right', fontsize=11)
ax2.grid(axis='x', alpha=0.3)
for bar, val in zip(ax2.patches, vals_r[::-1]):
    ax2.text(bar.get_width()+0.1, bar.get_y()+bar.get_height()/2,
             f'{val:.1f}%', va='center', fontsize=9)
plt.tight_layout()
plt.savefig(OUT+'rq2_topic_barchart_weighted.png', dpi=150, bbox_inches='tight')
print("Saved: rq2_topic_barchart_weighted.png")

plt.close('all')
print("\n✓ All done.")
