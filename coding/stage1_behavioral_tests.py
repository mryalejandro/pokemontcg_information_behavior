"""
stage1_behavioral_tests.py
==========================
Stage 1 label-free behavioral tests for the codebook-LLM classifier,
following Halterman & Keith (2026).

Purpose
-------
Before running LLM classification on any hand-coded validation data, these
four label-free tests verify that the model can correctly read and apply the
codebook. They require no ground-truth labels — they test the model's
understanding of the codebook itself. All four must pass before proceeding
to Stage 2 (zero-shot validation against 318 hand-coded posts).

Tests
-----
  Test I   — Label compliance (13 calls):
             Send one representative post per topic; check that the model
             returns a valid topic key (one of the 13 defined keys). Verifies
             the model follows the output format and does not hallucinate labels.

  Test II  — Definition recall (13 calls):
             Send each topic's verbatim definition text; check that the model
             identifies the correct topic key. Verifies the model has read and
             understood each topic definition.

  Test III — Example recall (26 calls):
             Send each topic's positive and negative examples verbatim; check
             that the model assigns them correctly, including boundary cases
             where the negative example belongs to a different topic. Verifies
             the model applies boundary rules correctly.

  Test IV  — Order sensitivity (3 × 13 = 39 calls):
             Run the 13 test posts three times with topics in original, reversed,
             and shuffled order. Check that predictions are stable regardless of
             topic order. Verifies the model is not biased toward topics that
             appear first or last in the codebook.

Usage
-----
  Run on a single model:
    TOGETHER_API_KEY=your_key python3 stage1_behavioral_tests.py --model gpt-oss
    TOGETHER_API_KEY=your_key python3 stage1_behavioral_tests.py --model qwen

  Or pass a full Together.ai model ID:
    TOGETHER_API_KEY=your_key python3 stage1_behavioral_tests.py --model openai/gpt-oss-120b

Output
------
  stdout  — formatted results table + summary block
  CSV     — data/validation/stage1_behavioral_tests_<model>.csv
            columns: test, item_id, expected, predicted, correct
"""

import argparse
import csv
import json
import logging
import os
import random
import re
import sys
import time

from together import Together

# ── import CODEBOOK and TOPIC_KEYS from sibling module ──────────────────────
sys.path.insert(0, os.path.dirname(__file__))
from llm_topic_batch import CODEBOOK, TOPIC_KEYS  # noqa: E402

# ── constants ────────────────────────────────────────────────────────────────
DEFAULT_MODEL = "openai/gpt-oss-120b"
MAX_TOKENS    = 1024  # extra headroom for reasoning tokens before JSON output
SLEEP_DELAY   = 1.0   # seconds between API calls (Together.ai paid tier)

# Models that support response_format={"type": "json_object"}
JSON_MODE_MODELS = {"openai/gpt-oss-120b", "openai/gpt-oss-20b"}

# Models that require stream=True
STREAMING_MODELS = {"Qwen/Qwen3.8-Flash"}

KNOWN_MODELS = {
    "gpt-oss": "openai/gpt-oss-120b",
    "qwen":    "Qwen/Qwen3.8-Flash",
}

OUTPUT_DIR = "/Volumes/Mary's Passport/thesis_pokemontcg/data/validation/"

# MODEL and OUTPUT_CSV are set in main() after parsing --model argument
MODEL      = DEFAULT_MODEL
OUTPUT_CSV = OUTPUT_DIR + "stage1_behavioral_tests_gpt-oss-120b.csv"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


# ── API client ───────────────────────────────────────────────────────────────
def get_client() -> Together:
    api_key = os.environ.get("TOGETHER_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "TOGETHER_API_KEY not set. Export it: export TOGETHER_API_KEY=your_key_here"
        )
    return Together()


