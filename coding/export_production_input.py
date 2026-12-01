"""
export_production_input.py
==========================
Builds two input CSVs for the Qwen production topic classification run:

1. circular_91.csv   — 91 posts from the original codebook-development set
                       (hand_topic labels included; circular but interesting)
2. production_7887.csv — full 7,887 exchange posts (no hand labels)

Both CSVs include title + selftext fetched from the database.
Feed either into llm_topic_together.py via --input flag.

Usage:
    python3 export_production_input.py
"""

import csv
import os
import sqlite3

DB_PATH    = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
OUT_DIR    = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results"

HAIKU_CSV  = os.path.join(OUT_DIR, "haiku_topic_results_merged.csv")
OLD_CSV    = "/Volumes/Mary's Passport/thesis_pokemontcg/data/hand_coding/Coding_1113 - Validation Coding.csv"

OUT_CIRCULAR   = os.path.join(OUT_DIR, "circular_91_input.csv")
OUT_PRODUCTION = os.path.join(OUT_DIR, "production_7887_input.csv")

# old topic name → current canonical key
OLD_NAME_MAP = {
    '7_purchase_worth':  '7_investment_advice',
    '9_market_dynamics': '9_market_conditions',
    '12_card_art':       '12_card_aesthetics',
}

def fetch_bodies(con, post_ids):
    """Return {post_id: (title, selftext)} — queries posts then posts_extended."""
    result = {}
    batch_size = 500
    for table in ('posts', 'posts_extended'):
        for i in range(0, len(post_ids), batch_size):
            batch = post_ids[i:i+batch_size]
            placeholders = ','.join(['?'] * len(batch))
            rows = con.execute(
                f"SELECT id, title, selftext FROM {table} WHERE id IN ({placeholders})",
                batch
            ).fetchall()
            for pid, title, body in rows:
                if pid not in result:          # posts table takes priority
                    result[pid] = (title or '', body or '')
    return result

def main():
    con = sqlite3.connect(DB_PATH)

    # ── 1. circular_91 ────────────────────────────────────────────────────────
    with open(OLD_CSV, encoding='utf-8') as f:
        old_rows = [r for r in csv.DictReader(f) if r['hand_topic'].strip()]

    old_ids = [r['post_id'] for r in old_rows]
    bodies  = fetch_bodies(con, old_ids)

    with open(OUT_CIRCULAR, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['post_id','year','title','body','hand_topic'])
        w.writeheader()
        for r in old_rows:
            pid   = r['post_id']
            title, body = bodies.get(pid, (r.get('title',''), r.get('body','')))
            raw_topic   = r['hand_topic'].strip()
            hand_topic  = OLD_NAME_MAP.get(raw_topic, raw_topic)
            w.writerow({
                'post_id':    pid,
                'year':       r.get('year',''),
                'title':      title,
                'body':       body,
                'hand_topic': hand_topic,
            })
    print(f"circular_91:   {len(old_rows)} rows → {OUT_CIRCULAR}")

    # ── 2. production_7887 ────────────────────────────────────────────────────
    with open(HAIKU_CSV, encoding='utf-8') as f:
        prod_rows = list(csv.DictReader(f))

    prod_ids = [r['post_id'] for r in prod_rows]
    bodies   = fetch_bodies(con, prod_ids)

    found    = sum(1 for pid in prod_ids if pid in bodies)
    print(f"production:    {len(prod_rows)} post_ids, {found} found in DB")

    with open(OUT_PRODUCTION, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['post_id','year','title','body','hand_topic'])
        w.writeheader()
        for r in prod_rows:
            pid = r['post_id']
            title, body = bodies.get(pid, (r.get('title',''), ''))
            w.writerow({
                'post_id':    pid,
                'year':       r.get('year',''),
                'title':      title,
                'body':       body,
                'hand_topic': '',
            })
    print(f"production:    {len(prod_rows)} rows → {OUT_PRODUCTION}")
    con.close()

if __name__ == "__main__":
    main()
