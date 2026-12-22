"""
clean.py
========
Cleans the r/PokemonTCG SQLite database in place by adding flag columns
to posts and comments. Does NOT delete rows — every decision is recorded
as a column so cleaning choices are transparent, reproducible, and
reversible.

Cleaning decisions (documented for methodology):
-------------------------------------------------
1. KNOWN BOT ACCOUNTS
   Posts and comments authored by explicitly known bot accounts
   (e.g. AutoModerator) are flagged with is_bot=1 and is_clean=0.
   No inference is used — only exact author name matches.

2. DELETED / REMOVED CONTENT
   [deleted] and [removed] body/selftext are flagged, not dropped.
   Row metadata (timestamp, score, thread context) is preserved.
   Rationale: the absence of content is itself a signal; dropping rows
   entirely would distort daily mention counts.

3. STICKIED MEGATHREADS
   Weekly "Pricing/Buying/Selling/Grading" megathreads are flagged
   with is_megathread=1. They are kept in full.
   Rationale: these threads contain high-density transactional discourse
   directly relevant to the thesis but differ structurally from organic
   posts. Flagging allows downstream analysis to include or exclude them.

4. EMPTY CONTENT
   Posts with empty selftext are NOT flagged — these are valid image/link
   posts where the title carries the content.
   Comments with empty or whitespace-only body ARE flagged.

Usage
-----
    python clean.py --db /Volumes/MySSD/pokemontcg_research/pokemontcg.db

    # Dry run — shows what would be flagged without writing anything:
    python clean.py --db pokemontcg.db --dry-run

Requirements
------------
    Standard library only (sqlite3, argparse, logging)
"""