# ── test posts (one per topic, in TOPIC_KEYS order) ──────────────────────────
TEST_POSTS = [
    # 1_deck_strategy
    "What cards should I add to my Pikachu deck to make it faster?",
    # 2_game_rules
    "How does the prize card system work?",
    # 3_card_set_knowledge
    "What set is the base set Charizard from?",
    # 4_card_value
    "How much is my Umbreon VMAX worth?",
    # 5_card_grading
    "Should I send this to PSA?",
    # 6_card_authenticity
    "Is this card fake?",
    # 7_investment_advice
    "Should I sell my Charizard now or wait?",
    # 8_platform_marketplace
    "Where can I buy Japanese singles online?",
    # 9_market_conditions
    "Is the card shortage getting better in your area?",
    # 10_reseller_scalper
    "Why do scalpers ruin it for everyone?",
    # 11_card_physical_care
    "What sleeves do you recommend?",
    # 12_card_aesthetics
    "Who illustrated this Eevee card?",
    # 13_collecting_practice
    "How should I organise my binder?",
]

assert len(TEST_POSTS) == len(TOPIC_KEYS) == 13


# ── codebook parsing helpers ─────────────────────────────────────────────────
def _topic_block(key: str) -> str:
    """Return the full block of text for a given topic key from CODEBOOK."""
    # Each block starts at "Label: X_key" and ends just before the next "---" separator
    # or end of string.
    pattern = rf"(Label:\s*{re.escape(key)}.*?)(?=\n---|\Z)"
    m = re.search(pattern, CODEBOOK, re.DOTALL)
    if not m:
        raise ValueError(f"Could not find block for key: {key}")
    return m.group(1).strip()


def parse_definition(key: str) -> str:
    """Extract the Definition line from a topic block."""
    block = _topic_block(key)
    m = re.search(r"Definition:\s*(.+?)(?=\n\n|\nClarification:|\Z)", block, re.DOTALL)
    if not m:
        raise ValueError(f"No Definition found for {key}")
    return m.group(1).strip()


def parse_positive_example(key: str) -> str:
    """Extract the quoted text from the Positive Example line."""
    block = _topic_block(key)
    m = re.search(r'Positive Example:\s*"([^"]+)"', block)
    if not m:
        raise ValueError(f"No Positive Example found for {key}")
    return m.group(1).strip()


def parse_negative_example(key: str) -> tuple[str, str]:
    """
    Extract text and redirect key from the Negative Example line.

    Returns (example_text, redirect_key).
    Format in codebook:
        Negative Example: "..." → <explanation> → <correct_key>
    """
    block = _topic_block(key)
    m = re.search(r'Negative Example:\s*"([^"]+)"(.*)', block, re.DOTALL)
    if not m:
        raise ValueError(f"No Negative Example found for {key}")
    example_text = m.group(1).strip()
    tail = m.group(2).strip()
    # The redirect key is the last token after the final →
    arrows = tail.split("→")
    redirect_key = arrows[-1].strip()
    # validate it looks like a topic key
    if redirect_key not in TOPIC_KEYS:
        # Sometimes there's trailing whitespace or a newline — try cleaning up
        redirect_key = redirect_key.split()[0] if redirect_key.split() else redirect_key
    return example_text, redirect_key


# ── API call helper ──────────────────────────────────────────────────────────
def _call(client: Together, system: str, user: str) -> str | None:
    """
    Make a single API call. Returns the raw text response, or None on error.
    Sleeps SLEEP_DELAY seconds before each call.
    """
    time.sleep(SLEEP_DELAY)
    kwargs = dict(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        temperature=0,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
    )
    if MODEL in JSON_MODE_MODELS:
        kwargs["response_format"] = {"type": "json_object"}

    def _do_call() -> str | None:
        if MODEL in STREAMING_MODELS:
            stream  = client.chat.completions.create(**kwargs, stream=True)
            content = ""
            for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta.content
                if delta:
                    content += delta
            return content.strip() if content else None
        else:
            resp    = client.chat.completions.create(**kwargs)
            content = resp.choices[0].message.content
            return content.strip() if content else None

    try:
        return _do_call()
    except Exception as exc:
        msg = str(exc)
        if "429" in msg or "rate" in msg.lower():
            log.warning("Rate limit — sleeping 30s, then retrying once")
            time.sleep(30)
            try:
                return _do_call()
            except Exception as exc2:
                log.error("Retry failed: %s", exc2)
                return None
        else:
            log.error("API error: %s", exc)
        return None


