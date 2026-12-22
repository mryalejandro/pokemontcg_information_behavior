"""
Lexicon-based content analysis — Run 1 (literature only).
16 categories derived strictly from L&T (2009) p.634-635 and Walker (2013) pp.79-88.
Every term must be directly present in or a close synonym of paper text.

Theoretical merges (driven by source texts):
  - C06 absorbed into C03: TCG provenance and object history collapse.
  - P05 absorbed into P01: Walker treats terminology as subcomponent of rules.
  - Case (2010) excluded: coin-collecting language, no TCG equivalent.

Extrapolations and domain assumptions removed in this audit:
  - "preservation" (C01) — L&T says "care or repair" only
  - "production", "age" (C03) — L&T says "what year, what country, what company"
  - "monetary" (C04) — not in L&T text
  - "fake", "copy" (C05) — L&T says "original or authentic" only
  - "community" (C07) — L&T says "history of rubber duck collecting" only
  - "organise", "storage", "presentation" (C08) — L&T says "how to display" only
  - "transact", "platform", "risk" (C09) — L&T says "bid, search terms, reliability of seller"
  - "social" (C10) — L&T says "how to network"
  - "gifting" (C11) — L&T says "hobbies, interests, characteristics of peers"
  - "tastes" (C12) — L&T says "interests of peers"
  - "timing" (P02) — not in Walker text

Usage:
    python coding/lexicon_test.py

Outputs:
    - Per-category hit count and % of exchange posts
    - Overlap matrix: which category pairs co-occur most
    - Posts with zero category match (null rate)
"""

import sqlite3
import csv
import re
from collections import defaultdict

DB_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
CSV_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/classifier_activity_merged.csv"

# -----------------------------------------------------------------------
# LEXICON — terms extracted directly from paper definitions
# L&T = Lee & Trace (2009), p. 634-635
# Walker = Walker (2013), pp. 80-88
# -----------------------------------------------------------------------

CATEGORIES = {

    # --- COLLECTOR (L&T) ---
    "C01_care_repair": {
        "label": "Care & repair",
        "source": "L&T p.634 | Run2: community vocabulary",
        "terms": ["care", "repair", "cleaning", "fixing", "damage",
                  "sleeve", "sleeves", "top loader", "toploader", "clean"]
    },
    "C02_availability": {
        "label": "Availability",
        "source": "L&T p.634",
        "terms": ["available", "stores", "online"]
    },
    "C03_provenance": {
        "label": "Provenance & object identity",
        "source": "L&T p.634 (C03+C06 merged) | Run2: community vocabulary | Run3: phrase refinement",
        "terms": ["series", "country", "manufacturer", "history",
                  "identify", "identifying",
                  "what set", "help identify", "identification"]
    },
    "C04_value_pricing": {
        "label": "Value & pricing",
        "source": "L&T p.634 | Run2: community vocabulary | Run3: removed FP terms",
        "terms": ["rare",
                  "worth", "price", "prices", "expensive", "market",
                  "how much", "price check", "going for"]
    },
    "C05_authenticity": {
        "label": "Authenticity",
        "source": "L&T p.634 | Run2: community vocabulary | Run3: phrase patterns",
        "terms": ["original", "genuine", "authentic",
                  "fake", "scam",
                  "real or fake", "is this fake", "is this real"]
    },
    "C07_hobby_history": {
        "label": "Hobby history",
        "source": "L&T p.635",
        "terms": ["history", "collecting"]
    },
    "C08_display_organisation": {
        "label": "Display & organisation",
        "source": "L&T p.635 | Run2: community vocabulary",
        "terms": ["display", "binder", "binders", "storage", "organizing", "organising"]
    },
    "C09_marketplace": {
        "label": "Marketplace navigation & seller reliability",
        "source": "L&T p.635 | Run2: community vocabulary",
        "terms": ["bidding", "seller", "trustworthiness", "shipping"]
    },
    "C10_networking": {
        "label": "Networking",
        "source": "L&T p.635",
        "terms": ["connect", "collectors", "finding"]
    },
    "C11_peer_interests": {
        "label": "Peer interests & characteristics",
        "source": "L&T p.635",
        "terms": ["interests", "preferences", "collectors", "trading"]
    },
    "C12_objects_peer": {
        "label": "Objects matching peer interests",
        "source": "L&T p.635",
        "terms": ["finding", "match", "sourcing"]
    },

    # --- INDUCTIVE ADDITION ---
    "C13_condition_grading": {
        "label": "Condition & grading",
        "source": "Case (2010); inductive from null post gap analysis",
        "terms": ["grading", "graded", "grade", "grades",
                  "psa", "cgc", "bgs",
                  "condition", "centering",
                  "misprint", "miscut",
                  "mint", "near mint",
                  "submission", "submit"]
    },

    # --- PLAYER (Walker) ---
    "P01_rules": {
        "label": "Rules & gameplay mechanics",
        "source": "Walker pp.80-86 (P01+P05 merged)",
        "terms": ["rules", "mechanics", "sideboards", "edge cases", "format", "rule changes", "gameplay", "terminology"]
    },
    "P02_card_interactions": {
        "label": "Card interactions",
        "source": "Walker p.86",
        "terms": ["work together"]
    },
    "P03_staying_current": {
        "label": "Staying current with new cards",
        "source": "Walker p.87",
        "terms": ["newly issued", "tracking", "releases"]
    },
    "P04_deck_construction": {
        "label": "Deck construction",
        "source": "Walker p.88",
        "terms": ["deck", "selecting", "combining", "playing style", "opponent"]
    },
    "P06_expansion_set": {
        "label": "Expansion set knowledge",
        "source": "Walker p.80",
        "terms": ["storylines", "expansion"]
    },
}


