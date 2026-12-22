"""
Null post vocabulary analysis — lexicon gap detection.

Finds exchange posts that match NO lexicon category (null posts), then
identifies vocabulary that is distinctive to those posts using the
Shen & Rudzicz (2017) discriminative principle:

    A term is only valid if its presence distinguishes the target.

Applied here in reverse: words that are high-frequency in null posts
AND low-frequency in category-matched posts = vocabulary the lexicon
is missing. These are candidates for:
  (a) expanding an existing category, or
  (b) creating a new category not in L&T / Walker

Procedure follows Graves et al. (2022): compute term frequency
distributions in a coded group, remove shared vocabulary, inspect
what remains.

Usage:
    python coding/null_post_analysis.py [--top N] [--min-freq F] [--ratio R]

Outputs:
    - data/null_post_vocab.txt (ranked candidate list)

References:
    Graves et al. (2022). Thematic analysis of Reddit content about
    buprenorphine-naloxone. J Addict Med, 16(4), 454-460.

    Shen & Rudzicz (2017). Detecting anxiety through Reddit. CLPsych 2017.
"""

import sqlite3
import csv
import re
import argparse
from collections import Counter

DB_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
CSV_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/classifier_activity_merged.csv"
OUT_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/null_post_vocab.txt"

# Run 1 lexicon — literature-only terms (must match lexicon_test.py)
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
    "P01_rules":                ["rules", "mechanics", "sideboards", "edge cases", "format",
                                 "rule changes", "gameplay", "terminology"],
    "P02_card_interactions":    ["work together"],
    "P03_staying_current":      ["newly issued", "tracking", "releases"],
    "P04_deck_construction":    ["deck", "selecting", "combining", "playing style", "opponent"],
    "P06_expansion_set":        ["storylines", "expansion"],
}

STOPWORDS = {
    "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your",
    "yours", "yourself", "yourselves", "he", "him", "his", "himself", "she",
    "her", "hers", "herself", "it", "its", "itself", "they", "them", "their",
    "theirs", "themselves", "what", "which", "who", "whom", "this", "that",
    "these", "those", "am", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "having", "do", "does", "did", "doing", "a", "an",
    "the", "and", "but", "if", "or", "because", "as", "until", "while", "of",
    "at", "by", "for", "with", "about", "against", "between", "into", "through",
    "during", "before", "after", "above", "below", "to", "from", "up", "down",
    "in", "out", "on", "off", "over", "under", "again", "further", "then",
    "once", "here", "there", "when", "where", "why", "how", "all", "both",
    "each", "few", "more", "most", "other", "some", "such", "no", "nor", "not",
    "only", "own", "same", "so", "than", "too", "very", "s", "t", "can",
    "will", "just", "don", "should", "now", "d", "ll", "m", "o", "re", "ve",
    "y", "ain", "aren", "couldn", "didn", "doesn", "hadn", "hasn", "haven",
    "isn", "ma", "mightn", "mustn", "needn", "shan", "shouldn", "wasn",
    "weren", "won", "wouldn", "also", "would", "could", "get", "got", "one",
    "like", "know", "think", "want", "make", "use", "see", "go", "im",
    "nbsp", "amp", "gt", "lt", "http", "www", "com",
    "card", "cards", "pokemon", "pokémon", "post", "anyone", "looking",
    "need", "help", "right", "good", "new", "people", "time", "way",
    "really", "much", "many", "every", "even", "still", "back", "going",
    "ve", "re", "ll", "doesn", "didn", "isn",
}


def compile_patterns(categories):
    import re
    compiled = {}
    for cat_id, terms in categories.items():
        compiled[cat_id] = [
            re.compile(r'\b' + re.escape(t) + r'\b', re.IGNORECASE)
            for t in terms
        ]
    return compiled


def matches_any(text, all_patterns):
    for patterns in all_patterns.values():
        if any(p.search(text) for p in patterns):
            return True
    return False


