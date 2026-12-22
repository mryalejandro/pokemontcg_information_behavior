"""
llm_lexicon_annotate.py
=======================
LLM annotation of the 664-post lexicon validation sample.

The LLM acts as an annotator, reading each post and assigning binary (0/1)
labels for each of the 17 information need categories (including C13).

Computes TWO kappa comparisons:
  1. LLM vs. researcher hand-coding  — shows LLM-human agreement
  2. LLM vs. Run 2 lexicon           — shows how much LLM beats the lexicon

Usage:
    TOGETHER_API_KEY=your_key python3 coding/llm_lexicon_annotate.py

Resume: skips posts already written to output CSV.
Cost estimate: ~$0.14 for 664 posts using Qwen3.8-Flash.

Output:
    data/llm_lexicon_annotations.csv   — LLM labels per post
    data/llm_lexicon_kappa.txt         — both kappa comparisons
"""

import csv
import json
import os
import re
import sqlite3
import time
from collections import defaultdict

# ── paths ──────────────────────────────────────────────────────────────────────
DB_PATH          = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
HAND_CODING_CSV  = "/Users/mary-annealejandro/Downloads/Coding_1113 - lexicon_validation_sample.csv"
ANNOTATIONS_OUT  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/llm_lexicon_annotations.csv"
KAPPA_OUT        = "/Volumes/Mary's Passport/thesis_pokemontcg/data/llm_lexicon_kappa.txt"

MODEL = "Qwen/Qwen3.8-Flash"

