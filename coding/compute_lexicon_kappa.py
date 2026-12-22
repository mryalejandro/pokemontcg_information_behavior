"""
Compute Cohen's kappa between hand-coded validation sample and lexicon.
Run 3 lexicon: removes buy/sell/common from C04; adds phrase terms to C03/C04/C05;
adds C13 condition/grading (read from hand-coded notes column).

Usage:
    python coding/compute_lexicon_kappa.py

Input:
    data/lexicon_validation_sample.csv

Output:
    Printed table: per-category kappa + overall mean
    data/lexicon_kappa_run3.txt
"""

import sqlite3
import csv
import re
from collections import defaultdict

DB_PATH   = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
CSV_PATH  = "/Users/mary-annealejandro/Downloads/Coding_1113 - lexicon_validation_sample.csv"
OUT_PATH  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/lexicon_kappa_run3.txt"

# Run 3 lexicon — matches lexicon_test.py exactly
CATEGORIES = {
    "C01_care_repair": {
        "label": "Care & repair",
        "terms": ["care", "repair", "cleaning", "fixing", "damage",
                  "sleeve", "sleeves", "top loader", "toploader", "clean"]
    },
    "C02_availability": {
        "label": "Availability",
        "terms": ["available", "stores", "online"]
    },
    "C03_provenance": {
        "label": "Provenance & object identity",
        "terms": ["series", "country", "manufacturer", "history",
                  "identify", "identifying",
                  "what set", "help identify", "identification"]
    },
    "C04_value_pricing": {
        "label": "Value & pricing",
        "terms": ["rare", "worth", "price", "prices", "expensive", "market",
                  "how much", "price check", "going for"]
    },
    "C05_authenticity": {
        "label": "Authenticity",
        "terms": ["original", "genuine", "authentic",
                  "fake", "scam",
                  "real or fake", "is this fake", "is this real"]
    },
    "C07_hobby_history": {
        "label": "Hobby history",
        "terms": ["history", "collecting"]
    },
    "C08_display_organisation": {
        "label": "Display & organisation",
        "terms": ["display", "binder", "binders", "storage", "organizing", "organising"]
    },
    "C09_marketplace": {
        "label": "Marketplace navigation",
        "terms": ["bidding", "seller", "trustworthiness", "shipping"]
    },
    "C10_networking": {
        "label": "Networking",
        "terms": ["connect", "collectors", "finding"]
    },
    "C11_peer_interests": {
        "label": "Peer interests",
        "terms": ["interests", "preferences", "collectors", "trading"]
    },
    "C12_objects_peer": {
        "label": "Objects for peers",
        "terms": ["finding", "match", "sourcing"]
    },
    "P01_rules": {
        "label": "Rules & gameplay",
        "terms": ["rules", "mechanics", "sideboards", "edge cases", "format",
                  "rule changes", "gameplay", "terminology"]
    },
    "P02_card_interactions": {
        "label": "Card interactions",
        "terms": ["work together"]
    },
    "P03_staying_current": {
        "label": "Staying current",
        "terms": ["newly issued", "tracking", "releases"]
    },
    "P04_deck_construction": {
        "label": "Deck construction",
        "terms": ["deck", "selecting", "combining", "playing style", "opponent"]
    },
    "P06_expansion_set": {
        "label": "Expansion sets",
        "terms": ["storylines", "expansion"]
    },
    "C13_condition_grading": {
        "label": "Condition & grading",
        "terms": ["grading", "graded", "grade", "grades",
                  "psa", "cgc", "bgs",
                  "condition", "centering",
                  "misprint", "miscut",
                  "mint", "near mint",
                  "submission", "submit"]
    },
}


def build_patterns(categories):
    compiled = {}
    for cat_id, cat in categories.items():
        compiled[cat_id] = [
            re.compile(r'\b' + re.escape(t) + r'\b', re.IGNORECASE)
            for t in cat["terms"]
        ]
    return compiled


def lexicon_label(text, patterns):
    """Return dict of cat_id -> 1/0 based on lexicon match."""
    return {cat_id: int(any(p.search(text) for p in pats))
            for cat_id, pats in patterns.items()}


def cohen_kappa(labels_human, labels_lexicon):
    """
    Compute Cohen's kappa for a single binary category.
    labels_human, labels_lexicon: lists of 0/1
    """
    n = len(labels_human)
    assert n == len(labels_lexicon), "Length mismatch"

    tp = sum(h == 1 and l == 1 for h, l in zip(labels_human, labels_lexicon))
    tn = sum(h == 0 and l == 0 for h, l in zip(labels_human, labels_lexicon))
    fp = sum(h == 0 and l == 1 for h, l in zip(labels_human, labels_lexicon))
    fn = sum(h == 1 and l == 0 for h, l in zip(labels_human, labels_lexicon))

    p_observed = (tp + tn) / n

    p_human_pos    = (tp + fn) / n
    p_lexicon_pos  = (tp + fp) / n
    p_human_neg    = (tn + fp) / n
    p_lexicon_neg  = (tn + fn) / n
    p_expected = (p_human_pos * p_lexicon_pos) + (p_human_neg * p_lexicon_neg)

    if p_expected == 1.0:
        return 1.0  # perfect agreement by chance (all same label)

    kappa = (p_observed - p_expected) / (1 - p_expected)
    return kappa


