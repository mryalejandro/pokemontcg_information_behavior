"""
llm_topic_together.py
=====================
Classify exchange posts using open-weight models via Together.ai API.

Applies the 13-topic codebook (from llm_topic_batch.py) to each post.
The LLM receives the full codebook as a system prompt and returns a
probability distribution across all 13 topics plus an orientation label.

Two models supported (select with --model flag):
  gpt-oss  →  openai/gpt-oss-120b   (JSON mode, non-streaming)
  qwen     →  Qwen/Qwen3.8-Flash    (streaming required)

Both are open-weight models available via Together.ai.

Usage:
  TOGETHER_API_KEY=your_key python3 llm_topic_together.py --model gpt-oss
  TOGETHER_API_KEY=your_key python3 llm_topic_together.py --model qwen

Resume capability: skips posts already written to the output CSV.
Saves a checkpoint every 25 posts.

Install dependency:  pip install together
Get a key at:        https://api.together.ai
"""

import argparse
import concurrent.futures
import csv
import json
import logging
import os
import sys
import time

from together import Together

# ── import CODEBOOK and TOPIC_KEYS from sibling module ────────────────────────
sys.path.insert(0, os.path.dirname(__file__))
from llm_topic_batch import CODEBOOK, TOPIC_KEYS  # noqa: E402

# ── paths ──────────────────────────────────────────────────────────────────────
# For validation run (318 hand-coded posts):
INPUT_CSV  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/hand_coding/Coding_1120_384_all.csv"

# Output CSV is set dynamically based on --model flag (see main())

# ── model settings ─────────────────────────────────────────────────────────────
DEFAULT_MODEL = "openai/gpt-oss-120b"
MAX_TOKENS    = 2048  # reasoning model needs headroom; full 13-topic JSON ~300 tokens + thinking
BODY_LIMIT    = 1500

KNOWN_MODELS = {
    "gpt-oss":  "openai/gpt-oss-120b",
    "qwen":     "Qwen/Qwen3.8-Flash",
}

JSON_MODE_MODELS = {"openai/gpt-oss-120b", "openai/gpt-oss-20b"}
STREAMING_MODELS = {"Qwen/Qwen3.8-Flash"}

# ── rate limiting ──────────────────────────────────────────────────────────────
SLEEP      = 0.0   # no per-call sleep needed; concurrency provides natural spacing
SLEEP_ERR  = 30    # seconds to wait after a rate-limit error
MAX_WORKERS = 10   # concurrent API requests

# ── output columns ─────────────────────────────────────────────────────────────
FIELDNAMES = [
    'post_id', 'year', 'title',
    'hand_topic', 'llm_top_topic', 'llm_top_share', 'match_topic',
    'hand_orient', 'llm_orient', 'match_orient', 'low_conf',
] + TOPIC_KEYS

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)


def get_client() -> Together:
    api_key = os.environ.get("TOGETHER_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "TOGETHER_API_KEY not set. Export it: export TOGETHER_API_KEY=your_key_here\n"
            "Get a key at https://api.together.ai"
        )
    return Together()


def build_text(title: str, body: str) -> str:
    text = f"TITLE: {title}"
    if body and body.strip():
        text += f"\n\nBODY: {body[:BODY_LIMIT]}"
    return text


def parse_response(raw: str) -> dict | None:
    if not raw:
        return None
    start = raw.find('{')
    end   = raw.rfind('}') + 1
    if start == -1 or end <= start:
        log.warning("No JSON object in response: %r", raw[:120])
        return None
    try:
        return json.loads(raw[start:end])
    except json.JSONDecodeError as exc:
        log.warning("JSON parse error (%s) in: %r", exc, raw[:120])
        return None


