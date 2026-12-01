"""
rebuild_sheet.py
================
Rebuilds open_coding_sample.xlsx by:
1. Loading the 220 posts from the existing sample (sample_ids_main.csv)
2. Mapping in any coded values from the exported CSV
3. Adding serves_also and used_link columns
4. Loading 330 new posts (seed 43, no overlap)
5. Writing one clean sheet: 550 rows total, coded rows pre-filled

Output: open_coding_sample.xlsx (overwritten)
"""

import csv
import random
import re
import sqlite3
from datetime import datetime
from collections import defaultdict, Counter

SEED_ORIG = 42
SEED_NEW  = 43
DB        = "../thesis_pokemon.db"
N_ORIG    = 20
N_NEW     = 30
DELETED   = {"[deleted]", "[removed]", ""}
CODED_CSV = "/Users/mary-annealejandro/Downloads/Coding_1113 - coding.csv"
IDS_CSV   = "sample_ids_main.csv"


# ── helpers ───────────────────────────────────────────────────────────────────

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


def is_empty(title, body):
    return not remove_urls(clean_body(title)) and not remove_urls(clean_body(body))


def truncate(text, limit=1500):
    return text if len(text) <= limit else text[:limit] + "…[cut]"


def flair_bucket(flair):
    f = (flair or "").strip()
    if not f: return "unflaired"
    fl = f.lower()
    if any(x in fl for x in ("help", "question")):       return "hq"
    if "discussion" in fl or "rant" in fl:               return "discussion"
    if any(x in fl for x in ("pull", "haul", "mail",
                              "opening", "collection")):  return "pulls"
    if any(x in fl for x in ("competitive", "deck",
                              "format")):                 return "competitive"
    if "giveaway" in fl:                                 return "giveaway"
    return "other_flair"


def load_all_posts(con, exclude_ids=None):
    posts = []
    for table in ("posts", "posts_extended"):
        rows = con.execute(f"""
            SELECT id, title, selftext, url, permalink,
                   link_flair_text, created_utc, is_self
            FROM {table} WHERE is_clean = 1
        """).fetchall()
        for r in rows:
            if exclude_ids and r["id"] in exclude_ids:
                continue
            title = clean_body(r["title"])
            body  = clean_body(r["selftext"])
            if is_empty(title, body):
                continue
            posts.append({
                "post_id":   r["id"],
                "title":     title,
                "body":      body,
                "flair":     (r["link_flair_text"] or "").strip(),
                "bucket":    flair_bucket(r["link_flair_text"]),
                "permalink": r["permalink"] or "",
                "media_url": "" if r["is_self"] else (r["url"] or ""),
                "has_body":  "yes" if (r["is_self"] and body) else "no",
                "year":  datetime.fromtimestamp(r["created_utc"]).year,
                "month": datetime.fromtimestamp(r["created_utc"]).strftime("%Y-%m"),
            })
    return posts


def sample_year(pool, rng, n):
    by_bucket = defaultdict(list)
    for p in pool:
        by_bucket[p["bucket"]].append(p)
    for b in by_bucket.values():
        rng.shuffle(b)
    buckets  = sorted(by_bucket.keys(), key=lambda b: -len(by_bucket[b]))
    base     = n // len(buckets)
    extra    = n % len(buckets)
    sampled  = []
    for i, b in enumerate(buckets):
        sampled += by_bucket[b][:base + (1 if i < extra else 0)]
    if len(sampled) < n:
        taken = {p["post_id"] for p in sampled}
        rest  = [p for p in pool if p["post_id"] not in taken]
        rng.shuffle(rest)
        sampled += rest[:n - len(sampled)]
    return sampled[:n]


# ── load coded values from exported CSV ──────────────────────────────────────

