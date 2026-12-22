"""
Null mismatch analysis: posts where the lexicon matched nothing (null)
but the researcher hand-coded at least one category.

Shows which categories the Run 1 lexicon is systematically blind to,
and prints example titles so you can see the vocabulary the lexicon missed.

Usage:
    python coding/lexicon_null_analysis.py

Output:
    Printed to stdout + saved to data/lexicon_null_analysis.txt
"""

import sqlite3
import csv
import re
from collections import defaultdict

CSV_PATH  = "/Users/mary-annealejandro/Downloads/Coding_1113 - lexicon_validation_sample.csv"
DB_PATH   = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
OUT_PATH  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/lexicon_null_analysis.txt"

CAT_IDS = [
    "C01_care_repair", "C02_availability", "C03_provenance", "C04_value_pricing",
    "C05_authenticity", "C07_hobby_history", "C08_display_organisation",
    "C09_marketplace", "C10_networking", "C11_peer_interests", "C12_objects_peer",
    "P01_rules", "P02_card_interactions", "P03_staying_current",
    "P04_deck_construction", "P06_expansion_set",
]

CATEGORIES = {
    "C01_care_repair":          ["care", "repair", "cleaning", "fixing", "damage"],
    "C02_availability":         ["available", "stores", "online"],
    "C03_provenance":           ["series", "country", "manufacturer", "history"],
    "C04_value_pricing":        ["buy", "sell", "common", "rare"],
    "C05_authenticity":         ["original", "genuine", "authentic"],
    "C07_hobby_history":        ["history", "collecting"],
    "C08_display_organisation": ["display"],
    "C09_marketplace":          ["bidding", "seller", "trustworthiness"],
    "C10_networking":           ["connect", "collectors", "finding"],
    "C11_peer_interests":       ["interests", "preferences", "collectors", "trading"],
    "C12_objects_peer":         ["finding", "match", "sourcing"],
    "P01_rules":                ["rules", "mechanics", "sideboards", "edge cases", "format", "rule changes", "gameplay", "terminology"],
    "P02_card_interactions":    ["work together"],
    "P03_staying_current":      ["newly issued", "tracking", "releases"],
    "P04_deck_construction":    ["deck", "selecting", "combining", "playing style", "opponent"],
    "P06_expansion_set":        ["storylines", "expansion"],
}

PATTERNS = {
    cat_id: [re.compile(r'\b' + re.escape(t) + r'\b', re.IGNORECASE) for t in terms]
    for cat_id, terms in CATEGORIES.items()
}


def lex_match(text):
    return [c for c, pats in PATTERNS.items() if any(p.search(text) for p in pats)]


def main():
    # --- Load hand-coded rows (skip cut / not question) ---
    coded = {}  # post_id -> list of human-coded categories
    with open(CSV_PATH, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            notes = row.get("notes", "").strip().lower()
            if "cut" in notes or "not question" in notes:
                continue
            human_cats = [c for c in CAT_IDS if row.get(c, "").strip() == "1"]
            if not human_cats:
                continue  # skip posts with no human label at all
            coded[row["post_id"].strip()] = human_cats

    print(f"Valid hand-coded posts (n): {len(coded)}")

    # --- Fetch post text from DB ---
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    ids  = list(coded.keys())

    texts = {}
    for i in range(0, len(ids), 500):
        batch = ids[i:i+500]
        placeholders = ",".join("?" * len(batch))
        cur.execute(f"""
            SELECT id, title, selftext FROM posts WHERE id IN ({placeholders})
            UNION ALL
            SELECT id, title, selftext FROM posts_extended WHERE id IN ({placeholders})
        """, batch + batch)
        for post_id, title, selftext in cur.fetchall():
            if post_id not in texts:
                texts[post_id] = (title or "") + " " + (selftext or "")
    conn.close()

    print(f"Posts fetched from DB: {len(texts)}")

    # --- Find null-lexicon posts that human coded as something ---
    null_human = []   # (post_id, human_cats, title)
    for post_id, human_cats in coded.items():
        text = texts.get(post_id, "")
        lex_cats = lex_match(text)
        if not lex_cats:  # lexicon found nothing
            title = text[:120].replace("\n", " ")
            null_human.append((post_id, human_cats, title))

    print(f"\nLexicon-null but human-coded: {len(null_human)} posts")

    # --- Count which categories those posts were coded as ---
    cat_counts = defaultdict(int)
    for _, human_cats, _ in null_human:
        for c in human_cats:
            cat_counts[c] += 1

    lines = []
    lines.append(f"Lexicon null-mismatch analysis — Run 1")
    lines.append(f"Posts where lexicon=null but researcher coded ≥1 category: {len(null_human)}")
    lines.append("=" * 80)

    lines.append("\nWhich categories are these posts coded as? (sorted by count)")
    lines.append(f"{'Category':<35} {'Count':>6}  {'% of null-mismatches':>20}")
    lines.append("-" * 65)
    for cat, count in sorted(cat_counts.items(), key=lambda x: -x[1]):
        pct = count / len(null_human) * 100
        lines.append(f"{cat:<35} {count:>6}  {pct:>19.1f}%")

    lines.append("\n\nEXAMPLE POSTS (first 10 per category, lexicon missed these)")
    for cat in sorted(cat_counts, key=lambda x: -cat_counts[x]):
        examples = [(pid, t) for pid, hc, t in null_human if cat in hc][:10]
        lines.append(f"\n--- {cat} ({cat_counts[cat]} missed) ---")
        for pid, title in examples:
            lines.append(f"  [{pid}] {title[:100]}")

    output = "\n".join(lines)
    print("\n" + output)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nSaved to {OUT_PATH}")


if __name__ == "__main__":
    main()
