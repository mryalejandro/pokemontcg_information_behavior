"""
Lexicon production run — Run 2 (17 categories, corpus-expanded).

Applies the finalized Run 2 lexicon to all 292,024 exchange posts.
Outputs a CSV with one row per post: post_id, year, and binary columns
for each of the 17 categories (1 = matched, 0 = not matched).

Also outputs a summary: category counts, null rate, and yearly proportions.

Usage:
    python3 coding/lexicon_production_run.py

Outputs:
    data/lexicon_production_results.csv   — per-post results
    data/lexicon_production_summary.txt   — aggregate counts + yearly breakdown
"""

import sqlite3
import csv
import re
from collections import defaultdict

DB_PATH      = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
CSV_PATH     = "/Volumes/Mary's Passport/thesis_pokemontcg/data/classifier_activity_merged.csv"
OUT_CSV      = "/Volumes/Mary's Passport/thesis_pokemontcg/data/lexicon_production_results.csv"
OUT_SUMMARY  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/lexicon_production_summary.txt"

CATEGORIES = {
    "C01_care_repair": {
        "label": "Care & repair",
        "terms": ["care","repair","cleaning","fixing","damage",
                  "sleeve","sleeves","top loader","toploader","clean"]
    },
    "C02_availability": {
        "label": "Availability",
        "terms": ["available","stores","online"]
    },
    "C03_provenance": {
        "label": "Provenance & object identity",
        "terms": ["series","country","manufacturer","history",
                  "identify","identifying"]
    },
    "C04_value_pricing": {
        "label": "Value & pricing",
        "terms": ["buy","sell","common","rare",
                  "worth","price","prices","expensive","market"]
    },
    "C05_authenticity": {
        "label": "Authenticity",
        "terms": ["original","genuine","authentic","fake","scam"]
    },
    "C07_hobby_history": {
        "label": "Hobby history",
        "terms": ["history","collecting"]
    },
    "C08_display_organisation": {
        "label": "Display & organisation",
        "terms": ["display","binder","binders","storage","organizing","organising"]
    },
    "C09_marketplace": {
        "label": "Marketplace navigation",
        "terms": ["bidding","seller","trustworthiness","shipping"]
    },
    "C10_networking": {
        "label": "Networking",
        "terms": ["connect","collectors","finding"]
    },
    "C11_peer_interests": {
        "label": "Peer interests",
        "terms": ["interests","preferences","collectors","trading"]
    },
    "C12_objects_peer": {
        "label": "Objects for peers",
        "terms": ["finding","match","sourcing"]
    },
    "P01_rules": {
        "label": "Rules & gameplay",
        "terms": ["rules","mechanics","sideboards","edge cases","format",
                  "rule changes","gameplay","terminology"]
    },
    "P02_card_interactions": {
        "label": "Card interactions",
        "terms": ["work together"]
    },
    "P03_staying_current": {
        "label": "Staying current",
        "terms": ["newly issued","tracking","releases"]
    },
    "P04_deck_construction": {
        "label": "Deck construction",
        "terms": ["deck","selecting","combining","playing style","opponent"]
    },
    "P06_expansion_set": {
        "label": "Expansion set knowledge",
        "terms": ["storylines","expansion"]
    },
    "C13_condition_grading": {
        "label": "Condition & grading",
        "terms": ["grading","graded","grade","grades","psa","cgc","bgs",
                  "condition","centering","misprint","miscut",
                  "mint","near mint","submission","submit"]
    },
}

CAT_IDS = list(CATEGORIES.keys())

PATTERNS = {
    cat_id: [re.compile(r'\b' + re.escape(t) + r'\b', re.IGNORECASE)
             for t in cat["terms"]]
    for cat_id, cat in CATEGORIES.items()
}


def match_categories(text):
    return {c: 1 if any(p.search(text) for p in PATTERNS[c]) else 0
            for c in CAT_IDS}


def main():
    # Load exchange post IDs with year
    print("Loading exchange post IDs...")
    exchange_posts = {}  # post_id -> year
    with open(CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["classifier_activity"] == "exchange":
                exchange_posts[row["post_id"]] = row.get("year", "")
    print(f"  Exchange posts: {len(exchange_posts):,}")

    # Fetch and classify
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    total = 0
    null_count = 0
    cat_counts = defaultdict(int)
    yearly_cats = defaultdict(lambda: defaultdict(int))   # year -> cat -> count
    yearly_total = defaultdict(int)

    print("Classifying posts...")
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as out_f:
        writer = csv.DictWriter(out_f, fieldnames=["post_id", "year"] + CAT_IDS)
        writer.writeheader()

        cur.execute("""
            SELECT id, title, selftext, created_utc
            FROM posts WHERE is_clean = 1
            UNION ALL
            SELECT id, title, selftext, created_utc
            FROM posts_extended WHERE is_clean = 1
        """)

        batch_size = 10000
        rows = cur.fetchmany(batch_size)
        while rows:
            for post_id, title, selftext, created_utc in rows:
                if post_id not in exchange_posts:
                    continue

                year = exchange_posts[post_id]
                if not year and created_utc:
                    try:
                        import datetime
                        year = str(datetime.datetime.utcfromtimestamp(int(created_utc)).year)
                    except Exception:
                        year = ""

                text = (title or "") + " " + (selftext or "")
                labels = match_categories(text)

                row_out = {"post_id": post_id, "year": year}
                row_out.update(labels)
                writer.writerow(row_out)

                total += 1
                if sum(labels.values()) == 0:
                    null_count += 1
                else:
                    for c in CAT_IDS:
                        if labels[c]:
                            cat_counts[c] += 1
                            yearly_cats[year][c] += 1
                    yearly_total[year] += 1

                if total % 50000 == 0:
                    print(f"  Processed {total:,}...")

            rows = cur.fetchmany(batch_size)

    conn.close()
    print(f"  Done. Total: {total:,}")

    # --- Summary ---
    lines = []
    lines.append("Lexicon production run — Run 2 (17 categories)")
    lines.append(f"Total exchange posts: {total:,}")
    lines.append(f"Null posts (no category match): {null_count:,} ({null_count/total*100:.1f}%)")
    lines.append("=" * 80)

    lines.append("\nCATEGORY COUNTS (sorted by hits)")
    lines.append(f"{'Category':<35} {'Label':<35} {'Hits':>8} {'%':>7}")
    lines.append("-" * 90)
    for cat_id in sorted(CAT_IDS, key=lambda c: -cat_counts[c]):
        pct = cat_counts[cat_id] / total * 100
        lines.append(f"{cat_id:<35} {CATEGORIES[cat_id]['label']:<35} {cat_counts[cat_id]:>8,} {pct:>6.1f}%")

    lines.append("\n\nYEARLY PROPORTIONS (% of exchange posts per year matching each category)")
    years = sorted(yearly_total.keys())
    header = f"{'Year':<6} {'Total':>8}  " + "  ".join(f"{c[:6]:>7}" for c in CAT_IDS)
    lines.append(header)
    lines.append("-" * len(header))
    for year in years:
        yt = yearly_total[year]
        if yt == 0:
            continue
        row_str = f"{year:<6} {yt:>8}  "
        row_str += "  ".join(f"{yearly_cats[year][c]/yt*100:>6.1f}%" for c in CAT_IDS)
        lines.append(row_str)

    output = "\n".join(lines)
    print("\n" + output)
    with open(OUT_SUMMARY, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nCSV saved to: {OUT_CSV}")
    print(f"Summary saved to: {OUT_SUMMARY}")


if __name__ == "__main__":
    main()
