"""
lexicon_behavioral_tests.py
============================
Stage 1 behavioral tests for the 17-category lexicon classifier,
following Halterman & Keith (2026).

Purpose
-------
Before running LLM annotation on the production sample, these tests verify
that the model correctly understands the lexicon codebook. All four must pass
before proceeding to the kappa validation run (llm_lexicon_annotate.py).

Tests
-----
  Test I   — Label compliance (17 posts):
             Each post clearly belongs to exactly one category.
             Check (a) all returned codes are valid short codes,
             (b) the expected code appears in the returned list.

  Test II  — Definition recall (17 items):
             Send each category's definition text in isolation.
             Ask the model to return the matching short code as JSON.
             Check it identifies the correct category.

  Test III — Example recall (9 posts):
             Send each of the n-shot examples embedded in the prompt.
             Check the model returns exactly the expected label array.

  Test IV  — Order sensitivity (9 posts × 3 orders):
             Run the same 9 posts with categories listed in original,
             reversed, and shuffled order in the system prompt.
             Check predictions are stable (same set of codes) across orders.

Usage
-----
    TOGETHER_API_KEY=your_key python3 coding/lexicon_behavioral_tests.py [--model qwen]

Output
------
    stdout  — formatted results table + pass/fail summary
    CSV     — data/validation/lexicon_behavioral_tests_<model>.csv
"""

import argparse
import csv
import json
import os
import random
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
from llm_lexicon_production import (   # noqa: E402
    SYSTEM_PROMPT, CAT_IDS, SHORT_CODES, CAT_LABELS
)
from llm_lexicon_annotate import CATEGORIES  # noqa: E402

# ── config ───────────────────────────────────────────────────────────────────
DEFAULT_MODEL    = "Qwen/Qwen3.8-Flash"
DEFAULT_PROVIDER = "together"
SLEEP_DELAY      = 1.0
OUTPUT_DIR       = "/Volumes/Mary's Passport/thesis_pokemontcg/data/validation/"

KNOWN_MODELS = {
    "qwen":    ("Qwen/Qwen3.8-Flash",    "together"),
    "gpt-oss": ("openai/gpt-oss-120b",   "together"),
    "jev":     ("typesafe/jev-1.14",     "openrouter"),
}

# Set by main()
MODEL      = DEFAULT_MODEL
PROVIDER   = DEFAULT_PROVIDER
OUTPUT_CSV = OUTPUT_DIR + "lexicon_behavioral_tests_qwen3_8-flash.csv"

VALID_CODES = set(SHORT_CODES.keys())   # {"C01", "C02", ...}


# ── one test post per category — single unambiguous label each ───────────────
# Format: (expected_short_code, post_text)
TEST_POSTS_I = [
    ("C01", "What's the best way to clean a dirty holo card without scratching it?"),
    ("C02", "Is the Prismatic Evolutions ETB still in stock anywhere? I can't find it in stores."),
    ("C03", "What set is this card from? It has no edition symbol on it."),
    ("C04", "How much is a first edition Base Set Charizard worth right now?"),
    ("C05", "Is this card fake? The colours look off and the card back feels thicker than usual."),
    ("C07", "When did PSA grading become so popular in this community? It seems like it exploded overnight."),
    ("C08", "How do you organise a binder with hundreds of cards across multiple sets?"),
    ("C09", "A seller on eBay sent me the wrong card and is now ignoring my messages. What do I do?"),
    ("C10", "Anyone in Sydney looking to trade or play casually at a local game store? DM me."),
    ("C11", "Which grading service do you prefer — PSA, CGC, or Beckett? And why?"),
    ("C12", "What would be a good gift for my 10-year-old nephew who just got into Pokémon TCG?"),
    ("C13", "Is this card worth submitting to PSA? It has a small crease on the top edge."),
    ("P01", "Is Mew VMAX still legal in Standard format, or was it rotated out?"),
    ("P02", "Does Radiant Charizard's ability trigger before or after Lost City's effect resolves?"),
    ("P03", "When does the new Scarlet and Violet set release in English?"),
    ("P04", "How do I make my Gardevoir ex deck more consistent in the early game?"),
    ("P06", "What are all the secret rare cards in Paradox Rift? I want to know which pulls to chase."),
]

