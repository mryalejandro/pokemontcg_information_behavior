"""
llm_lexicon_annotate_jev.py
============================
LLM annotation of the 664-post lexicon validation sample using
TypeSafe Jev 1.14 via the OpenRouter decisions API.

Jev is a decisions model, not a chat model. Each post is sent as
"state" with 17 simultaneous yes/no questions (one per category).
Jev returns a noul probability (0–1) per question. Raw probabilities
are saved; labels are assigned at a configurable threshold.

Threshold tuning (Deußer et al. 2026):
    Per-label thresholds are optimised against the hand-coded
    validation set to maximise Cohen's kappa per category.
    Use --tune to run this after annotation.

Usage:
    OPENROUTER_API_KEY=your_key python3 coding/llm_lexicon_annotate_jev.py
    OPENROUTER_API_KEY=your_key python3 coding/llm_lexicon_annotate_jev.py --tune

Output:
    data/llm_lexicon_annotations_jev_probs.csv   — raw noul probabilities
    data/llm_lexicon_kappa_jev.txt               — kappa at default threshold
    data/llm_lexicon_kappa_jev_tuned.txt         — kappa at per-label tuned thresholds
"""

import csv
import json
import os
import re
import sqlite3
import time
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

# ── config ─────────────────────────────────────────────────────────────────────
MODEL          = "typesafe/jev-1.14"
DECISIONS_URL  = "https://openrouter.ai/api/alpha/decisions"
THRESHOLD      = 0.5     # default noul probability threshold
CONCURRENCY    = 10

DB_PATH          = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
HAND_CODING_CSV  = "/Users/mary-annealejandro/Downloads/Coding_1113 - lexicon_validation_sample.csv"
PROBS_OUT        = "/Volumes/Mary's Passport/thesis_pokemontcg/data/llm_lexicon_annotations_jev_probs.csv"
ANNOTATIONS_OUT  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/llm_lexicon_annotations_jev.csv"  # kept for compat
KAPPA_OUT        = "/Volumes/Mary's Passport/thesis_pokemontcg/data/llm_lexicon_kappa_jev.txt"
KAPPA_TUNED_OUT  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/llm_lexicon_kappa_jev_tuned.txt"

