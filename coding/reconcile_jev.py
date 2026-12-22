"""
reconcile_jev.py
================
Reconciles the Jev production run to the correct 282,032-post exchange set
(from the MiniLM activity classifier).

Background
----------
The original Jev run used classifier_activity_merged.csv (292,024 exchange
posts from an older TF-IDF pipeline). The final activity classifier is
classifier_activity_fullcorpus_minilm_logreg4.csv (282,032 exchange posts).

This script:
  Step 1 — runs Jev on the 51,279 posts in MiniLM set but NOT in existing Jev
  Step 2 — merges: (existing Jev ∩ MiniLM) + new run = 282,032 final posts
            (61,254 posts in old Jev but NOT in MiniLM are discarded)

Run step 1 first (requires OPENROUTER_API_KEY):
    OPENROUTER_API_KEY=your_key python3 coding/reconcile_jev.py --run

After step 1 completes, merge:
    python3 coding/reconcile_jev.py --merge

Check progress anytime:
    python3 coding/reconcile_jev.py --status

Output files
------------
  data/results/llm_lexicon_reconcile_new.csv        — new 51,279 binary results
  data/results/llm_lexicon_reconcile_new_probs.csv  — new 51,279 prob results
  data/results/llm_lexicon_reconciled.csv           — final 282,032 binary
  data/results/llm_lexicon_reconciled_probs.csv     — final 282,032 probs
"""

import argparse
import csv
import os
import sqlite3
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import requests

# ── paths ──────────────────────────────────────────────────────────────────────
MINILM_CSV   = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/classifier_activity_fullcorpus_minilm_logreg4.csv"
OLD_BINARY   = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/llm_lexicon_production_jev.csv"
OLD_PROBS    = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/llm_lexicon_production_jev_probs.csv"
DB_PATH      = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"

NEW_BINARY   = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/llm_lexicon_reconcile_new.csv"
NEW_PROBS    = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/llm_lexicon_reconcile_new_probs.csv"
FINAL_BINARY = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/llm_lexicon_reconciled.csv"
FINAL_PROBS  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/llm_lexicon_reconciled_probs.csv"

# ── Jev config ─────────────────────────────────────────────────────────────────
MODEL         = "typesafe/jev-1.14"
DECISIONS_URL = "https://openrouter.ai/api/alpha/decisions"
THRESHOLD     = 0.5
CONCURRENCY   = 5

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
        "The post asks about collection management, binder organisation, display cases, shelving, or storage systems",
        "The post does not ask about collection organisation or display (note: asking about protecting individual cards from damage is NOT C08 — that is C01)"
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
        "The post does not ask about game rules in general. Asking how two specific named cards interact is NOT P01. Asking which cards to put in a deck is NOT P01."
    ),
    "P02": (
        "Does this post ask how two or more specific named cards work together, including combos, synergies, or rulings on a specific card-to-card interaction?",
        "The post asks about a specific interaction between named cards, including timing questions or combo potential",
        "The post does not ask about specific card-to-card interactions (note: general rules questions are NOT P02; deck strategy is NOT P02)"
    ),
    "P03": (
        "Does this post ask when something is releasing, whether something is out yet, or what changes are coming to the game — without asking about the full contents of a specific named set?",
        "The post asks about a release date, a restock date, a rotation date, upcoming format changes, or whether a recently announced product is available yet",
        "The post does not ask about timing or upcoming changes. Asking what cards are inside a specific named set is NOT P03. Asking where to buy something is NOT P03."
    ),
    "P04": (
        "Does this post ask for help building, improving, or evaluating a deck list, or ask for card recommendations for a specific deck strategy?",
        "The post asks for deck building advice, card ratios, card substitutions, or how to improve a specific deck or archetype",
        "The post does not ask about deck construction or strategy (note: general rules questions are NOT P04; specific card rulings are NOT P04)"
    ),
    "P06": (
        "Does this post ask about the specific contents, card list, pull rates, or chase cards of a named expansion set?",
        "The post names a specific set and asks about its card list, notable pulls, chase cards, pull rates, or whether it is worth buying",
        "The post does not ask about a specific set's card contents. Asking which set a card originally came from is NOT P06. Asking when a set releases is NOT P06."
    ),
}


