"""
ablation_codebook.py
====================
Halterman & Keith (2026) Stage 3 — codebook component ablation.

Four conditions following Halterman & Keith's additive-stripping design:

  A — full codebook (BASELINE, loaded from existing Qwen validation results)
      Definition + Clarification + Negative Clarification + Positive Example
      + Negative Example  →  κ=0.680 (already run, not re-run here)

  B — definitions only
      Definition + Clarification + Negative Clarification
      (examples stripped)

  C — definitions only, no clarifications
      Definition only
      (clarifications and examples stripped)

  D — names only
      "key — Display Name" pairs, no definitions, no examples, no clarifications

All new conditions (B, C, D) use Qwen 3.8 Flash via Together.ai — same model
as condition A for a clean within-model comparison.

The codebook is stripped programmatically by removing lines that begin with
"Positive Example:", "Negative Example:", "Clarification:", or
"Negative Clarification:" from each topic block.

Outputs:
  ABLATION_CSV  — post_id, hand_topic, cond_a–d top topics
  Prints kappa table after completion and at every checkpoint.

Usage:
  TOGETHER_API_KEY=... python3 ablation_codebook.py
"""

import csv
import json
import os
import re
import sys
import time

from together import Together

# ── paths ──────────────────────────────────────────────────────────────────────
RESEARCHER_CSV   = "/Volumes/Mary's Passport/thesis_pokemontcg/data/hand_coding/Coding_1120_384_all.csv"
QWEN_RESULTS_CSV = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/qwen3_8-flash_topic_results_validation.csv"
ABLATION_CSV     = "/Volumes/Mary's Passport/thesis_pokemontcg/data/validation/ablation_codebook.csv"

# ── import CODEBOOK and TOPIC_KEYS ────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(__file__))
from llm_topic_batch import CODEBOOK, TOPIC_KEYS  # noqa: E402

MODEL      = "Qwen/Qwen3.8-Flash"
MAX_TOKENS = 128
BODY_LIMIT = 1500
SLEEP      = 1.0
SLEEP_ERR  = 30

TOPIC_NAMES = {
    "1_deck_strategy":        "Deck Construction & Strategy",
    "2_game_rules":           "Game Rules & Getting Started",
    "3_card_set_knowledge":   "Card & Set Knowledge",
    "4_card_value":           "Card Value",
    "5_card_grading":         "Card Grading",
    "6_card_authenticity":    "Card Authenticity",
    "7_investment_advice":    "Investment Advice",
    "8_platform_marketplace": "Platform & Marketplace Navigation",
    "9_market_conditions":    "Market Conditions",
    "10_reseller_scalper":    "Reseller & Scalper Behavior",
    "11_card_physical_care":  "Card Physical Care",
    "12_card_aesthetics":     "Card Aesthetics",
    "13_collecting_practice": "Collecting Practice",
}

FIELDNAMES = [
    'post_id', 'hand_topic',
    'cond_a_full', 'cond_b_defs_only', 'cond_c_def_no_clarif', 'cond_d_names_only',
]


# ── codebook stripping ────────────────────────────────────────────────────────

def _strip_lines(codebook: str, prefixes_to_remove: list[str]) -> str:
    """Remove any line whose content starts with one of the given prefixes."""
    lines = codebook.split('\n')
    kept = []
    for line in lines:
        stripped = line.strip()
        if any(stripped.startswith(p) for p in prefixes_to_remove):
            continue
        kept.append(line)
    # collapse runs of 3+ blank lines to 2
    result = re.sub(r'\n{3,}', '\n\n', '\n'.join(kept))
    return result.strip()


def build_codebook_b(full: str) -> str:
    """B — definitions + clarifications, no examples."""
    return _strip_lines(full, ['Positive Example:', 'Negative Example:'])


def build_codebook_c(full: str) -> str:
    """C — definitions only, no clarifications, no examples."""
    return _strip_lines(full, [
        'Positive Example:', 'Negative Example:',
        'Clarification:', 'Negative Clarification:',
    ])


def build_codebook_d() -> str:
    """D — names only: key — Display Name pairs, nothing else."""
    names = '\n'.join(f'  {k} — {v}' for k, v in TOPIC_NAMES.items())
    keys  = ', '.join(TOPIC_KEYS)
    return (
        "You are classifying Reddit posts from r/PokemonTCG.\n"
        "The poster is seeking information or help from the community.\n\n"
        f"Topics:\n{names}\n\n"
        "Assign the single most fitting topic key.\n\n"
        "OUTPUT FORMAT (JSON only):\n"
        '{"top_topic": "<topic_key>"}\n\n'
        f"Where topic_key is exactly one of: {keys}"
    )