# ── category questions for the decisions API ───────────────────────────────────
# Each entry: (instructions, true_criterion, false_criterion)
# Phrased as clear yes/no questions using the codebook definitions + boundaries.
QUESTIONS = {
    "C01": (
        "Does this post ask how to care for, clean, fix, sleeve, or protect a card from physical damage such as bending, scratching, moisture, or UV?",
        "The post asks about card care, cleaning, repair, sleeving, or protecting cards from physical damage",
        "The post does not ask about physical card care or damage prevention (note: asking about storage organisation is NOT C01)"
    ),
    "C02": (
        "Does this post ask where to find or buy a specific product, or whether it is currently in stock or available in a region?",
        "The post asks about product availability, stock status, or where to find or buy a specific product",
        "The post does not ask about product availability (note: asking about transaction problems or scams is NOT C02)"
    ),
    "C03": (
        "Does this post ask what set, edition, language, or print run a specific card is from, or try to identify an unknown card?",
        "The post asks about the origin, set, edition, or identity of a specific card",
        "The post does not ask about a card's origin or identity (note: asking what cards are inside a whole set is NOT C03)"
    ),
    "C04": (
        "Does this post ask what a card or collection is worth, request a price check, or discuss market value or price trends?",
        "The post asks about card value, price, market trends, or whether a price is fair",
        "The post does not ask about card value or pricing"
    ),
    "C05": (
        "Does this post ask whether a card is fake, counterfeit, or genuine, or ask how to identify counterfeit cards?",
        "The post asks about card authenticity, whether a card is fake or real, or how to spot fakes",
        "The post does not ask about card authenticity or fakeness"
    ),
    "C07": (
        "Does this post reflect on how the Pokémon TCG hobby or the r/PokemonTCG community has changed over time — covering trends like scalping, grading booms, or how the community atmosphere has shifted?",
        "The post makes a community-level or market-level observation spanning multiple years, asking why or how the hobby changed, or nostalgically comparing 'then vs. now'",
        "The post does not reflect on the hobby's history as a whole. Asking about a specific card's history is NOT C07. A complaint about current prices alone is NOT C07. A pull post or deck question mentioning an old set is NOT C07."
    ),
    "C08": (
        "Does this post ask how to organise, sort, store, or display a collection of multiple cards — such as binder systems, display frames, shelf setups, or storage boxes?",
        "The post asks about how to arrange or store a collection: binder vs. binder, sorting by set vs. type, display case recommendations, storage boxes, or how to show off a collection",
        "The post does not ask about collection organisation or display. Asking how to protect a single card from damage (sleeves, toploaders) is NOT C08 — that is C01. Asking about grading a card is NOT C08 — that is C13."
    ),
    "C09": (
        "Does this post ask about the experience of buying or selling on a marketplace platform, or raise concerns about seller reliability, shipping problems, scams, or disputes?",
        "The post describes a transaction problem, scam, shipping issue, or asks about a specific seller or platform experience",
        "The post does not discuss marketplace transaction experience (note: asking where to find a product is NOT C09)"
    ),
    "C10": (
        "Does this post explicitly seek to find, meet, or connect with other collectors or players in a location or online community?",
        "The post is looking for trade partners, a local playgroup, a meetup, or asks for DMs to connect with other people",
        "The post does not seek personal contact or connection (note: asking for community opinions is NOT C10)"
    ),
    "C11": (
        "Does this post ask what other community members think, prefer, or recommend — such as polls, opinion questions, or preference questions?",
        "The post asks for community opinions, preferences, recommendations, or what others think about something",
        "The post does not ask for community opinions or preferences (note: seeking actual personal contact is NOT C11)"
    ),
    "C12": (
        "Does this post seek to find, buy, or recommend a card or product as a gift for someone else — a child, friend, family member, or partner?",
        "The post is looking for gift recommendations or buying something for someone else new to the hobby",
        "The post does not seek a product for someone else"
    ),
    "C13": (
        "Does this post ask about card condition assessment, professional grading services (PSA, CGC, BGS, ACE), centering, print defects, or whether submitting for grading is worthwhile?",
        "The post asks about card condition, grading services, centering, miscuts, or whether a card is worth grading",
        "The post does not ask about card condition or professional grading (note: asking if a card is fake is NOT C13)"
    ),
    "P01": (
        "Does this post ask about the official rules of the Pokémon TCG card game, turn structure, win conditions, format legality, or card rotation — not about a specific card's ability but about how the game itself works?",
        "The post asks a rules question that would apply regardless of which specific cards are in play: how turns work, what happens at game end, how Prize cards work, whether a card is legal in Standard or Expanded, or when a rotation takes effect",
        "The post does not ask about game rules in general. Asking how two specific named cards interact is NOT P01 — that is P02. Asking which cards to put in a deck is NOT P01 — that is P04. Asking about a card's attack damage or ability text is NOT P01 unless it raises a rules question."
    ),
    "P02": (
        "Does this post ask how two or more specific named cards work together, including combos, synergies, or rulings on a specific card-to-card interaction?",
        "The post asks about a specific interaction between named cards, including timing questions or combo potential",
        "The post does not ask about specific card-to-card interactions (note: general rules questions are NOT P02; deck strategy is NOT P02)"
    ),
    "P03": (
        "Does this post ask when something is releasing, whether something is out yet, or what changes are coming to the game — without asking about the full contents of a specific named set?",
        "The post asks about a release date, a restock date, a rotation date, upcoming format changes, or whether a recently announced product is available yet",
        "The post does not ask about timing or upcoming changes. Asking what cards are inside a specific named set is NOT P03 — that is P06. Asking where to buy something is NOT P03 — that is C02."
    ),
    "P04": (
        "Does this post ask for help building, improving, or evaluating a deck list, or ask for card recommendations for a specific deck strategy?",
        "The post asks for deck building advice, card ratios, card substitutions, or how to improve a specific deck or archetype",
        "The post does not ask about deck construction or strategy (note: general rules questions are NOT P04; specific card rulings are NOT P04)"
    ),
    "P06": (
        "Does this post ask what cards are inside a specific named expansion set, what the pull rates are, or which cards are worth chasing in a named set?",
        "The post names a specific set (e.g. Surging Sparks, Paldea Evolved, Paradox Rift) and asks about its card list, notable pulls, chase cards, or whether it is worth buying",
        "The post does not ask about a specific set's card contents. Asking which set a card originally came from is NOT P06 — that is C03. Asking when a set releases is NOT P06 — that is P03. A general question about pack buying strategy without naming a set is NOT P06."
    ),
}