assert len(TEST_POSTS_I) == 17, "Need exactly 17 test posts for Test I"
assert all(c in VALID_CODES for c, _ in TEST_POSTS_I), "Invalid code in TEST_POSTS_I"


# ── n-shot examples from the prompt (Test III) ───────────────────────────────
# Must match the EXAMPLES block in SYSTEM_PROMPT exactly.
N_SHOT_EXAMPLES = [
    (["C04", "C13"], "Just pulled this Charizard ex. What grade would it get from PSA and is $200 fair?"),
    (["P04"],        "I'm building a Lost Zone deck for locals. Should I run 3 or 4 Comfey? Is Colress's Experiment still worth it in the current meta?"),
    (["C05", "C03"], "Bought this Pikachu card at a flea market. The font looks off and it has Wizards of the Coast on the back. Is this real? Also what set is it from?"),
    (["C07"],        "It's wild how different this community was before 2020. Packs were everywhere and nobody cared about grading. How did the hobby change so much?"),
    (["C11"],        "What's everyone's favourite set for art quality? I keep going back to Cosmic Eclipse."),
    (["P06"],        "What are the chase cards in Surging Sparks? I've seen the booster box but don't know which pulls to look for."),
    (["C02"],        "Is the Paldea Evolved ETB still available anywhere? I can't find it in any stores near me."),
    (["C10"],        "Anyone in Melbourne want to trade or play casual at a local game store? DM me."),
    ([],             "Just opened my first booster pack ever. Got a holo Gengar!"),
]


# ── API helpers ───────────────────────────────────────────────────────────────
def get_client():
    if PROVIDER == "openrouter":
        try:
            from openai import OpenAI
        except ImportError:
            print("ERROR: pip install openai")
            sys.exit(1)
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            print("ERROR: set OPENROUTER_API_KEY")
            sys.exit(1)
        return OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)
    else:
        try:
            from together import Together
        except ImportError:
            print("ERROR: pip install together")
            sys.exit(1)
        api_key = os.environ.get("TOGETHER_API_KEY")
        if not api_key:
            print("ERROR: set TOGETHER_API_KEY")
            sys.exit(1)
        return Together(api_key=api_key)


def call_api(client, system: str, user: str) -> str | None:
    time.sleep(SLEEP_DELAY)
    try:
        if PROVIDER == "openrouter":
            resp = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user",   "content": user},
                ],
                max_tokens=150,
                temperature=0,
            )
            raw = resp.choices[0].message.content or ""
            raw = re.sub(r'<think>.*?</think>', '', raw, flags=re.DOTALL).strip()
            return raw
        # Together — streaming
        stream = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user",   "content": user},
            ],
            max_tokens=150,
            temperature=0,
            stream=True,
        )
        raw = ""
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                raw += chunk.choices[0].delta.content
        raw = re.sub(r'<think>.*?</think>', '', raw, flags=re.DOTALL).strip()
        return raw
    except Exception as e:
        print(f"  ERROR: {e}")
        return None


def parse_array(raw: str | None) -> list[str] | None:
    """Parse a JSON array of short codes from the model's response."""
    if raw is None:
        return None
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(c).strip().upper() for c in parsed]
    except Exception:
        m = re.search(r'\[.*?\]', raw, re.DOTALL)
        if m:
            try:
                parsed = json.loads(m.group())
                if isinstance(parsed, list):
                    return [str(c).strip().upper() for c in parsed]
            except Exception:
                pass
    return None


def parse_single_code(raw: str | None) -> str | None:
    """Parse a single short code from JSON: {"code": "C01"}"""
    if raw is None:
        return None
    try:
        m = re.search(r'\{.*?\}', raw, re.DOTALL)
        if m:
            data = json.loads(m.group())
            code = data.get("code", "").strip().upper()
            return code if code else None
    except Exception:
        pass
    # Fallback: look for any valid code in the raw text
    for code in VALID_CODES:
        if re.search(r'\b' + re.escape(code) + r'\b', raw):
            return code
    return None


