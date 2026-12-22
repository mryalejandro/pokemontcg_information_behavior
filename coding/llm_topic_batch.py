"""
llm_topic_batch.py
==================
Cost-optimised version of llm_topic_test.py using:
  - Anthropic Batch API (50% cheaper than synchronous)
  - Prompt caching on the codebook (90% cheaper on cached tokens)
  - Body truncated to 1500 chars
  - Same output format as llm_topic_test.py for drop-in compatibility

Usage:
  python3 llm_topic_batch.py            # submit + poll + save
  python3 llm_topic_batch.py --poll     # resume polling an existing batch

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
INPUT_CSV    = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/topic_augment_boom.csv"
OUTPUT_CSV   = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/haiku_topic_results_augment.csv"
BATCH_ID_FILE = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/haiku_batch_id.txt"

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

Read all 13 topic definitions carefully before assigning. Each entry follows this structure:
Label | Definition | Clarification | Negative Clarification | Positive Example | Negative Example

---

Label: 1_deck_strategy — Deck Construction & Strategy

Definition: Advice on building, optimising, or choosing a deck for competitive or casual play.

Clarification: Includes deck lists, card selection, synergy questions, and advice on which decks to play. Motivation is performing well in games.

Negative Clarification: Excludes game rules and mechanics (→ 2_game_rules). Excludes where to buy products (→ 7_investment_advice, 8_platform_marketplace).

Positive Example: "What cards should I replace in my Pikarom deck to make it more consistent?"
Negative Example: "Can you use a Supporter card the same turn you play it?" → Game rule question, not deck advice → 2_game_rules

---

Label: 2_game_rules — Game Rules & Getting Started

Definition: Foundational questions about how the Pokemon TCG works, or how to start playing.

Clarification: Includes in-game rulings, mechanics, card interactions, format legality, and new player orientation.

Negative Clarification: Excludes strategic deck selection (→ 1_deck_strategy). Excludes how to start collecting (→ 13_collecting_practice).

Positive Example: "Can you retreat a Pokemon, then send out another one in the same turn?"
Negative Example: "What's the best deck for a beginner to buy?" → Strategic deck recommendation, not a rules question → 1_deck_strategy

---

Label: 3_card_set_knowledge — Card & Set Knowledge

Definition: Factual information about a specific card or set.

Clarification: Includes card identification, set origin, editions, set contents, release dates, pack odds, reprint questions, misprint and factory error identification, and questions about card terminology or abbreviations (FA, IR, SAR, AR). Informational, not evaluative.

Negative Clarification: Excludes price checks (→ 4_card_value). Excludes authenticity questions (→ 6_card_authenticity). Excludes purchase decisions (→ 7_investment_advice).

Positive Example: "Does anyone know what set the yellow energy is from?"
Negative Example: "How much is this Charizard from Base Set worth?" → Poster already knows the card and wants a dollar figure → 4_card_value

---

Label: 4_card_value — Card Value

Definition: The worth of a specific card, lot, or collection on the secondary market.

Clarification: Includes price checks with no stated intention to act. Includes inherited or found collection appraisals.

Negative Clarification: Excludes posts with stated intention to buy, sell, hold, or open (→ 7_investment_advice). Excludes macro supply/demand questions (→ 9_market_conditions).

Positive Example: "How much is this card worth in euros?"
Negative Example: "Should I sell my Charizard now or hold?" → Poster has stated an intention to act → 7_investment_advice

---

Label: 5_card_grading — Card Grading

Definition: Questions about professional card grading services.

Clarification: Includes grading service comparisons (PSA, BGS, CGC), submission questions, grade estimates, reactions to results, and questions about whether to grade a card.

Negative Clarification: Excludes physical protection without grading intent (→ 11_card_physical_care). Excludes authenticity questions (→ 6_card_authenticity).

Positive Example: "Should I send this to PSA?"
Negative Example: "Is this card fake? The holo pattern looks wrong." → Poster suspects inauthenticity, not asking about grading → 6_card_authenticity

---

Label: 6_card_authenticity — Card Authenticity

Definition: Whether a specific card, pack, or product is genuine, counterfeit, or a known misprint or factory error.

Clarification: Includes "is this fake," "is this counterfeit" posts. Poster usually provides an image.

Negative Clarification: Excludes price checks where card is already identified (→ 4_card_value). Excludes grading service questions (→ 5_card_grading). Excludes misprint or factory error identification (→ 3_card_set_knowledge).

Positive Example: "My mom bought these from a card shop — are they real?"
Negative Example: "Should I get my Charizard graded at PSA or BGS?" → Asking about grading services, not questioning authenticity → 5_card_grading

---

Label: 7_investment_advice — Investment Advice

Definition: A recommendation on whether to buy, sell, hold, or open a specific card, product, or sealed item.

Clarification: Includes "should I buy," "should I hold," "is this a good deal," and "should I open this?" posts. Key signal is a decision with financial stakes.

Negative Clarification: Excludes price checks with no stated intention (→ 4_card_value). Excludes where to transact (→ 8_platform_marketplace). Key distinction from (4): poster is making a decision, not asking what something is worth.

Positive Example: "Cynthia full art — hold or sell?"
Negative Example: "How much is a Cynthia full art going for?" → Asking for a price, no decision intent → 4_card_value

---

Label: 8_platform_marketplace — Platform & Marketplace Navigation

Definition: Where or how to buy or sell Pokemon cards.

Clarification: Includes online buying and selling experiences (eBay, TCGplayer, Facebook Marketplace, Mandarake), retail storefront experiences (GameStop, Target, local card shops), trading venues, and selling logistics like shipping and packaging.

Negative Clarification: Excludes purchase decisions (→ 7_investment_advice). Excludes price checks (→ 4_card_value).

Positive Example: "Where to buy Japanese singles besides eBay?"
Negative Example: "Should I buy this ETB or wait for a reprint?" → Decision about buying, not where to transact → 7_investment_advice

---

Label: 9_market_conditions — Market Conditions

Definition: Macro-level questions about supply, demand, or availability in the Pokemon TCG market.

Clarification: Includes questions about product shortages, regional availability, whether the market is cooling or heating up, and general supply and demand trends. About the market as a system, not a specific card price.

Negative Clarification: Excludes specific card price checks (→ 4_card_value). Excludes scalper ethics (→ 10_reseller_scalper).

Positive Example: "Is the card shortage slowing down in your area?"
Negative Example: "How much is my Umbreon VMAX worth right now?" → Specific price request, not market conditions → 4_card_value

---

Label: 10_reseller_scalper — Reseller & Scalper Behavior

Definition: Questions about or reactions to scalper or reseller behaviour with a normative or ethical dimension.

Clarification: Includes posts where "scalper," "flipper," "bot," "weighing packs," "tampered," or "repackaged" is central, or where fairness or community harm is invoked.

Negative Clarification: Excludes market condition questions without ethical framing (→ 9_market_conditions). Excludes personal selling questions (→ 8_platform_marketplace).

Positive Example: "Is it ethical to buy cards at retail just to flip them online?"
Negative Example: "Why did Pokemon card prices spike so dramatically in 2020?" → Market conditions question, no ethical dimension → 9_market_conditions

---

Label: 11_card_physical_care — Card Physical Care

Definition: How to protect, sleeve, store, or preserve individual cards in good physical condition.

Clarification: Includes sleeve recommendations, binder and storage choices, humidity concerns, and safe handling.

Negative Clarification: Excludes grading preparation (→ 5_card_grading). Excludes collection organisation (→ 13_collecting_practice).

Positive Example: "Best clear sleeves?"
Negative Example: "How do I organise my binder by set?" → Collection organisation, not card protection → 13_collecting_practice

---

Label: 12_card_aesthetics — Card Aesthetics

Definition: Questions about or reactions to the artwork, visual design, or aesthetic qualities of a card.

Clarification: Includes questions about who illustrated a card, art style comparisons, aesthetic-driven collection curation (e.g. themed binders), and posts where the visual or aesthetic qualities of the card are the explicit subject. Note: abbreviations like IR (illustration rare) or FA (full art) can appear in art contexts — if the post is evaluating or appreciating the art style, assign here not to Card & Set Knowledge (3).

Negative Clarification: Excludes card or set identification where art is not the focus (→ 3_card_set_knowledge). Excludes general hobby preference without art focus.

Positive Example: "What's your underrated AR?"
Negative Example: "What set is this rainbow rare from?" → Factual set information, not aesthetic discussion → 3_card_set_knowledge

---

Label: 13_collecting_practice — Collecting Practice

Definition: How to build, organise, complete, or start a personal card collection.

Clarification: Includes binder organisation, want-list management, set completion, and new collector orientation.

Negative Clarification: Excludes learning to play the game (→ 2_game_rules). Excludes physical card protection (→ 11_card_physical_care). Excludes selling or liquidating (→ 8_platform_marketplace).

Positive Example: "How should I best organise my bulk?"
Negative Example: "How do I sleeve my cards to keep them in mint condition?" → Physical card protection, not collection organisation → 11_card_physical_care

---

OUTPUT FORMAT (JSON only, no other text):
{"topic_shares":{"1_deck_strategy":0.0,"2_game_rules":0.0,"3_card_set_knowledge":0.0,"4_card_value":0.0,"5_card_grading":0.0,"6_card_authenticity":0.0,"7_investment_advice":0.0,"8_platform_marketplace":0.0,"9_market_conditions":0.0,"10_reseller_scalper":0.0,"11_card_physical_care":0.0,"12_card_aesthetics":0.0,"13_collecting_practice":0.0},"orientation":"collecting"}

topic_shares must sum to exactly 1.0.
orientation must be one of: gameplay, collecting, market, unclear

IMPORTANT: Always return the JSON object, even if the post is very short, vague, or image-only. If you cannot determine the topic from the title alone, make your best guess or distribute probability across likely topics. Never refuse or explain — only output the JSON.
""".strip()

TOPIC_KEYS = [
    "1_deck_strategy","2_game_rules","3_card_set_knowledge",
    "4_card_value","5_card_grading","6_card_authenticity",
    "7_investment_advice","8_platform_marketplace","9_market_conditions",
    "10_reseller_scalper","11_card_physical_care","12_card_aesthetics",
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
