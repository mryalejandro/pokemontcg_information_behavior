"""
llm_topic_batch_2026extra.py
=============================
Identical to llm_topic_batch.py but operates ONLY on the 2026 sample.
Paths all use _2026extra suffixes — originals are never touched.

Usage:
  python3 llm_topic_batch_2026extra.py            # submit + poll + save
  python3 llm_topic_batch_2026extra.py --poll     # resume polling an existing batch

Saves batch_id to BATCH_ID_FILE so the script can be re-run to check status
without resubmitting.
"""

import argparse
import csv
import json
import os
import time

import anthropic

# ── paths ─────────────────────────────────────────────────────────────────────
INPUT_CSV     = "/Users/mary-annealejandro/Downloads/topic_sample_2026extra.csv"
OUTPUT_CSV    = "/Users/mary-annealejandro/Downloads/haiku_topic_results_2026extra.csv"
BATCH_ID_FILE = "/Users/mary-annealejandro/Downloads/haiku_batch_id_2026extra.txt"

# ── model ─────────────────────────────────────────────────────────────────────
MODEL      = "claude-haiku-4-5-20251001"
MAX_TOKENS = 256   # output is short JSON only
BODY_LIMIT = 1500  # chars; most questions are near the start

# ── codebook (cached — same for every request) ────────────────────────────────
CODEBOOK = """
You are classifying Reddit posts from r/PokemonTCG. Each post is an EXCHANGE post — the poster is seeking information, advice, or help from the community.

For each post, assign:
1. A probability distribution across the 13 topics below (values must sum to 1.0)
2. An orientation label: gameplay / collecting / market / unclear

TOPICS:

1.  Deck Construction & Strategy — Asking how to build, optimise, or choose a deck for play. Card selection, synergy, decklist refinement, or which decks are strong in the meta. Motivation is performing well in games.
    Example: "Is this an ok deck?" / "What cards should I replace in my Pikarom deck to make it more consistent?"
    NOT this topic: asking about game rules or mechanics (→ 2); asking what a card costs (→ 4).

2.  Game Rules & Getting Started — Asking how the game works: specific mechanics, rulings, card interactions, format legality. Also includes new player orientation: how to start playing, what to buy to begin, where to find leagues.
    Example: "Can you retreat a Pokemon, then send out another one in the same turn?" / "New player with a couple of questions about how to start."
    NOT this topic: asking which cards to put in a deck (→ 1); asking where to buy cards (→ 8).

3.  Card & Set Knowledge — Asking factual information about a card or set: what a card is, which set it comes from, its variant or edition, what cards are in a set, release dates, or pack odds/pull rates. Informational, not evaluative.
    Example: "Does anyone know what set the yellow energy is from?" / "Are there any non-Mewtwo cards that feature Mewtwo in the artwork?"
    NOT this topic: asking what a card is worth in dollars (→ 4); asking whether a card is fake (→ 6).

4.  Card Value — Asking what a specific card, lot, or collection is worth in dollars. Pure price check, no purchase decision or action stated.
    Example: "Is this priced correctly on eBay?" / "How much is this card worth in euros?"
    NOT this topic: asking about set contents or card identification (→ 3); asking whether to buy or sell (→ 7); asking about market trends generally (→ 9).

5.  Card Grading — Asking about professional grading: whether to submit, which service (PSA/BGS/CGC), how to submit, what grade to expect, or reacting to a grading result.
    Example: "Should I send this to PSA?" / "Anyone know much about grading services like Ludkins?"
    NOT this topic: asking if a card is fake or counterfeit (→ 6); asking what a card is worth without grading context (→ 4).

6.  Card Authenticity — Asking whether a specific card, pack, or product is genuine, counterfeit, or a known misprint/factory error. Poster suspects something is off.
    Example: "Is the Mewtwo on the right a fake or a misprint?" / "My mom bought these from a card shop — are they real?"
    NOT this topic: asking about professional grading services (→ 5); asking what a card is worth (→ 4).

7.  Purchase & Worth Advice — Asking whether a specific card, product, or sealed item is worth buying, holding, or investing in. Active decision about spending money, including sealed product held as long-term investment.
    Example: "Cynthia full art — hold or sell?" / "Which sets are the best to open for high hit rate?"
    NOT this topic: asking what a card is worth with no purchase intention (→ 4); asking which platform to use to buy/sell (→ 8).

8.  Platform & Marketplace Navigation — Asking where to buy or sell: which online platforms (eBay, TCGplayer, Facebook Marketplace) or offline venues (local stores, card fairs) to use. Includes selling logistics like shipping and packaging.
    Example: "Where to buy Japanese singles besides eBay?" / "Is this site legit to buy from?"
    NOT this topic: asking whether something is worth buying (→ 7); asking what a card is worth (→ 4).

9.  Market Dynamics — Asking why the Pokemon TCG market behaves as it does: macro price trends, what drives card values, general market conditions. Analytical, about the market as a system.
    Example: "Why are SV special illustration rares so cheap?" / "Should I try to sell my rainbow rare Charizard now or wait?"
    NOT this topic: asking about a specific card's price (→ 4); asking about scalpers specifically (→ 10).

10. Reseller & Scalper Behavior — Asking about or reacting to scalper/reseller behaviour. Has a normative or ethical dimension: fairness, community harm, whether reselling is acceptable.
    Example: "How to get people to stop weighing packs?" / "Is this pack resealed?"
    NOT this topic: asking about market trends analytically without ethical framing (→ 9).

11. Card Physical Care — Asking how to protect, sleeve, store, or preserve individual cards physically. Sleeve recommendations, binder choices, storage solutions.
    Example: "Best clear sleeves?" / "Will burying my cards in baking soda destroy them?"
    NOT this topic: asking how to organise or display a collection (→ 13); asking about card authenticity (→ 6).

12. Card Art Appreciation — Asking about or seeking reactions to card artwork, visual design, or illustration style. Art is explicitly the subject.
    Example: "What's your favourite card era and why?" / "What's your underrated AR?"
    NOT this topic: asking about card set contents or what set a card is from (→ 3); asking about card value (→ 4).

13. Collecting Practice — Asking how to build, organise, complete, or start a personal collection: binder organisation, set completion, getting started as a collector.
    Example: "How many cards of each do you keep?" / "How should I best organise my bulk?"
    NOT this topic: asking what cards are worth financially (→ 4); asking where to buy cards (→ 8); asking how to physically protect individual cards (→ 11).

KEY BOUNDARY RULES:
- Topic 3 vs 4: poster does not know what card they have or wants factual set info → 3; knows the card and wants a dollar figure → 4
- Topic 4 vs 7: "what is this worth?" with no action → 4; "is this worth buying/holding?" with intention → 7
- Topic 7 vs 8: "should I buy this?" value judgment → 7; "where do I buy/sell this?" platform/location → 8
- Topic 1 vs 2: specific deck or strategy → 1; rules, mechanics, or how to start playing → 2
- Topic 9 vs 10: analytical market understanding, no ethical angle → 9; scalper behaviour named with ethical framing → 10
- Topic 11 vs 13: protecting individual cards from damage → 11; organising or displaying a collection → 13

OUTPUT FORMAT (JSON only, no other text):
{"topic_shares":{"1_deck_strategy":0.0,"2_game_rules":0.0,"3_card_set_knowledge":0.0,"4_card_value":0.0,"5_card_grading":0.0,"6_card_authenticity":0.0,"7_purchase_worth":0.0,"8_platform_marketplace":0.0,"9_market_dynamics":0.0,"10_reseller_scalper":0.0,"11_card_physical_care":0.0,"12_card_art":0.0,"13_collecting_practice":0.0},"orientation":"collecting"}

topic_shares must sum to exactly 1.0.
orientation must be one of: gameplay, collecting, market, unclear

IMPORTANT: Always return the JSON object, even if the post is very short, vague, or image-only. If you cannot determine the topic from the title alone, make your best guess or distribute probability across likely topics. Never refuse or explain — only output the JSON.
""".strip()