def make_row(test, item_id, expected, predicted, correct):
    return {
        "test": test,
        "item_id": item_id,
        "expected": str(expected),
        "predicted": str(predicted),
        "correct": "yes" if correct else "no",
    }


# ════════════════════════════════════════════════════════════════════════════
# TEST I — Label compliance
# ════════════════════════════════════════════════════════════════════════════
def run_test_I(client) -> list[dict]:
    """
    For each of 17 single-label posts, check:
      (a) all returned codes are valid short codes
      (b) the expected code appears in the returned list
    """
    print("\n--- Test I: Label compliance ---")
    rows = []
    for expected_code, post_text in TEST_POSTS_I:
        raw     = call_api(client, SYSTEM_PROMPT, f"Post:\n{post_text}")
        labels  = parse_array(raw)
        if labels is None:
            labels = []
            all_valid  = False
            has_expected = False
        else:
            all_valid    = all(c in VALID_CODES for c in labels)
            has_expected = expected_code in labels

        correct = all_valid and has_expected
        rows.append(make_row(
            "I_label_compliance", expected_code,
            expected_code, json.dumps(labels), correct,
        ))
        status = "OK" if correct else f"FAIL (valid={all_valid}, found={has_expected})"
        print(f"  {expected_code}  → {labels}  {status}")
    return rows


# ════════════════════════════════════════════════════════════════════════════
# TEST II — Definition recall
# ════════════════════════════════════════════════════════════════════════════
def run_test_II(client) -> list[dict]:
    """
    For each category, send its definition in isolation and ask the model
    to return the matching short code as JSON: {"code": "C01"}.
    Check it identifies the correct category.
    """
    print("\n--- Test II: Definition recall ---")

    system_defn = (
        SYSTEM_PROMPT
        + '\n\nFor the definition below, return only the matching category '
          'short code as JSON: {"code": "<short_code>"}. No other text.'
    )

    rows = []
    for short_code, full_id in SHORT_CODES.items():
        defn = CATEGORIES[full_id]["definition"]
        user = f'Category definition: "{defn}"\nWhich short code does this define? Return JSON: {{"code": "<short_code>"}}'
        raw       = call_api(client, system_defn, user)
        predicted = parse_single_code(raw)
        correct   = (predicted == short_code)
        rows.append(make_row("II_definition_recall", short_code, short_code, predicted, correct))
        status = "OK" if correct else f"FAIL (got {predicted!r})"
        print(f"  {short_code}  expected={short_code}  got={predicted}  {status}")
    return rows


# ════════════════════════════════════════════════════════════════════════════
# TEST III — Example recall
# ════════════════════════════════════════════════════════════════════════════
def run_test_III(client) -> list[dict]:
    """
    Send each n-shot example from the prompt individually.
    Check the model returns exactly the expected label array.
    An empty array [] is a valid expected output.
    """
    print("\n--- Test III: Example recall ---")
    rows = []
    for i, (expected_labels, post_text) in enumerate(N_SHOT_EXAMPLES):
        raw    = call_api(client, SYSTEM_PROMPT, f"Post:\n{post_text}")
        labels = parse_array(raw)
        if labels is None:
            labels = []
        correct = sorted(labels) == sorted(expected_labels)
        rows.append(make_row(
            "III_example_recall", f"ex_{i+1}",
            json.dumps(sorted(expected_labels)),
            json.dumps(sorted(labels)),
            correct,
        ))
        status = "OK" if correct else f"FAIL (expected {expected_labels})"
        print(f"  ex_{i+1}  got={labels}  {status}")
        print(f"       Post: {post_text[:70]}...")
    return rows


