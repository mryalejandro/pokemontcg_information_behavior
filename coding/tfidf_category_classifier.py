"""
TF-IDF + Logistic Regression multi-label classifier for lexicon categories.

Trains one binary classifier per category on the 664-post hand-coded
validation sample, using 5-fold cross-validation to produce honest kappa
estimates. Then trains final models on all 664 posts and applies to the
full exchange corpus.

Usage:
    # Validate only (kappa comparison):
    python3 coding/tfidf_category_classifier.py --validate

    # Validate + run production on full corpus:
    python3 coding/tfidf_category_classifier.py --produce

Outputs:
    data/tfidf_kappa_results.txt       — per-category kappa vs lexicon & LLM
    data/tfidf_production_results.csv  — per-post labels for full corpus
    data/tfidf_production_summary.txt  — category counts + yearly proportions
"""

import argparse
import csv
import re
import sqlite3
from collections import defaultdict

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import cohen_kappa_score

# ── paths ──────────────────────────────────────────────────────────────────────
DB_PATH         = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
HAND_CODING_CSV = "/Users/mary-annealejandro/Downloads/Coding_1113 - lexicon_validation_sample.csv"
ACTIVITY_CSV    = "/Volumes/Mary's Passport/thesis_pokemontcg/data/classifier_activity_merged.csv"
LLM_KAPPA_PATH  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/llm_lexicon_kappa.txt"
LEX_KAPPA_PATH  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/lexicon_kappa_run2.txt"
OUT_KAPPA       = "/Volumes/Mary's Passport/thesis_pokemontcg/data/tfidf_kappa_results.txt"
OUT_CSV         = "/Volumes/Mary's Passport/thesis_pokemontcg/data/tfidf_production_results.csv"
OUT_SUMMARY     = "/Volumes/Mary's Passport/thesis_pokemontcg/data/tfidf_production_summary.txt"

CAT_IDS = [
    "C01_care_repair", "C02_availability", "C03_provenance",
    "C04_value_pricing", "C05_authenticity", "C07_hobby_history",
    "C08_display_organisation", "C09_marketplace", "C10_networking",
    "C11_peer_interests", "C12_objects_peer", "C13_condition_grading",
    "P01_rules", "P02_card_interactions", "P03_staying_current",
    "P04_deck_construction", "P06_expansion_set",
]

CAT_LABELS = {
    "C01_care_repair":        "Care & repair",
    "C02_availability":       "Availability",
    "C03_provenance":         "Provenance & object identity",
    "C04_value_pricing":      "Value & pricing",
    "C05_authenticity":       "Authenticity",
    "C07_hobby_history":      "Hobby history",
    "C08_display_organisation": "Display & organisation",
    "C09_marketplace":        "Marketplace navigation",
    "C10_networking":         "Networking",
    "C11_peer_interests":     "Peer interests",
    "C12_objects_peer":       "Objects for peers",
    "C13_condition_grading":  "Condition & grading",
    "P01_rules":              "Rules & gameplay",
    "P02_card_interactions":  "Card interactions",
    "P03_staying_current":    "Staying current",
    "P04_deck_construction":  "Deck construction",
    "P06_expansion_set":      "Expansion set knowledge",
}

# Reference kappas for comparison table
LEXICON_KAPPAS = {
    "C01_care_repair": 0.527, "C02_availability": 0.175,
    "C03_provenance": 0.095, "C04_value_pricing": 0.449,
    "C05_authenticity": 0.563, "C07_hobby_history": 0.126,
    "C08_display_organisation": 0.273, "C09_marketplace": 0.154,
    "C10_networking": 0.047, "C11_peer_interests": 0.036,
    "C12_objects_peer": -0.014, "C13_condition_grading": 0.701,
    "P01_rules": 0.079, "P02_card_interactions": 0.000,
    "P03_staying_current": -0.008, "P04_deck_construction": 0.634,
    "P06_expansion_set": 0.000,
}