def build_patterns(categories):
    """Compile regex patterns for each category."""
    compiled = {}
    for cat_id, cat in categories.items():
        patterns = [re.compile(r'\b' + re.escape(term) + r'\b', re.IGNORECASE)
                    for term in cat["terms"]]
        compiled[cat_id] = patterns
    return compiled


def text_matches_category(text, patterns):
    """Return True if any pattern matches the text."""
    return any(p.search(text) for p in patterns)


def main():
    # Load exchange post IDs
    print("Loading exchange post IDs from classifier CSV...")
    exchange_ids = set()
    with open(CSV_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["classifier_activity"] == "exchange":
                exchange_ids.add(row["post_id"])
    print(f"  Exchange posts: {len(exchange_ids):,}")

    # Connect to database
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Compile patterns
    patterns = build_patterns(CATEGORIES)
    cat_ids = list(CATEGORIES.keys())

    # Counters
    category_hits = defaultdict(int)
    pair_hits = defaultdict(int)
    null_count = 0
    total = 0

    print("Running lexicon classification...")
    cursor.execute("""
        SELECT id, title, selftext
        FROM posts
        WHERE is_clean = 1
    """)

    batch_size = 10000
    rows = cursor.fetchmany(batch_size)

    while rows:
        for row in rows:
            post_id, title, selftext = row
            if post_id not in exchange_ids:
                continue

            total += 1
            text = (title or "") + " " + (selftext or "")

            matched = [cat_id for cat_id in cat_ids
                       if text_matches_category(text, patterns[cat_id])]

            if not matched:
                null_count += 1
            else:
                for cat_id in matched:
                    category_hits[cat_id] += 1
                for i, a in enumerate(matched):
                    for b in matched[i+1:]:
                        pair = tuple(sorted([a, b]))
                        pair_hits[pair] += 1

        rows = cursor.fetchmany(batch_size)

    conn.close()

    # --- Output ---
    lines = []
    lines.append(f"Total exchange posts processed: {total:,}")
    lines.append(f"Posts with no category match (null): {null_count:,} ({null_count/total*100:.1f}%)")

    lines.append("\n--- HITS PER CATEGORY ---")
    lines.append(f"{'ID':<30} {'Label':<45} {'Hits':>8} {'%':>7}")
    lines.append("-" * 95)
    for cat_id in cat_ids:
        cat = CATEGORIES[cat_id]
        hits = category_hits[cat_id]
        pct = hits / total * 100 if total > 0 else 0
        lines.append(f"{cat_id:<30} {cat['label']:<45} {hits:>8,} {pct:>6.1f}%")

    lines.append("\n--- TOP 20 CATEGORY PAIR OVERLAPS ---")
    lines.append(f"{'Category A':<30} {'Category B':<30} {'Co-occurrences':>15}")
    lines.append("-" * 80)
    top_pairs = sorted(pair_hits.items(), key=lambda x: x[1], reverse=True)[:20]
    for (a, b), count in top_pairs:
        lines.append(f"{a:<30} {b:<30} {count:>15,}")

    output = "\n".join(lines)
    print(output)

    out_path = "/Volumes/Mary's Passport/thesis_pokemontcg/data/lexicon_run2_results.txt"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nResults saved to {out_path}")


if __name__ == "__main__":
    main()
