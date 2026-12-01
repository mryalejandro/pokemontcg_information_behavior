"""
build_second_coder_extra.py
===========================
Draws 20 additional posts for the second coder (not overlapping with the
original 30). Together with the first sheet, this gives 50 posts total —
the standard minimum for content analysis reliability (Riffe, Lacy & Fico 2014).

Why 50:
  30 posts yielded only ~11 exchange posts for theme kappa, which is thin.
  50 posts yields ~18 exchange posts, giving a more stable kappa estimate.

Seed: 88 (different from 77 used for original 30)
"""

import csv
import random
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

INPUT_XLSX        = "/Users/mary-annealejandro/Downloads/validation_sample_A.xlsx"
FIRST_BATCH_CSV   = "/Users/mary-annealejandro/Downloads/second_coder_sheet.xlsx - Coding Sheet.csv"
OUTPUT            = "/Users/mary-annealejandro/Downloads/second_coder_extra_20.xlsx"

SEED = 88
N    = 20

HEADER_FILL  = PatternFill('solid', fgColor='1F4E79')
HEADER_FONT  = Font(bold=True, color='FFFFFF', size=11)
SECTION_FILL = PatternFill('solid', fgColor='D9E1F2')
SECTION_FONT = Font(bold=True, size=11)
WRAP         = Alignment(wrap_text=True, vertical='top')
THIN         = Side(style='thin', color='CCCCCC')
BORDER       = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
YELLOW       = PatternFill('solid', fgColor='FFF2CC')

def build():
    # load already-coded post IDs from first batch
    already_coded = set()
    with open(FIRST_BATCH_CSV, encoding='utf-8') as f:
        for r in csv.DictReader(f):
            pid = r.get('post_id', '').strip()
            if pid:
                already_coded.add(pid)
    print(f"Excluding {len(already_coded)} already-coded posts")

    # load validation sample
    wb_in = openpyxl.load_workbook(INPUT_XLSX)
    ws_in = wb_in['Validation Coding']
    hdrs  = [cell.value for cell in ws_in[1]]
    all_posts = []
    for row in ws_in.iter_rows(min_row=2, values_only=True):
        r = dict(zip(hdrs, row))
        if r.get('post_id') and str(r['post_id']) not in already_coded:
            all_posts.append(r)

    print(f"Available posts (not in first batch): {len(all_posts)}")

    random.seed(SEED)
    posts = random.sample(all_posts, min(N, len(all_posts)))
    posts.sort(key=lambda r: r['year'])

    wb = openpyxl.Workbook()

    # ── Sheet 1: Instructions ─────────────────────────────────────────────────
    ws1 = wb.active
    ws1.title = 'Instructions'
    ws1.column_dimensions['A'].width = 100

    rows_text = [
        ("SECOND CODER — ADDITIONAL 20 POSTS", 'header'),
        ("", None),
        ("Thank you for doing this extra batch. Same instructions as before.", 'body'),
        ("These 20 posts are NEW — not in your previous sheet.", 'body'),
        ("", None),
        ("ACTIVITY — pick one:", 'section'),
        ("EXCHANGE    The poster is seeking something from the community: an answer, advice, a valuation, a recommendation, or any kind of help.", 'body'),
        ("PUBLISH     The poster is sharing something without primarily needing a response.", 'body'),
        ("DOESNT_FIT  Moderator post, subreddit announcement, or clearly off-topic.", 'body'),
        ("OTHER       Edge cases that do not clearly fit any of the above.", 'body'),
        ("", None),
        ("THEME — only fill this in if activity = EXCHANGE:", 'section'),
        ("GAMEPLAY    About playing the game: deck building, strategy, game rules, how to start playing.", 'body'),
        ("COLLECTING  About the hobby of collecting: card ID, card care, organising, card art, set knowledge, authenticity.", 'body'),
        ("MARKET      About the financial/market side: card values, buying/selling, grading, market trends, scalpers.", 'body'),
        ("UNCLEAR     Does not clearly fit one theme, or you are unsure.", 'body'),
        ("", None),
        ("REMINDER: A collector asking about card value or where to buy = MARKET.", 'body'),
        ("The orientation is about the SUBJECT of the post, not who the person is.", 'body'),
    ]

    for i, (text, style) in enumerate(rows_text, 1):
        cell = ws1.cell(row=i, column=1, value=text)
        cell.alignment = WRAP
        ws1.row_dimensions[i].height = 30 if style else 8
        if style == 'header':
            cell.font = Font(bold=True, size=14, color='1F4E79')
        elif style == 'section':
            cell.font = SECTION_FONT
            cell.fill = SECTION_FILL
        elif style == 'body':
            cell.font = Font(size=11)

    # ── Sheet 2: Coding Sheet ─────────────────────────────────────────────────
    ws2 = wb.create_sheet('Coding Sheet')

    headers = ['#', 'post_id', 'year', 'title', 'body', 'ACTIVITY', 'ACTIVITY_ALSO', 'THEME', 'THEME_ALSO', 'notes']
    widths  = [4,   12,        6,      40,       60,     14,         14,              14,      14,            20]

    for col_idx, (h, w) in enumerate(zip(headers, widths), 1):
        cell = ws2.cell(row=1, column=col_idx, value=h)
        cell.font = HEADER_FONT
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = BORDER
        ws2.column_dimensions[get_column_letter(col_idx)].width = w

    ws2.row_dimensions[1].height = 25
    ws2.freeze_panes = 'A2'

    dv_activity = DataValidation(type='list', formula1='"exchange,publish,doesnt_fit,other"', allow_blank=True, showDropDown=False)
    dv_activity.prompt = 'Pick one: exchange, publish, doesnt_fit, other'
    dv_activity_also = DataValidation(type='list', formula1='"exchange,publish,doesnt_fit,other"', allow_blank=True, showDropDown=False)
    dv_activity_also.prompt = 'Optional: secondary activity'
    dv_theme = DataValidation(type='list', formula1='"gameplay,collecting,market,unclear"', allow_blank=True, showDropDown=False)
    dv_theme.prompt = 'Exchange posts only: primary theme'
    dv_theme_also = DataValidation(type='list', formula1='"gameplay,collecting,market,unclear"', allow_blank=True, showDropDown=False)
    dv_theme_also.prompt = 'Optional: secondary theme'

    ws2.add_data_validation(dv_activity)
    ws2.add_data_validation(dv_activity_also)
    ws2.add_data_validation(dv_theme)
    ws2.add_data_validation(dv_theme_also)

    for row_idx, post in enumerate(posts, 2):
        vals = [
            row_idx - 1,
            post['post_id'],
            post['year'],
            post['title'],
            post['body'][:400] if post.get('body') else '',
            '', '', '', '', '',
        ]
        for col_idx, val in enumerate(vals, 1):
            cell = ws2.cell(row=row_idx, column=col_idx, value=val)
            cell.alignment = WRAP
            cell.border = BORDER
            if col_idx in (6, 7, 8, 9):
                cell.fill = YELLOW
        ws2.row_dimensions[row_idx].height = 80

        dv_activity.add(ws2.cell(row=row_idx, column=6))
        dv_activity_also.add(ws2.cell(row=row_idx, column=7))
        dv_theme.add(ws2.cell(row=row_idx, column=8))
        dv_theme_also.add(ws2.cell(row=row_idx, column=9))

    wb.save(OUTPUT)
    print(f"Saved: {OUTPUT}")
    print(f"Posts: {len(posts)} (years: {sorted(set(str(p['year']) for p in posts))})")

if __name__ == "__main__":
    build()