TOPIC_KEYS = [
    "1_deck_strategy","2_game_rules","3_card_set_knowledge",
    "4_card_value","5_card_grading","6_card_authenticity",
    "7_purchase_worth","8_platform_marketplace","9_market_dynamics",
    "10_reseller_scalper","11_card_physical_care","12_card_art",
    "13_collecting_practice"
]

FIELDNAMES = [
    'post_id','year','title',
    'hand_topic','llm_top_topic','llm_top_share','match_topic',
    'hand_orient','llm_orient','match_orient','low_conf'
] + TOPIC_KEYS


def get_client():
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if api_key:
        return anthropic.Anthropic(api_key=api_key)
    with open('/Users/mary-annealejandro/.config/anthropic/credentials/default.json') as f:
        token = json.load(f)['access_token']
    return anthropic.Anthropic(auth_token=token)


def build_text(title, body):
    text = f"TITLE: {title}"
    if body and body.strip():
        text += f"\n\nBODY: {body[:BODY_LIMIT]}"
    return text


def parse_response(raw):
    start = raw.find('{')
    end   = raw.rfind('}') + 1
    return json.loads(raw[start:end])


def load_done_ids():
    done = {}
    if os.path.exists(OUTPUT_CSV):
        with open(OUTPUT_CSV, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                done[row['post_id']] = row
    return done


def save_results(results):
    with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDNAMES)
        w.writeheader()
        w.writerows(results)


def submit_batch(client, posts):
    """Build and submit a batch of requests with cached codebook."""
    batch_requests = []
    for post in posts:
        pid   = post.get('post_id', '')
        title = post.get('title', '')
        body  = post.get('body', '') or post.get('selftext', '')
        text  = build_text(title, body)

        batch_requests.append({
            "custom_id": pid,
            "params": {
                "model": MODEL,
                "max_tokens": MAX_TOKENS,
                "system": [{
                    "type": "text",
                    "text": CODEBOOK,
                    "cache_control": {"type": "ephemeral"}
                }],
                "messages": [{"role": "user", "content": text}],
            }
        })

    print(f"Submitting batch of {len(batch_requests)} requests...")
    batch = client.messages.batches.create(requests=batch_requests)
    print(f"Batch submitted. ID: {batch.id}")
    print(f"Status: {batch.processing_status}")
    with open(BATCH_ID_FILE, 'w') as f:
        f.write(batch.id)
    print(f"Batch ID saved to: {BATCH_ID_FILE}")
    return batch.id


