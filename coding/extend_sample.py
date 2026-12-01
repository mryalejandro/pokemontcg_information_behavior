"""
extend_sample.py
================
Adds 30 more posts per year (330 total) to open_coding_sample.xlsx,
avoiding all post IDs already in sample_ids_main.csv.

Final sheet: 220 (existing) + 330 (new) = 550 posts total.
New rows appended to the "coding" sheet, shuffled within themselves.

Seed: 43 (different from original 42 to get new posts)
"""

import random
import sqlite3
import re
import csv
from datetime import datetime
from collections import defaultdict, Counter

SEED_NEW  = 43
DB        = "../thesis_pokemon.db"
N_EXTRA   = 30
DELETED   = {"[deleted]", "[removed]", ""}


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
    if any(x in fl for x in ("help", "question")):       return "hq"
    if "discussion" in fl or "rant" in fl:               return "discussion"
    if any(x in fl for x in ("pull", "haul", "mail",
                              "opening", "collection")):  return "pulls"
    if any(x in fl for x in ("competitive", "deck",
                              "format")):                 return "competitive"
    if "giveaway" in fl:                                 return "giveaway"
    return "other_flair"


def load_existing_ids():
    ids = set()
    try:
        with open("sample_ids_main.csv", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                ids.add(row["post_id"])
    except FileNotFoundError:
        pass
    return ids


def load_posts(con, exclude_ids):
    posts = []
    for table in ("posts", "posts_extended"):
        rows = con.execute(f"""
            SELECT id, title, selftext, url, permalink,
                   link_flair_text, created_utc, is_self
            FROM {table}
            WHERE is_clean = 1
        """).fetchall()
        for r in rows:
            if r["id"] in exclude_ids:
                continue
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


def sample_year(pool, rng, n=N_EXTRA):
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
    rng         = random.Random(SEED_NEW)
    exclude_ids = load_existing_ids()
    print(f"Existing post IDs to exclude: {len(exclude_ids)}")

    con = get_db()
    print("Loading posts (excluding existing sample)...")
    all_posts = load_posts(con, exclude_ids)
    con.close()
    print(f"Eligible posts: {len(all_posts):,}")

    by_year    = defaultdict(list)
    for p in all_posts:
        by_year[p["year"]].append(p)

    new_rows   = []
    year_stats = []
    for year in range(2016, 2027):
        sampled = sample_year(by_year.get(year, []), rng)
        new_rows.extend(sampled)
        no_body      = sum(1 for p in sampled if p["has_body"] == "no")
        flair_counts = Counter(p["bucket"] for p in sampled)
        year_stats.append((year, len(sampled), no_body, dict(flair_counts)))

    rng.shuffle(new_rows)

    # ── print summary ─────────────────────────────────────────────────────────
    print(f"\n{'Year':<6} {'New':>5} {'No body':>8}  Flair buckets")
    print("-" * 70)
    for year, n, no_body, fc in year_stats:
        fc_str = "  ".join(f"{k}:{v}" for k, v in sorted(fc.items()))
        print(f"{year:<6} {n:>5} {no_body:>8}  {fc_str}")
    print(f"\nNew rows: {len(new_rows)}  |  Total after append: {len(exclude_ids) + len(new_rows)}")

    # ── append to existing xlsx ────────────────────────────────────────────────
    import openpyxl
    from openpyxl.styles import PatternFill, Alignment, Border, Side

    wb  = openpyxl.load_workbook("open_coding_sample.xlsx")
    ws  = wb["coding"]

    # figure out next sample_id number from existing rows
    last_id = 0
    for row in ws.iter_rows(min_row=2, max_col=1, values_only=True):
        if row[0] and str(row[0]).startswith(""):
            try:
                last_id = max(last_id, int(str(row[0])))
            except (ValueError, TypeError):
                pass
    # actually just count data rows
    last_id = ws.max_row - 1  # subtract header

    ALT_FILL = PatternFill("solid", fgColor="EBF3FB")
    WRAP_TOP = Alignment(wrap_text=True, vertical="top")
    TOP      = Alignment(vertical="top")
    THIN     = Side(style="thin", color="CCCCCC")
    BORDER   = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

    # column order must match existing sheet
    # post_id, title, body, link, activity, also, what_it_does, serves, memo,
    # coded_by, date_coded, year, month, flair, has_body
    WRAP_COLS = {2, 3, 7, 9}  # title, body, what_it_does, memo (1-indexed)

    new_ids = []
    for i, p in enumerate(new_rows):
        sample_num = last_id + i + 1
        row_idx    = ws.max_row + 1

        permalink = p["permalink"]
        link = (f"https://reddit.com{permalink}"
                if permalink and not permalink.startswith("http")
                else permalink)

        values = [
            p["post_id"],
            p["title"],
            truncate(p["body"]) if p["body"] else "",
            link,
            "", "", "", "", "", "", "",   # activity … date_coded
            p["year"], p["month"], p["flair"], p["has_body"],
        ]

        fill = ALT_FILL if row_idx % 2 == 0 else None
        for col_idx, val in enumerate(values, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = WRAP_TOP if col_idx in WRAP_COLS else TOP
            cell.border    = BORDER
            if fill:
                cell.fill = fill
        ws.row_dimensions[row_idx].height = 85
        new_ids.append(p["post_id"])

    wb.save("open_coding_sample.xlsx")
    print("open_coding_sample.xlsx updated.")

    # ── update sample_ids_main.csv ────────────────────────────────────────────
    with open("sample_ids_main.csv", "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        start = len(exclude_ids) + 1
        for i, pid in enumerate(new_ids):
            w.writerow([start + i, pid])
    print(f"sample_ids_main.csv updated — {len(new_ids)} IDs appended.")


if __name__ == "__main__":
    main()