def load_coded(path):
    coded = {}
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            pid = row.get("post_id", "").strip()
            if pid:
                coded[pid] = row
    return coded


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    coded = load_coded(CODED_CSV)
    print(f"Coded rows loaded: {sum(1 for r in coded.values() if r.get('activity','').strip())}")

    con = get_db()
    print("Loading posts...")
    all_posts = load_all_posts(con)
    con.close()

    by_id   = {p["post_id"]: p for p in all_posts}
    by_year = defaultdict(list)
    for p in all_posts:
        by_year[p["year"]].append(p)

    # ── original 220 (seed 42) ────────────────────────────────────────────────
    rng_orig = random.Random(SEED_ORIG)
    orig_rows = []
    for year in range(2016, 2027):
        sampled = sample_year(by_year.get(year, []), rng_orig, N_ORIG)
        orig_rows.extend(sampled)
    rng_orig.shuffle(orig_rows)

    orig_ids = {p["post_id"] for p in orig_rows}

    # ── new 330 (seed 43) ─────────────────────────────────────────────────────
    rng_new  = random.Random(SEED_NEW)
    new_rows = []
    for year in range(2016, 2027):
        pool    = [p for p in by_year.get(year, []) if p["post_id"] not in orig_ids]
        sampled = sample_year(pool, rng_new, N_NEW)
        new_rows.extend(sampled)
    rng_new.shuffle(new_rows)

    # ── combine: orig first (preserves coded order), then new ─────────────────
    all_rows = orig_rows + new_rows
    for i, p in enumerate(all_rows, 1):
        p["sample_id"] = i

    # ── save IDs ──────────────────────────────────────────────────────────────
    with open(IDS_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "post_id"])
        for p in all_rows:
            w.writerow([p["sample_id"], p["post_id"]])

    print(f"Total rows: {len(all_rows)} (orig={len(orig_rows)}, new={len(new_rows)})")

    # ── build Excel ───────────────────────────────────────────────────────────
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    ACTIVITY_LIST = "exchange,publish,instruct,doesn't fit,other"
    SERVES_LIST   = "collecting,playing,market,unclear"

    # (name, width, wrap, hidden)
    COLUMNS = [
        ("post_id",      14,  False, False),
        ("title",        55,  True,  False),
        ("body",         75,  True,  False),
        ("link",         40,  False, False),
        ("activity",     16,  False, False),
        ("also",         16,  False, False),
        ("what_it_does", 55,  True,  False),
        ("serves",       16,  False, False),
        ("serves_also",  16,  False, False),
        ("memo",         40,  True,  False),
        ("coded_by",     14,  False, False),
        ("date_coded",   12,  False, False),
        ("used_link",    10,  False, False),
        # hidden
        ("year",          6,  False, True),
        ("month",         9,  False, True),
        ("flair",        20,  False, True),
        ("has_body",      9,  False, True),
    ]
    HIDDEN_FROM = 14

    HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
    HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
    ALT_FILL    = PatternFill("solid", fgColor="EBF3FB")
    CODED_FILL  = PatternFill("solid", fgColor="E2EFDA")  # green tint for coded rows
    WRAP_TOP    = Alignment(wrap_text=True, vertical="top")
    TOP         = Alignment(vertical="top")
    THIN        = Side(style="thin", color="CCCCCC")
    BORDER      = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "coding"

    col_names = [c[0] for c in COLUMNS]

    # header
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

    for row_idx, p in enumerate(all_rows, 2):
        pid  = p["post_id"]
        c    = coded.get(pid, {})
        is_coded = bool(c.get("activity", "").strip())

        permalink = p["permalink"]
        link = (f"https://reddit.com{permalink}"
                if permalink and not permalink.startswith("http")
                else permalink)

        values = [
            pid,
            p["title"],
            truncate(p["body"]) if p["body"] else "",
            link,
            c.get("activity", ""),
            c.get("also", ""),
            c.get("what_it_does", ""),
            c.get("serves", ""),
            "",   # serves_also — new column, leave blank
            c.get("memo", ""),
            c.get("coded_by", ""),
            c.get("date_coded", ""),
            c.get("used_link", ""),
            p["year"], p["month"], p["flair"], p["has_body"],
        ]

        # coded rows get green tint, uncoded get alternating white/blue
        if is_coded:
            fill = CODED_FILL
        else:
            fill = ALT_FILL if row_idx % 2 == 0 else None

        for col_idx, (val, (_, _, wrap, _hidden)) in enumerate(zip(values, COLUMNS), 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = WRAP_TOP if wrap else TOP
            cell.border    = BORDER
            if fill:
                cell.fill = fill
        ws.row_dimensions[row_idx].height = 85

    last_row = len(all_rows) + 1

    def add_dv(col_name, formula):
        col_idx    = col_names.index(col_name) + 1
        col_letter = get_column_letter(col_idx)
        dv = DataValidation(type="list", formula1=f'"{formula}"',
                            allow_blank=True, showErrorMessage=False)
        ws.add_data_validation(dv)
        dv.sqref = f"{col_letter}2:{col_letter}{last_row}"

    add_dv("activity",   ACTIVITY_LIST)
    add_dv("also",       ACTIVITY_LIST)
    add_dv("serves",     SERVES_LIST)
    add_dv("serves_also", SERVES_LIST)

    # ── codes sheet ───────────────────────────────────────────────────────────
    ws2 = wb.create_sheet("codes")
    HDR_FONT = Font(bold=True, color="FFFFFF", size=11)
    HDR_FILL = PatternFill("solid", fgColor="1F4E79")
    SECT_FILL = PatternFill("solid", fgColor="D9E1F2")
    BOLD = Font(bold=True, size=11)
    NORM = Font(size=11)
    W    = Alignment(wrap_text=True, vertical="top")

    headers = ["Code", "Definition", "Notes"]
    for col_idx, h in enumerate(headers, 1):
        cell = ws2.cell(row=1, column=col_idx, value=h)
        cell.font = HDR_FONT; cell.fill = HDR_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER

    code_rows = [
        ("other",         "No information activity.",
                          "Off-topic, empty, just an image with no text meaning."),
        ("instruct",      "A one-way request to buy, sell or trade.",
                          "The post directs an action at an anonymous counterpart. No reply needed."),
        ("exchange",      "The point is to get replies — by asking or discussing.",
                          "Test: delete the question. If the post still has a point, it may be publish, not exchange."),
        ("publish",       "Gives information and asks nothing back.",
                          "Pulls, collections, guides, news, PSAs, stories."),
        ("doesn't fit",   "An information activity none of these capture.",
                          "Name it in the 'new_activities' sheet. Write what you think it is in memo."),
        ("", "", ""),
        ("MULTI-CODE RULE", "", ""),
        ("activity + also", "Code the main activity in 'activity', a second one in 'also'.",
                          "e.g. pull post that also asks a question: publish + exchange."),
        ("serves + serves_also", "Code the main orientation in 'serves', a second in 'serves_also'.",
                          "e.g. 'is this worth grading to complete my set?' → market + collecting."),
        ("Can't decide",  "Pick one and write '50/50' in memo.", ""),
        ("", "", ""),
        ("DRESS NOTE", "", ""),
        ("dress",         "Writing or photographing the post.",
                          "Present in every post — not coded."),
        ("", "", ""),
        ("SERVES (exchange posts only)", "", ""),
        ("collecting",    "Question serves collecting.",
                          "ID, condition, fakes, storage, set completion, binders."),
        ("playing",       "Question serves playing.",
                          "Deck building, rules, legality, tournaments."),
        ("market",        "Question serves the market.",
                          "Pricing, grading to sell, investment, resale, flipping."),
        ("unclear",       "Cannot tell what the exchange serves.", "Use memo."),
    ]

    for row_idx, (code, defn, notes) in enumerate(code_rows, 2):
        is_sect = code in ("MULTI-CODE RULE", "DRESS NOTE", "SERVES (exchange posts only)")
        for col_idx, val in enumerate([code, defn, notes], 1):
            cell = ws2.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = W; cell.border = BORDER
            if is_sect:
                cell.font = Font(bold=True, size=11, color="1F4E79")
                cell.fill = SECT_FILL
            else:
                cell.font = BOLD if col_idx == 1 and code else NORM

    ws2.column_dimensions["A"].width = 25
    ws2.column_dimensions["B"].width = 50
    ws2.column_dimensions["C"].width = 55
    ws2.freeze_panes = "A2"

    # ── new_activities sheet ──────────────────────────────────────────────────
    ws3 = wb.create_sheet("new_activities")
    na_headers = ["working_name", "definition", "example_post_ids", "times_seen", "keep?"]
    for col_idx, h in enumerate(na_headers, 1):
        cell = ws3.cell(row=1, column=col_idx, value=h)
        cell.font = HDR_FONT; cell.fill = HDR_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = BORDER
    ws3.column_dimensions["A"].width = 20
    ws3.column_dimensions["B"].width = 55
    ws3.column_dimensions["C"].width = 30
    ws3.column_dimensions["D"].width = 12
    ws3.column_dimensions["E"].width = 10
    dv3 = DataValidation(type="list", formula1='"yes,no"',
                         allow_blank=True, showErrorMessage=False)
    ws3.add_data_validation(dv3)
    dv3.sqref = "E2:E200"
    ws3.freeze_panes = "A2"

    wb.save("open_coding_sample.xlsx")

    n_coded = sum(1 for p in all_rows if coded.get(p["post_id"], {}).get("activity", "").strip())
    print(f"\nopen_coding_sample.xlsx saved.")
    print(f"  Coded rows (green):   {n_coded}")
    print(f"  Uncoded rows:         {len(all_rows) - n_coded}")
    print(f"  Total:                {len(all_rows)}")
    print(f"  New column:           serves_also")
    print(f"  New column:           used_link")


if __name__ == "__main__":
    main()
