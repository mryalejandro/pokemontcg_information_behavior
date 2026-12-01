"""
zero_shot_topic.py
==================
Classifies exchange posts into 13 topics using zero-shot classification
(facebook/bart-large-mnli via HuggingFace transformers). Free, runs locally.

Zero-shot means: no training needed. You give it your topic descriptions and
it assigns probabilities across all 13 — same soft coding output as the LLM
approach, but free.

Install once:
  pip install transformers torch sentencepiece

Faster CPU-friendly alternative model (swap in MODEL below):
  cross-encoder/nli-MiniLM2-L6-H768   (~90MB, ~4x faster, slightly less accurate)

Modes:
  python3 zero_shot_topic.py validate      — runs on validation exchange posts
  python3 zero_shot_topic.py full_corpus   — runs on all exchange posts

Output matches llm_topic_results.csv format so calculate_kappa.py works unchanged.
"""

import sys
import csv
from transformers import pipeline

# ── Paths ─────────────────────────────────────────────────────────────────────
VALIDATION_IN  = "/Users/mary-annealejandro/Downloads/validation_exchange_posts.csv"
FULLCORPUS_IN  = "/Users/mary-annealejandro/Downloads/fullcorpus_exchange_posts.csv"
VALIDATION_OUT = "/Users/mary-annealejandro/Downloads/zero_shot_topic_validation.csv"
FULLCORPUS_OUT = "/Users/mary-annealejandro/Downloads/zero_shot_topic_fullcorpus.csv"

# Swap to smaller/faster model if CPU is slow:
# MODEL = "cross-encoder/nli-MiniLM2-L6-H768"
MODEL = "facebook/bart-large-mnli"

# ── Topic definitions (what the classifier sees as candidate labels) ───────────
# These are descriptive phrases, not just names — zero-shot works better with
# natural language descriptions that match how posts are phrased.
TOPIC_LABELS = {
    "1_deck_strategy":       "asking about deck building, competitive strategy, or card synergies for playing the game",
    "2_game_rules":          "asking about game rules, how to play, or getting started as a new player",
    "3_card_set_knowledge":  "asking about card sets, specific cards, card identification, or set contents",
    "4_card_value":          "asking how much a card is worth, its price, or whether to buy or sell",
    "5_card_grading":        "asking about professional card grading, grading services, or grading a specific card",
    "6_card_authenticity":   "asking if a card is real or fake, how to spot counterfeits, or card authentication",
    "7_purchase_worth":      "asking whether something is worth buying, where to buy, or for purchase recommendations",
    "8_platform_marketplace":"asking about where or how to sell, buy, or trade cards on specific platforms or marketplaces",
    "9_market_dynamics":     "asking about card market trends, price movements, or the state of the Pokemon card market",
    "10_reseller_scalper":   "asking about or discussing scalpers, resellers, or predatory market behavior",
    "11_card_physical_care": "asking about how to store, protect, sleeve, or physically care for cards",
    "12_card_art":           "asking about or appreciating card artwork, illustration style, or card aesthetics",
    "13_collecting_practice":"asking about collecting habits, collection organisation, binders, or the collecting hobby",
}

TOPIC_KEYS = list(TOPIC_LABELS.keys())
TOPIC_DESCS = list(TOPIC_LABELS.values())

TOPIC_TO_ORIENT = {
    '1':  'gameplay',   '2':  'gameplay',
    '3':  'collecting', '6':  'collecting', '11': 'collecting',
    '12': 'collecting', '13': 'collecting',
    '4':  'market',     '5':  'market',     '7':  'market',
    '8':  'market',     '9':  'market',     '10': 'market',
}

def top_topic_key(scores_dict):
    return max(scores_dict, key=scores_dict.get)

def scores_to_orientation(scores_dict):
    orient_scores = {'gameplay': 0, 'collecting': 0, 'market': 0}
    for key, score in scores_dict.items():
        num = key.split('_')[0]
        orient = TOPIC_TO_ORIENT.get(num, 'unclear')
        if orient in orient_scores:
            orient_scores[orient] += score
    return max(orient_scores, key=orient_scores.get)

def make_text(title, body):
    title = str(title or '').strip()
    body  = str(body  or '').strip()[:400]
    return f"{title}. {body}".strip()

def classify_posts(posts, out_path):
    print(f"Loading model: {MODEL}")
    print("(First run downloads the model — ~400MB for bart-large, ~90MB for MiniLM)")
    classifier = pipeline(
        "zero-shot-classification",
        model=MODEL,
        multi_label=True,   # assign probabilities to ALL topics, not just top 1
    )
    print(f"Classifying {len(posts)} posts...")

    results = []
    for i, post in enumerate(posts):
        text = make_text(post.get('title', ''), post.get('body', ''))
        out  = classifier(text, TOPIC_DESCS, multi_label=True)

        # map description back to topic key, normalise to sum=1
        raw_scores = dict(zip(
            [TOPIC_KEYS[TOPIC_DESCS.index(l)] for l in out['labels']],
            out['scores']
        ))
        total = sum(raw_scores.values())
        norm_scores = {k: round(v / total, 4) for k, v in raw_scores.items()}

        top_key    = top_topic_key(norm_scores)
        top_v      = norm_scores[top_key]
        orient     = scores_to_orientation(norm_scores)
        low_conf   = top_v < 0.4

        row = {
            'post_id':       post.get('post_id', ''),
            'year':          post.get('year', ''),
            'llm_top_topic': top_key,
            'llm_orient':    orient,
            'top_score':     top_v,
            'low_confidence': 'yes' if low_conf else '',
        }
        for k in TOPIC_KEYS:
            row[k] = norm_scores.get(k, 0.0)

        results.append(row)

        if (i + 1) % 10 == 0 or i == 0:
            print(f"  [{i+1}/{len(posts)}] {post.get('year','')} | "
                  f"top={top_key} ({top_v:.2f}) | orient={orient}")

    fieldnames = ['post_id', 'year', 'llm_top_topic', 'llm_orient',
                  'top_score', 'low_confidence'] + TOPIC_KEYS
    with open(out_path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(results)

    print(f"\nSaved: {out_path}")
    low = sum(1 for r in results if r['low_confidence'] == 'yes')
    print(f"Low confidence flags (top score < 0.4): {low}/{len(results)} ({low/len(results):.1%})")

def load_csv(path):
    with open(path, encoding='utf-8') as f:
        return list(csv.DictReader(f))

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else 'validate'
    if mode == 'validate':
        posts = load_csv(VALIDATION_IN)
        classify_posts(posts, VALIDATION_OUT)
    elif mode == 'full_corpus':
        posts = load_csv(FULLCORPUS_IN)
        classify_posts(posts, FULLCORPUS_OUT)
    else:
        print(f"Unknown mode: {mode}. Use validate or full_corpus.")
        sys.exit(1)