CAT_IDS = [
    "C01_care_repair", "C02_availability", "C03_provenance",
    "C04_value_pricing", "C05_authenticity", "C07_hobby_history",
    "C08_display_organisation", "C09_marketplace", "C10_networking",
    "C11_peer_interests", "C12_objects_peer", "C13_condition_grading",
    "P01_rules", "P02_card_interactions", "P03_staying_current",
    "P04_deck_construction", "P06_expansion_set",
]

SHORT_TO_FULL = {
    "C01": "C01_care_repair",    "C02": "C02_availability",
    "C03": "C03_provenance",     "C04": "C04_value_pricing",
    "C05": "C05_authenticity",   "C07": "C07_hobby_history",
    "C08": "C08_display_organisation", "C09": "C09_marketplace",
    "C10": "C10_networking",     "C11": "C11_peer_interests",
    "C12": "C12_objects_peer",   "C13": "C13_condition_grading",
    "P01": "P01_rules",          "P02": "P02_card_interactions",
    "P03": "P03_staying_current","P04": "P04_deck_construction",
    "P06": "P06_expansion_set",
}

# ── lexicon patterns (for kappa comparison) ────────────────────────────────────
LEXICON_TERMS = {
    "C01_care_repair":          ["care","repair","cleaning","fixing","damage","sleeve","sleeves","top loader","toploader","clean"],
    "C02_availability":         ["available","stores","online"],
    "C03_provenance":           ["series","country","manufacturer","history","identify","identifying"],
    "C04_value_pricing":        ["buy","sell","common","rare","worth","price","prices","expensive","market"],
    "C05_authenticity":         ["original","genuine","authentic","fake","scam"],
    "C07_hobby_history":        ["history","collecting"],
    "C08_display_organisation": ["display","binder","binders","storage","organizing","organising"],
    "C09_marketplace":          ["bidding","seller","trustworthiness","shipping"],
    "C10_networking":           ["connect","collectors","finding"],
    "C11_peer_interests":       ["interests","preferences","collectors","trading"],
    "C12_objects_peer":         ["finding","match","sourcing"],
    "C13_condition_grading":    ["grading","graded","grade","grades","psa","cgc","bgs","condition","centering","misprint","miscut","mint","near mint","submission","submit"],
    "P01_rules":                ["rules","mechanics","sideboards","edge cases","format","rule changes","gameplay","terminology"],
    "P02_card_interactions":    ["work together"],
    "P03_staying_current":      ["newly issued","tracking","releases"],
    "P04_deck_construction":    ["deck","selecting","combining","playing style","opponent"],
    "P06_expansion_set":        ["storylines","expansion"],
}


def build_lexicon_patterns():
    return {
        cat_id: [re.compile(r'\b' + re.escape(t) + r'\b', re.IGNORECASE) for t in terms]
        for cat_id, terms in LEXICON_TERMS.items()
    }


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