LLM_KAPPAS = {
    "C01_care_repair": 0.803, "C02_availability": 0.436,
    "C03_provenance": 0.537, "C04_value_pricing": 0.605,
    "C05_authenticity": 0.860, "C07_hobby_history": 0.157,
    "C08_display_organisation": 0.266, "C09_marketplace": 0.452,
    "C10_networking": 0.353, "C11_peer_interests": 0.274,
    "C12_objects_peer": 0.663, "C13_condition_grading": 0.705,
    "P01_rules": 0.198, "P02_card_interactions": 0.446,
    "P03_staying_current": 0.136, "P04_deck_construction": 0.813,
    "P06_expansion_set": -0.003,
}


# ── data loading ───────────────────────────────────────────────────────────────

def load_hand_coded():
    """Load researcher labels from validation CSV. C13 read from notes column."""
    hand_coded = {}
    with open(HAND_CODING_CSV, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            notes = row.get("notes", "").strip().lower()
            if "cut" in notes or "not question" in notes:
                continue
            labels = {}
            for c in CAT_IDS:
                if c == "C13_condition_grading":
                    labels[c] = 1 if re.search(
                        r'\b(grading|graded|condition|grade|misprint|miscut|centering|psa|cgc|bgs|mint)\b',
                        notes
                    ) else 0
                else:
                    val = row.get(c, "").strip()
                    labels[c] = 1 if val == "1" else 0
            hand_coded[row["post_id"].strip()] = labels
    return hand_coded


def fetch_texts(post_ids, conn):
    """Fetch title + selftext for a list of post IDs from both tables."""
    placeholders = ",".join("?" * len(post_ids))
    rows = conn.execute(
        f"""SELECT id, title, selftext FROM posts WHERE id IN ({placeholders})
            UNION ALL
            SELECT id, title, selftext FROM posts_extended WHERE id IN ({placeholders})""",
        list(post_ids) + list(post_ids)
    ).fetchall()
    return {r[0]: (r[1] or "") + " " + (r[2] or "") for r in rows}


# ── cross-validated kappa ──────────────────────────────────────────────────────

def cross_validate_classifiers(texts, labels_dict, n_splits=5):
    """
    5-fold cross-validation per category.
    Returns dict: cat_id -> kappa on held-out predictions.
    """
    post_ids = list(texts.keys())
    X_raw = [texts[pid] for pid in post_ids]

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        min_df=2,
        max_features=50000,
        sublinear_tf=True,
    )
    X = vectorizer.fit_transform(X_raw)

    cv_kappas = {}
    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=42)

    for cat_id in CAT_IDS:
        y = np.array([labels_dict[pid][cat_id] for pid in post_ids])
        n_pos = y.sum()

        # Need at least 5 positives to stratify reliably
        if n_pos < 5:
            cv_kappas[cat_id] = None
            continue

        all_true, all_pred = [], []
        for train_idx, test_idx in skf.split(X, y):
            clf = LogisticRegression(
                class_weight="balanced",
                max_iter=1000,
                C=1.0,
                solver="lbfgs",
            )
            clf.fit(X[train_idx], y[train_idx])
            pred = clf.predict(X[test_idx])
            all_true.extend(y[test_idx].tolist())
            all_pred.extend(pred.tolist())

        # cohen_kappa_score requires at least 2 unique values in both
        if len(set(all_true)) < 2 or len(set(all_pred)) < 2:
            cv_kappas[cat_id] = 0.0
        else:
            cv_kappas[cat_id] = cohen_kappa_score(all_true, all_pred)

    return cv_kappas, vectorizer, post_ids, X, labels_dict


def train_final_classifiers(vectorizer, post_ids, X, labels_dict):
    """Train one final classifier per category on all labeled data."""
    classifiers = {}
    for cat_id in CAT_IDS:
        y = np.array([labels_dict[pid][cat_id] for pid in post_ids])
        if y.sum() < 5:
            classifiers[cat_id] = None
            continue
        clf = LogisticRegression(
            class_weight="balanced",
            max_iter=1000,
            C=1.0,
            solver="lbfgs",
        )
        clf.fit(X, y)
        classifiers[cat_id] = clf
    return classifiers


