"""
generate_thesis_numbers.py
==========================
Computes all numbers needed for thesis_draft_1215.tex from the
reconciled Jev output (llm_lexicon_reconciled.csv).

Outputs a single text file with all values ready to paste into the thesis,
organised by priority area matching CORRECT_NUMBERS.md.

Usage:
    python3 coding/generate_thesis_numbers.py

Output:
    data/results/thesis_numbers.txt
"""

import csv
import math
from collections import defaultdict

JEV_CSV  = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/llm_lexicon_reconciled.csv"
OUT_PATH = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/thesis_numbers_jev_reconciled.txt"

COLLECTOR_CATS = [
    "C01_care_repair", "C02_availability", "C03_provenance",
    "C04_value_pricing", "C05_authenticity", "C07_hobby_history",
    "C08_display_organisation", "C09_marketplace", "C10_networking",
    "C12_objects_peer", "C13_condition_grading",
]
PLAYER_CATS = [
    "P01_rules", "P03_staying_current",
    "P04_deck_construction", "P06_expansion_set",
]
# C11 excluded from hobbyist type categories (not collector or player)
# but included in ALL_CATS so C11-only posts are not counted as null
ALL_CATS = COLLECTOR_CATS + PLAYER_CATS + ["C11_peer_interests"]

YEARS = ["2016","2017","2018","2019","2020","2021","2022","2023","2024","2025","2026"]


