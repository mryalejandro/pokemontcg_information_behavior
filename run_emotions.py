"""
run_emotions.py
===============
Scores posts and comments using GoEmotions multi-label emotion classification.

Model: SamLowe/roberta-base-go_emotions
    - RoBERTa-base fine-tuned on the GoEmotions dataset (Demszky et al., 2020)
    - Multi-label: one text can have several emotions simultaneously
    - 28 output labels: 27 emotions + neutral
    - ~900K downloads/month on Hugging Face

Labels (27 emotions + neutral):
    admiration, amusement, anger, annoyance, approval, caring, confusion,
    curiosity, desire, disappointment, disapproval, disgust, embarrassment,
    excitement, fear, gratitude, grief, joy, love, nervousness, optimism,
    pride, realization, relief, remorse, sadness, surprise, neutral

Output columns (written to posts_bertopic or comments_sentiment):
    top_emotion    — single highest-scoring emotion label
    emotion_labels — JSON array of all emotions above THRESHOLD (multi-label)
    emotion_scores — JSON array of corresponding scores (same order)

Usage
-----
    # Score posts (reads from posts_bertopic.clean_text)
    python run_emotions.py --db thesis_pokemon.db --target posts

    # Score comments (reads from comments_sentiment.clean_text)
    python run_emotions.py --db thesis_pokemon.db --target comments

    # Test with a small sample first
    python run_emotions.py --db thesis_pokemon.db --target posts --limit 500

    # Dry run — count unscored rows, no scoring
    python run_emotions.py --db thesis_pokemon.db --target posts --dry-run

Requirements
------------
    pip install transformers torch
"""

