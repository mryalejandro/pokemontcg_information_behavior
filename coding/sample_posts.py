"""
sample_posts.py
===============
Open coding sample for r/PokemonTCG thesis.

200 posts total (20 per year, 2016–2026), stratified by flair bucket.
Flair used only to diversify the sample — not for coding.
Rows shuffled so years are mixed.

Seed: 42 (fixed, reproducible)

Output:
  open_coding_sample.xlsx
"""

import csv
import random
import sqlite3
import re
from datetime import datetime
from collections import defaultdict, Counter

SEED   = 42
DB     = "../thesis_pokemon.db"
N_YEAR = 20
DELETED = {"[deleted]", "[removed]", ""}


def get_db():
    con = sqlite3.connect(DB, timeout=60)
    con.execute("PRAGMA journal_mode=WAL")
    con.row_factory = sqlite3.Row
    return con


def clean_body(text):
    t = (text or "").strip()
    return "" if t in DELETED else t


def remove_urls(text):
    return re.sub(r"http\S+|www\.\S+", "", text).strip()


def is_empty_after_clean(title, body):
    return not remove_urls(clean_body(title)) and not remove_urls(clean_body(body))


def truncate(text, limit=1500):
    if len(text) <= limit:
        return text
    return text[:limit] + "…[cut]"


def flair_bucket(flair):
    f = (flair or "").strip()
    if not f:
        return "unflaired"
    fl = f.lower()
    if any(x in fl for x in ("help", "question")):     return "hq"
    if "discussion" in fl or "rant" in fl:             return "discussion"
    if any(x in fl for x in ("pull", "haul", "mail",
                              "opening", "collection")): return "pulls"
    if any(x in fl for x in ("competitive", "deck",
                              "format")):               return "competitive"
    if "giveaway" in fl:                               return "giveaway"
    return "other_flair"


def load_posts(con):
    posts = []
    for table in ("posts", "posts_extended"):
        rows = con.execute(f"""
            SELECT id, title, selftext, url, permalink,
                   link_flair_text, created_utc, is_self
            FROM {table}
            WHERE is_clean = 1
        """).fetchall()
        for r in rows:
            title = clean_body(r["title"])
            body  = clean_body(r["selftext"])
            if is_empty_after_clean(title, body):
                continue
            has_body  = bool(r["is_self"] and body)
            media_url = "" if r["is_self"] else (r["url"] or "")
            flair     = (r["link_flair_text"] or "").strip()
            posts.append({
                "post_id":   r["id"],
                "title":     title,
                "body":      body,
                "flair":     flair,
                "bucket":    flair_bucket(flair),
                "permalink": r["permalink"] or "",
                "media_url": media_url,
                "has_body":  "yes" if has_body else "no",
                "year":  datetime.fromtimestamp(r["created_utc"]).year,
                "month": datetime.fromtimestamp(r["created_utc"]).strftime("%Y-%m"),
            })
    return posts


def sample_year(pool, rng, n=N_YEAR):
    by_bucket = defaultdict(list)
    for p in pool:
        by_bucket[p["bucket"]].append(p)
    for b in by_bucket.values():
        rng.shuffle(b)

    buckets   = sorted(by_bucket.keys(), key=lambda b: -len(by_bucket[b]))
    n_buckets = len(buckets)
    base      = n // n_buckets
    extra     = n % n_buckets

    sampled = []
    for i, b in enumerate(buckets):
        take = base + (1 if i < extra else 0)
        sampled += by_bucket[b][:take]

    if len(sampled) < n:
        taken = {p["post_id"] for p in sampled}
        rest  = [p for p in pool if p["post_id"] not in taken]
        rng.shuffle(rest)
        sampled += rest[:n - len(sampled)]

    return sampled[:n]


