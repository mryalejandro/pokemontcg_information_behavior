"""
Multi-label co-occurrence analysis for lexicon categories.

For each pair of categories, computes:
  - Co-occurrence count: posts assigned both categories
  - Jaccard similarity: |A ∩ B| / |A ∪ B|
  - Lift: P(A and B) / (P(A) × P(B))
    Lift > 1 = pair co-occurs more than chance (attraction)
    Lift < 1 = pair co-occurs less than chance (repulsion)
    Lift = 1 = independent

Also groups categories by orientation (collector / player / market) and
computes mean within-group vs. between-group lift — tests whether collector
and player information needs are empirically distinct clusters.

Run this after lexicon is finalised (Run 2 + C13).
For now runs on whatever CATEGORIES is defined below.

Usage:
    python coding/lexicon_cooccurrence.py

Output:
    data/lexicon_cooccurrence.txt
"""

import sqlite3
import csv
import re
from collections import defaultdict
from itertools import combinations

DB_PATH  = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
CSV_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/classifier_activity_merged.csv"
OUT_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/lexicon_cooccurrence.txt"

# Keep in sync with lexicon_test.py — update when Run 2 is finalised
CATEGORIES = {
    "C01_care_repair":          {"label": "Care & repair",             "group": "collector", "terms": ["care","repair","cleaning","fixing","damage"]},
    "C02_availability":         {"label": "Availability",              "group": "collector", "terms": ["available","stores","online"]},
    "C03_provenance":           {"label": "Provenance & identity",     "group": "collector", "terms": ["series","country","manufacturer","history"]},
    "C04_value_pricing":        {"label": "Value & pricing",           "group": "market",    "terms": ["buy","sell","common","rare"]},
    "C05_authenticity":         {"label": "Authenticity",              "group": "market",    "terms": ["original","genuine","authentic"]},
    "C07_hobby_history":        {"label": "Hobby history",             "group": "collector", "terms": ["history","collecting"]},
    "C08_display_organisation": {"label": "Display & organisation",    "group": "collector", "terms": ["display"]},
    "C09_marketplace":          {"label": "Marketplace",               "group": "market",    "terms": ["bidding","seller","trustworthiness"]},
    "C10_networking":           {"label": "Networking",                "group": "collector", "terms": ["connect","collectors","finding"]},
    "C11_peer_interests":       {"label": "Peer interests",            "group": "collector", "terms": ["interests","preferences","collectors","trading"]},
    "C12_objects_peer":         {"label": "Objects for peers",         "group": "collector", "terms": ["finding","match","sourcing"]},
    "P01_rules":                {"label": "Rules & gameplay",          "group": "player",    "terms": ["rules","mechanics","sideboards","edge cases","format","rule changes","gameplay","terminology"]},
    "P02_card_interactions":    {"label": "Card interactions",         "group": "player",    "terms": ["work together"]},
    "P03_staying_current":      {"label": "Staying current",           "group": "player",    "terms": ["newly issued","tracking","releases"]},
    "P04_deck_construction":    {"label": "Deck construction",         "group": "player",    "terms": ["deck","selecting","combining","playing style","opponent"]},
    "P06_expansion_set":        {"label": "Expansion sets",            "group": "player",    "terms": ["storylines","expansion"]},
}


def build_patterns(categories):
    compiled = {}
    for cat_id, cat in categories.items():
        compiled[cat_id] = [
            re.compile(r'\b' + re.escape(t) + r'\b', re.IGNORECASE)
            for t in cat["terms"]
        ]
    return compiled


