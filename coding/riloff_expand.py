"""
Riloff & Shepherd (1996) corpus-frequency scoring for lexicon expansion.

Implements a theory-driven variant of the Riloff & Shepherd semantic lexicon
building algorithm. Categories and seed terms come from the deductive lexicon
(L&T 2009, Walker 2013). This script scores candidate expansion terms by
comparing their frequency in category-matched posts to their frequency in
the full exchange corpus.

Score(word, category) = P(word | category posts) / P(word | all posts)
  = (count in category posts / total tokens in category posts)
  / (count in all posts / total tokens in all posts)

A score > 1 means the word is more concentrated in category posts than expected.
Only words with score >= MIN_SCORE and frequency >= MIN_FREQ are shown.

After running: Mary reads each category's candidate list and decides which words
to add to the lexicon in lexicon_test.py as domain-validated expansions.

Usage:
    python coding/riloff_expand.py [--top N] [--min-score S] [--min-freq F]

Outputs:
    - Per-category ranked candidate list (stdout)
    - data/riloff_candidates.txt (same, saved)

References:
    Riloff, E., & Shepherd, J. (1996). A corpus-based approach for building
    semantic lexicons. In Proceedings of EMNLP 1996, pp. 117-124.

    Shen, D., & Rudzicz, F. (2017). Detecting anxiety through Reddit.
    CLPsych 2017. [discriminative threshold principle]
"""

import sqlite3
import csv
import re
import argparse
from collections import defaultdict, Counter

DB_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
CSV_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/classifier_activity_merged.csv"
OUT_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/riloff_candidates.txt"

# Seed lexicon — matches lexicon_test.py Run 1 (literature only, audited)
# Every term directly from L&T (2009) p.634-635 or Walker (2013) pp.79-88
SEED_TERMS = {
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

# All seed terms flattened — excluded from candidates (already in lexicon)
ALL_SEED_TERMS = set(term for terms in SEED_TERMS.values() for term in terms)

# Standard stopwords — excluded from candidates (not discriminative)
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
    # Card/post structural words — present everywhere, not discriminative
    "card", "cards", "pokemon", "pokémon", "post", "anyone", "looking",
    "need", "help", "right", "good", "new", "people", "time", "way",
    "really", "much", "many", "every", "even", "still", "back", "going",
    "ve", "re", "ll", "doesn", "didn", "isn",
}


def tokenize(text):
    """Lowercase, extract word tokens (letters only, length >= 3)."""
    return [w for w in re.findall(r'\b[a-z]{3,}\b', text.lower())
            if w not in STOPWORDS]


def matches_any_seed(text, patterns):
    """Return True if text matches any seed pattern for a category."""
    return any(p.search(text) for p in patterns)


def compile_patterns(terms):
    """Compile word-boundary patterns for a list of terms."""
    return [re.compile(r'\b' + re.escape(t) + r'\b', re.IGNORECASE) for t in terms]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=30,
                        help="Candidates per category to show (default: 30)")
    parser.add_argument("--min-score", type=float, default=2.0,
                        help="Minimum Riloff score to include (default: 2.0)")
    parser.add_argument("--min-freq", type=int, default=20,
                        help="Minimum frequency in category posts (default: 20)")
    args = parser.parse_args()

    # --- Load exchange post IDs ---
    print("Loading exchange post IDs...")
    exchange_ids = set()
    with open(CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["classifier_activity"] == "exchange":
                exchange_ids.add(row["post_id"])
    print(f"  Exchange posts: {len(exchange_ids):,}")

    # --- Compile seed patterns ---
    seed_patterns = {cat: compile_patterns(terms)
                     for cat, terms in SEED_TERMS.items()}

    # --- Counters ---
    # corpus_freq[word] = count across ALL exchange posts
    # cat_freq[cat][word] = count in posts matched by that category
    corpus_freq = Counter()
    cat_freq = {cat: Counter() for cat in SEED_TERMS}
    corpus_total_tokens = 0
    cat_total_tokens = {cat: 0 for cat in SEED_TERMS}
    total_posts = 0

    print("Scanning corpus...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT id, title, selftext FROM posts WHERE is_clean = 1")

    batch_size = 10000
    rows = cursor.fetchmany(batch_size)
    while rows:
        for post_id, title, selftext in rows:
            if post_id not in exchange_ids:
                continue
            total_posts += 1
            text = (title or "") + " " + (selftext or "")
            tokens = tokenize(text)

            # Corpus-level counts
            corpus_freq.update(tokens)
            corpus_total_tokens += len(tokens)

            # Category-level counts — only for matched posts
            for cat, patterns in seed_patterns.items():
                if matches_any_seed(text, patterns):
                    cat_freq[cat].update(tokens)
                    cat_total_tokens[cat] += len(tokens)

        rows = cursor.fetchmany(batch_size)
    conn.close()

    print(f"  Posts processed: {total_posts:,}")
    print(f"  Corpus tokens:   {corpus_total_tokens:,}\n")

    # --- Score and rank candidates ---
    lines = []
    lines.append(f"Riloff & Shepherd expansion candidates")
    lines.append(f"Exchange posts: {total_posts:,} | Corpus tokens: {corpus_total_tokens:,}")
    lines.append(f"Filters: min_score={args.min_score}, min_freq={args.min_freq}, top={args.top}")
    lines.append("=" * 80)

    for cat in SEED_TERMS:
        n_cat_posts = sum(1 for _ in [0])  # just for label
        total_cat = cat_total_tokens[cat]
        if total_cat == 0:
            lines.append(f"\n{cat}: NO MATCHED POSTS")
            continue

        candidates = []
        for word, cat_count in cat_freq[cat].items():
            # Skip if already in lexicon, is a seed term, or is a stopword
            if word in ALL_SEED_TERMS:
                continue
            if cat_count < args.min_freq:
                continue

            corp_count = corpus_freq[word]
            if corp_count == 0:
                continue

            # Riloff score: relative concentration in category vs. corpus
            p_word_given_cat = cat_count / total_cat
            p_word_in_corpus = corp_count / corpus_total_tokens
            score = p_word_given_cat / p_word_in_corpus

            if score >= args.min_score:
                candidates.append((word, score, cat_count, corp_count))

        candidates.sort(key=lambda x: x[1], reverse=True)
        top = candidates[:args.top]

        seed_display = ", ".join(SEED_TERMS[cat])
        lines.append(f"\n{cat}")
        lines.append(f"  Seeds: {seed_display}")
        lines.append(f"  Category tokens: {total_cat:,}")
        lines.append(f"  {'Candidate':<25} {'Score':>8} {'In-cat':>8} {'Corpus':>8}")
        lines.append(f"  {'-'*55}")
        if top:
            for word, score, cat_count, corp_count in top:
                lines.append(f"  {word:<25} {score:>8.2f} {cat_count:>8,} {corp_count:>8,}")
        else:
            lines.append("  (no candidates above threshold)")

    output = "\n".join(lines)
    print(output)

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nSaved to {OUT_PATH}")


if __name__ == "__main__":
    main()
