"""
run_sentiment.py
================
Scores comments in comments_sentiment with a transformer-based sentiment model.

Model: cardiffnlp/twitter-roberta-base-sentiment-latest
    - Fine-tuned on ~124M tweets, then retrained on broader social media data
    - Three labels: Negative / Neutral / Positive
    - Strong on informal, short-form social media text (Reddit, Twitter)
    - Handles abbreviations, slang, light punctuation signals

Why NOT VADER:
    - VADER uses a lexicon built in 2014; misses Reddit/TCG slang
    - VADER scores are more sensitive to capitalisation tricks than meaning
    - Transformer models capture context (negation, sarcasm) better

Preprocessing (applied BEFORE scoring):
    - Truncate to 512 tokens (model hard limit — longer comments are rare)
    - No lowercasing — caps carry intensity ("AMAZING deal")
    - No punctuation removal — "!!!" is a sentiment signal
    - URLs/Reddit refs already stripped by preprocess_comments.py

Output columns (written back to comments_sentiment):
    - sentiment_label : 'positive' | 'neutral' | 'negative'
    - sentiment_score : float 0.0–1.0, confidence of the predicted label

Usage
-----
    python run_sentiment.py --db pokemontcg.db
    python run_sentiment.py --db pokemontcg.db --batch-size 256
    python run_sentiment.py --db pokemontcg.db --dry-run --limit 1000

Requirements
------------
    pip install transformers torch
    (or: pip install transformers tensorflow)
"""

import sqlite3
import argparse
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("comment_sentiment.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────────────

MODEL_NAME   = "cardiffnlp/twitter-roberta-base-sentiment-latest"
MAX_TOKENS   = 512       # transformer hard limit
LABEL_MAP    = {         # model output → stored label
    "positive": "positive",
    "neutral":  "neutral",
    "negative": "negative",
}

# ── Database ───────────────────────────────────────────────────────────────────

def get_db(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=60)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    return con


def count_unscored(con: sqlite3.Connection) -> int:
    return con.execute(
        "SELECT COUNT(*) FROM comments_sentiment WHERE sentiment_label IS NULL"
    ).fetchone()[0]


def fetch_unscored(con: sqlite3.Connection, limit: int | None = None):
    """Yield (comment_id, clean_text) for all unscored comments."""
    q = ("SELECT comment_id, clean_text FROM comments_sentiment "
         "WHERE sentiment_label IS NULL")
    if limit:
        q += f" LIMIT {limit}"
    return con.execute(q)


def write_scores(con: sqlite3.Connection,
                 rows: list[tuple[str, str, float]]) -> None:
    """Write (label, score, comment_id) back to comments_sentiment."""
    con.executemany(
        "UPDATE comments_sentiment "
        "SET sentiment_label = ?, sentiment_score = ? "
        "WHERE comment_id = ?",
        rows,
    )
    con.commit()


# ── Sentiment scoring ──────────────────────────────────────────────────────────

def load_pipeline():
    """Load the sentiment pipeline. Deferred import — avoids slow load at startup."""
    from transformers import pipeline
    log.info("Loading model: %s", MODEL_NAME)
    pipe = pipeline(
        "sentiment-analysis",
        model=MODEL_NAME,
        tokenizer=MODEL_NAME,
        max_length=MAX_TOKENS,
        truncation=True,
        device=-1,        # CPU; change to 0 for CUDA GPU
    )
    log.info("Model loaded.")
    return pipe


def score_batch(pipe, texts: list[str]) -> list[tuple[str, float]]:
    """
    Run the model on a batch of texts.
    Returns list of (label, score) tuples.
    """
    results = pipe(texts, batch_size=len(texts))
    output = []
    for r in results:
        raw_label = r["label"].lower()
        label = LABEL_MAP.get(raw_label, raw_label)
        score = round(r["score"], 4)
        output.append((label, score))
    return output


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Score comments in comments_sentiment with a sentiment model."
    )
    parser.add_argument("--db",         required=True, help="Path to SQLite database")
    parser.add_argument("--batch-size", type=int, default=128,
                        help="Comments per inference batch (default: 128)")
    parser.add_argument("--dry-run",    action="store_true",
                        help="Count unscored comments without scoring anything")
    parser.add_argument("--limit",      type=int, default=None,
                        help="Only score the first N unscored comments (for testing)")
    args = parser.parse_args()

    log.info("Starting sentiment scoring  db=%s", args.db)

    con = get_db(args.db)
    n_unscored = count_unscored(con)
    log.info("Unscored comments in comments_sentiment: %d", n_unscored)

    if args.dry_run:
        log.info("DRY RUN — no scoring performed.")
        con.close()
        return

    if n_unscored == 0:
        log.info("All comments already scored. Nothing to do.")
        con.close()
        return

    pipe = load_pipeline()

    total_scored = 0
    batch_ids    = []
    batch_texts  = []

    cursor = fetch_unscored(con, args.limit)

    for comment_id, clean_text in cursor:
        batch_ids.append(comment_id)
        batch_texts.append(clean_text)

        if len(batch_ids) >= args.batch_size:
            labels_scores = score_batch(pipe, batch_texts)
            write_rows = [
                (label, score, cid)
                for (label, score), cid in zip(labels_scores, batch_ids)
            ]
            write_scores(con, write_rows)
            total_scored += len(write_rows)

            if total_scored % 10_000 == 0 or total_scored == len(write_rows):
                log.info("  Scored %d comments...", total_scored)

            batch_ids.clear()
            batch_texts.clear()

    # Final partial batch
    if batch_ids:
        labels_scores = score_batch(pipe, batch_texts)
        write_rows = [
            (label, score, cid)
            for (label, score), cid in zip(labels_scores, batch_ids)
        ]
        write_scores(con, write_rows)
        total_scored += len(write_rows)

    con.close()

    log.info("")
    log.info("=" * 50)
    log.info("SENTIMENT SCORING SUMMARY")
    log.info("=" * 50)
    log.info("  Comments scored : %d", total_scored)
    log.info("  Model           : %s", MODEL_NAME)
    log.info("Done.")


if __name__ == "__main__":
    main()