def tokenize(text):
    return [w for w in re.findall(r'\b[a-z]{3,}\b', text.lower())
            if w not in STOPWORDS]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=100,
                        help="Top N words to show per output section (default: 100)")
    parser.add_argument("--min-freq", type=int, default=10,
                        help="Minimum frequency in null posts (default: 10)")
    parser.add_argument("--ratio", type=float, default=2.0,
                        help="Min ratio null_freq/matched_freq to flag as distinctive (default: 2.0)")
    args = parser.parse_args()

    # Load exchange IDs
    print("Loading exchange post IDs...")
    exchange_ids = set()
    with open(CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["classifier_activity"] == "exchange":
                exchange_ids.add(row["post_id"])
    print(f"  Exchange posts: {len(exchange_ids):,}")

    # Compile lexicon patterns
    patterns = compile_patterns(CATEGORIES)

    # Scan corpus
    print("Scanning corpus...")
    null_freq = Counter()
    matched_freq = Counter()
    null_count = 0
    matched_count = 0

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, selftext FROM posts WHERE is_clean = 1")

    batch_size = 10000
    rows = cursor.fetchmany(batch_size)
    while rows:
        for post_id, title, selftext in rows:
            if post_id not in exchange_ids:
                continue
            text = (title or "") + " " + (selftext or "")
            tokens = tokenize(text)
            is_null = not matches_any(text, patterns)
            if is_null:
                null_count += 1
                null_freq.update(tokens)
            else:
                matched_count += 1
                matched_freq.update(tokens)
        rows = cursor.fetchmany(batch_size)
    conn.close()

    total = null_count + matched_count
    print(f"  Total exchange posts: {total:,}")
    print(f"  Null posts (no category match): {null_count:,} ({null_count/total*100:.1f}%)")
    print(f"  Category-matched posts:         {matched_count:,} ({matched_count/total*100:.1f}%)")

    # Normalise frequencies to rates (per 1000 tokens)
    null_total_tokens = sum(null_freq.values())
    matched_total_tokens = sum(matched_freq.values())

    # Shen & Rudzicz: find words distinctive to null posts
    # Score = (null_rate / matched_rate) — high score = concentrated in nulls
    candidates = []
    for word, null_count_w in null_freq.most_common():
        if null_count_w < args.min_freq:
            break
        null_rate = null_count_w / null_total_tokens * 1000
        matched_count_w = matched_freq.get(word, 0)
        matched_rate = (matched_count_w / matched_total_tokens * 1000) if matched_count_w > 0 else 0.001
        ratio = null_rate / matched_rate
        if ratio >= args.ratio:
            candidates.append((word, null_count_w, matched_count_w, ratio))

    # Sort by null frequency descending (most common in nulls first)
    candidates.sort(key=lambda x: x[1], reverse=True)

    # Build output
    lines = []
    lines.append("Null post vocabulary analysis")
    lines.append(f"Null posts: {null_count:,} | Category-matched: {matched_count:,} | "
                 f"Null rate: {null_count/total*100:.1f}%")
    lines.append(f"Filters: min_freq={args.min_freq}, min_ratio={args.ratio}, top={args.top}")
    lines.append("=" * 80)
    lines.append(
        "\nThese words appear disproportionately in posts that matched NO category.\n"
        "They are candidates for:\n"
        "  (a) expanding an existing category — assign to best-fit category\n"
        "  (b) creating a new category — if they form a coherent new information need\n"
    )
    lines.append(f"{'Word':<25} {'Null freq':>10} {'Matched freq':>13} {'Ratio':>8}")
    lines.append("-" * 60)
    for word, nf, mf, ratio in candidates[:args.top]:
        lines.append(f"{word:<25} {nf:>10,} {mf:>13,} {ratio:>8.1f}x")

    lines.append("\n\n--- TOP 50 RAW NULL FREQUENCIES (no ratio filter) ---")
    lines.append("(Words most common in null posts regardless of discrimination)")
    lines.append(f"{'Word':<25} {'Null freq':>10} {'Matched freq':>13}")
    lines.append("-" * 50)
    for word, nf in null_freq.most_common(50):
        mf = matched_freq.get(word, 0)
        lines.append(f"{word:<25} {nf:>10,} {mf:>13,}")

    output = "\n".join(lines)
    print("\n" + output)

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nSaved to {OUT_PATH}")


if __name__ == "__main__":
    main()
