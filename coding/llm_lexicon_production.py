"""
llm_lexicon_production.py
=========================
Runs LLM lexicon annotation on the stratified production sample (6,601 posts).
Outputs per-post labels + yearly category proportions + yearly co-occurrence.

Resumes automatically — skips posts already in output CSV.

Usage:
    TOGETHER_API_KEY=your_key python3 coding/llm_lexicon_production.py

Outputs:
    data/results/llm_lexicon_production.csv      — per-post labels + year
    data/results/llm_lexicon_yearly.txt          — category % per year
    data/results/llm_lexicon_cooccurrence.txt    — top co-occurring pairs per year
"""

import csv
import json
import os
import re
import time
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed

MODEL       = "Qwen/Qwen3.8-Flash"
CONCURRENCY = 10   # simultaneous API requests

# Qwen3.8-Flash pricing on Together.ai ($/1M tokens)
PRICE_INPUT  = 0.20
PRICE_OUTPUT = 0.20

INPUT_CSV  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/production_sample_50test.csv"
OUT_CSV    = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/llm_lexicon_production_test.csv"
OUT_YEARLY = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/llm_lexicon_yearly.txt"
OUT_COOCC  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/llm_lexicon_cooccurrence.txt"

CAT_IDS = [
    "C01_care_repair", "C02_availability", "C03_provenance",
    "C04_value_pricing", "C05_authenticity", "C07_hobby_history",
    "C08_display_organisation", "C09_marketplace", "C10_networking",
    "C11_peer_interests", "C12_objects_peer", "C13_condition_grading",
    "P01_rules", "P02_card_interactions", "P03_staying_current",
    "P04_deck_construction", "P06_expansion_set",
]

CAT_LABELS = {
    "C01_care_repair":          "Care & repair",
    "C02_availability":         "Availability",
    "C03_provenance":           "Provenance",
    "C04_value_pricing":        "Value & pricing",
    "C05_authenticity":         "Authenticity",
    "C07_hobby_history":        "Hobby history",
    "C08_display_organisation": "Display & org",
    "C09_marketplace":          "Marketplace",
    "C10_networking":           "Networking",
    "C11_peer_interests":       "Peer interests",
    "C12_objects_peer":         "Objects for peers",
    "C13_condition_grading":    "Condition/grading",
    "P01_rules":                "Rules & gameplay",
    "P02_card_interactions":    "Card interactions",
    "P03_staying_current":      "Staying current",
    "P04_deck_construction":    "Deck construction",
    "P06_expansion_set":        "Expansion sets",
}

SHORT_CODES = {
    "C01": "C01_care_repair", "C02": "C02_availability",
    "C03": "C03_provenance",  "C04": "C04_value_pricing",
    "C05": "C05_authenticity","C07": "C07_hobby_history",
    "C08": "C08_display_organisation", "C09": "C09_marketplace",
    "C10": "C10_networking",  "C11": "C11_peer_interests",
    "C12": "C12_objects_peer","C13": "C13_condition_grading",
    "P01": "P01_rules",       "P02": "P02_card_interactions",
    "P03": "P03_staying_current", "P04": "P04_deck_construction",
    "P06": "P06_expansion_set",
}

import sys as _sys
import os as _os
_sys.path.insert(0, _os.path.dirname(__file__))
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