def _wrap_for_hard_label(codebook_body: str, keys_list: str) -> str:
    """
    Wrap a stripped codebook body in a system prompt that asks for a single
    hard label (top_topic JSON) instead of a full probability distribution.
    Used for conditions B and C where the full OUTPUT FORMAT from the original
    codebook (probability distribution) is replaced with a simpler request.
    """
    # Remove the original OUTPUT FORMAT block from the codebook body
    if 'OUTPUT FORMAT' in codebook_body:
        codebook_body = codebook_body[:codebook_body.index('OUTPUT FORMAT')].strip()

    return (
        codebook_body
        + "\n\n"
        "For the post below, return only the single most likely topic key as JSON:\n"
        '{"top_topic": "<topic_key>"}\n\n'
        f"Where topic_key is exactly one of: {keys_list}\n"
        "No other text."
    )


# ── LLM helpers ───────────────────────────────────────────────────────────────

def get_client() -> Together:
    api_key = os.environ.get('TOGETHER_API_KEY')
    if not api_key:
        raise EnvironmentError("TOGETHER_API_KEY not set.")
    return Together()


def build_post_text(title: str, body: str) -> str:
    text = f"TITLE: {title}"
    if body and body.strip():
        text += f"\n\nBODY: {body[:BODY_LIMIT]}"
    return text


def call_llm(client: Together, system_prompt: str, post_text: str) -> str:
    """Stream a single call to Qwen. Returns raw text or 'error'."""
    time.sleep(SLEEP)
    for _ in range(2):
        try:
            stream = client.chat.completions.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                temperature=0,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user",   "content": post_text},
                ],
                stream=True,
            )
            content = ""
            for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta.content
                if delta:
                    content += delta
            if not content.strip():
                return 'error'
            return content.strip()
        except Exception as e:
            msg = str(e)
            if "429" in msg or "rate" in msg.lower():
                print(f"  Rate limit — sleeping {SLEEP_ERR}s")
                time.sleep(SLEEP_ERR)
            else:
                print(f"  API error: {e}")
                return 'error'
    return 'error'


def parse_top_topic(raw: str) -> str:
    """Extract top_topic key from JSON response, handling Qwen thinking tags."""
    if '</think>' in raw:
        raw = raw[raw.rfind('</think>') + len('</think>'):]
    try:
        start = raw.find('{')
        end   = raw.rfind('}') + 1
        if start == -1 or end <= start:
            return 'parse_error'
        data  = json.loads(raw[start:end])
        topic = data.get('top_topic', '').strip()
        if topic in TOPIC_KEYS:
            return topic
        for k in TOPIC_KEYS:
            if k.startswith(topic.split('_')[0] + '_'):
                return k
        return topic
    except Exception:
        return 'parse_error'


# ── kappa ─────────────────────────────────────────────────────────────────────

def cohen_kappa(y1: list, y2: list) -> float | None:
    n = len(y1)
    if n == 0:
        return None
    labels = sorted(set(y1) | set(y2))
    po = sum(a == b for a, b in zip(y1, y2)) / n
    pe = sum((y1.count(l) / n) * (y2.count(l) / n) for l in labels)
    return round((po - pe) / (1 - pe), 3) if pe < 1.0 else 1.0


def interpret(k: float | None) -> str:
    if k is None: return "N/A"
    if k >= 0.80: return "almost perfect"
    if k >= 0.60: return "substantial"
    if k >= 0.40: return "moderate"
    if k >= 0.20: return "fair"
    return "slight"


# ── save + print ──────────────────────────────────────────────────────────────

