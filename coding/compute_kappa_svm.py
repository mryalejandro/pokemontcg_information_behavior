"""
compute_kappa_svm.py
====================
Computes Cohen's κ for the SVM extended validation run.

Inputs:
  - Hand-coded: /Volumes/Mary's Passport/thesis_pokemontcg/validation_svm_363.csv
  - Qwen results: data/results/qwen3_8-flash_production_sample_6564_svm_results.csv

Outputs:
  - κ at topic level (1–13)
  - κ at orientation level (market / collecting / gameplay)
  - Per-topic accuracy table
  - Effective n (after excluding non-genuine information requests)

Usage:
    python3 coding/compute_kappa_svm.py
"""

import csv
import sys
from collections import defaultdict, Counter

HAND_CODED = "/Volumes/Mary's Passport/thesis_pokemontcg/validation_svm_363.csv"
QWEN_RESULTS = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/qwen3_8-flash_production_sample_6564_svm_results.csv"

# Topic number → orientation
TOPIC_ORIENT = {
    "1": "gameplay", "2": "gameplay",
    "3": "collecting", "11": "collecting",
    "12": "collecting", "13": "collecting",
    "4": "market", "5": "market", "6": "market",
    "7": "market", "8": "market", "9": "market", "10": "market",
}

TOPIC_NAMES = {
    "1":  "Deck Construction & Strategy",
    "2":  "Game Rules & Getting Started",
    "3":  "Card & Set Knowledge",
    "4":  "Card Value",
    "5":  "Card Grading",
    "6":  "Card Authenticity",
    "7":  "Investment Advice",
    "8":  "Platform & Marketplace",
    "9":  "Market Conditions",
    "10": "Reseller & Scalper Behavior",
    "11": "Card Physical Care",
    "12": "Card Aesthetics",
    "13": "Collecting Practice",
}


def cohen_kappa(y_true, y_pred):
    """Compute Cohen's κ from two lists of labels."""
    labels = sorted(set(y_true) | set(y_pred))
    n = len(y_true)
    if n == 0:
        return float("nan")

    # Observed agreement
    p_o = sum(a == b for a, b in zip(y_true, y_pred)) / n

    # Expected agreement
    true_counts = Counter(y_true)
    pred_counts = Counter(y_pred)
    p_e = sum((true_counts[l] / n) * (pred_counts[l] / n) for l in labels)

    if p_e == 1.0:
        return 1.0
    return (p_o - p_e) / (1 - p_e)


def extract_topic_number(raw: str) -> str:
    """Extract numeric topic from strings like '1 - Deck Construction & Strategy' or '1'."""
    raw = raw.strip()
    if not raw:
        return ""
    # Handle "N - Name" format
    if " - " in raw:
        return raw.split(" - ")[0].strip()
    # Handle plain number
    return raw.split()[0].strip()


def main():
    # ── 1. Load hand-coded data ────────────────────────────────────────────────
    hand = {}
    excluded = 0
    with open(HAND_CODED, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            pid = row["post_id"].strip()
            other = row.get("other", "").strip()
            topic_raw = row.get("hand_topic", "").strip()
            topic_num = extract_topic_number(topic_raw)

            if other or not topic_num:
                excluded += 1
                continue

            orient = TOPIC_ORIENT.get(topic_num, "unclear")
            hand[pid] = {"topic": topic_num, "orientation": orient}

    print(f"Hand-coded: {len(hand)} valid posts ({excluded} excluded)")

    # ── 2. Load Qwen results ───────────────────────────────────────────────────
    qwen = {}
    with open(QWEN_RESULTS, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            pid = row["post_id"].strip()
            # llm_top_topic is like "1_deck_strategy" — extract number
            top = row.get("llm_top_topic", "").strip()
            if top:
                topic_num = top.split("_")[0]
                orient = TOPIC_ORIENT.get(topic_num, "unclear")
                qwen[pid] = {"topic": topic_num, "orientation": orient}

    print(f"Qwen results: {len(qwen)} posts classified")

    # ── 3. Merge on post_id ────────────────────────────────────────────────────
    matched = [(hand[pid], qwen[pid]) for pid in hand if pid in qwen]
    print(f"Matched: {len(matched)} posts\n")

    if not matched:
        print("ERROR: No matching post IDs. Check that Qwen run is complete.")
        sys.exit(1)

    y_topic_hand  = [m[0]["topic"]       for m in matched]
    y_topic_qwen  = [m[1]["topic"]       for m in matched]
    y_orient_hand = [m[0]["orientation"] for m in matched]
    y_orient_qwen = [m[1]["orientation"] for m in matched]

    # ── 4. Compute κ ──────────────────────────────────────────────────────────
    kappa_topic  = cohen_kappa(y_topic_hand, y_topic_qwen)
    kappa_orient = cohen_kappa(y_orient_hand, y_orient_qwen)
    acc_topic    = sum(a == b for a, b in zip(y_topic_hand, y_topic_qwen)) / len(matched)
    acc_orient   = sum(a == b for a, b in zip(y_orient_hand, y_orient_qwen)) / len(matched)

    print(f"{'='*50}")
    print(f"TOPIC LEVEL    κ = {kappa_topic:.3f}  (accuracy {acc_topic*100:.1f}%,  n={len(matched)})")
    print(f"ORIENTATION    κ = {kappa_orient:.3f}  (accuracy {acc_orient*100:.1f}%,  n={len(matched)})")
    print(f"{'='*50}\n")

    # ── 5. Per-topic accuracy ──────────────────────────────────────────────────
    per_topic = defaultdict(lambda: {"correct": 0, "total": 0})
    for h, q in zip(y_topic_hand, y_topic_qwen):
        per_topic[h]["total"] += 1
        if h == q:
            per_topic[h]["correct"] += 1

    print(f"{'#':<4}  {'Topic':<35}  {'Orient':<12}  {'n':>4}  {'Acc':>6}")
    print(f"{'-'*4}  {'-'*35}  {'-'*12}  {'-'*4}  {'-'*6}")
    for num in sorted(per_topic.keys(), key=lambda x: int(x)):
        d = per_topic[num]
        acc = d["correct"] / d["total"] * 100 if d["total"] else 0
        caution = " *" if d["total"] < 10 else ""
        print(f"{num:<4}  {TOPIC_NAMES.get(num,'?'):<35}  "
              f"{TOPIC_ORIENT.get(num,'?'):<12}  "
              f"{d['total']:>4}  {acc:>5.1f}%{caution}")
    print(f"\n* = fewer than 10 validation instances, interpret with caution")

    # ── 6. Per-orientation accuracy ────────────────────────────────────────────
    print(f"\n{'Orientation':<14}  {'n':>4}  {'Acc':>6}")
    print(f"{'-'*14}  {'-'*4}  {'-'*6}")
    per_orient = defaultdict(lambda: {"correct": 0, "total": 0})
    for h, q in zip(y_orient_hand, y_orient_qwen):
        per_orient[h]["total"] += 1
        if h == q:
            per_orient[h]["correct"] += 1
    for o in ["market", "collecting", "gameplay"]:
        d = per_orient[o]
        acc = d["correct"] / d["total"] * 100 if d["total"] else 0
        print(f"{o:<14}  {d['total']:>4}  {acc:>5.1f}%")


if __name__ == "__main__":
    main()