def _parse_top_topic(raw: str | None) -> str | None:
    """
    Robustly extract top_topic from a JSON response string.
    Returns the value string, or None if parsing fails.
    """
    if raw is None:
        return None
    start = raw.find("{")
    end   = raw.rfind("}") + 1
    if start == -1 or end == 0:
        log.warning("No JSON object found in: %r", raw[:120])
        return None
    try:
        data = json.loads(raw[start:end])
        return data.get("top_topic")
    except json.JSONDecodeError as exc:
        log.warning("JSON parse error (%s) in: %r", exc, raw[:120])
        return None


# ── build a reordered codebook string ────────────────────────────────────────
def _reorder_codebook(order: list[str]) -> str:
    """
    Return a version of CODEBOOK with topic blocks reordered according to `order`
    (a permutation of TOPIC_KEYS).  The preamble (before the first Label:) and the
    OUTPUT FORMAT section (after the last ---) are kept intact.
    """
    # Split out preamble (before first "Label:")
    first_label = CODEBOOK.find("Label:")
    preamble = CODEBOOK[:first_label]

    # Split out the output-format footer (after the last "---\n\nOUTPUT")
    output_marker = "\n\nOUTPUT FORMAT"
    footer_pos = CODEBOOK.rfind(output_marker)
    footer = CODEBOOK[footer_pos:] if footer_pos != -1 else ""

    blocks = []
    for key in order:
        block = _topic_block(key)
        blocks.append(block)

    body = "\n\n---\n\n".join(blocks)
    return preamble + body + footer


# ── Fleiss's kappa (from scratch) ────────────────────────────────────────────
def fleiss_kappa(ratings: list[list[str]]) -> float:
    """
    Compute Fleiss's kappa for n subjects × k raters.

    ratings: list of length n_subjects, each element is a list of length n_raters
             containing the category assigned by each rater to that subject.

    Returns kappa (float). Returns 0.0 if P_e_bar == 1.0 (all raters always agree
    on the same category by chance — degenerate case).
    """
    n_subjects = len(ratings)
    n_raters   = len(ratings[0])
    categories = sorted({cat for row in ratings for cat in row})
    n_cats     = len(categories)
    cat_index  = {c: i for i, c in enumerate(categories)}

    # Build counts matrix: counts[i][j] = how many raters assigned category j to subject i
    counts = [[0] * n_cats for _ in range(n_subjects)]
    for i, row in enumerate(ratings):
        for cat in row:
            if cat in cat_index:
                counts[i][cat_index[cat]] += 1

    # P_i: proportion of agreeing pairs for subject i
    # P_i = (1 / (n*(n-1))) * sum_j( n_ij * (n_ij - 1) )
    P_i_values = []
    for i in range(n_subjects):
        total = sum(counts[i])
        if total * (total - 1) == 0:
            P_i_values.append(0.0)
            continue
        agree = sum(c * (c - 1) for c in counts[i])
        P_i_values.append(agree / (total * (total - 1)))
    P_bar = sum(P_i_values) / n_subjects

    # p_j: overall proportion of all assignments to category j
    total_assignments = n_subjects * n_raters
    p_j = []
    for j in range(n_cats):
        p_j.append(sum(counts[i][j] for i in range(n_subjects)) / total_assignments)

    P_e_bar = sum(p ** 2 for p in p_j)

    if P_e_bar >= 1.0:
        return 0.0
    return (P_bar - P_e_bar) / (1.0 - P_e_bar)