def load_jev(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rows.append(row)
    return rows


def pct(n, d):
    if d == 0:
        return 0.0
    return n / d * 100


def fmt(v):
    return f"{v:.1f}\\%"


def jaccard(a, b, both):
    union = a + b - both
    return both / union if union > 0 else 0.0


def lift(p_a, p_b, p_both):
    if p_a * p_b == 0:
        return 0.0
    return p_both / (p_a * p_b)


def run():
    rows = load_jev(JEV_CSV)
    total = len(rows)
    print(f"Loaded {total:,} rows from reconciled Jev output")

    # Index by year
    by_year = defaultdict(list)
    for r in rows:
        by_year[r["year"]].append(r)

    lines = []
    lines.append("=" * 70)
    lines.append("THESIS NUMBERS — generated from llm_lexicon_reconciled.csv")
    lines.append(f"Total seeking posts: {total:,}")
    lines.append("=" * 70)

    # ── PRIORITY 1: overall count ──────────────────────────────────────────
    lines.append("\n## PRIORITY 1 — Replace 292,007 with 282,032")
    lines.append(f"Correct count: {total:,}")

    # ── PRIORITY 2: tab:hobbyist_year ──────────────────────────────────────
    lines.append("\n## PRIORITY 2 — tab:hobbyist_year")
    lines.append(f"{'Year':<6} {'N':>8} {'Coll%':>7} {'Play%':>7} {'Null%':>7}")
    lines.append("-" * 40)

    total_coll = total_play = total_null = 0
    for y in YEARS:
        yr_rows = by_year[y]
        n = len(yr_rows)
        has_coll = sum(1 for r in yr_rows if any(int(r.get(c, 0)) for c in COLLECTOR_CATS))
        has_play = sum(1 for r in yr_rows if any(int(r.get(c, 0)) for c in PLAYER_CATS))
        has_null = sum(1 for r in yr_rows if not any(int(r.get(c, 0)) for c in ALL_CATS))
        total_coll += has_coll
        total_play += has_play
        total_null += has_null
        lines.append(f"{y:<6} {n:>8,} {pct(has_coll,n):>6.1f}% {pct(has_play,n):>6.1f}% {pct(has_null,n):>6.1f}%")

    lines.append("-" * 40)
    lines.append(f"{'Total':<6} {total:>8,} {pct(total_coll,total):>6.1f}% {pct(total_play,total):>6.1f}% {pct(total_null,total):>6.1f}%")

    # ── PRIORITY 3: tab:collector_year ────────────────────────────────────
    lines.append("\n## PRIORITY 3 — tab:collector_year")
    lines.append("(% of posts with at least one collector label that year)")
    header = f"{'Year':<6}" + "".join(f"{c[:3]:>7}" for c in COLLECTOR_CATS)
    lines.append(header)
    lines.append("-" * (6 + 7 * len(COLLECTOR_CATS)))

    for y in YEARS:
        yr_rows = by_year[y]
        coll_rows = [r for r in yr_rows if any(int(r.get(c, 0)) for c in COLLECTOR_CATS)]
        nc = len(coll_rows)
        vals = "".join(f"{pct(sum(1 for r in coll_rows if int(r.get(c,0))), nc):>6.1f}%" for c in COLLECTOR_CATS)
        lines.append(f"{y:<6}{vals}")

    # Overall collector
    coll_rows_all = [r for r in rows if any(int(r.get(c, 0)) for c in COLLECTOR_CATS)]
    nc_all = len(coll_rows_all)
    vals_all = "".join(f"{pct(sum(1 for r in coll_rows_all if int(r.get(c,0))), nc_all):>6.1f}%" for c in COLLECTOR_CATS)
    lines.append(f"{'Total':<6}{vals_all}")

    # ── PRIORITY 4: tab:player_year ───────────────────────────────────────
    lines.append("\n## PRIORITY 4 — tab:player_year")
    lines.append("(% of posts with at least one player label that year)")
    header2 = f"{'Year':<6}" + "".join(f"{c[:3]:>7}" for c in PLAYER_CATS)
    lines.append(header2)
    lines.append("-" * (6 + 7 * len(PLAYER_CATS)))

    for y in YEARS:
        yr_rows = by_year[y]
        play_rows = [r for r in yr_rows if any(int(r.get(c, 0)) for c in PLAYER_CATS)]
        np_ = len(play_rows)
        vals = "".join(f"{pct(sum(1 for r in play_rows if int(r.get(c,0))), np_):>6.1f}%" for c in PLAYER_CATS)
        lines.append(f"{y:<6}{vals}")

    play_rows_all = [r for r in rows if any(int(r.get(c, 0)) for c in PLAYER_CATS)]
    np_all = len(play_rows_all)
    vals_all2 = "".join(f"{pct(sum(1 for r in play_rows_all if int(r.get(c,0))), np_all):>6.1f}%" for c in PLAYER_CATS)
    lines.append(f"{'Total':<6}{vals_all2}")

    # ── PRIORITY 5: overall category proportions (for \val{} tags) ────────
    lines.append("\n## PRIORITY 5 — Overall category proportions (% of ALL seeking posts)")
    for c in ALL_CATS:
        n_cat = sum(1 for r in rows if int(r.get(c, 0)))
        lines.append(f"  {c}: {pct(n_cat, total):.1f}% (n={n_cat:,})")

    # ── PRIORITY 6: fig:key_cats pgfplots coordinates ─────────────────────
    KEY_CATS = [
        "C04_value_pricing", "C13_condition_grading",
        "P04_deck_construction", "C02_availability",
        "C05_authenticity", "C09_marketplace",
    ]
    lines.append("\n## PRIORITY 6 — fig:key_cats pgfplots coordinates (% of ALL seeking posts)")
    for c in KEY_CATS:
        coords = []
        for y in YEARS:
            yr_rows = by_year[y]
            n_yr = len(yr_rows)
            n_cat = sum(1 for r in yr_rows if int(r.get(c, 0)))
            coords.append(f"({y},{pct(n_cat,n_yr):.1f})")
        lines.append(f"  {c}:")
        lines.append(f"    {' '.join(coords)}")

    # ── PRIORITY 7: tab:cooccurrence ──────────────────────────────────────
    lines.append("\n## PRIORITY 7 — tab:cooccurrence (top co-occurring pairs)")
    PAIRS = [
        ("C04_value_pricing",    "C13_condition_grading"),
        ("C04_value_pricing",    "C05_authenticity"),
        ("C04_value_pricing",    "C09_marketplace"),
        ("C04_value_pricing",    "C02_availability"),
        ("C13_condition_grading","C05_authenticity"),
        ("C13_condition_grading","C09_marketplace"),
        ("C05_authenticity",     "C09_marketplace"),
        ("P04_deck_construction","P01_rules"),
        ("P04_deck_construction","P06_expansion_set"),
        ("P04_deck_construction","P02_card_interactions"),
        ("C04_value_pricing",    "P06_expansion_set"),
    ]
    lines.append(f"{'Pair':<45} {'n_both':>7} {'Jaccard':>8} {'Lift':>6}")
    lines.append("-" * 70)
    for a, b in PAIRS:
        na    = sum(1 for r in rows if int(r.get(a, 0)))
        nb    = sum(1 for r in rows if int(r.get(b, 0)))
        nboth = sum(1 for r in rows if int(r.get(a, 0)) and int(r.get(b, 0)))
        j     = jaccard(na, nb, nboth)
        pa, pb, pb2 = pct(na, total)/100, pct(nb, total)/100, pct(nboth, total)/100
        l     = lift(pa, pb, pb2)
        lines.append(f"{a[:20]+'+'+b[:20]:<45} {nboth:>7,} {j:>8.3f} {l:>6.2f}")

    # ── PRIORITY 9: Abstract numbers ──────────────────────────────────────
    lines.append("\n## PRIORITY 9 — Abstract key numbers")
    has_coll_all = sum(1 for r in rows if any(int(r.get(c, 0)) for c in COLLECTOR_CATS))
    has_play_all = sum(1 for r in rows if any(int(r.get(c, 0)) for c in PLAYER_CATS))
    lines.append(f"  Collector-dominant: {pct(has_coll_all, total):.1f}% of seeking posts")
    lines.append(f"  Player share: {pct(has_play_all, total):.1f}% of seeking posts")

    # 2016 vs 2025 player share
    play_2016 = [r for r in by_year["2016"] if any(int(r.get(c,0)) for c in PLAYER_CATS)]
    play_2025 = [r for r in by_year["2025"] if any(int(r.get(c,0)) for c in PLAYER_CATS)]
    n_2016 = len(by_year["2016"])
    n_2025 = len(by_year["2025"])
    lines.append(f"  Player share 2016: {pct(len(play_2016), n_2016):.1f}%")
    lines.append(f"  Player share 2025: {pct(len(play_2025), n_2025):.1f}%")

    # C13 2016 vs 2025
    coll_2016 = [r for r in by_year["2016"] if any(int(r.get(c,0)) for c in COLLECTOR_CATS)]
    coll_2025 = [r for r in by_year["2025"] if any(int(r.get(c,0)) for c in COLLECTOR_CATS)]
    c13_2016 = sum(1 for r in coll_2016 if int(r.get("C13_condition_grading",0)))
    c13_2025 = sum(1 for r in coll_2025 if int(r.get("C13_condition_grading",0)))
    lines.append(f"  C13 (grading) 2016: {pct(c13_2016, len(coll_2016)):.1f}% of collector posts")
    lines.append(f"  C13 (grading) 2025: {pct(c13_2025, len(coll_2025)):.1f}% of collector posts")

    # C13 2020 (boom year)
    coll_2020 = [r for r in by_year["2020"] if any(int(r.get(c,0)) for c in COLLECTOR_CATS)]
    c13_2020  = sum(1 for r in coll_2020 if int(r.get("C13_condition_grading",0)))
    lines.append(f"  C13 (grading) 2020: {pct(c13_2020, len(coll_2020)):.1f}% of collector posts")

    # ── Write output ──────────────────────────────────────────────────────
    out = "\n".join(lines)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"\nWritten to {OUT_PATH}")
    print(out)


if __name__ == "__main__":
    run()
