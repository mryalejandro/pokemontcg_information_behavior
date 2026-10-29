"""
run_bertopic.py
===============
Runs BERTopic on the preprocessed posts in posts_bertopic_text table and
saves topic assignments back to the database.

Pipeline:
    1. Load clean_text from posts_bertopic_text
    2. Embed documents with sentence-transformers (all-MiniLM-L6-v2)
    3. Reduce dimensions with UMAP
    4. Cluster with HDBSCAN
    5. Represent topics with c-TF-IDF
    6. Save topic assignments back to posts_bertopic_text
    7. Export topic info (top words per topic) to CSV for manual inspection

Usage
-----
    python run_bertopic.py --db pokemontcg.db
    python run_bertopic.py --db pokemontcg.db --sample 10000  # quick test run

Requirements
------------
    pip install bertopic sentence-transformers umap-learn hdbscan
"""

import sqlite3
import argparse
import logging
import csv

import numpy as np
from pathlib import Path
from bertopic import BERTopic
from sentence_transformers import SentenceTransformer
from umap import UMAP
from hdbscan import HDBSCAN

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bertopic.log", encoding="utf-8"),
    ],
)
log = logging.getLogger(__name__)

# ── Configuration ──────────────────────────────────────────────────────────────

EMBEDDING_MODEL    = "all-MiniLM-L6-v2"   # fast, well-tested on short texts
RANDOM_STATE       = 42                    # for reproducibility
EMBEDDINGS_PATH    = Path("bertopic_embeddings.npy")   # cached embeddings
EMBEDDINGS_IDX     = Path("bertopic_embeddings_index.npy")  # matching post_ids
MODEL_PATH         = "bertopic_model"      # saved BERTopic model directory

# UMAP parameters
UMAP_N_NEIGHBORS  = 15
UMAP_N_COMPONENTS = 5
UMAP_MIN_DIST     = 0.0

# HDBSCAN parameters
HDBSCAN_MIN_CLUSTER_SIZE    = 50    # minimum posts to form a topic
HDBSCAN_MIN_SAMPLES         = 10

# ── Database ───────────────────────────────────────────────────────────────────

def get_db(path: str) -> sqlite3.Connection:
    con = sqlite3.connect(path, timeout=60)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    return con


def load_documents(con: sqlite3.Connection, sample: int | None = None):
    """Load post IDs, clean text, and timestamps from posts_bertopic_text."""
    query = "SELECT post_id, clean_text, created_utc FROM posts_bertopic_text"
    if sample:
        query += f" ORDER BY RANDOM() LIMIT {sample}"
    rows = con.execute(query).fetchall()
    post_ids    = [r[0] for r in rows]
    docs        = [r[1] for r in rows]
    timestamps  = [r[2] for r in rows]  # Unix epoch — for Topics over Time
    return post_ids, docs, timestamps


def ensure_topic_column(con: sqlite3.Connection) -> None:
    """Add topic_id column to posts_bertopic_text if it doesn't exist."""
    existing = {row[1] for row in con.execute("PRAGMA table_info(posts_bertopic_text)")}
    if "topic_id" not in existing:
        con.execute("ALTER TABLE posts_bertopic_text ADD COLUMN topic_id INTEGER")
        con.commit()
        log.info("Added topic_id column to posts_bertopic_text")


def save_topic_assignments(con: sqlite3.Connection,
                           post_ids: list, topics: list) -> None:
    """Write topic assignments back to posts_bertopic_text."""
    con.executemany(
        "UPDATE posts_bertopic_text SET topic_id = ? WHERE post_id = ?",
        [(int(t), pid) for t, pid in zip(topics, post_ids)],
    )
    con.commit()
    log.info("Saved %d topic assignments", len(post_ids))


# ── BERTopic ───────────────────────────────────────────────────────────────────

def build_model() -> BERTopic:
    umap_model = UMAP(
        n_neighbors=UMAP_N_NEIGHBORS,
        n_components=UMAP_N_COMPONENTS,
        min_dist=UMAP_MIN_DIST,
        metric="cosine",
        random_state=RANDOM_STATE,
    )
    hdbscan_model = HDBSCAN(
        min_cluster_size=HDBSCAN_MIN_CLUSTER_SIZE,
        min_samples=HDBSCAN_MIN_SAMPLES,
        metric="euclidean",
        cluster_selection_method="eom",
        prediction_data=True,
    )
    model = BERTopic(
        embedding_model=EMBEDDING_MODEL,
        umap_model=umap_model,
        hdbscan_model=hdbscan_model,
        language="english",
        calculate_probabilities=False,
        verbose=True,
    )
    return model