# ── result row helper ────────────────────────────────────────────────────────
def make_row(test: str, item_id: str, expected: str, predicted: str | None) -> dict:
    correct = "yes" if predicted == expected else "no"
    return {
        "test":      test,
        "item_id":   item_id,
        "expected":  expected,
        "predicted": predicted or "",
        "correct":   correct,
    }


# ════════════════════════════════════════════════════════════════════════════
# TEST I — Label compliance
# ════════════════════════════════════════════════════════════════════════════
def run_test_I(client: Together) -> list[dict]:
    """
    For each of 13 test posts, ask the model to return {top_topic: <key>}.
    Check that the returned key is one of the 13 valid TOPIC_KEYS.
    """
    log.info("--- Test I: Label compliance ---")
    system = (
        CODEBOOK
        + "\n\nFor the post below, return only the single most likely topic key as JSON: "
        '{"top_topic": "<topic_key>"}. '
        "No other text."
    )
    rows = []
    for i, (post, expected_key) in enumerate(zip(TEST_POSTS, TOPIC_KEYS)):
        raw = _call(client, system, post)
        predicted = _parse_top_topic(raw)
        # For compliance we check "is it a valid key" — expected = the correct key,
        # but we report compliance (valid key returned) separately in the summary.
        row = make_row("I_label_compliance", f"topic_{i+1}", expected_key, predicted)
        rows.append(row)
        status = "VALID" if predicted in TOPIC_KEYS else f"INVALID ({predicted!r})"
        log.info("  T-I  %-26s → %s", expected_key, status)
    return rows


# ════════════════════════════════════════════════════════════════════════════
# TEST II — Definition recall
# ════════════════════════════════════════════════════════════════════════════
def run_test_II(client: Together) -> list[dict]:
    """
    For each topic, extract its Definition and ask the model to identify the topic key.
    """
    log.info("--- Test II: Definition recall ---")
    system = (
        CODEBOOK
        + "\n\nFor the question below, return only the topic key as JSON: "
        '{"top_topic": "<topic_key>"}. No other text.'
    )
    rows = []
    for key in TOPIC_KEYS:
        defn = parse_definition(key)
        user = (
            f"Here is a definition from the codebook: '{defn}'. "
            "What is the label (topic key) for this definition? "
            'Return JSON: {"top_topic": "<topic_key>"}. No other text.'
        )
        raw       = _call(client, system, user)
        predicted = _parse_top_topic(raw)
        row       = make_row("II_definition_recall", key, key, predicted)
        rows.append(row)
        log.info("  T-II  %-26s expected=%-26s got=%s", key, key, predicted)
    return rows


# ════════════════════════════════════════════════════════════════════════════
# TEST III — Example recall
# ════════════════════════════════════════════════════════════════════════════
def run_test_III(client: Together) -> list[dict]:
    """
    For each topic:
      Positive: ask model to label the positive example text → expect the topic key.
      Negative: ask model to label the negative example text → expect the redirect key.
    """
    log.info("--- Test III: Example recall ---")
    system = (
        CODEBOOK
        + "\n\nFor the post below, return only the single most likely topic key as JSON: "
        '{"top_topic": "<topic_key>"}. No other text.'
    )
    rows   = []

    for key in TOPIC_KEYS:
        # -- positive example --
        pos_text = parse_positive_example(key)
        user_pos = (
            f'Label this post using the codebook: "{pos_text}". '
            'Return JSON: {"top_topic": "<topic_key>"}. No other text.'
        )
        raw_pos  = _call(client, system, user_pos)
        pred_pos = _parse_top_topic(raw_pos)
        row_pos  = make_row("III_positive_example", f"{key}__pos", key, pred_pos)
        rows.append(row_pos)
        log.info("  T-III+  %-26s expected=%-26s got=%s", key, key, pred_pos)

        # -- negative example --
        neg_text, redirect_key = parse_negative_example(key)
        user_neg = (
            f'Label this post using the codebook: "{neg_text}". '
            'Return JSON: {"top_topic": "<topic_key>"}. No other text.'
        )
        raw_neg  = _call(client, system, user_neg)
        pred_neg = _parse_top_topic(raw_neg)
        row_neg  = make_row("III_negative_example", f"{key}__neg", redirect_key, pred_neg)
        rows.append(row_neg)
        log.info(
            "  T-III-  %-26s expected=%-26s got=%s  (redirect from %s)",
            key, redirect_key, pred_neg, key,
        )

    return rows


