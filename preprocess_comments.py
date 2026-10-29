"""
preprocess_comments.py
======================
Preprocesses clean comments and populates the comments_sentiment table.
Links each comment to its parent post's topic_id from posts_bertopic.

Preprocessing (light — preserves sentiment signals):
    1. Filter is_clean = 1 comments only
    2. Exclude comments whose parent post is deleted (no topic possible)
    3. Remove URLs
    4. Remove non-ASCII / encoding artifacts
    5. Remove line breaks and extra whitespace
    6. Keep punctuation, emoticons, capitalisation — sentiment signals

Does NOT:
    - Lowercase (capitalisation carries sentiment: "THIS IS AMAZING")
    - Remove punctuation (!!!, ??? carry sentiment)
    - Remove stopwords
    - Lemmatize

Run AFTER run_bertopic.py — requires topic_id to be populated in posts_bertopic.

Usage
-----
    python preprocess_comments.py --db pokemontcg.db
    python preprocess_comments.py --db pokemontcg.db --dry-run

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
        logging.FileHandler("preprocess_comments.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────────────

MIN_TOKENS = 3    # shorter threshold than posts — comments are naturally shorter
BATCH_SIZE = 10_000

# ── Text cleaning ──────────────────────────────────────────────────────────────

RE_URL        = re.compile(r"http\S+|www\.\S+")
RE_REDDIT_REF = re.compile(r"\b[ru]/\w+")
RE_NON_ASCII  = re.compile(r"[^\x00-\x7F]+")
RE_WHITESPACE = re.compile(r"\s+")


def clean_text(body: str) -> str | None:
    """Light cleaning for sentiment analysis — preserves emotional signals."""
    text = body.strip()

    # Remove URLs
    text = RE_URL.sub(" ", text)

    # Remove Reddit mentions
    text = RE_REDDIT_REF.sub(" ", text)

    # Remove non-ASCII
    text = RE_NON_ASCII.sub(" ", text)

    # Collapse whitespace
    text = RE_WHITESPACE.sub(" ", text).strip()

    # Minimum token check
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


def check_topics_ready(con: sqlite3.Connection) -> bool:
    """Check that BERTopic has been run and topic_id is populated."""
    result = con.execute(
        "SELECT COUNT(*) FROM posts_bertopic WHERE topic_id IS NOT NULL"
    ).fetchone()[0]
    return result > 0


def fetch_clean_comments(con: sqlite3.Connection):
    """
    Yield clean comments joined to their parent post's topic_id.
    Excludes comments whose parent post has no topic assignment.
    """
    return con.execute("""
        SELECT
            c.id,
            c.author_fullname,
            c.body,
            c.created_utc,
            c.controversiality,
            REPLACE(c.link_id, 't3_', '') as post_id,
            p.topic_id
        FROM comments c
        JOIN posts_bertopic p ON p.post_id = REPLACE(c.link_id, 't3_', '')
        WHERE c.is_clean = 1
          AND p.topic_id IS NOT NULL
    """)


def populate_table(con: sqlite3.Connection, dry_run: bool) -> dict:
    total    = 0
    inserted = 0
    skipped  = 0
    noise    = 0
    batch    = []

    for row in fetch_clean_comments(con):
        total += 1
        text = clean_text(row["body"])

        if text is None:
            skipped += 1
            continue

        is_noise = 1 if row["topic_id"] == -1 else 0
        if is_noise:
            noise += 1

        batch.append((
            row["id"],
            row["post_id"],
            row["topic_id"],
            is_noise,
            row["author_fullname"],
            text,
            row["created_utc"],
            row["controversiality"],
        ))
        inserted += 1

        if not dry_run and len(batch) >= BATCH_SIZE:
            con.executemany(
                "INSERT OR IGNORE INTO comments_sentiment "
                "(comment_id, post_id, topic_id, is_noise_topic, author_fullname, "
                " clean_text, created_utc, controversiality) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                batch,
            )
            con.commit()
            batch.clear()
            log.info("  Inserted %d rows so far...", inserted)

    # Final batch
    if not dry_run and batch:
        con.executemany(
            "INSERT OR IGNORE INTO comments_sentiment "
            "(comment_id, post_id, topic_id, is_noise_topic, author_fullname, "
            " clean_text, created_utc, controversiality) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            batch,
        )
        con.commit()

    return {"total": total, "inserted": inserted,
            "skipped": skipped, "noise": noise}


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Preprocess clean comments for sentiment analysis."
    )
    parser.add_argument("--db",      required=True, help="Path to SQLite database")
    parser.add_argument("--dry-run", action="store_true",
                        help="Count what would be inserted without writing")
    args = parser.parse_args()

    mode = "DRY RUN" if args.dry_run else "LIVE"
    log.info("Starting comment preprocessing  [%s]  db=%s", mode, args.db)

    con = get_db(args.db)

    if not check_topics_ready(con):
        log.error("topic_id is not populated in posts_bertopic.")
        log.error("Run run_bertopic.py first before preprocessing comments.")
        con.close()
        return

    counts = populate_table(con, args.dry_run)
    con.close()

    log.info("")
    log.info("=" * 50)
    log.info("PREPROCESSING SUMMARY")
    log.info("=" * 50)
    log.info("  Comments processed        : %d", counts["total"])
    log.info("  Inserted into table       : %d", counts["inserted"])
    log.info("  Skipped (< %d tokens)     : %d", MIN_TOKENS, counts["skipped"])
    log.info("  Noise topic (topic_id=-1) : %d", counts["noise"])
    log.info("Done.")


if __name__ == "__main__":
    main()
