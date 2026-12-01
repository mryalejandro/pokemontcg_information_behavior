"""
build_second_coder_sheet.py
===========================
Creates a clean Excel sheet for the second coder.
Takes 30 posts from the validation sample.
Two sheets: Instructions + Coding sheet.
"""

import csv
import random
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

INPUT_CSV  = "/Users/mary-annealejandro/Downloads/validation_sample_A.xlsx"
OUTPUT     = "/Users/mary-annealejandro/Downloads/second_coder_sheet.xlsx"
SEED       = 77
N          = 30

# --- styles ---
HEADER_FILL  = PatternFill('solid', fgColor='1F4E79')
HEADER_FONT  = Font(bold=True, color='FFFFFF', size=11)
SECTION_FILL = PatternFill('solid', fgColor='D9E1F2')
SECTION_FONT = Font(bold=True, size=11)
WRAP         = Alignment(wrap_text=True, vertical='top')
THIN         = Side(style='thin', color='CCCCCC')
BORDER       = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
YELLOW       = PatternFill('solid', fgColor='FFF2CC')

def build():
    # load posts from validation Excel
    wb_in = openpyxl.load_workbook(INPUT_CSV)
    ws_in = wb_in['Validation Coding']
    hdrs  = [cell.value for cell in ws_in[1]]
    all_posts = []
    for row in ws_in.iter_rows(min_row=2, values_only=True):
        r = dict(zip(hdrs, row))
        if r.get('post_id'):
            all_posts.append(r)

    random.seed(SEED)
    posts = random.sample(all_posts, min(N, len(all_posts)))
    # sort by year for readability
    posts.sort(key=lambda r: r['year'])

    wb = openpyxl.Workbook()

    # ── Sheet 1: Instructions ──────────────────────────────────────────────
    ws1 = wb.active
    ws1.title = 'Instructions'
    ws1.column_dimensions['A'].width = 100

    rows = [
        ("SECOND CODER INSTRUCTIONS", 'header'),
        ("", None),
        ("Thank you for helping with this research. This should take about 45 minutes.", 'body'),
        ("", None),
        ("WHAT YOU ARE CODING", 'section'),
        ("These are real Reddit posts from r/PokemonTCG (2016–2026). For each post you will fill in two things:", 'body'),
        ("  1. ACTIVITY — what kind of post is this?", 'body'),
        ("  2. THEME — if it is an exchange post, what is it about?", 'body'),
        ("", None),
        ("ACTIVITY — pick one:", 'section'),
        ("EXCHANGE    The poster is seeking something from the community: an answer, advice, a valuation, a recommendation, or any kind of help. The poster is waiting for a useful reply.", 'body'),
        ("            Examples: asking what a card is worth, asking for deck advice, asking if a card is fake, asking where to buy something.", 'body'),
        ("", None),
        ("PUBLISH     The poster is sharing something without primarily needing a response. 'Look at this' posts: showing off a pull, sharing a collection photo, posting a meme, sharing news.", 'body'),
        ("            Examples: 'Look at my haul!', 'Here are my pulls', posting a YouTube video, posting a meme.", 'body'),
        ("            Note: instructional posts (guides, tutorials, tips) are also PUBLISH.", 'body'),
        ("", None),
        ("DOESNT_FIT  The post is a moderator announcement, subreddit rules reminder, or clearly off-topic.", 'body'),
        ("OTHER       Edge cases that do not clearly fit any of the above.", 'body'),
        ("", None),
        ("IMPORTANT: A question in the title does NOT automatically mean EXCHANGE.", 'body'),
        ("  'Does anyone want my code cards?' = PUBLISH (giving something away)", 'body'),
        ("  'Storing cards' with a body asking how to store them = EXCHANGE (seeking help)", 'body'),
        ("  Giveaway posts = PUBLISH even if phrased as a question", 'body'),
        ("", None),
        ("THEME — only fill this in if activity = EXCHANGE:", 'section'),
        ("GAMEPLAY    The post is about playing the game: deck building, game rules, competitive strategy, how to start playing.", 'body'),
        ("COLLECTING  The post is about the hobby of collecting: card identification, card care, organising a collection, card art, set knowledge, card authenticity.", 'body'),
        ("MARKET      The post is about the financial/market side: card values, buying/selling advice, grading, market trends, scalpers, investment.", 'body'),
        ("UNCLEAR     The post does not clearly fit one theme, or you are unsure.", 'body'),
        ("", None),
        ("HOW TO USE THE CODING SHEET", 'section'),
        ("Go to the 'Coding Sheet' tab. For each post:", 'body'),
        ("  1. Read the title and body.", 'body'),
        ("  2. Fill in the ACTIVITY column (yellow) with: exchange / publish / doesnt_fit / other", 'body'),
        ("  3. If the post clearly spans TWO activity types, also fill in ACTIVITY_ALSO with the secondary one (optional).", 'body'),
        ("  4. If activity = exchange, fill in the THEME column (yellow) with the PRIMARY theme: gameplay / collecting / market / unclear", 'body'),
        ("  5. If the post clearly spans TWO themes, also fill in THEME_ALSO with the secondary theme.", 'body'),
        ("  6. If activity is NOT exchange, leave THEME and THEME_ALSO blank.", 'body'),
        ("  7. Leave the NOTES column for anything you want to flag.", 'body'),
        ("", None),
        ("If you are unsure about a post, go with your first instinct. There are no trick questions.", 'body'),
        ("If a post clearly spans two themes, pick the most dominant one in THEME, and the secondary one in THEME_ALSO.", 'body'),
        ("", None),
        ("QUICK DECISION SHORTCUTS", 'section'),
        ("Stuck on ACTIVITY? Ask yourself: is the poster waiting for something useful back?", 'body'),
        ("  YES → exchange.   NO (they're just sharing, even with a question mark) → publish.", 'body'),
        ("", None),
        ("Stuck on THEME? Ask yourself: what would a helpful reply look like?", 'body'),
        ("  A reply about how to play the game → GAMEPLAY", 'body'),
        ("  A reply about card values, buying, selling, grading, or the market → MARKET", 'body'),
        ("  A reply about the collection itself, card care, art, or set knowledge → COLLECTING", 'body'),
        ("", None),
        ("STILL UNSURE? Message the researcher directly. It is better to ask than to guess on a tricky post.", 'body'),
    ]

    for i, (text, style) in enumerate(rows, 1):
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

    # ── Sheet 2: Coding Sheet ──────────────────────────────────────────────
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

    # dropdowns for coder columns
    dv_activity = DataValidation(
        type='list',
        formula1='"exchange,publish,doesnt_fit,other"',
        allow_blank=True,
        showDropDown=False
    )
    dv_activity.prompt = 'Pick one: exchange, publish, doesnt_fit, other'

    dv_activity_also = DataValidation(
        type='list',
        formula1='"exchange,publish,doesnt_fit,other"',
        allow_blank=True,
        showDropDown=False
    )
    dv_activity_also.prompt = 'Optional: secondary activity if post clearly spans two'

    dv_theme = DataValidation(
        type='list',
        formula1='"gameplay,collecting,market,unclear"',
        allow_blank=True,
        showDropDown=False
    )
    dv_theme.prompt = 'Exchange posts only: primary theme'

    dv_theme_also = DataValidation(
        type='list',
        formula1='"gameplay,collecting,market,unclear"',
        allow_blank=True,
        showDropDown=False
    )
    dv_theme_also.prompt = 'Optional: secondary theme if post clearly spans two'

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
            '',  # ACTIVITY
            '',  # ACTIVITY_ALSO (optional)
            '',  # THEME (primary)
            '',  # THEME_ALSO (secondary, optional)
            '',  # notes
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
    print(f"Posts included: {len(posts)} (years: {sorted(set(p['year'] for p in posts))})")

if __name__ == "__main__":
    build()