Respond ONLY with a JSON array of matching short codes on a single line.
Examples: ["C04","C13"]  |  ["P04"]  |  []
Do not include any explanation."""


def load_input():
    """Load stratified sample: {post_id: {year, text}}"""
    posts = {}
    with open(INPUT_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            text = (row.get("title") or "") + " " + (row.get("body") or "")
            posts[row["post_id"]] = {"year": row.get("year", ""), "text": text.strip()}
    return posts


def load_done():
    """Return set of post_ids already in output CSV."""
    if not os.path.exists(OUT_CSV):
        return set()
    with open(OUT_CSV, encoding="utf-8") as f:
        return {row["post_id"] for row in csv.DictReader(f)}


def classify_post(client, post_id, text):
    """Call LLM and return binary label dict. Returns None on failure."""
    try:
        stream = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user",   "content": f"Post:\n{text[:1500]}"},
            ],
            max_tokens=100,
            temperature=0,
            stream=True,
        )
        raw = ""
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                raw += chunk.choices[0].delta.content

        raw = re.sub(r'<think>.*?</think>', '', raw, flags=re.DOTALL).strip()

        parsed = None
        try:
            parsed = json.loads(raw)
        except Exception:
            m = re.search(r'\[.*?\]', raw, re.DOTALL)
            if m:
                try:
                    parsed = json.loads(m.group())
                except Exception:
                    pass

        if not isinstance(parsed, list):
            print(f"  WARNING: bad response for {post_id}: {repr(raw[:100])}")
            return None

        labels = {c: 0 for c in CAT_IDS}
        for code in parsed:
            full = SHORT_CODES.get(str(code).strip().upper())
            if full:
                labels[full] = 1
        return labels

    except Exception as e:
        print(f"  ERROR on {post_id}: {e}")
        return None


def fmt_time(seconds):
    h, m = divmod(int(seconds), 3600)
    m, s = divmod(m, 60)
    if h:
        return f"{h}h {m}m {s}s"
    elif m:
        return f"{m}m {s}s"
    return f"{s}s"


def run_annotation():
    try:
        from together import Together
    except ImportError:
        print("ERROR: pip install together")
        return

    api_key = os.environ.get("TOGETHER_API_KEY")
    if not api_key:
        print("ERROR: set TOGETHER_API_KEY")
        return

    posts = load_input()
    done  = load_done()
    todo  = [(pid, posts[pid]) for pid in posts if pid not in done]
    print(f"Total: {len(posts):,} | Done: {len(done):,} | Remaining: {len(todo):,}")
    print(f"Concurrency: {CONCURRENCY} parallel requests\n")

    # Shared state (thread-safe via lock)
    lock        = threading.Lock()
    completed   = 0
    failed      = 0
    total_in    = 0   # input tokens (estimated)
    total_out   = 0   # output tokens (estimated)
    start       = time.time()

    write_header = not os.path.exists(OUT_CSV)
    out_f  = open(OUT_CSV, "a", newline="", encoding="utf-8")
    writer = csv.DictWriter(out_f, fieldnames=["post_id", "year"] + CAT_IDS)
    if write_header:
        writer.writeheader()

    def process(pid, info):
        client = Together(api_key=api_key)   # each thread gets its own client
        text   = info["text"]
        labels = classify_post(client, pid, text)

        # Estimate tokens: 1 token ≈ 4 chars
        in_tokens  = (len(SYSTEM_PROMPT) + len(text[:1500])) // 4
        out_tokens = 20   # short code array is ~20 tokens

        return pid, info["year"], labels, in_tokens, out_tokens

    with ThreadPoolExecutor(max_workers=CONCURRENCY) as executor:
        futures = {executor.submit(process, pid, info): pid
                   for pid, info in todo}

        for future in as_completed(futures):
            pid, year, labels, in_tok, out_tok = future.result()

            with lock:
                if labels is not None:
                    row = {"post_id": pid, "year": year}
                    row.update(labels)
                    writer.writerow(row)
                    completed += 1
                    total_in  += in_tok
                    total_out += out_tok
                else:
                    failed += 1

                total_done = completed + failed
                if total_done % 50 == 0 or total_done == len(todo):
                    out_f.flush()
                    elapsed   = time.time() - start
                    rate      = completed / elapsed if elapsed > 0 else 0
                    remaining = len(todo) - total_done
                    eta       = remaining / rate if rate > 0 else 0
                    cost      = (total_in * PRICE_INPUT + total_out * PRICE_OUTPUT) / 1_000_000
                    print(f"  {completed:,}/{len(todo):,} done | "
                          f"{rate*60:.1f} posts/min | "
                          f"elapsed {fmt_time(elapsed)} | "
                          f"ETA {fmt_time(eta)} | "
                          f"cost so far ~${cost:.4f}")

    out_f.close()
    elapsed   = time.time() - start
    rate      = completed / elapsed if elapsed > 0 else 0
    total_cost = (total_in * PRICE_INPUT + total_out * PRICE_OUTPUT) / 1_000_000

    print(f"\nDone. {completed:,} posts in {fmt_time(elapsed)} "
          f"({rate*60:.1f} posts/min)")
    print(f"Failed: {failed}")
    print(f"Estimated cost: ${total_cost:.4f}  "
          f"(~${total_cost / completed * len(posts):.4f} projected for full {len(posts):,} posts)")
    print(f"Results in {OUT_CSV}")


def compute_summaries():
    """Read output CSV and write yearly proportions + co-occurrence."""
    rows = []
    with open(OUT_CSV, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append(row)

    print(f"\nComputing summaries on {len(rows):,} classified posts...")

    # --- Yearly proportions ---
    yearly_counts = defaultdict(lambda: defaultdict(int))
    yearly_total  = defaultdict(int)
    yearly_null   = defaultdict(int)

    for row in rows:
        year = row.get("year", "")
        matched = [c for c in CAT_IDS if row.get(c, "0") == "1"]
        yearly_total[year] += 1
        if not matched:
            yearly_null[year] += 1
        for c in matched:
            yearly_counts[year][c] += 1

    years = sorted(yearly_total.keys())

    lines = ["LLM Lexicon Production — Yearly Category Proportions",
             f"Stratified sample: {len(rows):,} posts | Model: {MODEL}",
             "=" * 100]

    # Header row
    short = [c.split("_")[0] for c in CAT_IDS]
    lines.append(f"{'Year':<6} {'N':>6} {'Null%':>6}  " + "  ".join(f"{s:>5}" for s in short))
    lines.append("-" * 100)

    for year in years:
        n = yearly_total[year]
        null_pct = yearly_null[year] / n * 100 if n else 0
        row_str = f"{year:<6} {n:>6} {null_pct:>5.1f}%  "
        row_str += "  ".join(
            f"{yearly_counts[year][c]/n*100:>4.0f}%" for c in CAT_IDS
        )
        lines.append(row_str)

    with open(OUT_YEARLY, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"Yearly proportions saved to {OUT_YEARLY}")

    # --- Co-occurrence by year ---
    coocc_lines = ["LLM Lexicon Production — Co-occurrence by Year",
                   f"Stratified sample: {len(rows):,} posts",
                   "Metric: Jaccard similarity (co-occ / union)",
                   "=" * 80]

    for year in years:
        year_rows = [r for r in rows if r.get("year") == year]
        pair_counts   = defaultdict(int)
        single_counts = defaultdict(int)

        for row in year_rows:
            matched = [c for c in CAT_IDS if row.get(c, "0") == "1"]
            for c in matched:
                single_counts[c] += 1
            for i, a in enumerate(matched):
                for b in matched[i+1:]:
                    pair_counts[tuple(sorted([a, b]))] += 1

        top = sorted(pair_counts.items(), key=lambda x: -x[1])[:10]
        coocc_lines.append(f"\n{year} (n={len(year_rows)})")
        coocc_lines.append(f"  {'Category A':<32} {'Category B':<32} {'Co-occ':>7} {'Jaccard':>8}")
        coocc_lines.append("  " + "-" * 82)
        for (a, b), count in top:
            union = single_counts[a] + single_counts[b] - count
            jac   = count / union if union else 0
            coocc_lines.append(f"  {a:<32} {b:<32} {count:>7} {jac:>8.3f}")

    with open(OUT_COOCC, "w", encoding="utf-8") as f:
        f.write("\n".join(coocc_lines))
    print(f"Co-occurrence saved to {OUT_COOCC}")


if __name__ == "__main__":
    run_annotation()
    if os.path.exists(OUT_CSV):
        compute_summaries()