def main():
    rng = random.Random(SEED)
    con = get_db()
    print("Loading posts...")
    all_posts = load_posts(con)
    con.close()
    print(f"Eligible posts: {len(all_posts):,}")

    by_year = defaultdict(list)
    for p in all_posts:
        by_year[p["year"]].append(p)

    rows       = []
    year_stats = []
    for year in range(2016, 2027):
        sampled = sample_year(by_year.get(year, []), rng)
        rows.extend(sampled)
        no_body      = sum(1 for p in sampled if p["has_body"] == "no")
        flair_counts = Counter(p["bucket"] for p in sampled)
        year_stats.append((year, len(sampled), no_body, dict(flair_counts)))

    rng.shuffle(rows)
    for i, p in enumerate(rows, 1):
        p["sample_id"] = i

    # ── save IDs ──────────────────────────────────────────────────────────────
    with open("sample_ids_main.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "post_id"])
        for p in rows:
            w.writerow([p["sample_id"], p["post_id"]])

    # ── summary ───────────────────────────────────────────────────────────────
    print(f"\n{'Year':<6} {'Posts':>6} {'No body':>8}  Flair buckets")
    print("-" * 70)
    for year, n, no_body, fc in year_stats:
        fc_str = "  ".join(f"{k}:{v}" for k, v in sorted(fc.items()))
        print(f"{year:<6} {n:>6} {no_body:>8}  {fc_str}")
    total_no_body = sum(1 for p in rows if p["has_body"] == "no")
    print(f"\nTotal: {len(rows)}  |  No body: {total_no_body}")

    # ── build workbook ────────────────────────────────────────────────────────
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side, Protection
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    ACTIVITY_LIST = "exchange,publish,instruct,doesn't fit,other"
    SERVES_LIST   = "collecting,playing,market,unclear"

    # column spec: (name, width, wrap, hidden)
    COLUMNS = [
        ("post_id",      14,  False, False),
        ("title",        55,  True,  False),
        ("body",         75,  True,  False),
        ("link",         40,  False, False),
        ("activity",     16,  False, False),
        ("also",         16,  False, False),
        ("what_it_does", 55,  True,  False),
        ("serves",       16,  False, False),
        ("memo",         40,  True,  False),
        ("coded_by",     14,  False, False),
        ("date_coded",   12,  False, False),
        # hidden
        ("year",          6,  False, True),
        ("month",         9,  False, True),
        ("flair",        20,  False, True),
        ("has_body",      9,  False, True),
    ]
    HIDDEN_FROM = 12   # 1-indexed

    HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
    HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
    ALT_FILL    = PatternFill("solid", fgColor="EBF3FB")
    WRAP_TOP    = Alignment(wrap_text=True, vertical="top")
    TOP         = Alignment(vertical="top")
    THIN        = Side(style="thin", color="CCCCCC")
    BORDER      = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

    wb = openpyxl.Workbook()

    # ── Sheet 1: coding ───────────────────────────────────────────────────────
    ws = wb.active
    ws.title = "coding"

    for col_idx, (col_name, width, _, hidden) in enumerate(COLUMNS, 1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.font      = HEADER_FONT
        cell.fill      = HEADER_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border    = BORDER
        cd = ws.column_dimensions[get_column_letter(col_idx)]
        cd.width  = width
        cd.hidden = hidden

    ws.row_dimensions[1].height = 25
    ws.freeze_panes = "A2"

    col_names = [c[0] for c in COLUMNS]

    for row_idx, p in enumerate(rows, 2):
        permalink = p["permalink"]
        link = (f"https://reddit.com{permalink}"
                if permalink and not permalink.startswith("http")
                else permalink)

        values = [
            p["post_id"],
            p["title"],
            truncate(p["body"]) if p["body"] else "",
            link,
            "",   # activity
            "",   # also
            "",   # what_it_does
            "",   # serves
            "",   # memo
            "",   # coded_by
            "",   # date_coded
            p["year"], p["month"], p["flair"], p["has_body"],
        ]
        fill = ALT_FILL if row_idx % 2 == 0 else None
        for col_idx, (val, (_, _, wrap, _hidden)) in enumerate(zip(values, COLUMNS), 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = WRAP_TOP if wrap else TOP
            cell.border    = BORDER
            if fill:
                cell.fill = fill
        ws.row_dimensions[row_idx].height = 85

    last_row = len(rows) + 1

    def add_dv(col_name, formula):
        col_idx    = col_names.index(col_name) + 1
        col_letter = get_column_letter(col_idx)
        dv = DataValidation(type="list", formula1=f'"{formula}"',
                            allow_blank=True, showErrorMessage=False)
        ws.add_data_validation(dv)
        dv.sqref = f"{col_letter}2:{col_letter}{last_row}"

    add_dv("activity", ACTIVITY_LIST)
    add_dv("also",     ACTIVITY_LIST)
    add_dv("serves",   SERVES_LIST)

    # ── Sheet 2: codes ────────────────────────────────────────────────────────
    ws2 = wb.create_sheet("codes")

    HDR_FONT  = Font(bold=True, color="FFFFFF", size=11)
    HDR_FILL  = PatternFill("solid", fgColor="1F4E79")
    BOLD      = Font(bold=True, size=11)
    NORMAL    = Font(size=11)
    WRAP55    = Alignment(wrap_text=True, vertical="top")

    headers = ["Code", "Definition", "Notes"]
    for col_idx, h in enumerate(headers, 1):
        cell = ws2.cell(row=1, column=col_idx, value=h)
        cell.font      = HDR_FONT
        cell.fill      = HDR_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border    = BORDER

    code_rows = [
        ("other",
         "No information activity.",
         "Off-topic, empty, just an image file with no text meaning."),
        ("instruct",
         "A one-way request to buy, sell or trade.",
         "The post directs an action at an anonymous counterpart. No reply needed."),
        ("exchange",
         "The point is to get replies — by asking or discussing.",
         "Test: delete the question. If the post still has a point, it may be publish, not exchange."),
        ("publish",
         "Gives information and asks nothing back.",
         "Pulls, collections, guides, news, PSAs, stories. The community is the audience, not a respondent."),
        ("doesn't fit",
         "An information activity none of these capture.",
         "Name it in the 'new_activities' sheet. Write what you think it is in memo."),
        ("", "", ""),
        ("MULTI-CODE RULE", "", ""),
        ("activity + also",
         "Code the main activity in 'activity', a second one in 'also'.",
         "e.g. pull post that also asks a question: publish + exchange."),
        ("Can't decide",
         "Pick one and write '50/50' in memo.",
         ""),
        ("", "", ""),
        ("DRESS NOTE", "", ""),
        ("dress",
         "Writing or photographing the post.",
         "Present in every post, so it is not coded."),
        ("", "", ""),
        ("SERVES (exchange only)", "", ""),
        ("collecting",
         "Question serves collecting.",
         "ID, condition, fakes, storage, set completion, binders."),
        ("playing",
         "Question serves playing.",
         "Deck building, rules, legality, tournaments."),
        ("market",
         "Question serves the market.",
         "Pricing, grading to sell, investment, resale, flipping."),
        ("unclear",
         "Cannot tell what the exchange serves.",
         "Use memo to describe why."),
    ]

    SECTION_FILL = PatternFill("solid", fgColor="D9E1F2")

    for row_idx, (code, defn, notes) in enumerate(code_rows, 2):
        is_section = code in ("MULTI-CODE RULE", "DRESS NOTE", "SERVES (exchange only)")
        is_empty   = not code and not defn and not notes
        for col_idx, val in enumerate([code, defn, notes], 1):
            cell = ws2.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = WRAP55
            cell.border    = BORDER
            if is_section:
                cell.font = Font(bold=True, size=11, color="1F4E79")
                cell.fill = SECTION_FILL
            elif not is_empty:
                cell.font = BOLD if col_idx == 1 else NORMAL

    ws2.column_dimensions["A"].width = 22
    ws2.column_dimensions["B"].width = 50
    ws2.column_dimensions["C"].width = 55
    ws2.freeze_panes = "A2"

    # ── Sheet 3: new_activities ───────────────────────────────────────────────
    ws3 = wb.create_sheet("new_activities")

    na_headers = ["working_name", "definition", "example_post_ids", "times_seen", "keep?"]
    for col_idx, h in enumerate(na_headers, 1):
        cell = ws3.cell(row=1, column=col_idx, value=h)
        cell.font      = HDR_FONT
        cell.fill      = HDR_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border    = BORDER

    ws3.column_dimensions["A"].width = 20
    ws3.column_dimensions["B"].width = 55
    ws3.column_dimensions["C"].width = 30
    ws3.column_dimensions["D"].width = 12
    ws3.column_dimensions["E"].width = 10

    # keep? dropdown
    dv3 = DataValidation(type="list", formula1='"yes,no"',
                         allow_blank=True, showErrorMessage=False)
    ws3.add_data_validation(dv3)
    dv3.sqref = "E2:E200"
    ws3.freeze_panes = "A2"

    wb.save("open_coding_sample.xlsx")
    print("\nopen_coding_sample.xlsx saved.")
    print("Sheets: coding | codes | new_activities")


if __name__ == "__main__":
    main()