# ── categories — Run 2 definitions + Run 2 terms ───────────────────────────────
CATEGORIES = {
    "C01_care_repair": {
        "label": "Care & repair",
        "definition": "Post asks how to care for, clean, fix, sleeve, or protect a card from physical damage (bending, scratches, moisture, UV). Example: 'Best sleeves for holos?' or 'How do I flatten a bent card?' NOT storage for display (C08).",
        "terms": ["care","repair","cleaning","fixing","damage","sleeve","sleeves","top loader","toploader","clean"]
    },
    "C02_availability": {
        "label": "Availability",
        "definition": "Post asks where to find or buy a specific product, whether it is in stock, or available in a region. Example: 'Is the ETB in stock anywhere?' or 'Can I still find this set at retail?' NOT platform experience (C09) or price (C04).",
        "terms": ["available","stores","online"]
    },
    "C03_provenance": {
        "label": "Provenance & object identity",
        "definition": "Post asks what set, edition, language, print run, or country a specific card is from, or tries to identify an unknown card. Example: 'What set is this from?' or 'Is this a 1st edition?' NOT asking what is inside a whole set (P06).",
        "terms": ["series","country","manufacturer","history","identify","identifying"]
    },
    "C04_value_pricing": {
        "label": "Value & pricing",
        "definition": "Post asks what a card or collection is worth, requests a price check, or discusses market value, price trends, or rarity premiums. Example: 'How much is this worth?' or 'Is $50 fair?' Includes buy/sell/trade valuation questions.",
        "terms": ["buy","sell","common","rare","worth","price","prices","expensive","market"]
    },
    "C05_authenticity": {
        "label": "Authenticity",
        "definition": "Post asks whether a card is fake, counterfeit, or genuine, or asks how to spot fakes. Example: 'Is this card real?' or 'How do I tell if this is counterfeit?' Always tag C05 if fakeness is questioned, even if condition is also discussed.",
        "terms": ["original","genuine","authentic","fake","scam"]
    },
    "C07_hobby_history": {
        "label": "Hobby history",
        "definition": "Post asks about or reflects on the history of the Pokémon TCG hobby, the collecting community, or how the market or community has changed over time. Example: 'When did grading become popular?' or 'How was this community different before 2020?' NOT history of a specific card or set.",
        "terms": ["history","collecting"]
    },
    "C08_display_organisation": {
        "label": "Display & organisation",
        "definition": "Post asks how to display, store, or organise a collection. Focus: collection management, binders, binder organisation, display frames, shelving. Example: 'How should I organise my binder?' or 'Best display case for graded slabs?' NOT protecting individual cards from damage (C01).",
        "terms": ["display","binder","binders","storage","organizing","organising"]
    },
    "C09_marketplace": {
        "label": "Marketplace navigation",
        "definition": "Post asks about experience buying or selling on a platform (eBay, TCGPlayer, Mercari), or raises concerns about seller reliability, shipping, scams, or disputes. Example: 'Got scammed on TCGPlayer — what do I do?' or 'Is this seller trustworthy?' NOT locating a product (C02).",
        "terms": ["bidding","seller","trustworthiness","shipping"]
    },
    "C10_networking": {
        "label": "Networking",
        "definition": "Post explicitly seeks to find, meet, or connect with other collectors or players in a location or online. Example: 'Anyone in Melbourne want to trade?' or 'Looking for a local playgroup.' NOT asking for opinions (C11).",
        "terms": ["connect","collectors","finding"]
    },
    "C11_peer_interests": {
        "label": "Peer interests",
        "definition": "Post asks what other community members think, prefer, or recommend. Focus: community opinion, polls, shared experience. Example: 'Which grading service do you prefer?' or 'What is your favourite set?' or 'Does anyone else think vintage is better?' NOT seeking personal contact (C10).",
        "terms": ["interests","preferences","collectors","trading"]
    },
    "C12_objects_peer": {
        "label": "Objects for peers",
        "definition": "Post seeks to find, buy, or recommend a card or product for someone else — a gift, a child, a friend, a partner. Example: 'My nephew loves Pikachu, what should I get him?' or 'Looking for a birthday gift for a collector friend.'",
        "terms": ["finding","match","sourcing"]
    },
    "C13_condition_grading": {
        "label": "Condition & grading",
        "definition": "Post asks about card condition assessment, professional grading (PSA, CGC, BGS, ACE), centering, print defects, miscuts, creases, or whether submitting for grading is worthwhile. Example: 'What grade would this get?' or 'Is this worth sending to PSA?' Always tag C13 when condition or grading is discussed.",
        "terms": ["grading","graded","grade","grades","psa","cgc","bgs","condition","centering","misprint","miscut","mint","near mint","submission","submit"]
    },
    "P01_rules": {
        "label": "Rules & gameplay",
        "definition": "Post asks about official game rules, turn structure, mechanics, format legality (Standard, Expanded), or how the game is played. Example: 'Is this card legal in Standard?' or 'How does the prize card mechanic work?' NOT card-to-card interactions (P02) or deck strategy (P04).",
        "terms": ["rules","mechanics","sideboards","edge cases","format","rule changes","gameplay","terminology"]
    },
    "P02_card_interactions": {
        "label": "Card interactions",
        "definition": "Post asks how two or more specific named cards work together, including combos, synergies, rulings on a specific interaction, or timing questions. Example: 'Does Card A trigger Card B?' NOT general rules (P01) or deck building strategy (P04).",
        "terms": ["work together"]
    },
    "P03_staying_current": {
        "label": "Staying current",
        "definition": "Post asks about new or upcoming card releases, recent meta changes, new ban list updates, or seeks to track what is newly available. Example: 'When does the new set release?' or 'What changed in the latest rotation?' NOT detailed questions about a specific set's content (P06).",
        "terms": ["newly issued","tracking","releases"]
    },
    "P04_deck_construction": {
        "label": "Deck construction",
        "definition": "Post asks for help building, improving, or evaluating a deck. Focus: card selection, strategy, synergy, competitive performance. Example: 'How can I improve this deck?' or 'What cards work well in a [archetype] deck?' NOT general rules (P01).",
        "terms": ["deck","selecting","combining","playing style","opponent"]
    },
    "P06_expansion_set": {
        "label": "Expansion set knowledge",
        "definition": "Post asks about the specific contents, card list, pull rates, mechanics, lore, or theme of a named expansion set. Example: 'Which cards are in Paradox Rift?' or 'What are the pull rates for this set?' NOT asking which set a card came from (C03) or when a set releases (P03).",
        "terms": ["storylines","expansion"]
    },
}

CAT_IDS = list(CATEGORIES.keys())

SHORT_CODES = {
    "C01": "C01_care_repair",
    "C02": "C02_availability",
    "C03": "C03_provenance",
    "C04": "C04_value_pricing",
    "C05": "C05_authenticity",
    "C07": "C07_hobby_history",
    "C08": "C08_display_organisation",
    "C09": "C09_marketplace",
    "C10": "C10_networking",
    "C11": "C11_peer_interests",
    "C12": "C12_objects_peer",
    "C13": "C13_condition_grading",
    "P01": "P01_rules",
    "P02": "P02_card_interactions",
    "P03": "P03_staying_current",
    "P04": "P04_deck_construction",
    "P06": "P06_expansion_set",
}

