"""
explore_ner.py
Run a pre-trained NER model (dslim/bert-base-NER) on a sample of
r/PokemonTCG posts and show what entity types come out.

This is exploratory — no output saved to database.
"""

import sqlite3
import re
from collections import Counter, defaultdict
from transformers import pipeline

DB = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
CSV = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/classifier_activity_fullcorpus_minilm_logreg4.csv"
MODEL = "dslim/bert-base-NER"
SAMPLE_N = 200  # posts to run through NER

# -----------------------------------------------------------------------
# 1. Pull a sample of exchange posts with full text
# -----------------------------------------------------------------------
def load_posts(n):
    import pandas as pd
    # Load exchange post IDs from classifier output
    df = pd.read_csv(CSV)
    exchange_ids = df[df['classifier_activity'] == 'exchange']['post_id'].tolist()

    # Sample n IDs
    import random
    random.seed(42)
    sample_ids = random.sample(exchange_ids, min(n, len(exchange_ids)))
    placeholders = ','.join('?' * len(sample_ids))

    conn = sqlite3.connect(DB)
    cur = conn.cursor()
    cur.execute(f"""
        SELECT id,
               CASE
                 WHEN selftext IS NOT NULL
                      AND selftext NOT IN ('', '[removed]', '[deleted]')
                 THEN title || ' ' || selftext
                 ELSE title
               END AS text
        FROM posts
        WHERE id IN ({placeholders})
    """, sample_ids)
    rows = cur.fetchall()
    conn.close()
    return rows   # [(id, text), ...]


def clean(text):
    """Strip URLs and excess whitespace."""
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:512]   # bert max is 512 tokens; truncate here safely


# -----------------------------------------------------------------------
# 2. Run NER
# -----------------------------------------------------------------------
def run_ner(posts, model_name):
    print(f"Loading model: {model_name} ...")
    ner = pipeline("ner", model=model_name, aggregation_strategy="simple")
    print(f"Running NER on {len(posts)} posts ...\n")

    all_entities = []          # flat list of dicts
    post_entities = []         # one entry per post

    for post_id, raw_text in posts:
        text = clean(raw_text)
        try:
            ents = ner(text)
        except Exception as e:
            ents = []
        post_entities.append((post_id, text, ents))
        all_entities.extend(ents)

    return post_entities, all_entities


# -----------------------------------------------------------------------
# 3. Summarise
# -----------------------------------------------------------------------
def summarise(all_entities, post_entities):
    # Count by entity type
    type_counts = Counter(e["entity_group"] for e in all_entities)
    print("=== Entity type counts (across all posts) ===")
    for label, count in type_counts.most_common():
        print(f"  {label:8s}  {count}")

    # Top words per entity type
    by_type = defaultdict(list)
    for e in all_entities:
        word = e["word"].strip()
        if len(word) > 1:
            by_type[e["entity_group"]].append(word.lower())

    print("\n=== Top entities per type ===")
    for label in ["ORG", "PER", "LOC", "MISC"]:
        if label in by_type:
            top = Counter(by_type[label]).most_common(15)
            print(f"\n  {label}:")
            for word, cnt in top:
                print(f"    {cnt:4d}  {word}")

    # Show 10 example posts with their entities
    print("\n=== Example posts with entities ===")
    shown = 0
    for post_id, text, ents in post_entities:
        if ents and shown < 10:
            print(f"\n  POST: {text[:120]}")
            for e in ents:
                print(f"    [{e['entity_group']}] {e['word']!r}  (score={e['score']:.2f})")
            shown += 1


# -----------------------------------------------------------------------
# 4. Main
# -----------------------------------------------------------------------
if __name__ == "__main__":
    posts = load_posts(SAMPLE_N)
    print(f"Loaded {len(posts)} posts from database.\n")

    post_entities, all_entities = run_ner(posts, MODEL)

    print(f"\nTotal entities found: {len(all_entities)}\n")
    summarise(all_entities, post_entities)