import sqlite3
import argparse
import logging
import json

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("emotions.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────────────

MODEL_NAME = "SamLowe/roberta-base-go_emotions"
THRESHOLD  = 0.3    # minimum score for a label to be included in emotion_labels
                    # standard threshold for GoEmotions multi-label output

# ── Database ───────────────────────────────────────────────────────────────────

def get_db(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=60)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    return con


def ensure_emotion_columns(con: sqlite3.Connection, table: str) -> None:
    """Add emotion columns to table if they don't exist yet."""
    existing = {row[1] for row in con.execute(f"PRAGMA table_info({table})")}
    cols = {
        "top_emotion":    "TEXT",
        "emotion_labels": "TEXT",
        "emotion_scores": "TEXT",
    }
    for col, dtype in cols.items():
        if col not in existing:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {dtype}")
            log.info("Added column %s to %s", col, table)
    con.commit()


def get_id_column(table: str) -> str:
    return "post_id" if table == "posts_bertopic" else "comment_id"


def count_unscored(con: sqlite3.Connection, table: str) -> int:
    return con.execute(
        f"SELECT COUNT(*) FROM {table} WHERE top_emotion IS NULL"
    ).fetchone()[0]


def fetch_unscored(con: sqlite3.Connection, table: str,
                   limit: int | None = None):
    id_col = get_id_column(table)
    q = f"SELECT {id_col}, clean_text FROM {table} WHERE top_emotion IS NULL"
    if limit:
        q += f" LIMIT {limit}"
    return con.execute(q)


def write_scores(con: sqlite3.Connection, table: str,
                 rows: list[tuple]) -> None:
    """Write (top_emotion, emotion_labels, emotion_scores, id) back to table."""
    id_col = get_id_column(table)
    con.executemany(
        f"UPDATE {table} "
        f"SET top_emotion = ?, emotion_labels = ?, emotion_scores = ? "
        f"WHERE {id_col} = ?",
        rows,
    )
    con.commit()


# ── Emotion scoring ────────────────────────────────────────────────────────────

def load_pipeline():
    from transformers import pipeline
    log.info("Loading model: %s", MODEL_NAME)
    pipe = pipeline(
        "text-classification",
        model=MODEL_NAME,
        tokenizer=MODEL_NAME,
        max_length=512,
        truncation=True,
        top_k=None,      # return scores for ALL 28 labels
        device=-1,       # CPU; change to 0 for CUDA GPU
    )
    log.info("Model loaded.")
    return pipe


def score_batch(pipe, texts: list[str]) -> list[tuple[str, str, str]]:
    """
    Score a batch of texts.
    Returns list of (top_emotion, emotion_labels_json, emotion_scores_json).
    """
    results = pipe(texts, batch_size=len(texts))
    output = []
    for result in results:
        # result is a list of {label, score} dicts for all 28 labels
        # Sort by score descending
        sorted_r = sorted(result, key=lambda x: x["score"], reverse=True)

        top_emotion = sorted_r[0]["label"]

        # Keep all labels above threshold
        above = [(r["label"], round(r["score"], 4))
                 for r in sorted_r if r["score"] >= THRESHOLD]

        if not above:
            # Fall back to top label even if below threshold
            above = [(sorted_r[0]["label"], round(sorted_r[0]["score"], 4))]

        labels = json.dumps([a[0] for a in above])
        scores = json.dumps([a[1] for a in above])

        output.append((top_emotion, labels, scores))
    return output


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Score posts or comments with GoEmotions emotion model."
    )
    parser.add_argument("--db",         required=True,
                        help="Path to SQLite database")
    parser.add_argument("--target",     required=True,
                        choices=["posts", "comments"],
                        help="Score 'posts' (posts_bertopic) or 'comments' (comments_sentiment)")
    parser.add_argument("--batch-size", type=int, default=64,
                        help="Texts per inference batch (default: 64)")
    parser.add_argument("--limit",      type=int, default=None,
                        help="Only score first N unscored rows (for testing)")
    parser.add_argument("--dry-run",    action="store_true",
                        help="Count unscored rows without scoring anything")
    args = parser.parse_args()

    table = "posts_bertopic" if args.target == "posts" else "comments_sentiment"
    log.info("Emotion scoring  target=%s  table=%s  db=%s",
             args.target, table, args.db)

    con = get_db(args.db)
    ensure_emotion_columns(con, table)

    n_unscored = count_unscored(con, table)
    log.info("Unscored rows in %s: %d", table, n_unscored)

    if args.dry_run:
        log.info("DRY RUN — no scoring performed.")
        con.close()
        return

    if n_unscored == 0:
        log.info("All rows already scored. Nothing to do.")
        con.close()
        return

    pipe = load_pipeline()

    total_scored = 0
    batch_ids    = []
    batch_texts  = []

    for row_id, clean_text in fetch_unscored(con, table, args.limit):
        batch_ids.append(row_id)
        batch_texts.append(clean_text)

        if len(batch_ids) >= args.batch_size:
            scored = score_batch(pipe, batch_texts)
            write_rows = [
                (top, labels, scores, rid)
                for (top, labels, scores), rid in zip(scored, batch_ids)
            ]
            write_scores(con, table, write_rows)
            total_scored += len(write_rows)

            if total_scored % 5_000 == 0:
                log.info("  Scored %d rows...", total_scored)

            batch_ids.clear()
            batch_texts.clear()

    # Final partial batch
    if batch_ids:
        scored = score_batch(pipe, batch_texts)
        write_rows = [
            (top, labels, scores, rid)
            for (top, labels, scores), rid in zip(scored, batch_ids)
        ]
        write_scores(con, table, write_rows)
        total_scored += len(write_rows)

    con.close()

    log.info("")
    log.info("=" * 50)
    log.info("EMOTION SCORING SUMMARY")
    log.info("=" * 50)
    log.info("  Rows scored  : %d", total_scored)
    log.info("  Target       : %s (%s)", args.target, table)
    log.info("  Model        : %s", MODEL_NAME)
    log.info("  Threshold    : %.2f", THRESHOLD)
    log.info("Done.")


if __name__ == "__main__":
    main()