def parse_c13_from_notes(notes_str):
    """Return 1 if notes mention condition/grading terms, 0 otherwise."""
    if not notes_str:
        return 0
    return 1 if re.search(r'\b(C13|grading|graded|condition|grade|psa|cgc|bgs|mint|centering|misprint|miscut)\b',
                           notes_str, re.IGNORECASE) else 0


def main():
    # --- Load hand-coded validation sample ---
    print("Loading hand-coded validation sample...")
    # Categories that have dedicated columns in the CSV (all except C13)
    csv_cat_ids = [c for c in CATEGORIES.keys() if c != "C13_condition_grading"]

    coded_rows = []
    with open(CSV_PATH, encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            coded_rows.append(row)   # blank = 0 (sparse positive coding)

    print(f"  Coded posts loaded: {len(coded_rows)}")
    if len(coded_rows) == 0:
        print("No fully coded posts found.")
        return

    # --- Fetch post text from database (posts + posts_extended) ---
    print("Fetching post text from database...")
    post_ids = [r["post_id"] for r in coded_rows]
    placeholders = ",".join("?" * len(post_ids))
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        f"""SELECT id, title, selftext FROM posts WHERE id IN ({placeholders})
            UNION ALL
            SELECT id, title, selftext FROM posts_extended WHERE id IN ({placeholders})""",
        post_ids + post_ids
    )
    post_texts = {row[0]: (row[1] or "") + " " + (row[2] or "")
                  for row in cursor.fetchall()}
    conn.close()
    print(f"  Posts retrieved: {len(post_texts)}")

    # --- Run lexicon on each post ---
    patterns = build_patterns(CATEGORIES)
    cat_ids  = list(CATEGORIES.keys())

    human_labels   = defaultdict(list)
    lexicon_labels = defaultdict(list)

    for row in coded_rows:
        pid  = row["post_id"]
        text = post_texts.get(pid, "")
        lex  = lexicon_label(text, patterns)

        for cat_id in cat_ids:
            if cat_id == "C13_condition_grading":
                human_val = parse_c13_from_notes(row.get("notes", ""))
            else:
                val = row.get(cat_id, "").strip()
                human_val = 1 if val == "1" else 0
            lexicon_val = lex[cat_id]
            human_labels[cat_id].append(human_val)
            lexicon_labels[cat_id].append(lexicon_val)

    # --- Compute kappa per category ---
    lines = []
    lines.append("Cohen's kappa: Run 3 lexicon vs. hand-coded (n={})".format(len(coded_rows)))
    lines.append("Run 3 changes: C04 removed buy/sell/common; C03/C04/C05 phrase terms added")
    lines.append("=" * 80)
    lines.append(f"{'Category':<32} {'Kappa':>7}  {'Human+':>7} {'Lex+':>6}  {'TP':>5} {'FP':>5} {'FN':>5}")
    lines.append("-" * 80)

    kappas = []
    for cat_id in cat_ids:
        h = human_labels[cat_id]
        l = lexicon_labels[cat_id]
        k = cohen_kappa(h, l)
        kappas.append(k)
        tp = sum(hv == 1 and lv == 1 for hv, lv in zip(h, l))
        fp = sum(hv == 0 and lv == 1 for hv, lv in zip(h, l))
        fn = sum(hv == 1 and lv == 0 for hv, lv in zip(h, l))
        lines.append(f"{cat_id:<32} {k:>7.3f}  {sum(h):>7} {sum(l):>6}  {tp:>5} {fp:>5} {fn:>5}")

    overall = sum(kappas) / len(kappas)
    lines.append("-" * 80)
    lines.append(f"{'Overall mean kappa':<40} {overall:>7.3f}")

    lines.append("\nKappa benchmarks (Landis & Koch 1977):")
    lines.append("  <0.20 Slight  0.21-0.40 Fair  0.41-0.60 Moderate  0.61-0.80 Substantial  >0.80 Almost perfect")

    lines.append("\nCategories at Moderate or above:")
    for cat_id, k in sorted(zip(cat_ids, kappas), key=lambda x: -x[1]):
        if k >= 0.41:
            bench = "Substantial" if k >= 0.61 else "Moderate"
            lines.append(f"  {cat_id:<32} {k:.3f}  {bench}")

    output = "\n".join(lines)
    print("\n" + output)

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nSaved to {OUT_PATH}")


if __name__ == "__main__":
    main()