def classify_post(api_key, post_id, title, body):
    """Call Jev decisions API. Returns raw noul probability dict {full_id: float} or None.

    Uses structured JSON state (title + body as separate fields) following the
    Jev guide recommendation that focused objects with distinct fields perform
    better than a single concatenated text string.
    """
    questions = {}
    for code, (instructions, true_crit, false_crit) in QUESTIONS.items():
        questions[code] = {
            "type": "noul",
            "instructions": instructions,
            "criteria": {"true": true_crit, "false": false_crit}
        }

    payload = {
        "model": MODEL,
        "state": {
            "subreddit": "r/PokemonTCG",
            "community": "Pokémon Trading Card Game collectors and players",
            "post_title": title[:300],
            "post_body":  body[:1200],
            "classification_note": (
                "Assign only categories that represent the core information need "
                "expressed in this post. A post may qualify for multiple categories."
            ),
        },
        "questions": questions,
    }

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://thesis.local",
        "X-Title": "PokemonTCG Thesis Research",
    }

    try:
        resp = requests.post(DECISIONS_URL, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        answers = resp.json().get("answers", {})

        probs = {c: 0.0 for c in CAT_IDS}
        for code, full_id in SHORT_TO_FULL.items():
            ans = answers.get(code, {})
            probs[full_id] = float(ans.get("noul", 0.0))
        return probs

    except Exception as e:
        print(f"  ERROR on {post_id}: {e}")
        return None


def annotate_with_llm(posts, api_key):
    done = set()
    if os.path.exists(PROBS_OUT):
        with open(PROBS_OUT, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                done.add(row["post_id"])
        print(f"  Resuming — {len(done)} posts already annotated")

    todo = [(pid, title, body) for pid, title, body in posts if pid not in done]
    print(f"  Total: {len(posts)} | Done: {len(done)} | Remaining: {len(todo)}")
    print(f"  Concurrency: {CONCURRENCY}\n")

    write_header = not os.path.exists(PROBS_OUT)
    prob_f  = open(PROBS_OUT,  "a", newline="", encoding="utf-8")
    prob_w  = csv.DictWriter(prob_f,  fieldnames=["post_id"] + CAT_IDS)
    if write_header:
        prob_w.writeheader()

    lock      = threading.Lock()
    completed = [0]
    failed    = [0]
    start     = time.time()

    def _fmt(s):
        h, m = divmod(int(s), 3600); m, s = divmod(m, 60)
        return f"{h}h {m}m {s}s" if h else f"{m}m {s}s" if m else f"{s}s"

    def process(post_id, title, body):
        return post_id, classify_post(api_key, post_id, title, body)

    with ThreadPoolExecutor(max_workers=CONCURRENCY) as executor:
        futures = {executor.submit(process, pid, title, body): pid
                   for pid, title, body in todo}
        for future in as_completed(futures):
            post_id, probs = future.result()
            with lock:
                if probs is not None:
                    # Write raw probabilities
                    row_p = {"post_id": post_id}
                    row_p.update({c: f"{probs.get(c, 0.0):.4f}" for c in CAT_IDS})
                    prob_w.writerow(row_p)
                    completed[0] += 1
                else:
                    failed[0] += 1

                total_done = completed[0] + failed[0]
                if total_done % 50 == 0 or total_done == len(todo):
                    prob_f.flush()
                    elapsed = time.time() - start
                    rate    = completed[0] / elapsed if elapsed > 0 else 0
                    eta     = (len(todo) - total_done) / rate if rate > 0 else 0
                    print(f"  {completed[0]}/{len(todo)} | {rate*60:.1f} posts/min | "
                          f"elapsed {_fmt(elapsed)} | ETA {_fmt(eta)}")

    prob_f.close()
    print(f"  Done. {completed[0]} annotated, {failed[0]} failed.")


def load_probs():
    """Load raw probability CSV → {post_id: {cat: float}}"""
    probs = {}
    if not os.path.exists(PROBS_OUT):
        return probs
    with open(PROBS_OUT, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            probs[row["post_id"]] = {c: float(row[c]) for c in CAT_IDS}
    return probs


def probs_to_binary(probs_dict, thresholds):
    """Apply per-category thresholds to raw prob dict."""
    return {
        pid: {c: 1 if probs[c] >= thresholds.get(c, THRESHOLD) else 0
              for c in CAT_IDS}
        for pid, probs in probs_dict.items()
    }


def compute_and_report_kappa(post_texts, thresholds=None, out_path=None):
    if thresholds is None:
        thresholds = {c: THRESHOLD for c in CAT_IDS}
    if out_path is None:
        out_path = KAPPA_OUT

    probs_dict = load_probs()
    if not probs_dict:
        # Fallback to old binary file if probs not yet collected
        if not os.path.exists(ANNOTATIONS_OUT):
            print("No annotations file found. Run annotation first.")
            return {}
        llm_labels = {}
        with open(ANNOTATIONS_OUT, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                llm_labels[row["post_id"]] = {c: int(row[c]) for c in CAT_IDS}
    else:
        llm_labels = probs_to_binary(probs_dict, thresholds)

    hand_coded = load_hand_coded()
    patterns   = build_lexicon_patterns()

    # Load Qwen annotations for Jev vs LLM comparison
    qwen_labels = {}
    qwen_csv = "/Volumes/Mary's Passport/thesis_pokemontcg/data/llm_lexicon_annotations.csv"
    if os.path.exists(qwen_csv):
        with open(qwen_csv, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                qwen_labels[row["post_id"]] = {c: int(row[c]) for c in CAT_IDS}

    common_ids = [pid for pid in llm_labels
                  if pid in hand_coded and pid in post_texts]
    print(f"  Posts in all three (Jev + hand-coded + DB): {len(common_ids)}")

    jev_v_human = defaultdict(lambda: {"jev": [], "human": []})
    jev_v_lex   = defaultdict(lambda: {"jev": [], "lex": []})
    jev_v_qwen  = defaultdict(lambda: {"jev": [], "qwen": []})

    for pid in common_ids:
        text = post_texts[pid]
        lex  = lexicon_label(text, patterns)
        for c in CAT_IDS:
            jev_v_human[c]["jev"].append(llm_labels[pid][c])
            jev_v_human[c]["human"].append(hand_coded[pid][c])
            jev_v_lex[c]["jev"].append(llm_labels[pid][c])
            jev_v_lex[c]["lex"].append(lex[c])
            if pid in qwen_labels:
                jev_v_qwen[c]["jev"].append(llm_labels[pid][c])
                jev_v_qwen[c]["qwen"].append(qwen_labels[pid][c])

    n = len(common_ids)
    has_qwen = bool(qwen_labels)

    lines = [
        "Jev vs. Researcher, Qwen, and Run 2 Lexicon — Cohen's kappa",
        f"Model: {MODEL}  |  n = {n}  |  threshold = {THRESHOLD}",
        "=" * 100,
        f"{'Category':<35} {'Jev vs Human':>13} {'Jev vs Qwen':>13} {'Jev vs Lexicon':>15}",
        "-" * 100,
    ]

    kappas_human, kappas_qwen, kappas_lex = [], [], []

    for c in CAT_IDS:
        h_jev   = jev_v_human[c]["jev"]
        h_human = jev_v_human[c]["human"]
        l_jev   = jev_v_lex[c]["jev"]
        l_lex   = jev_v_lex[c]["lex"]

        jev_pos   = sum(h_jev)
        human_pos = sum(h_human)
        lex_pos   = sum(l_lex)

        if jev_pos < 3 and human_pos < 3:
            kh_str = "          n/a"
        else:
            kh = cohen_kappa(h_jev, h_human)
            kh_str = f"        {kh:>6.3f}"
            kappas_human.append(kh)

        if has_qwen and c in jev_v_qwen and len(jev_v_qwen[c]["jev"]) > 0:
            q_jev  = jev_v_qwen[c]["jev"]
            q_qwen = jev_v_qwen[c]["qwen"]
            if sum(q_jev) < 3 and sum(q_qwen) < 3:
                kq_str = "          n/a"
            else:
                kq = cohen_kappa(q_jev, q_qwen)
                kq_str = f"        {kq:>6.3f}"
                kappas_qwen.append(kq)
        else:
            kq_str = "          n/a"

        if jev_pos < 3 and lex_pos < 3:
            kl_str = "            n/a"
        else:
            kl = cohen_kappa(l_jev, l_lex)
            kl_str = f"          {kl:>6.3f}"
            kappas_lex.append(kl)

        lines.append(f"{c:<35} {kh_str}  {kq_str}  {kl_str}")

    lines.append("-" * 100)
    if kappas_human:
        qwen_mean_str = f"{sum(kappas_qwen)/len(kappas_qwen):>13.3f}" if kappas_qwen else "          n/a"
        lines.append(
            f"{'Overall mean (reported categories)':<35} "
            f"{sum(kappas_human)/len(kappas_human):>13.3f}  "
            f"{qwen_mean_str}  "
            f"{sum(kappas_lex)/len(kappas_lex):>15.3f}"
        )
    lines.append("\nFor comparison — Run 2 lexicon vs. researcher hand-coding: κ = 0.226")
    lines.append(f"For comparison — Qwen vs. researcher hand-coding: κ = 0.438")
    lines.append("\nKappa benchmarks (Landis & Koch 1977):")
    lines.append("  <0.20 Slight  0.21-0.40 Fair  0.41-0.60 Moderate  0.61-0.80 Substantial  >0.80 Almost perfect")

    output = "\n".join(lines)
    print("\n" + output)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nSaved to {out_path}")

    # Return per-category kappas for threshold tuning
    cat_kappas = {}
    for c in CAT_IDS:
        h_jev   = jev_v_human[c]["jev"]
        h_human = jev_v_human[c]["human"]
        if sum(h_jev) >= 3 or sum(h_human) >= 3:
            cat_kappas[c] = cohen_kappa(h_jev, h_human)
    return cat_kappas


def tune_thresholds(post_texts):
    """
    Per-label threshold tuning following Deußer et al. (2026).
    Sweeps thresholds 0.1–0.9 per category to maximise Cohen's kappa
    against hand-coded labels on the validation set.
    Reports kappa at tuned thresholds vs. kappa at default 0.5.
    """
    probs_dict = load_probs()
    if not probs_dict:
        print("No probabilities file found. Run annotation first.")
        return

    hand_coded = load_hand_coded()
    common_ids = [pid for pid in probs_dict if pid in hand_coded and pid in post_texts]
    print(f"  Posts available for tuning: {len(common_ids)}")

    SWEEP = [round(t, 2) for t in [x / 100 for x in range(5, 95, 5)]]  # 0.05 to 0.90

    tuned_thresholds = {}
    tuned_kappas     = {}
    default_kappas   = {}

    for c in CAT_IDS:
        human_vec = [hand_coded[pid][c] for pid in common_ids]
        prob_vec  = [probs_dict[pid][c]  for pid in common_ids]

        human_pos = sum(human_vec)
        if human_pos < 3:
            continue  # skip categories with too few positives

        # Kappa at default threshold
        default_bin = [1 if p >= THRESHOLD else 0 for p in prob_vec]
        default_kappas[c] = cohen_kappa(default_bin, human_vec)

        # Find best threshold
        best_k, best_t = -999, THRESHOLD
        for t in SWEEP:
            pred = [1 if p >= t else 0 for p in prob_vec]
            k = cohen_kappa(pred, human_vec)
            if k > best_k:
                best_k, best_t = k, t

        tuned_thresholds[c] = best_t
        tuned_kappas[c]     = best_k

    # Report
    n = len(common_ids)
    lines = [
        "Jev — Per-label Threshold Tuning (Deußer et al. 2026)",
        f"Model: {MODEL}  |  n = {n}  |  sweep: 0.05–0.90 in steps of 0.05",
        "=" * 75,
        f"{'Category':<35} {'Default κ (0.50)':>16} {'Tuned κ':>9} {'Threshold':>10}",
        "-" * 75,
    ]

    dk_vals, tk_vals = [], []
    for c in CAT_IDS:
        if c not in tuned_kappas:
            lines.append(f"{c:<35} {'n/a':>16} {'n/a':>9} {'n/a':>10}")
            continue
        dk = default_kappas[c]
        tk = tuned_kappas[c]
        tt = tuned_thresholds[c]
        flag = " ▲" if tk > dk + 0.01 else ("  " if abs(tk - dk) <= 0.01 else " ▼")
        lines.append(f"{c:<35} {dk:>16.3f} {tk:>9.3f}{flag}  {tt:>8.2f}")
        dk_vals.append(dk)
        tk_vals.append(tk)

    lines.append("-" * 75)
    if dk_vals:
        lines.append(
            f"{'Mean (reported categories)':<35} "
            f"{sum(dk_vals)/len(dk_vals):>16.3f} "
            f"{sum(tk_vals)/len(tk_vals):>9.3f}"
        )

    lines.append("\nKappa benchmarks (Landis & Koch 1977):")
    lines.append("  <0.20 Slight  0.21-0.40 Fair  0.41-0.60 Moderate  0.61-0.80 Substantial  >0.80 Almost perfect")
    lines.append("\n▲ = tuned threshold improved kappa by >0.01")

    output = "\n".join(lines)
    print("\n" + output)
    with open(KAPPA_TUNED_OUT, "w", encoding="utf-8") as f:
        f.write(output)
    print(f"\nSaved to {KAPPA_TUNED_OUT}")

    # Apply tuned thresholds and write a binary annotations file for downstream use
    tuned_labels = probs_to_binary(probs_dict, tuned_thresholds)
    tuned_bin_out = ANNOTATIONS_OUT.replace(".csv", "_tuned.csv")
    with open(tuned_bin_out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["post_id"] + CAT_IDS)
        w.writeheader()
        for pid, labels in tuned_labels.items():
            row = {"post_id": pid}
            row.update(labels)
            w.writerow(row)
    print(f"Tuned binary annotations saved to {tuned_bin_out}")


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--annotate-only", action="store_true")
    parser.add_argument("--kappa-only",    action="store_true")
    parser.add_argument("--tune",          action="store_true",
                        help="Run per-label threshold tuning (Deußer et al. 2026)")
    args = parser.parse_args()

    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        print("ERROR: set OPENROUTER_API_KEY")
        return

    print("Loading hand-coded validation sample...")
    hand_coded = load_hand_coded()
    sample_ids = list(hand_coded.keys())
    print(f"  Valid coded posts: {len(sample_ids)}")

    print("Fetching post text from database...")
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()
    post_texts  = {}   # {pid: "title body"} — for kappa/tuning (lexicon matching needs joined text)
    post_fields = {}   # {pid: (title, body)} — for Jev structured state
    for i in range(0, len(sample_ids), 500):
        batch = sample_ids[i:i+500]
        ph    = ",".join("?" * len(batch))
        cur.execute(
            f"SELECT id,title,selftext FROM posts WHERE id IN ({ph}) "
            f"UNION ALL SELECT id,title,selftext FROM posts_extended WHERE id IN ({ph})",
            batch + batch
        )
        for pid, t, s in cur.fetchall():
            if pid not in post_texts:
                title = (t or "").strip()
                body  = (s or "").strip()
                post_texts[pid]  = title + " " + body
                post_fields[pid] = (title, body)
    conn.close()
    print(f"  Posts with text: {len(post_texts)}")

    if not args.kappa_only and not args.tune:
        posts = [(pid, post_fields[pid][0], post_fields[pid][1])
                 for pid in sample_ids if pid in post_fields]
        print(f"\nAnnotating {len(posts)} posts with {MODEL}...")
        annotate_with_llm(posts, api_key)

    if not args.annotate_only and not args.tune:
        print("\nComputing kappa at default threshold (0.5)...")
        compute_and_report_kappa(post_texts)

    if args.tune:
        print("\nRunning per-label threshold tuning...")
        tune_thresholds(post_texts)


if __name__ == "__main__":
    main()