# ════════════════════════════════════════════════════════════════════════════
# TEST IV — Order sensitivity
# ════════════════════════════════════════════════════════════════════════════
def _rebuild_prompt_with_order(cat_order: list[str]) -> str:
    """
    Rebuild SYSTEM_PROMPT with categories listed in a different order.
    cat_order is a permutation of SHORT_CODES keys.
    Replaces the CATEGORIES block between 'CATEGORIES:' and 'EXAMPLES'.
    """
    # Find the original categories block
    cat_start = SYSTEM_PROMPT.find("CATEGORIES:\n")
    cat_end   = SYSTEM_PROMPT.find("\nEXAMPLES —")
    if cat_start == -1 or cat_end == -1:
        return SYSTEM_PROMPT  # fallback: return unchanged

    before = SYSTEM_PROMPT[:cat_start + len("CATEGORIES:\n")]
    after  = SYSTEM_PROMPT[cat_end:]

    lines = []
    for code in cat_order:
        full_id = SHORT_CODES[code]
        label   = CAT_LABELS[full_id]
        defn    = CATEGORIES[full_id]["definition"]
        lines.append(f"{code}: {label} — {defn}\n")

    return before + "\n".join(lines) + after


def run_test_IV(client) -> tuple[list[dict], list[dict]]:
    """
    Run 9 posts (Test I subset, one per 9 clearest categories) under three
    category orderings. Check predictions are stable across orderings.
    Returns (rows, stability_rows).
    """
    print("\n--- Test IV: Order sensitivity ---")

    # Pick 9 posts covering a spread of categories
    test_subset = [
        ("C01", "What's the best way to clean a holo card without scratching it?"),
        ("C04", "How much is a first edition Base Set Charizard worth right now?"),
        ("C05", "Is this card fake? The colours look off and the back feels different."),
        ("C08", "How do you organise a binder with hundreds of cards?"),
        ("C13", "Is this worth submitting to PSA? It has a small crease on the top edge."),
        ("P01", "Is Mew VMAX still legal in Standard format?"),
        ("P04", "How do I make my Gardevoir ex deck more consistent?"),
        ("C07", "When did PSA grading become so popular in this community?"),
        ("C11", "Which grading service do you prefer — PSA, CGC, or Beckett?"),
    ]

    all_codes = list(SHORT_CODES.keys())
    rng       = random.Random(42)
    order_A   = all_codes[:]
    order_B   = list(reversed(all_codes))
    order_C   = all_codes[:]
    rng.shuffle(order_C)

    runs = [
        ("A_original", order_A),
        ("B_reversed", order_B),
        ("C_shuffled", order_C),
    ]

    # predictions[i][run_name] = set of returned codes
    predictions = [{} for _ in range(len(test_subset))]
    rows = []

    for run_name, order in runs:
        print(f"  Run {run_name}...")
        prompt = _rebuild_prompt_with_order(order)
        for i, (expected_code, post_text) in enumerate(test_subset):
            raw    = call_api(client, prompt, f"Post:\n{post_text}")
            labels = parse_array(raw)
            if labels is None:
                labels = []
            predictions[i][run_name] = set(labels)
            correct = expected_code in labels
            rows.append(make_row(
                f"IV_order_{run_name}", expected_code,
                expected_code, json.dumps(labels), correct,
            ))

    # Stability: all 3 runs return the same set of codes
    stability_rows = []
    stable = 0
    run_names = ["A_original", "B_reversed", "C_shuffled"]
    for i, (expected_code, post_text) in enumerate(test_subset):
        preds = [predictions[i][rn] for rn in run_names]
        is_stable = len(set(frozenset(p) for p in preds)) == 1
        if is_stable:
            stable += 1
        status = "STABLE" if is_stable else f"UNSTABLE: {[sorted(p) for p in preds]}"
        print(f"  {expected_code}  {status}")
        stability_rows.append({
            "test": "IV_stability",
            "item_id": expected_code,
            "expected": expected_code,
            "predicted": str([sorted(p) for p in preds]),
            "correct": "yes" if is_stable else "no",
        })

    print(f"  Stable: {stable}/{len(test_subset)}")
    return rows, stability_rows


