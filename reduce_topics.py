"""
reduce_topics.py
================
Merges BERTopic topics down to a target number using cosine similarity
between topic embeddings — no re-fitting, no re-embedding needed.

How it works
------------
BERTopic represents each topic as a weighted average of its document
embeddings. reduce_topics() computes cosine similarity between all topic
representations and iteratively merges the most similar pair until the
target is reached. This is fast (~seconds) because the embeddings and
topic representations are already computed.

Requires (produced by run_bertopic.py):
    - bertopic_model/       — saved fitted BERTopic model
    - bertopic_embeddings.npy — pre-computed document embeddings
    - bertopic_embeddings_index.npy — post_ids matching the embeddings

Usage
-----
    python reduce_topics.py --db pokemontcg.db --nr-topics 50
    python reduce_topics.py --db pokemontcg.db --nr-topics 30 --dry-run

Requirements
------------
    pip install bertopic sentence-transformers
"""

import sqlite3
import argparse
import logging
import numpy as np
from pathlib import Path
from bertopic import BERTopic

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bertopic.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

EMBEDDINGS_PATH = Path("bertopic_embeddings.npy")
EMBEDDINGS_IDX  = Path("bertopic_embeddings_index.npy")
MODEL_PATH      = "bertopic_model"

# ── Database ───────────────────────────────────────────────────────────────────

def get_db(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=60)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    return con


def load_documents_ordered(con: sqlite3.Connection,
                            post_ids: list[str]) -> list[str]:
    """
    Load clean_text in the same order as post_ids.
    This is required — reduce_topics() needs docs aligned with embeddings.
    """
    id_to_text = dict(con.execute(
        "SELECT post_id, clean_text FROM posts_bertopic"
    ).fetchall())
    return [id_to_text[pid] for pid in post_ids if pid in id_to_text]


def save_topic_assignments(con: sqlite3.Connection,
                           post_ids: list, topics: list) -> None:
    con.executemany(
        "UPDATE posts_bertopic SET topic_id = ? WHERE post_id = ?",
        [(int(t), pid) for t, pid in zip(topics, post_ids)],
    )
    con.commit()
    log.info("Saved %d topic assignments to posts_bertopic", len(post_ids))


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Reduce BERTopic topics to a target count via merging."
    )
    parser.add_argument("--db",        required=True, help="Path to SQLite database")
    parser.add_argument("--nr-topics", type=int, required=True,
                        help="Target number of topics after reduction (excl. noise)")
    parser.add_argument("--dry-run",   action="store_true",
                        help="Show what reduction would do — no DB writes")
    args = parser.parse_args()

    log.info("Topic reduction  target=%d  db=%s", args.nr_topics, args.db)

    # ── Load model ──────────────────────────────────────────────
    if not Path(MODEL_PATH).exists():
        log.error("Model not found at '%s/'", MODEL_PATH)
        log.error("Re-run run_bertopic.py first — it now saves the model.")
        return

    log.info("Loading saved BERTopic model from %s/...", MODEL_PATH)
    model = BERTopic.load(MODEL_PATH)
    log.info("Model loaded.")

    # ── Load embeddings ─────────────────────────────────────────
    if not EMBEDDINGS_PATH.exists() or not EMBEDDINGS_IDX.exists():
        log.error("Embeddings not found (%s / %s)", EMBEDDINGS_PATH, EMBEDDINGS_IDX)
        log.error("Re-run run_bertopic.py first — it now saves embeddings.")
        return

    log.info("Loading embeddings from %s...", EMBEDDINGS_PATH)
    embeddings = np.load(EMBEDDINGS_PATH)
    post_ids   = np.load(EMBEDDINGS_IDX, allow_pickle=True).tolist()
    log.info("Embeddings shape: %s", embeddings.shape)

    # ── Load documents (must match embedding order) ─────────────
    con = get_db(args.db)
    log.info("Loading documents from posts_bertopic...")
    docs = load_documents_ordered(con, post_ids)
    log.info("Loaded %d documents", len(docs))

    if len(docs) != len(post_ids):
        log.error("Document count mismatch: %d docs vs %d post_ids",
                  len(docs), len(post_ids))
        con.close()
        return

    # ── Current state ────────────────────────────────────────────
    topic_info_before = model.get_topic_info()
    n_before = len(topic_info_before[topic_info_before["Topic"] != -1])
    n_noise_before = (topic_info_before[topic_info_before["Topic"] == -1]["Count"].values[0]
                      if -1 in topic_info_before["Topic"].values else 0)

    log.info("")
    log.info("BEFORE reduction:")
    log.info("  Topics : %d", n_before)
    log.info("  Noise  : %d  (%.1f%%)", n_noise_before,
             100 * n_noise_before / len(docs))

    if args.nr_topics >= n_before:
        log.warning("Target %d >= current %d — nothing to reduce.",
                    args.nr_topics, n_before)
        con.close()
        return

    # ── Reduce ───────────────────────────────────────────────────
    log.info("")
    log.info("Reducing %d → %d topics...", n_before, args.nr_topics)
    model.reduce_topics(docs, nr_topics=args.nr_topics)
    new_topics = model.topics_
    log.info("Reduction complete.")

    # ── After state ──────────────────────────────────────────────
    topic_info_after = model.get_topic_info()
    n_after = len(topic_info_after[topic_info_after["Topic"] != -1])
    n_noise_after = (topic_info_after[topic_info_after["Topic"] == -1]["Count"].values[0]
                     if -1 in topic_info_after["Topic"].values else 0)

    log.info("")
    log.info("=" * 50)
    log.info("REDUCTION SUMMARY")
    log.info("=" * 50)
    log.info("  Topics before  : %d", n_before)
    log.info("  Topics after   : %d", n_after)
    log.info("  Noise before   : %d  (%.1f%%)", n_noise_before,
             100 * n_noise_before / len(docs))
    log.info("  Noise after    : %d  (%.1f%%)", n_noise_after,
             100 * n_noise_after / len(docs))
    log.info("")
    log.info("Top 15 topics after reduction:")
    for _, row in topic_info_after[topic_info_after["Topic"] != -1].head(15).iterrows():
        log.info("  Topic %3d  |  %6d docs  |  %s",
                 row["Topic"], row["Count"], row["Name"])

    if args.dry_run:
        log.info("")
        log.info("DRY RUN — no changes written to DB.")
        con.close()
        return

    # ── Save back to DB ──────────────────────────────────────────
    log.info("")
    log.info("Writing reduced topic assignments to posts_bertopic...")
    save_topic_assignments(con, post_ids, new_topics)

    # Export updated topic info CSV
    topic_info_after.to_csv("bertopic_topics_reduced.csv", index=False)
    log.info("Reduced topic info exported to bertopic_topics_reduced.csv")

    # Save updated model
    log.info("Saving reduced model to %s/...", MODEL_PATH)
    from bertopic import BERTopic as _BERTopic
    model.save(MODEL_PATH, serialization="safetensors",
               save_ctfidf=True, save_embedding_model=True)
    log.info("Model saved.")

    con.close()
    log.info("Done. Review bertopic_topics_reduced.csv to label topics.")


if __name__ == "__main__":
    main()
