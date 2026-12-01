"""
bart_topic_classifier.py
========================
Zero-shot topic classification using facebook/bart-large-mnli.
Runs on the stratified sample (topic_sample_stratified.csv).
Outputs the same format as llm_topic_test.py for direct kappa comparison.

Usage:
  python3 bart_topic_classifier.py              # full 5500-post sample
  python3 bart_topic_classifier.py --test 50    # quick test on 50 posts
"""

import csv
import sys
import time
import argparse
from transformers import pipeline

INPUT_CSV       = "/Users/mary-annealejandro/Downloads/topic_sample_stratified.csv"
VALIDATION_CSV  = "/Users/mary-annealejandro/Downloads/validation_exchange_posts.csv"
OUTPUT_CSV      = "/Users/mary-annealejandro/Downloads/bart_topic_results.csv"
OUTPUT_VAL_CSV  = "/Users/mary-annealejandro/Downloads/bart_topic_results_validation.csv"

TOPIC_KEYS = [
    "1_deck_strategy", "2_game_rules", "3_card_set_knowledge",
    "4_card_value", "5_card_grading", "6_card_authenticity",
    "7_purchase_worth", "8_platform_marketplace", "9_market_dynamics",
    "10_reseller_scalper", "11_card_physical_care", "12_card_art",
    "13_collecting_practice"
]

# Short hypothesis labels for BART NLI
# Format: "This post is about <label>"
TOPIC_LABELS = {
    "1_deck_strategy":        "building or optimising a Pokemon TCG deck for competitive play",
    "2_game_rules":           "asking how the Pokemon TCG game rules or mechanics work",
    "3_card_set_knowledge":   "identifying a card, set, or variant, or asking what cards exist",
    "4_card_value":           "asking what a specific card or collection is worth in money",
    "5_card_grading":         "asking about professional card grading services like PSA or BGS",
    "6_card_authenticity":    "asking whether a card or pack is genuine, fake, or a misprint",
    "7_purchase_worth":       "deciding whether to buy, sell, hold, or invest in cards or sealed product",
    "8_platform_marketplace": "asking where to buy or sell cards online or in person",
    "9_market_dynamics":      "asking why card prices or the Pokemon TCG market behaves a certain way",
    "10_reseller_scalper":    "asking about scalpers, resellers, or the ethics of reselling",
    "11_card_physical_care":  "asking how to sleeve, store, or physically protect cards",
    "12_card_art":            "asking about or appreciating card artwork and illustration style",
    "13_collecting_practice": "asking how to build, organise, or start a personal card collection",
}

TOPIC_TO_ORIENT = {
    "1": "gameplay", "2": "gameplay",
    "3": "collecting", "6": "collecting", "11": "collecting",
    "12": "collecting", "13": "collecting",
    "4": "market", "5": "market", "7": "market",
    "8": "market", "9": "market", "10": "market",
}

CANDIDATE_LABELS = [TOPIC_LABELS[k] for k in TOPIC_KEYS]


def derive_orientation(shares):
    market     = sum(shares[k] for k in TOPIC_KEYS if k.split('_')[0] in {'4','5','7','8','9','10'})
    gameplay   = sum(shares[k] for k in TOPIC_KEYS if k.split('_')[0] in {'1','2'})
    collecting = sum(shares[k] for k in TOPIC_KEYS if k.split('_')[0] in {'3','6','11','12','13'})
    return max([('market', market), ('gameplay', gameplay), ('collecting', collecting)],
               key=lambda x: x[1])[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--test', type=int, default=0, help='Run on first N posts only')
    parser.add_argument('--validation', action='store_true', help='Run on validation sample instead')
    args = parser.parse_args()

    print("Loading BART model (facebook/bart-large-mnli) on MPS...")
    classifier = pipeline(
        "zero-shot-classification",
        model="facebook/bart-large-mnli",
        device="mps",
    )
    print("Model loaded.")

    input_path  = VALIDATION_CSV if args.validation else INPUT_CSV
    output_path = OUTPUT_VAL_CSV if args.validation else OUTPUT_CSV

    posts = []
    with open(input_path, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            posts.append(row)

    if args.test:
        posts = posts[:args.test]

    print(f"Classifying {len(posts)} posts...")

    results = []
    errors  = []

    for i, post in enumerate(posts):
        pid   = post.get('post_id', '')
        year  = post.get('year', '')
        title = post.get('title', '')
        body  = post.get('body', '') or ''

        text = f"TITLE: {title}"
        if body.strip():
            text += f"\n\nBODY: {body[:400]}"

        try:
            out = classifier(text, CANDIDATE_LABELS, multi_label=False)

            # map scores back to topic keys (already sum to 1.0 with multi_label=False)
            label_to_key = {v: k for k, v in TOPIC_LABELS.items()}
            shares = {k: 0.0 for k in TOPIC_KEYS}
            for lbl, score in zip(out['labels'], out['scores']):
                shares[label_to_key[lbl]] = round(score, 4)

            top     = max(shares, key=shares.get)
            top_v   = shares[top]
            orient  = derive_orientation(shares)
            low_conf = 'yes' if top_v < 0.4 else 'no'

            results.append({
                'post_id':       pid,
                'year':          year,
                'title':         title[:80],
                'llm_top_topic': top,
                'llm_top_share': round(top_v, 2),
                'llm_orient':    orient,
                'low_conf':      low_conf,
                **{k: shares[k] for k in TOPIC_KEYS}
            })

            flag = ' *** LOW CONF' if low_conf == 'yes' else ''
            print(f"[{i+1:04d}/{len(posts)}] {year} | {top} ({top_v:.0%}) | {orient}{flag} | {title[:50]}")

        except Exception as e:
            errors.append((pid, str(e)))
            print(f"[{i+1:04d}/{len(posts)}] ERROR {pid}: {e}")

    if results:
        fieldnames = ['post_id', 'year', 'title',
                      'llm_top_topic', 'llm_top_share', 'llm_orient', 'low_conf'] + TOPIC_KEYS
        with open(output_path, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=fieldnames)
            w.writeheader()
            w.writerows(results)
        print(f"\nSaved: {output_path}")

    low = [r for r in results if r['low_conf'] == 'yes']
    print(f"Low confidence: {len(low)}/{len(results)} ({len(low)/max(len(results),1):.1%})")

    if errors:
        print(f"\nErrors ({len(errors)}):")
        for pid, e in errors:
            print(f"  {pid}: {e}")


if __name__ == "__main__":
    main()
