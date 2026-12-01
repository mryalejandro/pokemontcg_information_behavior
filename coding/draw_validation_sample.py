"""
draw_validation_sample.py
=========================
Draws validation sample from the clean post corpus:
220 posts stratified by year (20 per year, 2016-2026).
Excludes all 550 posts used in codebook construction.
Saves as Excel with dropdown validation for hand-coding.

Replicable: random.seed(99), fixed query, documented in methodology.
"""

import sqlite3
import csv
import random
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

DB_PATH        = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
HAND_CODED_CSV = "/Users/mary-annealejandro/Downloads/Coding_1113 - coding (4).csv"
OUTPUT         = "/Users/mary-annealejandro/Downloads/validation_sample_A.xlsx"

SEED       = 99
N_PER_YEAR = 20

HEADER_FILL = PatternFill('solid', fgColor='1F4E79')
HEADER_FONT = Font(bold=True, color='FFFFFF', size=11)
YELLOW      = PatternFill('solid', fgColor='FFF2CC')
WRAP        = Alignment(wrap_text=True, vertical='top')
THIN        = Side(style='thin', color='CCCCCC')
BORDER      = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

TOPIC_OPTIONS = (
    '"1_deck_strategy,2_game_rules,3_card_set_knowledge,4_card_value,'
    '5_card_grading,6_card_authenticity,7_purchase_worth,8_platform_marketplace,'
    '9_market_dynamics,10_reseller_scalper,11_card_physical_care,'
    '12_card_art,13_collecting_practice"'
)

def load_existing_post_ids(csv_path):
    ids = set()
    with open(csv_path, encoding='utf-8') as f:
        for row in csv.DictReader(f):
            pid = row.get('post_id', '').strip()
            if pid:
                ids.add(pid)
    print(f"Excluding {len(ids)} already-coded posts")
    return ids

def draw_sample():
    random.seed(SEED)
    existing_ids = load_existing_post_ids(HAND_CODED_CSV)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("""
        SELECT id, title, selftext, created_utc,
               strftime('%Y', datetime(created_utc, 'unixepoch')) AS year
        FROM posts
        WHERE is_clean = 1 AND is_megathread = 0
          AND title IS NOT NULL AND title != ''
        UNION ALL
        SELECT id, title, selftext, created_utc,
               strftime('%Y', datetime(created_utc, 'unixepoch')) AS year
        FROM posts_extended
        WHERE is_clean = 1 AND is_megathread = 0
          AND title IS NOT NULL AND title != ''
    """)
    all_posts = [dict(r) for r in cur.fetchall()]
    conn.close()

    print(f"Total clean non-megathread posts: {len(all_posts)}")

    by_year = {}
    for p in all_posts:
        yr = p['year']
        if yr and p['id'] not in existing_ids:
            by_year.setdefault(yr, []).append(p)

    years = sorted(by_year.keys())
    sample = []
    for yr in years:
        pool  = by_year[yr]
        n     = min(N_PER_YEAR, len(pool))
        drawn = random.sample(pool, n)
        for p in drawn:
            p['sample_year'] = yr
        sample.extend(drawn)
        print(f"  {yr}: drew {n} from {len(pool)} available")

    print(f"\nTotal: {len(sample)} posts")
    return sample

def build_excel(sample):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Validation Coding'

    headers = ['#', 'post_id', 'year', 'title', 'body',
               'hand_activity', 'hand_activity_also',
               'hand_topic', 'hand_topic_also',
               'hand_orientation', 'hand_orientation_also',
               'notes']
    widths  = [4,   14,        6,     45,      60,
               18,             18,
               22,              22,
               20,              20,
               20]

    for col_idx, (h, w) in enumerate(zip(headers, widths), 1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = w

    ws.row_dimensions[1].height = 25
    ws.freeze_panes = 'A2'

    # dropdowns
    dv_activity = DataValidation(
        type='list',
        formula1='"exchange,publish,doesnt_fit,other"',
        allow_blank=True,
        showDropDown=False
    )
    dv_activity.prompt  = 'Pick activity type'
    dv_activity.error   = 'Must be: exchange, publish, doesnt_fit, or other'

    dv_topic = DataValidation(
        type='list',
        formula1=TOPIC_OPTIONS,
        allow_blank=True,
        showDropDown=False
    )
    dv_topic.prompt = 'Exchange posts only: pick top topic'

    dv_orient = DataValidation(
        type='list',
        formula1='"gameplay,collecting,market,unclear"',
        allow_blank=True,
        showDropDown=False
    )
    dv_orient.prompt = 'Exchange posts only: pick theme/orientation'

    dv_topic_also = DataValidation(
        type='list',
        formula1=TOPIC_OPTIONS,
        allow_blank=True,
        showDropDown=False
    )
    dv_topic_also.prompt = 'Optional: secondary topic if post clearly spans two'

    dv_activity_also = DataValidation(
        type='list',
        formula1='"exchange,publish,doesnt_fit,other"',
        allow_blank=True, showDropDown=False
    )
    dv_activity_also.prompt = 'Optional: secondary activity if post clearly spans two'

    dv_orient_also = DataValidation(
        type='list',
        formula1='"gameplay,collecting,market,unclear"',
        allow_blank=True, showDropDown=False
    )
    dv_orient_also.prompt = 'Optional: secondary orientation if post clearly spans two'

    ws.add_data_validation(dv_activity)
    ws.add_data_validation(dv_activity_also)
    ws.add_data_validation(dv_topic)
    ws.add_data_validation(dv_topic_also)
    ws.add_data_validation(dv_orient)
    ws.add_data_validation(dv_orient_also)

    for row_idx, post in enumerate(sample, 2):
        vals = [
            row_idx - 1,
            post['id'],
            post['sample_year'],
            post['title'],
            (post['selftext'] or '')[:500],
            '', '',   # hand_activity, hand_activity_also
            '', '',   # hand_topic, hand_topic_also
            '', '',   # hand_orientation, hand_orientation_also
            ''        # notes
        ]
        for col_idx, val in enumerate(vals, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = WRAP
            cell.border = BORDER
            if col_idx in (6, 7, 8, 9, 10, 11):
                cell.fill = YELLOW
        ws.row_dimensions[row_idx].height = 80

        dv_activity.add(ws.cell(row=row_idx, column=6))
        dv_activity_also.add(ws.cell(row=row_idx, column=7))
        dv_topic.add(ws.cell(row=row_idx, column=8))
        dv_topic_also.add(ws.cell(row=row_idx, column=9))
        dv_orient.add(ws.cell(row=row_idx, column=10))
        dv_orient_also.add(ws.cell(row=row_idx, column=11))

    wb.save(OUTPUT)
    print(f"Saved: {OUTPUT}")
    print("\nYellow columns = you fill in:")
    print("  hand_activity / hand_activity_also       — every post (also = optional)")
    print("  hand_topic / hand_topic_also             — exchange posts only (also = optional)")
    print("  hand_orientation / hand_orientation_also — exchange posts only (also = optional)")

if __name__ == "__main__":
    sample = draw_sample()
    build_excel(sample)