from llm_lexicon_codebook import LEXICON_CODEBOOK as _CODEBOOK  # noqa: E402

SYSTEM_PROMPT = _CODEBOOK + """

DISAMBIGUATION — read before annotating:
- C01 vs C08: C01 = protecting a card from physical damage; C08 = organising or displaying a collection.
- C02 vs C09: C02 = "where can I find/buy this product?"; C09 = experience with a platform (scams, shipping, seller issues).
- C03 vs P06: C03 = "what set is THIS CARD from?"; P06 = "what cards/content are IN this set?"
- P01 vs P02 vs P04: P01 = official rules or format legality; P02 = how named cards interact; P04 = deck strategy or card selection.
- C10 vs C11: C10 = seeking actual contact or meetup with people; C11 = asking for opinions or preferences.
- P03 vs P06: P03 = tracking what is new or upcoming; P06 = questions about a specific named set's content.

EXAMPLES — apply these labels to the following posts:

Post: "Just pulled this Charizard ex. What grade would it get from PSA and is $200 fair?"
Labels: ["C04","C13"]

Post: "I'm building a Lost Zone deck for locals. Should I run 3 or 4 Comfey? Is Colress's Experiment still worth it in the current meta?"
Labels: ["P04"]

Post: "Bought this Pikachu card at a flea market. The font looks off and it has Wizards of the Coast on the back. Is this real? Also what set is it from?"
Labels: ["C05","C03"]

Post: "It's wild how different this community was before 2020. Packs were everywhere and nobody cared about grading. How did the hobby change so much?"
Labels: ["C07"]

Post: "What's everyone's favourite set for art quality? I keep going back to Cosmic Eclipse."
Labels: ["C11"]

Post: "What are the chase cards in Surging Sparks? I've seen the booster box but don't know which pulls to look for."
Labels: ["P06"]

Post: "Is the Paldea Evolved ETB still available anywhere? I can't find it in any stores near me."
Labels: ["C02"]

Post: "Anyone in Melbourne want to trade or play casual at a local game store? DM me."
Labels: ["C10"]

Post: "Just opened my first booster pack ever. Got a holo Gengar!"
Labels: []

Respond ONLY with a JSON array of matching short codes, on a single line.
Examples:
["C04","C13"]
["P04"]
[]

Do not include any explanation or text outside the array."""


def build_lexicon_patterns():
    compiled = {}
    for cat_id, cat in CATEGORIES.items():
        compiled[cat_id] = [
            re.compile(r'\b' + re.escape(t) + r'\b', re.IGNORECASE)
            for t in cat["terms"]
        ]
    return compiled


def lexicon_label(text, patterns):
    return {cat_id: int(any(p.search(text) for p in pats))
            for cat_id, pats in patterns.items()}


def cohen_kappa(labels_a, labels_b):
    n = len(labels_a)
    if n == 0:
        return None
    tp = sum(a == 1 and b == 1 for a, b in zip(labels_a, labels_b))
    tn = sum(a == 0 and b == 0 for a, b in zip(labels_a, labels_b))
    fp = sum(a == 0 and b == 1 for a, b in zip(labels_a, labels_b))
    fn = sum(a == 1 and b == 0 for a, b in zip(labels_a, labels_b))
    p_obs = (tp + tn) / n
    p_a_pos = (tp + fn) / n
    p_b_pos = (tp + fp) / n
    p_a_neg = (tn + fp) / n
    p_b_neg = (tn + fn) / n
    p_exp = p_a_pos * p_b_pos + p_a_neg * p_b_neg
    if p_exp >= 1.0:
        return 1.0
    return (p_obs - p_exp) / (1 - p_exp)