# ── helpers ────────────────────────────────────────────────────────────────────

def fmt_time(seconds):
    h, m = divmod(int(seconds), 3600)
    m, s = divmod(m, 60)
    return f"{h}h {m}m {s}s" if h else f"{m}m {s}s" if m else f"{s}s"


def load_minilm_exchange():
    """Return dict {post_id: year} for all MiniLM exchange posts (282,032)."""
    posts = {}
    with open(MINILM_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["classifier_activity"] == "exchange":
                posts[row["post_id"]] = row.get("year", "")
    return posts


def load_old_jev_ids():
    """Return set of post_ids already in the old Jev binary output."""
    if not os.path.exists(OLD_BINARY):
        return set()
    with open(OLD_BINARY, encoding="utf-8") as f:
        return {row["post_id"] for row in csv.DictReader(f)}


def load_new_done():
    """Return set of post_ids already processed in the new run output."""
    if not os.path.exists(NEW_BINARY):
        return set()
    with open(NEW_BINARY, encoding="utf-8") as f:
        return {row["post_id"] for row in csv.DictReader(f)}


def fetch_texts(post_ids):
    """Fetch title + body from DB for given post IDs."""
    texts = {}
    ids = list(post_ids)
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    for i in range(0, len(ids), 500):
        batch = ids[i:i + 500]
        ph = ",".join("?" * len(batch))
        cur.execute(
            f"SELECT id,title,selftext FROM posts WHERE id IN ({ph}) "
            f"UNION ALL SELECT id,title,selftext FROM posts_extended WHERE id IN ({ph})",
            batch + batch
        )
        for pid, t, s in cur.fetchall():
            if pid not in texts:
                texts[pid] = ((t or "").strip(), (s or "").strip())
    conn.close()
    return texts


def classify_post(api_key, post_id, title, body):
    """Call Jev decisions API. Returns raw noul probabilities or None."""
    questions = {
        code: {
            "type": "noul",
            "instructions": instr,
            "criteria": {"true": true_c, "false": false_c}
        }
        for code, (instr, true_c, false_c) in QUESTIONS.items()
    }

    payload = {
        "model": MODEL,
        "state": {
            "subreddit": "r/PokemonTCG",
            "community": "Pokémon Trading Card Game collectors and players",
            "post_title": title[:300],
            "post_body": body[:1200],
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
            probs[full_id] = float(answers.get(code, {}).get("noul", 0.0))
        return probs
    except Exception as e:
        print(f"  ERROR {post_id}: {e}")
        return None


# ── commands ───────────────────────────────────────────────────────────────────

def cmd_status():
    """Report current state without running anything."""
    minilm = load_minilm_exchange()
    old_ids = load_old_jev_ids()
    new_done = load_new_done()

    need = set(minilm.keys()) - old_ids
    remaining = need - new_done

    print(f"MiniLM exchange posts (target):  {len(minilm):,}")
    print(f"Old Jev results:                 {len(old_ids):,}")
    print(f"Overlap (keep as-is):            {len(set(minilm.keys()) & old_ids):,}")
    print(f"Need new Jev run:                {len(need):,}")
    print(f"New run — already done:          {len(new_done):,}")
    print(f"New run — remaining:             {len(remaining):,}")
    print()
    if len(remaining) == 0 and len(new_done) > 0:
        print("New run complete. Ready to merge: python3 coding/reconcile_jev.py --merge")
    elif len(remaining) > 0:
        pct = (len(new_done) / len(need) * 100) if need else 0
        print(f"Progress: {pct:.1f}% ({len(new_done):,}/{len(need):,})")
        print("To continue: OPENROUTER_API_KEY=your_key python3 coding/reconcile_jev.py --run")


def cmd_run():
    """Run Jev on the 51,279 missing posts. Resumes if interrupted."""
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        print("ERROR: set OPENROUTER_API_KEY")
        return

    print("Loading MiniLM exchange posts...")
    minilm = load_minilm_exchange()
    print(f"  MiniLM exchange: {len(minilm):,}")

    print("Loading existing Jev results...")
    old_ids = load_old_jev_ids()
    print(f"  Existing Jev: {len(old_ids):,}")

    need = {pid: yr for pid, yr in minilm.items() if pid not in old_ids}
    print(f"  Need new run: {len(need):,}")

    print("Checking new run progress...")
    new_done = load_new_done()
    print(f"  Already done: {len(new_done):,}")

    todo_ids = {pid: yr for pid, yr in need.items() if pid not in new_done}
    print(f"  Remaining: {len(todo_ids):,}")

    if not todo_ids:
        print("\nAll new posts already classified. Run --merge to combine.")
        return

    print("Fetching post texts from DB...")
    texts = fetch_texts(todo_ids.keys())
    print(f"  Posts with text: {len(texts):,}")

    todo = [(pid, todo_ids[pid], texts[pid][0], texts[pid][1])
            for pid in todo_ids if pid in texts]
    no_text = len(todo_ids) - len(texts)
    if no_text:
        print(f"  WARNING: {no_text} posts have no text in DB — will be skipped")

    est_cost = len(todo) * 0.05 / 648
    print(f"\nClassifying {len(todo):,} posts at CONCURRENCY={CONCURRENCY}")
    print(f"Estimated cost: ~${est_cost:.2f}")
    print(f"Estimated time: ~{fmt_time(len(todo) / (1767 * CONCURRENCY / 10))}\n")

    write_bin_header = not os.path.exists(NEW_BINARY)
    write_prb_header = not os.path.exists(NEW_PROBS)

    bin_f = open(NEW_BINARY, "a", newline="", encoding="utf-8")
    prb_f = open(NEW_PROBS,  "a", newline="", encoding="utf-8")
    bin_w = csv.DictWriter(bin_f, fieldnames=["post_id", "year"] + CAT_IDS)
    prb_w = csv.DictWriter(prb_f, fieldnames=["post_id", "year"] + CAT_IDS)
    if write_bin_header:
        bin_w.writeheader()
    if write_prb_header:
        prb_w.writeheader()

    lock = threading.Lock()
    completed = [0]
    failed = [0]
    start = time.time()

    def process(pid, year, title, body):
        return pid, year, classify_post(api_key, pid, title, body)

    with ThreadPoolExecutor(max_workers=CONCURRENCY) as executor:
        futures = {executor.submit(process, pid, yr, t, b): pid
                   for pid, yr, t, b in todo}

        for future in as_completed(futures):
            pid, year, probs = future.result()
            with lock:
                if probs is not None:
                    row_b = {"post_id": pid, "year": year}
                    row_b.update({c: 1 if probs[c] >= THRESHOLD else 0 for c in CAT_IDS})
                    bin_w.writerow(row_b)

                    row_p = {"post_id": pid, "year": year}
                    row_p.update({c: f"{probs[c]:.4f}" for c in CAT_IDS})
                    prb_w.writerow(row_p)

                    completed[0] += 1
                else:
                    failed[0] += 1

                total_done = completed[0] + failed[0]
                if total_done % 500 == 0 or total_done == len(todo):
                    bin_f.flush()
                    prb_f.flush()
                    elapsed = time.time() - start
                    rate = completed[0] / elapsed if elapsed > 0 else 0
                    eta = (len(todo) - total_done) / rate if rate > 0 else 0
                    cost = completed[0] * 0.05 / 648
                    print(f"  {completed[0]:,}/{len(todo):,} | "
                          f"{rate * 60:.0f} posts/min | "
                          f"elapsed {fmt_time(elapsed)} | "
                          f"ETA {fmt_time(eta)} | "
                          f"~${cost:.2f}")

    bin_f.close()
    prb_f.close()

    elapsed = time.time() - start
    print(f"\nDone. {completed[0]:,} classified, {failed[0]} failed in {fmt_time(elapsed)}")
    print("Run --merge to combine with existing results.")


def cmd_merge():
    """Merge filtered old results + new results into final 282,032-post output."""
    print("Loading MiniLM exchange post IDs (target set)...")
    minilm = load_minilm_exchange()
    target_ids = set(minilm.keys())
    print(f"  Target: {len(target_ids):,}")

    # Check new run is complete
    new_done = load_new_done()
    old_ids = load_old_jev_ids()
    need = target_ids - old_ids
    missing_from_new = need - new_done
    if missing_from_new:
        print(f"WARNING: {len(missing_from_new):,} posts still need classification.")
        print("Run --run first, then --merge.")
        print("Proceeding with available data — these posts will be omitted.")

    # Merge binary
    print("\nMerging binary results...")
    written = set()
    with open(FINAL_BINARY, "w", newline="", encoding="utf-8") as out_f:
        writer = csv.DictWriter(out_f, fieldnames=["post_id", "year"] + CAT_IDS)
        writer.writeheader()

        # From old results — keep only posts in target set
        kept_old = 0
        with open(OLD_BINARY, encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["post_id"] in target_ids:
                    writer.writerow(row)
                    written.add(row["post_id"])
                    kept_old += 1
        print(f"  From old run (filtered): {kept_old:,}")

        # From new run
        added_new = 0
        if os.path.exists(NEW_BINARY):
            with open(NEW_BINARY, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    if row["post_id"] in target_ids and row["post_id"] not in written:
                        writer.writerow(row)
                        written.add(row["post_id"])
                        added_new += 1
        print(f"  From new run:            {added_new:,}")
        print(f"  Total written:           {len(written):,}")

    # Merge probs
    print("\nMerging probability results...")
    written_p = set()
    with open(FINAL_PROBS, "w", newline="", encoding="utf-8") as out_f:
        writer = csv.DictWriter(out_f, fieldnames=["post_id", "year"] + CAT_IDS)
        writer.writeheader()

        kept_old_p = 0
        if os.path.exists(OLD_PROBS):
            with open(OLD_PROBS, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    if row["post_id"] in target_ids:
                        writer.writerow(row)
                        written_p.add(row["post_id"])
                        kept_old_p += 1

        added_new_p = 0
        if os.path.exists(NEW_PROBS):
            with open(NEW_PROBS, encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    if row["post_id"] in target_ids and row["post_id"] not in written_p:
                        writer.writerow(row)
                        written_p.add(row["post_id"])
                        added_new_p += 1

        print(f"  Probs written: {len(written_p):,}")

    print(f"\nFinal outputs:")
    print(f"  Binary: {FINAL_BINARY}")
    print(f"  Probs:  {FINAL_PROBS}")
    print(f"\nExpected total: 282,032 | Actual: {len(written):,}")

    if len(written) != 282032:
        diff = 282032 - len(written)
        print(f"  WARNING: {abs(diff):,} posts {'missing' if diff > 0 else 'extra'}")
        print("  These are likely posts with no text in the DB.")

    # Year breakdown
    print("\nYear breakdown of final output:")
    from collections import defaultdict
    year_counts = defaultdict(int)
    with open(FINAL_BINARY, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            year_counts[row["year"]] += 1
    for y in sorted(year_counts):
        print(f"  {y}: {year_counts[y]:,}")


# ── entry point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reconcile Jev run to MiniLM 282,032 exchange posts")
    group = parser.add_mutually_exclusive_group(required=False)
    group.add_argument("--run",    action="store_true", help="Run Jev on 51,279 missing posts")
    group.add_argument("--merge",  action="store_true", help="Merge old filtered + new results")
    group.add_argument("--status", action="store_true", help="Check current progress")
    args = parser.parse_args()

    if args.status:
        cmd_status()
    elif args.run:
        cmd_run()
    elif args.merge:
        cmd_merge()
    else:
        # No flag: run everything end-to-end
        cmd_run()
        print("\n" + "="*60)
        print("Run complete. Starting merge...")
        print("="*60 + "\n")
        cmd_merge()