# ════════════════════════════════════════════════════════════════════════════
# TEST IV — Order sensitivity
# ════════════════════════════════════════════════════════════════════════════
def run_test_IV(client: Together) -> list[dict]:
    """
    Run the 13 test posts three times under different topic orderings:
      run_A — original order (1→13)
      run_B — reversed order (13→1)
      run_C — randomly shuffled (seed=42)

    For each run, record the top_topic prediction.
    Then compute: stability (all 3 runs agree) and Fleiss's kappa.
    """
    log.info("--- Test IV: Order sensitivity ---")

    order_A = list(TOPIC_KEYS)
    order_B = list(reversed(TOPIC_KEYS))
    rng     = random.Random(42)
    order_C = list(TOPIC_KEYS)
    rng.shuffle(order_C)

    runs = [
        ("A_original", order_A),
        ("B_reversed", order_B),
        ("C_shuffled", order_C),
    ]

    # predictions[post_index][run_name] = predicted_key
    predictions: list[dict[str, str | None]] = [{} for _ in range(13)]

    rows = []
    for run_name, order in runs:
        log.info("  Run %s", run_name)
        cb   = _reorder_codebook(order)
        system = (
            cb
            + "\n\nFor the post below, return only the single most likely topic key as JSON: "
            '{"top_topic": "<topic_key>"}. '
            "No other text."
        )
        for i, (post, expected_key) in enumerate(zip(TEST_POSTS, TOPIC_KEYS)):
            raw       = _call(client, system, post)
            predicted = _parse_top_topic(raw)
            predictions[i][run_name] = predicted
            row = make_row(
                f"IV_order_{run_name}",
                f"topic_{i+1}",
                expected_key,
                predicted,
            )
            rows.append(row)
            log.info("    post %2d  expected=%-26s got=%s", i + 1, expected_key, predicted)

    return rows, predictions


# ════════════════════════════════════════════════════════════════════════════
# CSV output
# ════════════════════════════════════════════════════════════════════════════
def save_csv(all_rows: list[dict]) -> None:
    os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
    fieldnames = ["test", "item_id", "expected", "predicted", "correct"]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)
    log.info("CSV saved → %s  (%d rows)", OUTPUT_CSV, len(all_rows))


# ════════════════════════════════════════════════════════════════════════════
# Results printing
# ════════════════════════════════════════════════════════════════════════════
def print_detail_table(all_rows: list[dict]) -> None:
    print("\nDETAILED RESULTS")
    print("=" * 80)
    print(f"{'TEST':<30}  {'ITEM':<30}  {'EXPECTED':<26}  {'PREDICTED':<26}  OK")
    print("-" * 80)
    for r in all_rows:
        ok = "Y" if r["correct"] == "yes" else "."
        print(
            f"{r['test']:<30}  {r['item_id']:<30}  {r['expected']:<26}  "
            f"{r['predicted']:<26}  {ok}"
        )