def poll_batch(client, batch_id):
    """Poll until batch is ended, then return."""
    print(f"Polling batch {batch_id}...")
    while True:
        batch = client.messages.batches.retrieve(batch_id)
        counts = batch.request_counts
        print(f"  Status: {batch.processing_status} | "
              f"processing={counts.processing} "
              f"succeeded={counts.succeeded} "
              f"errored={counts.errored} "
              f"canceled={counts.canceled} "
              f"expired={counts.expired}")
        if batch.processing_status == 'ended':
            return batch
        time.sleep(30)


def process_results(client, batch_id, posts_by_id, existing_results):
    """Download batch results and build final output rows."""
    results = list(existing_results.values())
    errors  = []

    for result in client.messages.batches.results(batch_id):
        pid  = result.custom_id
        post = posts_by_id.get(pid, {})
        year  = post.get('year', '')
        title = post.get('title', '')
        hand_topic  = post.get('hand_topic', '')
        hand_orient = post.get('hand_orientation', '')

        if result.result.type == 'succeeded':
            raw = result.result.message.content[0].text.strip()
            try:
                data   = parse_response(raw)
                shares = data.get('topic_shares', {})
                orient = data.get('orientation', 'unclear')
                top    = max(shares, key=shares.get)
                top_v  = shares[top]
                low_conf = 'yes' if top_v < 0.4 else 'no'

                match_topic  = ''
                match_orient = ''
                if hand_topic:
                    match_topic = 'yes' if hand_topic in top else 'no'
                if hand_orient:
                    match_orient = 'yes' if orient == hand_orient else 'no'

                results.append({
                    'post_id':       pid,
                    'year':          year,
                    'title':         title[:80],
                    'hand_topic':    hand_topic,
                    'llm_top_topic': top,
                    'llm_top_share': round(top_v, 2),
                    'match_topic':   match_topic,
                    'hand_orient':   hand_orient,
                    'llm_orient':    orient,
                    'match_orient':  match_orient,
                    'low_conf':      low_conf,
                    **{k: round(shares.get(k, 0), 3) for k in TOPIC_KEYS}
                })
            except Exception as e:
                errors.append((pid, f"parse error: {e} | raw: {raw[:100]}"))
        else:
            errors.append((pid, str(result.result.type)))

    return results, errors


def print_summary(results, errors):
    matched = [r for r in results if r.get('match_topic') == 'yes']
    coded   = [r for r in results if r.get('hand_topic')]
    low     = [r for r in results if r.get('low_conf') == 'yes']
    if coded:
        print(f"Topic accuracy:       {len(matched)}/{len(coded)} = {len(matched)/len(coded):.1%}")
    print(f"Low confidence flags: {len(low)}/{len(results)} ({len(low)/len(results):.1%})")
    if errors:
        print(f"\nErrors ({len(errors)}):")
        for pid, e in errors:
            print(f"  {pid}: {e}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--poll', action='store_true',
                        help='Only poll/download an existing batch (skip submission)')
    args = parser.parse_args()

    client = get_client()

    # Load input posts
    all_posts = []
    with open(INPUT_CSV, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            all_posts.append(row)

    # Resume: skip already-done posts
    existing = load_done_ids()
    pending  = [p for p in all_posts if p.get('post_id','') not in existing]
    posts_by_id = {p.get('post_id',''): p for p in all_posts}

    print(f"Input:    {len(all_posts)} posts")
    print(f"Done:     {len(existing)} already in output")
    print(f"Pending:  {len(pending)} to classify")

    if not args.poll:
        if len(pending) == 0:
            print("Nothing to do — all posts already classified.")
            return

        # Check for existing batch_id
        if os.path.exists(BATCH_ID_FILE):
            with open(BATCH_ID_FILE) as f:
                batch_id = f.read().strip()
            print(f"Found existing batch ID: {batch_id} — going straight to polling.")
        else:
            batch_id = submit_batch(client, pending)
    else:
        if not os.path.exists(BATCH_ID_FILE):
            print(f"ERROR: --poll specified but {BATCH_ID_FILE} not found.")
            return
        with open(BATCH_ID_FILE) as f:
            batch_id = f.read().strip()
        print(f"Polling existing batch: {batch_id}")

    # Poll
    batch = poll_batch(client, batch_id)
    print(f"\nBatch ended. succeeded={batch.request_counts.succeeded}, "
          f"errored={batch.request_counts.errored}")

    # Process results
    results, errors = process_results(client, batch_id, posts_by_id, existing)
    save_results(results)
    print(f"\nSaved {len(results)} rows → {OUTPUT_CSV}")
    print_summary(results, errors)

    # Clean up batch ID file
    if os.path.exists(BATCH_ID_FILE):
        os.remove(BATCH_ID_FILE)
        print(f"Cleaned up {BATCH_ID_FILE}")


if __name__ == "__main__":
    main()