def export_topic_info(model: BERTopic, output_path: str) -> None:
    """Export topic info (top words + counts) to CSV for manual inspection."""
    topic_info = model.get_topic_info()
    topic_info.to_csv(output_path, index=False)
    log.info("Topic info exported to %s", output_path)


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        description="Run BERTopic on preprocessed posts."
    )
    parser.add_argument("--db",     required=True, help="Path to SQLite database")
    parser.add_argument("--sample", type=int, default=None,
                        help="Random sample size for a quick test run")
    args = parser.parse_args()

    log.info("Starting BERTopic  db=%s  sample=%s", args.db,
             args.sample or "all")

    con = get_db(args.db)

    # Load documents
    log.info("Loading documents from posts_bertopic_text...")
    post_ids, docs, timestamps = load_documents(con, args.sample)
    log.info("Loaded %d documents", len(docs))

    # Use cached embeddings if available and post_ids match
    embeddings = None
    if not args.sample and EMBEDDINGS_PATH.exists() and EMBEDDINGS_IDX.exists():
        cached_ids = np.load(EMBEDDINGS_IDX, allow_pickle=True).tolist()
        if cached_ids == post_ids:
            log.info("Loading cached embeddings from %s...", EMBEDDINGS_PATH)
            embeddings = np.load(EMBEDDINGS_PATH)
            log.info("Cached embeddings loaded: shape %s", embeddings.shape)
        else:
            log.warning("Cached embeddings post_id mismatch — re-embedding.")

    if embeddings is None:
        log.info("Computing embeddings with %s...", EMBEDDING_MODEL)
        from sentence_transformers import SentenceTransformer
        encoder = SentenceTransformer(EMBEDDING_MODEL)
        embeddings = encoder.encode(docs, show_progress_bar=True,
                                    batch_size=64, convert_to_numpy=True)
        if not args.sample:
            np.save(EMBEDDINGS_PATH, embeddings)
            np.save(EMBEDDINGS_IDX, np.array(post_ids, dtype=object))
            log.info("Embeddings saved to %s", EMBEDDINGS_PATH)

    # Build and run model
    log.info("Building BERTopic model...")
    model = build_model()

    log.info("Fitting BERTopic (UMAP → HDBSCAN → c-TF-IDF)...")
    topics, _ = model.fit_transform(docs, embeddings)

    # Summary
    topic_info = model.get_topic_info()
    n_topics   = len(topic_info[topic_info["Topic"] != -1])
    n_noise    = topic_info[topic_info["Topic"] == -1]["Count"].values[0] if -1 in topic_info["Topic"].values else 0

    log.info("")
    log.info("=" * 50)
    log.info("BERTOPIC RESULTS")
    log.info("=" * 50)
    log.info("  Documents         : %d", len(docs))
    log.info("  Topics found      : %d", n_topics)
    log.info("  Noise (topic -1)  : %d  (%.1f%%)", n_noise, 100 * n_noise / len(docs))
    log.info("")
    log.info("Top 10 topics by size:")
    for _, row in topic_info[topic_info["Topic"] != -1].head(10).iterrows():
        log.info("  Topic %3d  |  %5d docs  |  %s",
                 row["Topic"], row["Count"], row["Name"])

    # Save the fitted model for future reduction without re-fitting
    if not args.sample:
        log.info("Saving model to %s/...", MODEL_PATH)
        model.save(MODEL_PATH, serialization="safetensors",
                   save_ctfidf=True, save_embedding_model=EMBEDDING_MODEL)
        log.info("Model saved.")

    # Save assignments to DB
    ensure_topic_column(con)
    save_topic_assignments(con, post_ids, topics)

    # Export topic info to CSV
    output_csv = "bertopic_topics.csv"
    export_topic_info(model, output_csv)

    # Export Topics over Time to CSV
    log.info("Computing Topics over Time...")
    import pandas as pd
    timestamps_dt = pd.to_datetime(timestamps, unit="s")
    topics_over_time = model.topics_over_time(docs, timestamps_dt, nr_bins=20)
    topics_over_time.to_csv("bertopic_topics_over_time.csv", index=False)
    log.info("Topics over time exported to bertopic_topics_over_time.csv")

    con.close()
    log.info("Done. Review %s to label topics.", output_csv)


if __name__ == "__main__":
    main()