import sqlite3
import argparse
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("clean.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

# ── Configuration ─────────────────────────────────────────────────────────────

# Explicitly known bot / automated accounts.
# Only exact author name matches are used — no inference.
# Extend this list if you discover more during analysis.
BOT_ACCOUNTS = {
    "AutoModerator",
    "Automoderator",         # capitalisation variant
    "BotDefense",
    "sneakpeek_bot",
    "vreddit_bot",
    "converter-bot",
    "reddit",
}

# Substrings in post titles that identify weekly megathreads (case-insensitive).
MEGATHREAD_KEYWORDS = [
    "weekly pricing",
    "buying/selling",
    "grading",
    "general questions",
    "weekly discussion",
    "weekly thread",
]


# ── Database helpers ──────────────────────────────────────────────────────────

def get_db(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=30)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    con.row_factory = sqlite3.Row
    return con


def add_column_if_missing(con: sqlite3.Connection, table: str,
                           column: str, col_type: str, default: str) -> None:
    existing = {row[1] for row in con.execute(f"PRAGMA table_info({table})")}
    if column not in existing:
        con.execute(
            f"ALTER TABLE {table} ADD COLUMN {column} {col_type} DEFAULT {default}"
        )
        log.info("  Added column %s.%s", table, column)


def ensure_flag_columns(con: sqlite3.Connection,
                         posts_table: str = "posts",
                         comments_table: str = "comments") -> None:
    """Add all flag columns if they don't already exist. Safe to re-run."""
    log.info("Ensuring flag columns exist …")

    add_column_if_missing(con, posts_table,    "is_bot",              "INTEGER", "0")
    add_column_if_missing(con, posts_table,    "is_deleted_content",  "INTEGER", "0")
    add_column_if_missing(con, posts_table,    "is_megathread",       "INTEGER", "0")
    add_column_if_missing(con, posts_table,    "is_clean",            "INTEGER", "1")

    add_column_if_missing(con, comments_table, "is_bot",              "INTEGER", "0")
    add_column_if_missing(con, comments_table, "is_deleted_content",  "INTEGER", "0")
    add_column_if_missing(con, comments_table, "is_empty_body",       "INTEGER", "0")
    add_column_if_missing(con, comments_table, "is_clean",            "INTEGER", "1")

    con.commit()


# ── Step 1: Known bot accounts ────────────────────────────────────────────────

def flag_bot_accounts(con: sqlite3.Connection, dry_run: bool,
                       posts_table: str = "posts",
                       comments_table: str = "comments") -> dict:
    """Flag posts and comments authored by explicitly known bot accounts."""
    placeholders = ",".join("?" * len(BOT_ACCOUNTS))
    params = list(BOT_ACCOUNTS)
    counts = {}

    for table in (posts_table, comments_table):
        condition = f"author IN ({placeholders})"
        if dry_run:
            counts[table] = con.execute(
                f"SELECT COUNT(*) FROM {table} WHERE {condition}", params
            ).fetchone()[0]
        else:
            cur = con.execute(
                f"UPDATE {table} SET is_bot=1, is_clean=0 WHERE {condition}", params
            )
            counts[table] = cur.rowcount

    if not dry_run:
        con.commit()
    # normalise keys so callers can use posts_table / comments_table
    return counts


# ── Step 2: Deleted / removed content ────────────────────────────────────────

def flag_deleted_content(con: sqlite3.Connection, dry_run: bool,
                          posts_table: str = "posts",
                          comments_table: str = "comments") -> dict:
    counts = {}

    post_condition    = "selftext IN ('[deleted]', '[removed]') OR author = '[deleted]'"
    comment_condition = "body IN ('[deleted]', '[removed]') OR author = '[deleted]'"

    if dry_run:
        counts["posts"]    = con.execute(f"SELECT COUNT(*) FROM {posts_table}    WHERE {post_condition}").fetchone()[0]
        counts["comments"] = con.execute(f"SELECT COUNT(*) FROM {comments_table} WHERE {comment_condition}").fetchone()[0]
    else:
        cur = con.execute(f"UPDATE {posts_table}    SET is_deleted_content=1, is_clean=0 WHERE {post_condition}")
        counts["posts"] = cur.rowcount
        cur = con.execute(f"UPDATE {comments_table} SET is_deleted_content=1, is_clean=0 WHERE {comment_condition}")
        counts["comments"] = cur.rowcount
        con.commit()

    return counts


# ── Step 3: Megathread flagging ───────────────────────────────────────────────

def flag_megathreads(con: sqlite3.Connection, dry_run: bool,
                      posts_table: str = "posts") -> dict:
    conditions = " OR ".join(["LOWER(title) LIKE ?"] * len(MEGATHREAD_KEYWORDS))
    params = [f"%{kw}%" for kw in MEGATHREAD_KEYWORDS]
    full_condition = f"(stickied = 1 OR author = 'AutoModerator') AND ({conditions})"

    if dry_run:
        count = con.execute(
            f"SELECT COUNT(*) FROM {posts_table} WHERE {full_condition}", params
        ).fetchone()[0]
    else:
        cur = con.execute(
            f"UPDATE {posts_table} SET is_megathread=1 WHERE {full_condition}", params
        )
        count = cur.rowcount
        con.commit()

    return {"posts": count}


# ── Step 4: Empty comment bodies ─────────────────────────────────────────────

def flag_empty_comments(con: sqlite3.Connection, dry_run: bool,
                         comments_table: str = "comments") -> dict:
    condition = "TRIM(body) = '' OR body IS NULL"

    if dry_run:
        count = con.execute(f"SELECT COUNT(*) FROM {comments_table} WHERE {condition}").fetchone()[0]
    else:
        cur = con.execute(
            f"UPDATE {comments_table} SET is_empty_body=1, is_clean=0 WHERE {condition}"
        )
        count = cur.rowcount
        con.commit()

    return {"comments": count}


# ── Summary report ────────────────────────────────────────────────────────────

def print_summary(con: sqlite3.Connection, dry_run: bool,
                   posts_table: str = "posts",
                   comments_table: str = "comments") -> None:
    prefix = "[DRY RUN] " if dry_run else ""

    total_posts    = con.execute(f"SELECT COUNT(*) FROM {posts_table}").fetchone()[0]
    total_comments = con.execute(f"SELECT COUNT(*) FROM {comments_table}").fetchone()[0]

    log.info("")
    log.info("%s%s", prefix, "=" * 55)
    log.info("%sCLEANING SUMMARY  [%s / %s]", prefix, posts_table, comments_table)
    log.info("%s%s", prefix, "=" * 55)

    if not dry_run:
        def pct(n, total): return f"{100*n/total:.1f}%" if total else "n/a"

        for label, table, total in [("POSTS", posts_table, total_posts),
                                     ("COMMENTS", comments_table, total_comments)]:
            log.info("%s%s  (total: %d)", prefix, label, total)

            n_bot = con.execute(f"SELECT COUNT(*) FROM {table} WHERE is_bot=1").fetchone()[0]
            log.info("%s  known bots           : %6d  (%s)", prefix, n_bot, pct(n_bot, total))

            n_del = con.execute(f"SELECT COUNT(*) FROM {table} WHERE is_deleted_content=1").fetchone()[0]
            log.info("%s  deleted/removed      : %6d  (%s)", prefix, n_del, pct(n_del, total))

            if table == posts_table:
                n_mega = con.execute(f"SELECT COUNT(*) FROM {posts_table} WHERE is_megathread=1").fetchone()[0]
                log.info("%s  megathread           : %6d  (%s)", prefix, n_mega, pct(n_mega, total))

            if table == comments_table:
                n_empty = con.execute(f"SELECT COUNT(*) FROM {comments_table} WHERE is_empty_body=1").fetchone()[0]
                log.info("%s  empty body           : %6d  (%s)", prefix, n_empty, pct(n_empty, total))

            n_clean = con.execute(f"SELECT COUNT(*) FROM {table} WHERE is_clean=1").fetchone()[0]
            log.info("%s  ── clean (is_clean=1): %6d  (%s)", prefix, n_clean, pct(n_clean, total))
            log.info("")


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Clean the r/PokemonTCG SQLite database by adding flag columns."
    )
    parser.add_argument("--db",      required=True, help="Path to SQLite database")
    parser.add_argument("--dry-run", action="store_true",
                        help="Show what would be flagged without writing anything")
    parser.add_argument("--suffix",  default="",
                        help="Table suffix to clean (e.g. '_extended' targets "
                             "posts_extended and comments_extended). Default: '' (original tables)")
    args = parser.parse_args()

    posts_table    = f"posts{args.suffix}"
    comments_table = f"comments{args.suffix}"

    mode = "DRY RUN" if args.dry_run else "LIVE"
    log.info("Starting cleaning  [%s]  db=%s  tables=%s/%s",
             mode, args.db, posts_table, comments_table)

    con = get_db(args.db)

    if not args.dry_run:
        ensure_flag_columns(con, posts_table, comments_table)

    log.info("── Step 1: Known bot accounts ──")
    bot_counts = flag_bot_accounts(con, args.dry_run, posts_table, comments_table)
    log.info("  Posts flagged: %d  |  Comments flagged: %d",
             bot_counts[posts_table], bot_counts[comments_table])

    log.info("── Step 2: Deleted / removed content ──")
    del_counts = flag_deleted_content(con, args.dry_run, posts_table, comments_table)
    log.info("  Posts flagged: %d  |  Comments flagged: %d",
             del_counts["posts"], del_counts["comments"])

    log.info("── Step 3: Megathread posts ──")
    mega_counts = flag_megathreads(con, args.dry_run, posts_table)
    log.info("  Posts flagged as megathread: %d", mega_counts["posts"])

    log.info("── Step 4: Empty comment bodies ──")
    empty_counts = flag_empty_comments(con, args.dry_run, comments_table)
    log.info("  Comments flagged: %d", empty_counts["comments"])

    print_summary(con, args.dry_run, posts_table, comments_table)
    con.close()
    log.info("Done.")


if __name__ == "__main__":
    main()