def load_hand_coded():
    """Load researcher hand-coded labels from validation CSV.
    C13 is coded via notes column. Skips cut/not question rows."""
    hand_coded = {}
    with open(HAND_CODING_CSV, encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            notes = row.get("notes", "").strip().lower()
            if "cut" in notes or "not question" in notes:
                continue
            labels = {}
            for c in CAT_IDS:
                if c == "C13_condition_grading":
                    labels[c] = 1 if any(x in notes for x in [
                        "condition","grading","graded","grade","misprint",
                        "miscut","centering","psa","cgc","bgs"
                    ]) else 0
                else:
                    labels[c] = int(row.get(c, "0").strip() or 0)
            hand_coded[row["post_id"].strip()] = labels
    return hand_coded


def annotate_with_llm(posts):
    try:
        from together import Together
    except ImportError:
        print("ERROR: pip install together")
        return {}

    import threading
    from concurrent.futures import ThreadPoolExecutor, as_completed

    api_key = os.environ.get("TOGETHER_API_KEY")
    if not api_key:
        print("ERROR: set TOGETHER_API_KEY")
        return {}

    CONCURRENCY = 10

    done = set()
    if os.path.exists(ANNOTATIONS_OUT):
        with open(ANNOTATIONS_OUT, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                done.add(row["post_id"])
        print(f"  Resuming — {len(done)} posts already annotated")

    todo = [(pid, txt) for pid, txt in posts if pid not in done]
    print(f"  Total: {len(posts)} | Done: {len(done)} | Remaining: {len(todo)}")
    print(f"  Concurrency: {CONCURRENCY}\n")

    write_header = not os.path.exists(ANNOTATIONS_OUT)
    out_f = open(ANNOTATIONS_OUT, "a", newline="", encoding="utf-8")
    writer = csv.DictWriter(out_f, fieldnames=["post_id"] + CAT_IDS)
    if write_header:
        writer.writeheader()

    lock = threading.Lock()
    completed = [0]
    failed = [0]
    start = time.time()

    def _fmt(s):
        h, m = divmod(int(s), 3600); m, s = divmod(m, 60)
        return f"{h}h {m}m {s}s" if h else f"{m}m {s}s" if m else f"{s}s"

    def process(post_id, text):
        client = Together(api_key=api_key)
        user_msg = f"Post title and body:\n{text[:1500]}"
        try:
            stream = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user",   "content": user_msg},
                ],
                max_tokens=250,
                temperature=0,
                stream=True,
            )
            raw = ""
            for chunk in stream:
                if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                    raw += chunk.choices[0].delta.content
            raw = re.sub(r'<think>.*?</think>', '', raw, flags=re.DOTALL).strip()

            matched_codes = None
            try:
                parsed = json.loads(raw)
                if isinstance(parsed, list):
                    matched_codes = parsed
            except Exception:
                arr_match = re.search(r'\[.*?\]', raw, re.DOTALL)
                if arr_match:
                    try:
                        matched_codes = json.loads(arr_match.group())
                    except Exception:
                        pass

            if matched_codes is None:
                print(f"  WARNING: no array found for {post_id} — raw: {repr(raw[:200])}")
                return post_id, None

            labels = {c: 0 for c in CAT_IDS}
            for code in matched_codes:
                code = code.strip()
                if code in SHORT_CODES:
                    labels[SHORT_CODES[code]] = 1
            return post_id, labels

        except Exception as e:
            print(f"  ERROR on {post_id}: {e}")
            return post_id, None

    with ThreadPoolExecutor(max_workers=CONCURRENCY) as executor:
        futures = {executor.submit(process, pid, txt): pid for pid, txt in todo}
        for future in as_completed(futures):
            post_id, labels = future.result()
            with lock:
                if labels is not None:
                    row_out = {"post_id": post_id}
                    row_out.update({cat_id: int(labels.get(cat_id, 0)) for cat_id in CAT_IDS})
                    writer.writerow(row_out)
                    completed[0] += 1
                else:
                    failed[0] += 1

                total_done = completed[0] + failed[0]
                if total_done % 50 == 0 or total_done == len(todo):
                    out_f.flush()
                    elapsed = time.time() - start
                    rate = completed[0] / elapsed if elapsed > 0 else 0
                    eta = (len(todo) - total_done) / rate if rate > 0 else 0
                    print(f"  {completed[0]}/{len(todo)} | {rate*60:.1f} posts/min | "
                          f"elapsed {_fmt(elapsed)} | ETA {_fmt(eta)}")

    out_f.close()
    print(f"  Done. {completed[0]} annotated, {failed[0]} failed. Output: {ANNOTATIONS_OUT}")