def main():
    print("Loading exchange post IDs...")
    exchange_ids = set()
    with open(CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["classifier_activity"] == "exchange":
                exchange_ids.add(row["post_id"])
    print(f"  Exchange posts: {len(exchange_ids):,}")

    print("Fetching posts (posts + posts_extended)...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, title, selftext FROM posts WHERE is_clean = 1
        UNION ALL
        SELECT id, title, selftext FROM posts_extended WHERE is_clean = 1
    """)

    patterns = build_patterns(CATEGORIES)
    cat_ids  = list(CATEGORIES.keys())

    # Per-post label sets
    cat_counts = defaultdict(int)   # single category counts
    pair_counts = defaultdict(int)  # pair co-occurrence counts
    total = 0

    batch_size = 10000
    rows = cursor.fetchmany(batch_size)
    while rows:
        for post_id, title, selftext in rows:
            if post_id not in exchange_ids:
                continue
            text    = (title or "") + " " + (selftext or "")
            matched = [c for c in cat_ids if any(p.search(text) for p in patterns[c])]
            if not matched:
                continue
            total += 1
            for c in matched:
                cat_counts[c] += 1
            for a, b in combinations(sorted(matched), 2):
                pair_counts[(a, b)] += 1

        rows = cursor.fetchmany(batch_size)
    conn.close()

    # Total posts that matched at least one category
    n = total
    print(f"  Posts with at least one category match: {n:,}")

    # Compute Jaccard and Lift for all pairs
    results = []
    for (a, b), co_count in pair_counts.items():
        pa   = cat_counts[a] / n
        pb   = cat_counts[b] / n
        pab  = co_count / n
        lift = pab / (pa * pb) if (pa * pb) > 0 else 0
        union = cat_counts[a] + cat_counts[b] - co_count
        jaccard = co_count / union if union > 0 else 0
        results.append({
            "a": a, "b": b,
            "label_a": CATEGORIES[a]["label"],
            "label_b": CATEGORIES[b]["label"],
            "group_a": CATEGORIES[a]["group"],
            "group_b": CATEGORIES[b]["group"],
            "co_count": co_count,
            "lift": lift,
            "jaccard": jaccard,
        })

    results.sort(key=lambda x: x["lift"], reverse=True)

    lines = []
    lines.append("Multi-label co-occurrence analysis — Lexicon Run 1")
    lines.append(f"Posts with ≥1 category match: {n:,}")
    lines.append("=" * 100)

    # --- Full table sorted by lift ---
    lines.append("\nALL PAIRS SORTED BY LIFT (lift > 1 = co-occur more than chance)")
    lines.append(f"{'Category A':<30} {'Category B':<30} {'Co-occur':>9} {'Lift':>7} {'Jaccard':>8} {'Relation'}")
    lines.append("-" * 100)
    for r in results:
        relation = f"{r['group_a']} × {r['group_b']}"
        lines.append(
            f"{r['a']:<30} {r['b']:<30} {r['co_count']:>9,} {r['lift']:>7.2f} {r['jaccard']:>8.3f}  {relation}"
        )

    # --- Top 15 attractions ---
    lines.append("\n\nTOP 15 PAIRS BY LIFT (strongest co-occurrence)")
    lines.append(f"{'Category A':<30} {'Category B':<30} {'Lift':>7} {'Co-occur':>9}")
    lines.append("-" * 80)
    for r in results[:15]:
        lines.append(f"{r['a']:<30} {r['b']:<30} {r['lift']:>7.2f} {r['co_count']:>9,}")

    # --- Top 15 repulsions (lift < 1) ---
    repulsions = sorted([r for r in results if r["lift"] < 1], key=lambda x: x["lift"])
    lines.append("\n\nTOP 15 PAIRS BY REPULSION (lift < 1 = co-occur less than chance)")
    lines.append(f"{'Category A':<30} {'Category B':<30} {'Lift':>7} {'Co-occur':>9}")
    lines.append("-" * 80)
    for r in repulsions[:15]:
        lines.append(f"{r['a']:<30} {r['b']:<30} {r['lift']:>7.2f} {r['co_count']:>9,}")

    # --- Within-group vs. between-group lift ---
    lines.append("\n\nGROUP-LEVEL LIFT SUMMARY")
    lines.append("Tests whether collector / player / market categories cluster within their groups")
    lines.append(f"{'Pair type':<30} {'Mean lift':>10} {'N pairs':>8}")
    lines.append("-" * 55)

    group_lifts = defaultdict(list)
    for r in results:
        ga, gb = r["group_a"], r["group_b"]
        if ga == gb:
            key = f"within {ga}"
        else:
            key = f"{ga} × {gb}" if ga < gb else f"{gb} × {ga}"
        group_lifts[key].append(r["lift"])

    for key in sorted(group_lifts.keys()):
        lifts = group_lifts[key]
        mean  = sum(lifts) / len(lifts)
        lines.append(f"{key:<30} {mean:>10.2f} {len(lifts):>8}")

    lines.append("\nInterpretation:")
    lines.append("  Within-group mean lift >> between-group = collector and player needs are empirically distinct.")
    lines.append("  Within-group mean lift ≈ between-group = categories mix across hobbyist types.")

    output = "\n".join(lines)
    print("\n" + output)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nSaved to {OUT_PATH}")


if __name__ == "__main__":
    main()
