"""
Year-by-year lexicon category trends (Run 1).

For each year 2016-2026, counts how many exchange posts matched each category
and what % of that year's exchange posts each category represents.

Usage:
    python coding/lexicon_yearly_trends.py

Output:
    data/lexicon_yearly_trends.txt
"""

import sqlite3
import csv
import re
from collections import defaultdict
from datetime import datetime

DB_PATH  = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
CSV_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/classifier_activity_merged.csv"
OUT_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/lexicon_yearly_trends.txt"

CATEGORIES = {
    "C01_care_repair":          {"label": "Care & repair",             "terms": ["care","repair","cleaning","fixing","damage"]},
    "C02_availability":         {"label": "Availability",              "terms": ["available","stores","online"]},
    "C03_provenance":           {"label": "Provenance & identity",     "terms": ["series","country","manufacturer","history"]},
    "C04_value_pricing":        {"label": "Value & pricing",           "terms": ["buy","sell","common","rare"]},
    "C05_authenticity":         {"label": "Authenticity",              "terms": ["original","genuine","authentic"]},
    "C07_hobby_history":        {"label": "Hobby history",             "terms": ["history","collecting"]},
    "C08_display_organisation": {"label": "Display & organisation",    "terms": ["display"]},
    "C09_marketplace":          {"label": "Marketplace",               "terms": ["bidding","seller","trustworthiness"]},
    "C10_networking":           {"label": "Networking",                "terms": ["connect","collectors","finding"]},
    "C11_peer_interests":       {"label": "Peer interests",            "terms": ["interests","preferences","collectors","trading"]},
    "C12_objects_peer":         {"label": "Objects for peers",         "terms": ["finding","match","sourcing"]},
    "P01_rules":                {"label": "Rules & gameplay",          "terms": ["rules","mechanics","sideboards","edge cases","format","rule changes","gameplay","terminology"]},
    "P02_card_interactions":    {"label": "Card interactions",         "terms": ["work together"]},
    "P03_staying_current":      {"label": "Staying current",          "terms": ["newly issued","tracking","releases"]},
    "P04_deck_construction":    {"label": "Deck construction",         "terms": ["deck","selecting","combining","playing style","opponent"]},
    "P06_expansion_set":        {"label": "Expansion sets",            "terms": ["storylines","expansion"]},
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

    print("Fetching posts from database (posts + posts_extended)...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, title, selftext, created_utc FROM posts WHERE is_clean = 1
        UNION ALL
        SELECT id, title, selftext, created_utc FROM posts_extended WHERE is_clean = 1
    """)

    patterns = build_patterns(CATEGORIES)
    cat_ids  = list(CATEGORIES.keys())

    # year -> cat_id -> count
    year_cat   = defaultdict(lambda: defaultdict(int))
    year_total = defaultdict(int)
    year_null  = defaultdict(int)

    batch_size = 10000
    rows = cursor.fetchmany(batch_size)
    processed = 0
    while rows:
        for post_id, title, selftext, created_utc in rows:
            if post_id not in exchange_ids:
                continue
            try:
                year = datetime.utcfromtimestamp(int(created_utc)).year
            except (TypeError, ValueError, OSError):
                continue
            if year < 2016 or year > 2026:
                continue

            text    = (title or "") + " " + (selftext or "")
            matched = [c for c in cat_ids if any(p.search(text) for p in patterns[c])]

            year_total[year] += 1
            if matched:
                for c in matched:
                    year_cat[year][c] += 1
            else:
                year_null[year] += 1

        processed += len(rows)
        rows = cursor.fetchmany(batch_size)

    conn.close()

    years = sorted(year_total.keys())

    lines = []
    lines.append("Lexicon Run 1 — year-by-year category trends")
    lines.append("=" * 100)

    # --- Table 1: raw counts per category per year ---
    lines.append("\nRAW HITS PER CATEGORY PER YEAR (absolute count)")
    header = f"{'Category':<30}" + "".join(f"{y:>7}" for y in years)
    lines.append(header)
    lines.append("-" * len(header))
    for cat_id in cat_ids:
        label = CATEGORIES[cat_id]["label"]
        row = f"{cat_id:<30}" + "".join(f"{year_cat[y][cat_id]:>7,}" for y in years)
        lines.append(row)
    lines.append("-" * len(header))
    totals_row = f"{'Total exchange posts':<30}" + "".join(f"{year_total[y]:>7,}" for y in years)
    lines.append(totals_row)
    null_row   = f"{'Null posts (no match)':<30}" + "".join(f"{year_null[y]:>7,}" for y in years)
    lines.append(null_row)
    nullpct_row = f"{'Null rate':<30}" + "".join(f"{year_null[y]/year_total[y]*100:>6.1f}%" for y in years)
    lines.append(nullpct_row)

    # --- Table 2: % of year's exchange posts ---
    lines.append("\n\n% OF THAT YEAR'S EXCHANGE POSTS MATCHING EACH CATEGORY")
    lines.append(header)
    lines.append("-" * len(header))
    for cat_id in cat_ids:
        label = CATEGORIES[cat_id]["label"]
        row = f"{cat_id:<30}" + "".join(
            f"{year_cat[y][cat_id]/year_total[y]*100:>6.1f}%" for y in years
        )
        lines.append(row)

    # --- Notable trends ---
    lines.append("\n\nNOTABLE TRENDS (categories with biggest swing 2016 → 2025)")
    lines.append(f"{'Category':<30} {'2016%':>7} {'2025%':>7} {'Change':>8}")
    lines.append("-" * 60)
    swings = []
    for cat_id in cat_ids:
        p2016 = year_cat[2016][cat_id] / year_total[2016] * 100 if year_total[2016] else 0
        p2025 = year_cat[2025][cat_id] / year_total[2025] * 100 if year_total[2025] else 0
        swings.append((cat_id, p2016, p2025, p2025 - p2016))
    swings.sort(key=lambda x: abs(x[3]), reverse=True)
    for cat_id, p16, p25, delta in swings:
        direction = "▲" if delta > 0 else "▼"
        lines.append(f"{cat_id:<30} {p16:>6.1f}% {p25:>6.1f}% {direction}{abs(delta):>6.1f}pp")

    output = "\n".join(lines)
    print("\n" + output)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nSaved to {OUT_PATH}")


if __name__ == "__main__":
    main()