# ── production run ─────────────────────────────────────────────────────────────

def run_production(classifiers, vectorizer):
    """Classify all exchange posts and write per-post CSV + summary."""
    print("Loading exchange post IDs...")
    exchange_posts = {}
    with open(ACTIVITY_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["classifier_activity"] == "exchange":
                exchange_posts[row["post_id"]] = row.get("year", "")
    print(f"  Exchange posts: {len(exchange_posts):,}")

    conn = sqlite3.connect(DB_PATH)

    total = 0
    null_count = 0
    cat_counts = defaultdict(int)
    yearly_cats = defaultdict(lambda: defaultdict(int))
    yearly_total = defaultdict(int)

    print("Classifying posts...")
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as out_f:
        writer = csv.DictWriter(out_f, fieldnames=["post_id", "year"] + CAT_IDS)
        writer.writeheader()

        conn.execute("""
            CREATE TEMP VIEW all_posts AS
            SELECT id, title, selftext, created_utc FROM posts WHERE is_clean = 1
            UNION ALL
            SELECT id, title, selftext, created_utc FROM posts_extended WHERE is_clean = 1
        """)

        batch_size = 5000
        cursor = conn.execute("SELECT id, title, selftext, created_utc FROM all_posts")
        rows = cursor.fetchmany(batch_size)

        while rows:
            # Filter to exchange posts
            batch = [(r[0], (r[1] or "") + " " + (r[2] or ""), r[3])
                     for r in rows if r[0] in exchange_posts]

            if batch:
                ids_b   = [b[0] for b in batch]
                texts_b = [b[1] for b in batch]
                utcs_b  = [b[2] for b in batch]

                X_batch = vectorizer.transform(texts_b)

                for i, post_id in enumerate(ids_b):
                    year = exchange_posts[post_id]
                    if not year and utcs_b[i]:
                        try:
                            import datetime
                            year = str(datetime.datetime.utcfromtimestamp(
                                int(utcs_b[i])).year)
                        except Exception:
                            year = ""

                    row_out = {"post_id": post_id, "year": year}
                    any_match = False
                    for cat_id in CAT_IDS:
                        clf = classifiers.get(cat_id)
                        if clf is None:
                            label = 0
                        else:
                            label = int(clf.predict(X_batch[i])[0])
                        row_out[cat_id] = label
                        if label:
                            any_match = True
                            cat_counts[cat_id] += 1
                            yearly_cats[year][cat_id] += 1

                    writer.writerow(row_out)
                    total += 1
                    if any_match:
                        yearly_total[year] += 1
                    else:
                        null_count += 1

            if total % 50000 == 0 and total > 0:
                print(f"  {total:,} processed...")

            rows = cursor.fetchmany(batch_size)

    conn.close()
    print(f"  Done. Total: {total:,}")

    # --- Summary ---
    lines = ["TF-IDF + LogReg production run",
             f"Total exchange posts: {total:,}",
             f"Null (no category): {null_count:,} ({null_count/total*100:.1f}%)",
             "=" * 80,
             "\nCATEGORY COUNTS",
             f"{'Category':<35} {'Label':<35} {'Hits':>8} {'%':>7}",
             "-" * 90]

    for cat_id in sorted(CAT_IDS, key=lambda c: -cat_counts[c]):
        pct = cat_counts[cat_id] / total * 100
        lines.append(f"{cat_id:<35} {CAT_LABELS[cat_id]:<35} {cat_counts[cat_id]:>8,} {pct:>6.1f}%")

    years = sorted(yearly_total.keys())
    lines += ["", "\nYEARLY PROPORTIONS (% of exchange posts matching each category)"]
    header = f"{'Year':<6} {'Total':>8}  " + "  ".join(f"{c[:6]:>7}" for c in CAT_IDS)
    lines += [header, "-" * len(header)]
    for year in years:
        yt = yearly_total[year]
        if not yt:
            continue
        row_str = f"{year:<6} {yt:>8}  "
        row_str += "  ".join(f"{yearly_cats[year][c]/yt*100:>6.1f}%" for c in CAT_IDS)
        lines.append(row_str)

    output = "\n".join(lines)
    print("\n" + output)
    with open(OUT_SUMMARY, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nCSV: {OUT_CSV}\nSummary: {OUT_SUMMARY}")


# ── main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--validate", action="store_true",
                        help="Run cross-validation and print kappa comparison")
    parser.add_argument("--produce", action="store_true",
                        help="Run validation then production on full corpus")
    args = parser.parse_args()

    if not args.validate and not args.produce:
        parser.print_help()
        return

    print("Loading hand-coded labels...")
    hand_coded = load_hand_coded()
    print(f"  Posts loaded: {len(hand_coded)}")

    print("Fetching post texts from database...")
    conn = sqlite3.connect(DB_PATH)
    texts = fetch_texts(list(hand_coded.keys()), conn)
    conn.close()
    print(f"  Texts retrieved: {len(texts)}")

    # Align: only posts with both label and text
    common = {pid: texts[pid] for pid in hand_coded if pid in texts}
    print(f"  Posts with text + labels: {len(common)}")

    print(f"\nRunning 5-fold cross-validation ({len(CAT_IDS)} categories)...")
    cv_kappas, vectorizer, post_ids, X, labels_dict = cross_validate_classifiers(
        common, hand_coded
    )

    # --- Kappa comparison table ---
    lines = [
        "TF-IDF + LogReg vs Lexicon vs LLM — Cohen's kappa",
        f"Cross-validation: 5-fold stratified (n={len(common)})",
        "=" * 90,
        f"{'Category':<32} {'TF-IDF (CV)':>12} {'Lexicon':>9} {'LLM':>9} {'Positives':>10}",
        "-" * 90,
    ]

    tfidf_vals, lex_vals, llm_vals = [], [], []
    for cat_id in CAT_IDS:
        k = cv_kappas.get(cat_id)
        lex_k = LEXICON_KAPPAS.get(cat_id, 0)
        llm_k = LLM_KAPPAS.get(cat_id, 0)
        n_pos = sum(hand_coded[pid][cat_id] for pid in common if pid in hand_coded)
        k_str = f"{k:.3f}" if k is not None else "  n/a"
        lines.append(f"{cat_id:<32} {k_str:>12} {lex_k:>9.3f} {llm_k:>9.3f} {n_pos:>10}")
        if k is not None:
            tfidf_vals.append(k)
            lex_vals.append(lex_k)
            llm_vals.append(llm_k)

    lines += [
        "-" * 90,
        f"{'Overall mean (reported)':<32} {np.mean(tfidf_vals):>12.3f} "
        f"{np.mean(lex_vals):>9.3f} {np.mean(llm_vals):>9.3f}",
        "",
        "Kappa benchmarks (Landis & Koch 1977):",
        "  <0.20 Slight  0.21-0.40 Fair  0.41-0.60 Moderate  0.61-0.80 Substantial  >0.80 Almost perfect",
        "",
        "Categories where TF-IDF beats lexicon:",
    ]
    for cat_id in CAT_IDS:
        k = cv_kappas.get(cat_id)
        if k is not None and k > LEXICON_KAPPAS.get(cat_id, 0):
            diff = k - LEXICON_KAPPAS[cat_id]
            lines.append(f"  {cat_id:<32} {k:.3f}  (lexicon: {LEXICON_KAPPAS[cat_id]:.3f}, +{diff:.3f})")

    output = "\n".join(lines)
    print("\n" + output)
    with open(OUT_KAPPA, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nKappa results saved to {OUT_KAPPA}")

    if args.produce:
        print("\nTraining final classifiers on all labeled data...")
        classifiers = train_final_classifiers(vectorizer, post_ids, X, labels_dict)
        active = sum(1 for c in classifiers.values() if c is not None)
        print(f"  Trained {active} classifiers ({len(CAT_IDS) - active} skipped — too few positives)")
        run_production(classifiers, vectorizer)


if __name__ == "__main__":
    main()