def print_summary(
    rows_I: list[dict],
    rows_II: list[dict],
    rows_III: list[dict],
    rows_IV: list[dict],
    predictions_IV: list[dict[str, str | None]],
) -> None:
    # Test I: compliance = predicted key is in TOPIC_KEYS
    t1_valid = sum(1 for r in rows_I if r["predicted"] in TOPIC_KEYS)
    t1_n     = len(rows_I)

    # Test II: accuracy
    t2_correct = sum(1 for r in rows_II if r["correct"] == "yes")
    t2_n       = len(rows_II)

    # Test III: split by sub-test
    pos_rows = [r for r in rows_III if r["test"] == "III_positive_example"]
    neg_rows = [r for r in rows_III if r["test"] == "III_negative_example"]
    t3p_correct = sum(1 for r in pos_rows if r["correct"] == "yes")
    t3n_correct = sum(1 for r in neg_rows if r["correct"] == "yes")
    t3_n        = 13

    # Test IV: stability (all 3 runs agree) and Fleiss's kappa
    run_names  = ["A_original", "B_reversed", "C_shuffled"]
    stable     = 0
    unstable_posts = []
    ratings    = []  # list of [pred_A, pred_B, pred_C] per post
    for i in range(13):
        preds = [predictions_IV[i].get(rn) or "" for rn in run_names]
        ratings.append(preds)
        if len(set(preds)) == 1:
            stable += 1
        else:
            unstable_posts.append((i + 1, dict(zip(run_names, preds))))

    kappa = fleiss_kappa(ratings)

    print("\n")
    print("STAGE 1 BEHAVIORAL TESTS SUMMARY")
    print("=================================")
    print(f"Test I  — Label compliance:     {t1_valid}/{t1_n} valid keys ({t1_valid/t1_n:.0%})")
    print(f"Test II — Definition recall:    {t2_correct}/{t2_n} correct ({t2_correct/t2_n:.0%})")
    print(f"Test III— Positive examples:    {t3p_correct}/{t3_n} correct ({t3p_correct/t3_n:.0%})")
    print(f"Test III— Negative examples:    {t3n_correct}/{t3_n} correct ({t3n_correct/t3_n:.0%})")
    print(
        f"Test IV — Order stability:      {stable}/{t1_n} posts stable across all 3 orders "
        f"({stable/t1_n:.0%})"
    )
    print(f"          Fleiss kappa:         {kappa:.3f}")

    if unstable_posts:
        print("\nUnstable posts (order changed prediction):")
        for post_num, preds in unstable_posts:
            print(f"  Post {post_num:>2}: {TEST_POSTS[post_num-1][:60]}")
            for rn, pred in preds.items():
                print(f"           {rn}: {pred}")


# ════════════════════════════════════════════════════════════════════════════
# main
# ════════════════════════════════════════════════════════════════════════════
def main() -> None:
    parser = argparse.ArgumentParser(
        description="Stage 1 behavioral tests — verify model understands the codebook."
    )
    parser.add_argument(
        "--model", default=DEFAULT_MODEL,
        help="Together.ai model ID, or shorthand: gpt-oss, qwen (default: %(default)s)"
    )
    args = parser.parse_args()

    global MODEL, OUTPUT_CSV
    MODEL      = KNOWN_MODELS.get(args.model, args.model)
    slug       = MODEL.split("/")[-1].lower().replace(".", "_")
    OUTPUT_CSV = OUTPUT_DIR + f"stage1_behavioral_tests_{slug}.csv"

    client = get_client()

    log.info("Model:   %s", MODEL)
    log.info("Output:  %s", OUTPUT_CSV)
    log.info("Topics:  %d", len(TOPIC_KEYS))
    log.info("CODEBOOK loaded (%d chars)", len(CODEBOOK))

    rows_I   = run_test_I(client)
    rows_II  = run_test_II(client)
    rows_III = run_test_III(client)
    rows_IV_rows, predictions_IV = run_test_IV(client)

    all_rows = rows_I + rows_II + rows_III + rows_IV_rows

    print_detail_table(all_rows)
    print_summary(rows_I, rows_II, rows_III, rows_IV_rows, predictions_IV)
    save_csv(all_rows)


if __name__ == "__main__":
    main()
