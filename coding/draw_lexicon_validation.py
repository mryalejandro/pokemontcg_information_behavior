"""
Draw 200 random exchange posts for lexicon validation.

Outputs a CSV ready for hand-coding. Each row = one post.
You read each post and mark which categories apply (1 = yes, 0 = no).
Multi-label: a post can belong to multiple categories simultaneously.

After hand-coding, run compute_lexicon_kappa.py to compare your labels
against what the lexicon assigns → Cohen's kappa per category + overall.

Usage:
    python coding/draw_lexicon_validation.py

Output:
    data/lexicon_validation_sample.csv
"""

import sqlite3
import csv
import random

DB_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
CSV_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/classifier_activity_merged.csv"
OUT_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/lexicon_validation_sample.csv"

SAMPLE_N = 664  # 99% CI ±5% MOE, N=282,032 exchange posts (Cochran 1977)
RANDOM_SEED = 42

CATEGORIES = [
    "C01_care_repair",
    "C02_availability",
    "C03_provenance",
    "C04_value_pricing",
    "C05_authenticity",
    "C07_hobby_history",
    "C08_display_organisation",
    "C09_marketplace",
    "C10_networking",
    "C11_peer_interests",
    "C12_objects_peer",
    "P01_rules",
    "P02_card_interactions",
    "P03_staying_current",
    "P04_deck_construction",
    "P06_expansion_set",
]

def main():
    # Load exchange post IDs
    print("Loading exchange post IDs...")
    exchange_ids = set()
    with open(CSV_PATH, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["classifier_activity"] == "exchange":
                exchange_ids.add(row["post_id"])
    print(f"  Exchange posts available: {len(exchange_ids):,}")

    # Fetch all exchange posts from DB
    print("Fetching posts from database...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, title, selftext
        FROM posts
        WHERE is_clean = 1
    """)

    posts = []
    for post_id, title, selftext in cursor.fetchall():
        if post_id not in exchange_ids:
            continue
        # Truncate selftext for readability in CSV
        body = (selftext or "").strip()
        if len(body) > 500:
            body = body[:500] + "..."
        posts.append({
            "post_id": post_id,
            "title": (title or "").strip(),
            "selftext_preview": body,
        })
    conn.close()
    print(f"  Posts loaded: {len(posts):,}")

    # Draw random sample
    random.seed(RANDOM_SEED)
    sample = random.sample(posts, min(SAMPLE_N, len(posts)))
    sample.sort(key=lambda x: x["post_id"])
    print(f"  Sample drawn: {len(sample)}")

    # Write CSV
    fieldnames = ["post_id", "title", "selftext_preview"] + CATEGORIES + ["notes"]
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for post in sample:
            row = {**post}
            for cat in CATEGORIES:
                row[cat] = ""   # blank = not yet coded; fill with 1 or 0
            row["notes"] = ""
            writer.writerow(row)

    print(f"\nSaved to {OUT_PATH}")
    print(f"Open in Excel or Google Sheets.")
    print(f"For each post: read title + selftext_preview, fill each category column with 1 (yes) or 0 (no).")
    print(f"A post can have multiple 1s — this is multi-label coding.")


if __name__ == "__main__":
    main()