def save_and_print(researcher: dict, cond_a: dict, cond_b: dict,
                   cond_c: dict, cond_d: dict) -> None:
    SKIP = {'', 'parse_error', 'error'}
    os.makedirs(os.path.dirname(ABLATION_CSV), exist_ok=True)

    rows = []
    for pid in researcher:
        rows.append({
            'post_id':              pid,
            'hand_topic':           researcher[pid],
            'cond_a_full':          cond_a.get(pid, ''),
            'cond_b_defs_only':     cond_b.get(pid, ''),
            'cond_c_def_no_clarif': cond_c.get(pid, ''),
            'cond_d_names_only':    cond_d.get(pid, ''),
        })

    with open(ABLATION_CSV, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nKappa comparison (n valid per condition):")
    print("=" * 65)
    for label, cond in [
        ("A — full codebook (baseline)",              cond_a),
        ("B — defs + clarifications, no examples",    cond_b),
        ("C — definitions only",                      cond_c),
        ("D — names only",                            cond_d),
    ]:
        hand = [researcher[p] for p in researcher if cond.get(p,'') not in SKIP]
        pred = [cond[p]        for p in researcher if cond.get(p,'') not in SKIP]
        if not hand:
            print(f"  {label}: no data yet")
            continue
        po = sum(h == p for h, p in zip(hand, pred)) / len(hand)
        k  = cohen_kappa(hand, pred)
        print(f"  {label}")
        print(f"    n={len(hand)}, agreement={po:.1%}, kappa={k} ({interpret(k)})")
    print()
    print("Benchmarks: 0.81+ almost perfect | 0.61–0.80 substantial | 0.41–0.60 moderate")


# ── main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    SKIP_LABELS = {'m', 'no_topic', ''}

    # Load hand topics + post text
    print("Loading validation data...")
    researcher: dict[str, str] = {}
    post_texts: dict[str, tuple[str, str]] = {}

    with open(RESEARCHER_CSV, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            pid   = row['post_id'].strip()
            topic = str(row.get('hand_topic', '') or '').strip().lower()
            title = str(row.get('title', '') or '').strip()
            body  = str(row.get('body', '') or '').strip()
            if topic not in SKIP_LABELS:
                num     = topic.split('_')[0].split('-')[0].strip()
                matched = next((k for k in TOPIC_KEYS if k.startswith(num + '_')), topic)
                researcher[pid] = matched
                post_texts[pid] = (title, body)

    print(f"  Posts with valid hand topics: {len(researcher)}")

    # Build all four prompts — same hard-label format for clean comparison
    keys_list  = ', '.join(TOPIC_KEYS)
    prompt_a   = _wrap_for_hard_label(CODEBOOK, keys_list)
    prompt_b   = _wrap_for_hard_label(build_codebook_b(CODEBOOK), keys_list)
    prompt_c   = _wrap_for_hard_label(build_codebook_c(CODEBOOK), keys_list)
    prompt_d   = build_codebook_d()

    # Resume from checkpoint
    cond_a: dict[str, str] = {}
    cond_b: dict[str, str] = {}
    cond_c: dict[str, str] = {}
    cond_d: dict[str, str] = {}
    if os.path.exists(ABLATION_CSV):
        with open(ABLATION_CSV, encoding='utf-8') as f:
            for row in csv.DictReader(f):
                pid = row['post_id']
                for cond, col in [(cond_a, 'cond_a_full'),
                                   (cond_b, 'cond_b_defs_only'),
                                   (cond_c, 'cond_c_def_no_clarif'),
                                   (cond_d, 'cond_d_names_only')]:
                    v = row.get(col, '')
                    if v and v not in ('parse_error', 'error'):
                        cond[pid] = v
        print(f"  Resuming: A={len(cond_a)}, B={len(cond_b)}, C={len(cond_c)}, D={len(cond_d)} already done")

    client  = get_client()
    pending = [pid for pid in post_texts
               if pid not in cond_a or pid not in cond_b
               or pid not in cond_c or pid not in cond_d]
    print(f"\nRunning ablation on {len(pending)} posts × 4 conditions (A, B, C, D)...")
    print("(four API calls per post)\n")

    for i, pid in enumerate(pending, 1):
        title, body = post_texts[pid]
        post_text   = build_post_text(title, body)

        if pid not in cond_a:
            cond_a[pid] = parse_top_topic(call_llm(client, prompt_a, post_text))
        if pid not in cond_b:
            cond_b[pid] = parse_top_topic(call_llm(client, prompt_b, post_text))
        if pid not in cond_c:
            cond_c[pid] = parse_top_topic(call_llm(client, prompt_c, post_text))
        if pid not in cond_d:
            cond_d[pid] = parse_top_topic(call_llm(client, prompt_d, post_text))

        if i % 25 == 0:
            print(f"  {i}/{len(pending)} done")
            save_and_print(researcher, cond_a, cond_b, cond_c, cond_d)

    print(f"\nDone. Ran {len(pending)} posts × 4 conditions.")
    save_and_print(researcher, cond_a, cond_b, cond_c, cond_d)
    print(f"Saved → {ABLATION_CSV}")


if __name__ == "__main__":
    main()