def compute_and_report_kappa(post_texts):
    """Compute two kappa comparisons:
       1. LLM vs. researcher hand-coding
       2. LLM vs. Run 2 lexicon
    """
    if not os.path.exists(ANNOTATIONS_OUT):
        print("No annotations file found. Run annotation first.")
        return

    # Load LLM annotations
    llm_labels = {}
    with open(ANNOTATIONS_OUT, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            llm_labels[row["post_id"]] = {c: int(row[c]) for c in CAT_IDS}

    # Load researcher hand-coded labels
    hand_coded = load_hand_coded()

    # Build Run 2 lexicon patterns
    patterns = build_lexicon_patterns()

    # Find posts present in all three: LLM, hand-coded, and DB
    common_ids = [pid for pid in llm_labels
                  if pid in hand_coded and pid in post_texts]
    print(f"  Posts in all three (LLM + hand-coded + DB): {len(common_ids)}")

    # Collect labels per category
    llm_v_human  = defaultdict(lambda: {"llm": [], "human": []})
    llm_v_lex    = defaultdict(lambda: {"llm": [], "lex": []})

    for pid in common_ids:
        text = post_texts[pid]
        lex  = lexicon_label(text, patterns)
        for c in CAT_IDS:
            llm_v_human[c]["llm"].append(llm_labels[pid][c])
            llm_v_human[c]["human"].append(hand_coded[pid][c])
            llm_v_lex[c]["llm"].append(llm_labels[pid][c])
            llm_v_lex[c]["lex"].append(lex[c])

    n = len(common_ids)
    lines = []
    lines.append("LLM Annotator vs. Researcher and vs. Run 2 Lexicon — Cohen's kappa")
    lines.append(f"Model: {MODEL}  |  n = {n}")
    lines.append("=" * 85)
    lines.append(f"{'Category':<35} {'LLM vs Human':>14} {'LLM vs Lexicon':>16}")
    lines.append("-" * 85)

    kappas_human = []
    kappas_lex   = []

    for c in CAT_IDS:
        h_llm   = llm_v_human[c]["llm"]
        h_human = llm_v_human[c]["human"]
        l_llm   = llm_v_lex[c]["llm"]
        l_lex   = llm_v_lex[c]["lex"]

        llm_pos   = sum(h_llm)
        human_pos = sum(h_human)
        lex_pos   = sum(l_lex)

        if llm_pos < 3 and human_pos < 3:
            kh_str = "       n/a"
        else:
            kh = cohen_kappa(h_llm, h_human)
            kh_str = f"     {kh:>6.3f}"
            kappas_human.append(kh)

        if llm_pos < 3 and lex_pos < 3:
            kl_str = "         n/a"
        else:
            kl = cohen_kappa(l_llm, l_lex)
            kl_str = f"       {kl:>6.3f}"
            kappas_lex.append(kl)

        lines.append(f"{c:<35} {kh_str}  {kl_str}")

    lines.append("-" * 85)
    if kappas_human:
        lines.append(f"{'Overall mean (reported categories)':<35} {sum(kappas_human)/len(kappas_human):>14.3f}  {sum(kappas_lex)/len(kappas_lex):>16.3f}")

    lines.append(f"\nFor comparison — Run 2 lexicon vs. researcher hand-coding: κ = 0.226")
    lines.append("\nKappa benchmarks (Landis & Koch 1977):")
    lines.append("  <0.20 Slight  0.21-0.40 Fair  0.41-0.60 Moderate  0.61-0.80 Substantial  >0.80 Almost perfect")

    output = "\n".join(lines)
    print("\n" + output)
    with open(KAPPA_OUT, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nSaved to {KAPPA_OUT}")


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--annotate-only", action="store_true")
    parser.add_argument("--kappa-only",    action="store_true")
    args = parser.parse_args()

    # Load hand-coded to get post IDs
    print("Loading hand-coded validation sample...")
    hand_coded = load_hand_coded()
    sample_ids = list(hand_coded.keys())
    print(f"  Valid coded posts: {len(sample_ids)}")

    # Fetch post text from DB
    print("Fetching post text from database...")
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    post_texts = {}
    for i in range(0, len(sample_ids), 500):
        batch = sample_ids[i:i+500]
        ph = ",".join("?" * len(batch))
        cur.execute(f"SELECT id,title,selftext FROM posts WHERE id IN ({ph}) UNION ALL SELECT id,title,selftext FROM posts_extended WHERE id IN ({ph})", batch+batch)
        for pid, t, s in cur.fetchall():
            if pid not in post_texts:
                post_texts[pid] = (t or "") + " " + (s or "")
    conn.close()
    print(f"  Posts with text: {len(post_texts)}")

    if not args.kappa_only:
        posts = [(pid, post_texts.get(pid, "")) for pid in sample_ids if pid in post_texts]
        print(f"\nAnnotating {len(posts)} posts with {MODEL}...")
        annotate_with_llm(posts)

    if not args.annotate_only:
        print("\nComputing kappa...")
        compute_and_report_kappa(post_texts)


if __name__ == "__main__":
    main()
