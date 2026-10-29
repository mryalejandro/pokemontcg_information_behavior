"""
preprocess_bertopic.py
======================
Preprocesses clean self-text posts (is_self=1) and populates the
posts_bertopic_text table with text ready for BERTopic topic modelling.

WHY TEXT POSTS ONLY (is_self=1):
    80% of r/PokemonTCG posts are image/link posts with no body text.
    BERTopic needs text to discover topics. The full posts_bertopic table
    (all posts) is preserved. This script writes to a separate table
    posts_bertopic_text for the two-stage topic pipeline:
        Stage 1 — fit BERTopic on posts_bertopic_text (topic discovery)
        Stage 2 — assign image posts via transform() using comment text

Preprocessing steps (light, as recommended for embedding-based models):
    1. Filter is_clean = 1 AND is_self = 1 posts only
    2. Concatenate title + selftext
    3. Lowercase
    4. Remove URLs
    5. Remove Reddit mentions (r/..., u/...)
    6. Remove non-ASCII / encoding artifacts
    7. Remove extra whitespace and line breaks
    8. Exclude documents under MIN_TOKENS tokens after cleaning

No lemmatization, no stopword removal, no domain keyword stripping.
BERTopic works on near-natural text — heavy preprocessing hurts embeddings.

Usage
-----
    python preprocess_bertopic.py --db thesis_pokemon.db
    python preprocess_bertopic.py --db thesis_pokemon.db --dry-run

Requirements
------------
    Standard library only (sqlite3, re, argparse, logging)
"""

import re
import sqlite3
import argparse
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("preprocess_bertopic.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────────────

MIN_TOKENS = 5   # documents with fewer tokens after cleaning are excluded

BATCH_SIZE = 10_000  # rows inserted per transaction

# ── Text cleaning ──────────────────────────────────────────────────────────────

# Compiled regex patterns for speed
RE_URL        = re.compile(r"http\S+|www\.\S+")
RE_REDDIT_REF = re.compile(r"\b[ru]/\w+")
RE_NON_ASCII  = re.compile(r"[^\x00-\x7F]+")
RE_WHITESPACE = re.compile(r"\s+")


def clean_text(title: str, selftext: str | None) -> str | None:
    """
    Combines title and selftext, applies light cleaning.
    Returns None if the result is too short to be useful.
    """
    # Combine title and selftext
    body = selftext if selftext and selftext.strip() else ""
    text = f"{title} {body}".strip()

    # Lowercase
    text = text.lower()

    # Remove URLs
    text = RE_URL.sub(" ", text)

    # Remove Reddit mentions (r/..., u/...)
    text = RE_REDDIT_REF.sub(" ", text)

    # Remove non-ASCII characters (encoding artifacts, emoji residue)
    text = RE_NON_ASCII.sub(" ", text)

    # Collapse whitespace and line breaks
    text = RE_WHITESPACE.sub(" ", text).strip()

    # Check minimum token count
    if len(text.split()) < MIN_TOKENS:
        return None

    return text


# ── Database ───────────────────────────────────────────────────────────────────

def get_db(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=60)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    con.row_factory = sqlite3.Row
    return con


def ensure_table(con: sqlite3.Connection) -> None:
    """Create posts_bertopic_text if it doesn't exist."""
    con.execute("""
        CREATE TABLE IF NOT EXISTS posts_bertopic_text (
            post_id         TEXT PRIMARY KEY,
            author_fullname TEXT,
            clean_text      TEXT NOT NULL,
            created_utc     INTEGER,
            link_flair_text TEXT,
            topic_id        INTEGER
        )
    """)
    con.execute("""
        CREATE INDEX IF NOT EXISTS idx_pbt_topic
        ON posts_bertopic_text (topic_id)
    """)
    con.execute("""
        CREATE INDEX IF NOT EXISTS idx_pbt_created
        ON posts_bertopic_text (created_utc)
    """)
    con.commit()


def fetch_clean_posts(con: sqlite3.Connection):
    """Yield clean self-text posts only (is_self=1)."""
    return con.execute("""
        SELECT id, author_fullname, title, selftext, created_utc, link_flair_text
        FROM posts
        WHERE is_clean = 1
          AND is_self = 1
    """)


def populate_table(con: sqlite3.Connection, dry_run: bool) -> dict:
    total     = 0
    inserted  = 0
    skipped   = 0
    batch     = []

    for row in fetch_clean_posts(con):
        total += 1
        text = clean_text(row["title"], row["selftext"])

        if text is None:
            skipped += 1
            continue

        batch.append((
            row["id"],
            row["author_fullname"],
            text,
            row["created_utc"],
            row["link_flair_text"],
        ))
        inserted += 1

        if not dry_run and len(batch) >= BATCH_SIZE:
            con.executemany(
                "INSERT OR IGNORE INTO posts_bertopic_text "
                "(post_id, author_fullname, clean_text, created_utc, link_flair_text) "
                "VALUES (?, ?, ?, ?, ?)",
                batch,
            )
            con.commit()
            batch.clear()
            log.info("  Inserted %d rows so far...", inserted)

    # Final batch
    if not dry_run and batch:
        con.executemany(
            "INSERT OR IGNORE INTO posts_bertopic_text "
            "(post_id, author_fullname, clean_text, created_utc, link_flair_text) "
            "VALUES (?, ?, ?, ?, ?)",
            batch,
        )
        con.commit()

    return {"total": total, "inserted": inserted, "skipped": skipped}


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Preprocess clean posts for BERTopic topic modelling."
    )
    parser.add_argument("--db",      required=True, help="Path to SQLite database")
    parser.add_argument("--dry-run", action="store_true",
                        help="Count what would be inserted without writing")
    args = parser.parse_args()

    mode = "DRY RUN" if args.dry_run else "LIVE"
    log.info("Starting preprocessing  [%s]  db=%s", mode, args.db)
    log.info("MIN_TOKENS = %d", MIN_TOKENS)

    con = get_db(args.db)
    if not args.dry_run:
        ensure_table(con)
    counts = populate_table(con, args.dry_run)
    con.close()

    log.info("")
    log.info("=" * 50)
    log.info("PREPROCESSING SUMMARY")
    log.info("=" * 50)
    log.info("  Clean posts processed : %d", counts["total"])
    log.info("  Inserted into table   : %d", counts["inserted"])
    log.info("  Skipped (< %d tokens) : %d", MIN_TOKENS, counts["skipped"])
    log.info("Done.")


if __name__ == "__main__":
    main()
