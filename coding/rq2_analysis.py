"""
rq2_analysis.py
===============
RQ2 — What are people exchanging about?

Inputs:  haiku_topic_results_stratified.csv
Outputs: rq2_topic_table.csv
         rq2_theme_breakdown.csv
         rq2_topic_barchart.png
         rq2_theme_piechart.png

Soft coding: each post contributes fractional shares to each topic,
rather than a single hard label. Topic totals are summed shares.
"""

import csv
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from collections import defaultdict

INPUT_CSV        = "data/results/qwen3_8-flash_production_sample_6601_results.csv"
OUT_TOPIC_TABLE  = "data/results/rq2_topic_table.csv"
OUT_THEME_TABLE  = "data/results/rq2_theme_breakdown.csv"
OUT_TOPIC_CHART  = "data/results/rq2_topic_barchart.png"
OUT_THEME_CHART  = "data/results/rq2_theme_piechart.png"

TOPIC_KEYS = [
    "1_deck_strategy", "2_game_rules", "3_card_set_knowledge",
    "4_card_value", "5_card_grading", "6_card_authenticity",
    "7_investment_advice", "8_platform_marketplace", "9_market_conditions",
    "10_reseller_scalper", "11_card_physical_care", "12_card_aesthetics",
    "13_collecting_practice"
]

TOPIC_LABELS = {
    "1_deck_strategy":        "Deck Strategy",
    "2_game_rules":           "Game Rules",
    "3_card_set_knowledge":   "Card & Set Knowledge",
    "4_card_value":           "Card Value",
    "5_card_grading":         "Card Grading",
    "6_card_authenticity":    "Card Authenticity",
    "7_investment_advice":    "Investment Advice",
    "8_platform_marketplace": "Platform & Marketplace",
    "9_market_conditions":    "Market Conditions",
    "10_reseller_scalper":    "Reseller & Scalper",
    "11_card_physical_care":  "Card Physical Care",
    "12_card_aesthetics":     "Card Aesthetics",
    "13_collecting_practice": "Collecting Practice",
}

THEME_MAP = {
    "1": "Gameplay", "2": "Gameplay",
    "3": "Collecting", "11": "Collecting",
    "12": "Collecting", "13": "Collecting",
    "4": "Market", "5": "Market", "6": "Market", "7": "Market",
    "8": "Market", "9": "Market", "10": "Market",
}

THEME_COLOURS = {
    "Gameplay":   "#4CAF50",
    "Collecting": "#2196F3",
    "Market":     "#FF9800",
}

def main():
    posts = []
    with open(INPUT_CSV, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            posts.append(r)

    n = len(posts)
    print(f"Loaded {n} posts")

    # --- topic shares (soft) ---
    topic_totals = defaultdict(float)
    for post in posts:
        for k in TOPIC_KEYS:
            try:
                topic_totals[k] += float(post.get(k, 0) or 0)
            except ValueError:
                pass

    grand_total = sum(topic_totals.values())

    # sort by share descending
    ranked = sorted(TOPIC_KEYS, key=lambda k: topic_totals[k], reverse=True)

    print("\nRQ2 — Topic Distribution (soft coding)")
    print(f"{'Rank':>4}  {'Topic':<30} {'Share':>8}  {'%':>7}")
    rows = []
    for rank, k in enumerate(ranked, 1):
        share = topic_totals[k]
        pct   = share / grand_total * 100
        theme = THEME_MAP.get(k.split('_')[0], '?')
        print(f"{rank:>4}  {TOPIC_LABELS[k]:<30} {share:>8.1f}  {pct:>6.1f}%  [{theme}]")
        rows.append({'rank': rank, 'topic': k, 'label': TOPIC_LABELS[k],
                     'theme': theme, 'share': round(share, 2),
                     'pct': round(pct, 2)})

    with open(OUT_TOPIC_TABLE, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['rank','topic','label','theme','share','pct'])
        w.writeheader()
        w.writerows(rows)
    print(f"\nSaved: {OUT_TOPIC_TABLE}")

    # --- theme breakdown ---
    theme_totals = defaultdict(float)
    for k in TOPIC_KEYS:
        theme = THEME_MAP.get(k.split('_')[0], 'Other')
        theme_totals[theme] += topic_totals[k]

    print("\nRQ2 — Theme Breakdown")
    theme_rows = []
    for theme in ['Gameplay', 'Collecting', 'Market']:
        share = theme_totals[theme]
        pct   = share / grand_total * 100
        print(f"  {theme:<12} {share:>8.1f}  {pct:>6.1f}%")
        theme_rows.append({'theme': theme, 'share': round(share,2), 'pct': round(pct,2)})

    with open(OUT_THEME_TABLE, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['theme','share','pct'])
        w.writeheader()
        w.writerows(theme_rows)
    print(f"Saved: {OUT_THEME_TABLE}")

    # --- topic bar chart ---
    fig, ax = plt.subplots(figsize=(12, 7))
    labels  = [TOPIC_LABELS[k] for k in ranked]
    values  = [topic_totals[k] / grand_total * 100 for k in ranked]
    colours = [THEME_COLOURS.get(THEME_MAP.get(k.split('_')[0]), '#999') for k in ranked]

    bars = ax.barh(labels[::-1], values[::-1], color=colours[::-1], edgecolor='white')
    ax.set_xlabel('Share of all exchange posts (%)', fontsize=12)
    ax.set_title('RQ2 — Topic Distribution across Exchange Posts\n(r/PokemonTCG 2016–2025, soft coding)',
                 fontsize=13, fontweight='bold')

    # legend
    from matplotlib.patches import Patch
    legend = [Patch(color=c, label=t) for t, c in THEME_COLOURS.items()]
    ax.legend(handles=legend, loc='lower right')
    ax.grid(axis='x', alpha=0.3)

    for bar, val in zip(bars, values[::-1]):
        ax.text(bar.get_width() + 0.2, bar.get_y() + bar.get_height()/2,
                f'{val:.1f}%', va='center', fontsize=9)

    plt.tight_layout()
    plt.savefig(OUT_TOPIC_CHART, dpi=150, bbox_inches='tight')
    print(f"Saved: {OUT_TOPIC_CHART}")

    # --- theme pie chart ---
    fig, ax = plt.subplots(figsize=(7, 7))
    themes = ['Gameplay', 'Collecting', 'Market']
    sizes  = [theme_totals[t] for t in themes]
    colors = [THEME_COLOURS[t] for t in themes]
    wedges, texts, autotexts = ax.pie(
        sizes, labels=themes, colors=colors,
        autopct='%1.1f%%', startangle=140,
        textprops={'fontsize': 13}
    )
    for at in autotexts:
        at.set_fontsize(12)
        at.set_fontweight('bold')
    ax.set_title('RQ2 — Theme Breakdown\n(Gameplay / Collecting / Market)',
                 fontsize=13, fontweight='bold')
    plt.tight_layout()
    plt.savefig(OUT_THEME_CHART, dpi=150, bbox_inches='tight')
    print(f"Saved: {OUT_THEME_CHART}")
    plt.close('all')

if __name__ == "__main__":
    main()