def load_done_ids() -> dict:
    done = {}
    if os.path.exists(OUTPUT_CSV):
        with open(OUTPUT_CSV, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                done[row['post_id']] = row
    return done


def save_results(results: list[dict]) -> None:
    with open(OUTPUT_CSV, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=FIELDNAMES)
        w.writeheader()
        w.writerows(results)


def classify_post(client: Together, post_text: str) -> dict | None:
    """
    Call Together.ai API for a single post. Returns parsed JSON dict or None on error.
    Handles streaming (required by Qwen) and JSON mode (GPT-OSS).
    Retries once on rate-limit (429).
    """
    time.sleep(SLEEP)
    kwargs = dict(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        temperature=0,
        messages=[
            {"role": "system", "content": CODEBOOK},
            {"role": "user",   "content": post_text},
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

    for attempt in range(2):
        try:
            raw = _do_call()
            if raw is None:
                return None
            return parse_response(raw)
        except Exception as exc:
            msg = str(exc)
            if "429" in msg or "rate" in msg.lower():
                log.warning("Rate limit hit — sleeping %ds", SLEEP_ERR)
                time.sleep(SLEEP_ERR)
            else:
                log.error("API error: %s", exc)
                return None
    return None


def build_row(pid, year, title, hand_topic, hand_orient, data) -> dict:
    shares   = data.get('topic_shares', {})
    orient   = data.get('orientation', 'unclear')
    top      = max(shares, key=shares.get) if shares else ''
    top_v    = shares.get(top, 0)
    low_conf = 'yes' if top_v < 0.4 else 'no'

    match_topic  = ''
    match_orient = ''
    if hand_topic:
        match_topic = 'yes' if hand_topic == top else 'no'
    if hand_orient:
        match_orient = 'yes' if orient == hand_orient else 'no'

    return {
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
        **{k: round(shares.get(k, 0), 3) for k in TOPIC_KEYS},
    }


def print_summary(results: list[dict], errors: list) -> None:
    coded   = [r for r in results if r.get('hand_topic')]
    matched = [r for r in coded  if r.get('match_topic') == 'yes']
    low     = [r for r in results if r.get('low_conf') == 'yes']
    if coded:
        log.info("Topic accuracy:       %d/%d = %.1f%%",
                 len(matched), len(coded), 100 * len(matched) / len(coded))
    log.info("Low confidence flags: %d/%d (%.1f%%)",
             len(low), len(results), 100 * len(low) / len(results))
    if errors:
        log.warning("Errors (%d):", len(errors))
        for pid, e in errors:
            log.warning("  %s: %s", pid, e)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=DEFAULT_MODEL,
                        help="Together.ai model ID, or shorthand: gpt-oss, qwen")
    parser.add_argument("--input", default=None,
                        help="Override input CSV path (default: validation CSV)")
    parser.add_argument("--output", default=None,
                        help="Override output CSV path (default: derived from model + input name)")
    args = parser.parse_args()

    model      = KNOWN_MODELS.get(args.model, args.model)
    input_csv  = args.input or INPUT_CSV

    # derive output filename from model shortname + input basename
    slug       = model.split("/")[-1].lower().replace(".", "_")
    if args.output:
        output = args.output
    else:
        import os
        base   = os.path.splitext(os.path.basename(input_csv))[0]
        output = os.path.join(os.path.dirname(input_csv).replace("/hand_coding", "/results"),
                              f"{slug}_{base}_results.csv")
        # keep old default for validation CSV
        if "Coding_1120_384_all" in input_csv:
            output = input_csv.replace(
                "/data/hand_coding/Coding_1120_384_all.csv",
                f"/data/results/{slug}_topic_results_validation.csv"
            )

    global MODEL, OUTPUT_CSV, INPUT_CSV_PATH
    MODEL           = model
    OUTPUT_CSV      = output
    INPUT_CSV_PATH  = input_csv

    client = get_client()
    log.info("Model:  %s", MODEL)
    log.info("Input:  %s", input_csv)
    log.info("Output: %s", OUTPUT_CSV)

    # Load input
    all_posts = []
    with open(input_csv, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            all_posts.append(row)

    # Resume: skip already-done posts
    existing = load_done_ids()
    pending  = [p for p in all_posts if p.get('post_id', '') not in existing]
    log.info("Total: %d | Done: %d | Pending: %d",
             len(all_posts), len(existing), len(pending))

    if not pending:
        log.info("Nothing to do — all posts already classified.")
        return

    results = list(existing.values())
    errors  = []

    def process_post(post):
        """Classify one post. Returns (row, error_msg) — called from worker threads."""
        pid        = post.get('post_id', '')
        year       = post.get('year', '')
        title      = post.get('title', '')
        body       = post.get('body', '') or post.get('selftext', '')
        hand_topic  = post.get('hand_topic', '').strip().lower()
        hand_orient = post.get('hand_orient', '')

        if hand_topic and hand_topic not in ('m', 'no_topic'):
            num     = hand_topic.split('_')[0].split('-')[0].strip()
            matched = next((k for k in TOPIC_KEYS if k.startswith(num + '_')), hand_topic)
            hand_topic = matched

        if hand_topic in ('m', 'no_topic'):
            return pid, None, 'skipped'

        post_text = build_text(title, body)
        data      = classify_post(client, post_text)

        if data is None:
            return pid, None, 'classification failed'

        row = build_row(pid, year, title, hand_topic, hand_orient, data)
        return pid, row, None

    completed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(process_post, post): post for post in pending}
        for future in concurrent.futures.as_completed(futures):
            completed += 1
            pid, row, err = future.result()

            if err == 'skipped':
                log.info("  [%d/%d] %s — skipped", completed, len(pending), pid)
                continue
            if err:
                errors.append((pid, err))
                log.warning("  [%d/%d] %s — FAILED: %s", completed, len(pending), pid, err)
                continue

            results.append(row)
            log.info("  [%d/%d] %s | top=%s (%.2f) | match=%s",
                     completed, len(pending), pid,
                     row['llm_top_topic'], row['llm_top_share'],
                     row.get('match_topic', '?'))

            # Checkpoint every 25 completions — only main thread writes
            if completed % 25 == 0:
                save_results(results)
                log.info("  → checkpoint saved (%d rows)", len(results))

    save_results(results)
    log.info("Saved %d rows → %s", len(results), OUTPUT_CSV)
    print_summary(results, errors)


if __name__ == "__main__":
    main()