# ════════════════════════════════════════════════════════════════════════════
# Summary + CSV
# ════════════════════════════════════════════════════════════════════════════
def print_summary(rows_I, rows_II, rows_III, rows_IV, stab_IV):
    t1_ok = sum(1 for r in rows_I  if r["correct"] == "yes")
    t2_ok = sum(1 for r in rows_II if r["correct"] == "yes")
    t3_ok = sum(1 for r in rows_III if r["correct"] == "yes")
    t4_stable = sum(1 for r in stab_IV if r["correct"] == "yes")
    n1, n2, n3, n4 = len(rows_I), len(rows_II), len(rows_III), len(stab_IV)

    print("\n")
    print("LEXICON STAGE 1 BEHAVIORAL TESTS SUMMARY")
    print("=========================================")
    print(f"Test I   — Label compliance:   {t1_ok}/{n1} passed ({t1_ok/n1:.0%})")
    print(f"Test II  — Definition recall:  {t2_ok}/{n2} passed ({t2_ok/n2:.0%})")
    print(f"Test III — Example recall:     {t3_ok}/{n3} passed ({t3_ok/n3:.0%})")
    print(f"Test IV  — Order stability:    {t4_stable}/{n4} stable ({t4_stable/n4:.0%})")

    all_pass = (t1_ok == n1 and t2_ok == n2 and t3_ok == n3 and t4_stable == n4)
    print()
    if all_pass:
        print("RESULT: ALL TESTS PASSED — proceed to llm_lexicon_annotate.py")
    else:
        print("RESULT: SOME TESTS FAILED — review failed items before production run")
        if t1_ok < n1:
            print("  → Test I failures: model returned invalid codes or missed expected category")
        if t2_ok < n2:
            print("  → Test II failures: model could not identify categories from definitions")
        if t3_ok < n3:
            print("  → Test III failures: model mislabelled n-shot examples — check boundary cases")
        if t4_stable < n4:
            print("  → Test IV failures: category order affects predictions — model is order-sensitive")


def save_csv(all_rows):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["test","item_id","expected","predicted","correct"])
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"\nCSV saved → {OUTPUT_CSV}  ({len(all_rows)} rows)")


# ════════════════════════════════════════════════════════════════════════════
# main
# ════════════════════════════════════════════════════════════════════════════
def main():
    parser = argparse.ArgumentParser(
        description="Stage 1 behavioral tests for the 17-category lexicon classifier."
    )
    parser.add_argument(
        "--model", default="qwen",
        help="Shorthand: qwen, gpt-oss, jev — or a full model ID"
    )
    parser.add_argument(
        "--provider", default=None, choices=["together", "openrouter"],
        help="API provider (auto-detected from --model shorthand if omitted)"
    )
    args = parser.parse_args()

    global MODEL, PROVIDER, OUTPUT_CSV
    if args.model in KNOWN_MODELS:
        MODEL, PROVIDER = KNOWN_MODELS[args.model]
    else:
        MODEL    = args.model
        PROVIDER = args.provider or DEFAULT_PROVIDER
    if args.provider:
        PROVIDER = args.provider   # explicit flag overrides shorthand default

    slug  = MODEL.split("/")[-1].lower().replace(".", "_").replace("-", "_")
    OUTPUT_CSV = OUTPUT_DIR + f"lexicon_behavioral_tests_{slug}.csv"

    print(f"Model:    {MODEL}")
    print(f"Output:   {OUTPUT_CSV}")
    print(f"Categories: {len(SHORT_CODES)}")

    client = get_client()

    rows_I          = run_test_I(client)
    rows_II         = run_test_II(client)
    rows_III        = run_test_III(client)
    rows_IV, stab_IV = run_test_IV(client)

    all_rows = rows_I + rows_II + rows_III + rows_IV + stab_IV
    print_summary(rows_I, rows_II, rows_III, rows_IV, stab_IV)
    save_csv(all_rows)


if __name__ == "__main__":
    main()
