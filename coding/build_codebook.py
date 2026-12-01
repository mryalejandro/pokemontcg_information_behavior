import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill('solid', fgColor='1F4E79')
HEADER_FONT = Font(bold=True, color='FFFFFF', size=11)
WRAP = Alignment(wrap_text=True, vertical='top')
THIN = Side(style='thin', color='CCCCCC')
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

orient_colors = {
    'playing':    'D9EAD3',
    'market':     'FCE5CD',
    'collecting': 'CFE2F3',
}

# 13-topic codebook — Halterman & Keith (2026) format:
# Label, Definition (1 sentence), Clarification, Negative Clarification, Positive Example, Negative Example
# Restructured Nov 2026

# Theme/orientation mapping (kept for reference; not in Excel):
# playing:    1_deck_strategy, 2_game_rules
# collecting: 3_card_set_knowledge, 6_card_authenticity, 11_card_physical_care, 12_card_aesthetics, 13_collecting_practice
# market:     4_card_value, 5_card_grading, 7_investment_advice, 8_platform_marketplace, 9_market_conditions, 10_reseller_scalper

topics = [
    (1, 'Deck Construction & Strategy',
     'Advice on building, optimising, or choosing a deck for competitive or casual play.',
     'Includes deck lists, card selection, synergy questions, and advice on which decks to play. Motivation is performing well in games.',
     'Excludes game rules and mechanics (→ 2). Excludes where to buy products (→ 7, 8).',
     '"What cards should I replace in my Pikarom deck to make it more consistent?"',
     '"Can you use a Supporter card the same turn you play it?" → This is a game rule question, not deck advice — assign to Game Rules & Getting Started (2).'),

    (2, 'Game Rules & Getting Started',
     'Foundational questions about how the Pokemon TCG works, or how to start playing.',
     'Includes in-game rulings, mechanics, card interactions, format legality, and new player orientation.',
     'Excludes strategic deck selection (→ 1). Excludes how to start collecting (→ 13).',
     '"Can you retreat a Pokemon, then send out another one in the same turn?"',
     '"What\'s the best deck for a beginner to buy?" → This asks for a strategic deck recommendation, not a rules explanation — assign to Deck Construction & Strategy (1).'),

    (3, 'Card & Set Knowledge',
     'Factual information about a specific card or set.',
     'Includes card identification, set origin, editions, set contents, release dates, pack odds, reprint questions, misprint and factory error identification, and questions about card terminology or abbreviations (FA, IR, SAR, AR). Informational, not evaluative.',
     'Excludes price checks (→ 4). Excludes authenticity questions (→ 6). Excludes purchase decisions (→ 7).',
     '"Does anyone know what set the yellow energy is from?"',
     '"How much is this Charizard from Base Set worth?" → Poster already knows the card and wants a dollar figure — assign to Card Value (4).'),

    (4, 'Card Value',
     'The worth of a specific card, lot, or collection on the secondary market.',
     'Includes price checks with no stated intention to act, inherited or found collection appraisals, and questions about why a card or product is priced a certain way.',
     'Excludes posts with stated intention to buy, sell, hold, or open (→ 7). Excludes macro supply/demand questions (→ 9).',
     '"How much is this card worth in euros?"',
     '"Should I sell my Charizard now or hold?" → Poster has stated an intention to act — assign to Investment Advice (7).'),

    (5, 'Card Grading',
     'Questions about professional card grading services.',
     'Includes grading service comparisons (PSA, BGS, CGC), submission questions, grade estimates, reactions to results, and questions about whether to grade a card.',
     'Excludes physical protection without grading intent (→ 11). Excludes authenticity questions (→ 6).',
     '"Should I send this to PSA?"',
     '"Is this card fake? The holo pattern looks wrong." → Poster suspects inauthenticity, not asking about grading services — assign to Card Authenticity (6).'),

    (6, 'Card Authenticity',
     'Whether a specific card, pack, or product is genuine, counterfeit, or a known misprint or factory error.',
     'Includes "is this fake," "is this counterfeit" posts. Poster usually provides an image.',
     'Excludes price checks where card is already identified (→ 4). Excludes grading service questions (→ 5). Excludes misprint or factory error identification (→ 3).',
     '"My mom bought these from a card shop — are they real?"',
     '"Should I get my Charizard graded at PSA or BGS?" → Poster is asking about grading services, not questioning authenticity — assign to Card Grading (5).'),

    (7, 'Investment Advice',
     'A recommendation on whether to buy, sell, hold, or open a specific card, product, or sealed item.',
     'Includes "should I buy," "should I hold," "is this a good deal," and "should I open this?" posts. Key signal is a decision with financial stakes.',
     'Excludes price checks with no stated intention (→ 4). Excludes where to transact (→ 8). Key distinction from (4): poster is making a decision, not asking what something is worth.',
     '"Cynthia full art — hold or sell?"',
     '"How much is a Cynthia full art going for?" → Poster is asking for a price, not seeking a decision recommendation — assign to Card Value (4).'),

    (8, 'Platform & Marketplace Navigation',
     'Where or how to buy or sell Pokemon cards.',
     'Includes online buying and selling experiences (eBay, TCGplayer, Facebook Marketplace, Mandarake), retail storefront experiences (GameStop, Target, local card shops), trading venues, and selling logistics like shipping and packaging.',
     'Excludes purchase decisions (→ 7). Excludes price checks (→ 4).',
     '"Where to buy Japanese singles besides eBay?"',
     '"Should I buy this ETB or wait for a reprint?" → Poster is asking for a decision, not where to transact — assign to Investment Advice (7).'),

    (9, 'Market Conditions',
     'Macro-level questions about supply, demand, or availability in the Pokemon TCG market.',
     'Includes questions about product shortages, regional availability, whether the market is cooling or heating up, and general supply and demand trends. About the market as a system, not a specific card price.',
     'Excludes specific card price checks (→ 4). Excludes scalper ethics (→ 10).',
     '"Is the card shortage slowing down in your area?"',
     '"How much is my Umbreon VMAX worth right now?" → Specific price request, not market conditions — assign to Card Value (4).'),

    (10, 'Reseller & Scalper Behavior',
     'Questions about or reactions to scalper or reseller behaviour with a normative or ethical dimension.',
     'Includes posts where "scalper," "flipper," "bot," "weighing packs," "tampered," or "repackaged" is central, or where fairness or community harm is invoked.',
     'Excludes market condition questions without ethical framing (→ 9). Excludes personal selling questions (→ 8).',
     '"Is it ethical to buy cards at retail just to flip them online?"',
     '"Why did Pokemon card prices spike so dramatically in 2020?" → Market conditions question, no ethical dimension — assign to Market Conditions (9).'),

    (11, 'Card Physical Care',
     'How to protect, sleeve, store, or preserve individual cards in good physical condition.',
     'Includes sleeve recommendations, binder and storage choices, humidity concerns, and safe handling.',
     'Excludes grading preparation (→ 5). Excludes collection organisation (→ 13).',
     '"Best clear sleeves?"',
     '"How do I organise my binder by set?" → Poster is asking about collection organisation, not card protection — assign to Collecting Practice (13).'),

    (12, 'Card Aesthetics',
     'Questions about or reactions to the artwork, visual design, or aesthetic qualities of a card.',
     'Includes questions about who illustrated a card, art style comparisons, aesthetic-driven collection curation (e.g. themed binders), and posts where the visual or aesthetic qualities of the card are the explicit subject. Note: abbreviations like IR (illustration rare) or FA (full art) can appear in art contexts — if the post is evaluating or appreciating the art style, assign here not to Card & Set Knowledge (3).',
     'Excludes card or set identification where art is not the focus (→ 3). Excludes general hobby preference without art focus.',
     '"What\'s your underrated AR?"',
     '"What set is this rainbow rare from?" → Poster wants factual set information, not aesthetic discussion — assign to Card & Set Knowledge (3).'),

    (13, 'Collecting Practice',
     'How to build, organise, complete, or start a personal card collection.',
     'Includes binder organisation, want-list management, set completion, and new collector orientation.',
     'Excludes learning to play the game (→ 2). Excludes physical card protection (→ 11). Excludes selling or liquidating (→ 8).',
     '"How should I best organise my bulk?"',
     '"How do I sleeve my cards to keep them in mint condition?" → Poster is asking about physical card protection, not collection organisation — assign to Card Physical Care (11).'),
]

wb = openpyxl.Workbook()
ws = wb.active
ws.title = 'codebook'

COLUMNS = [
    ('#', 4),
    ('Topic', 24),
    ('Definition', 50),
    ('Clarification', 48),
    ('Negative Clarification', 48),
    ('Positive Example', 38),
    ('Negative Example', 48),
]

for col_idx, (name, width) in enumerate(COLUMNS, 1):
    cell = ws.cell(row=1, column=col_idx, value=name)
    cell.font = HEADER_FONT
    cell.fill = HEADER_FILL
    cell.alignment = Alignment(horizontal='center', vertical='center')
    cell.border = BORDER
    ws.column_dimensions[get_column_letter(col_idx)].width = width

ws.row_dimensions[1].height = 25
ws.freeze_panes = 'A2'

for row_idx, (num, name, defn, clarif, neg_clarif, pos_ex, neg_ex) in enumerate(topics, 2):
    vals = [num, name, defn, clarif, neg_clarif, pos_ex, neg_ex]
    for col_idx, val in enumerate(vals, 1):
        cell = ws.cell(row=row_idx, column=col_idx, value=val)
        cell.alignment = WRAP
        cell.border = BORDER
    ws.row_dimensions[row_idx].height = 110

# boundary decisions sheet
ws2 = wb.create_sheet('boundary_decisions')
decisions = [
    ('Pair', 'Rule'),
    ('3 vs 4', 'Poster does not know what card they have, or wants factual set/odds info -> Card & Set Knowledge (3). Poster knows the card and wants a dollar figure -> Card Value (4).'),
    ('4 vs 7', '"What is this worth?" with no action stated -> Card Value (4). "Should I buy/hold/sell this?" with intention present -> Investment Advice (7).'),
    ('5 vs 6', 'Concern is whether card is genuine or a misprint -> Card Authenticity (6). Concern is professional grading service and submission -> Card Grading (5).'),
    ('5 vs 11', 'Preparing for professional grading -> Card Grading (5). Protecting a card physically with no grading intent -> Card Physical Care (11).'),
    ('7 vs 8', '"Should I buy/hold this?" with decision framing -> Investment Advice (7). "Where do I buy or sell this?" with platform/location focus -> Platform & Marketplace Navigation (8).'),
    ('1 vs 2', 'Poster has a specific deck or card list and wants strategic advice -> Deck Construction & Strategy (1). Asking about rules, mechanics, or how to start playing -> Game Rules & Getting Started (2).'),
    ('4 vs 9', 'Specific card or product price check -> Card Value (4). Macro supply, demand, or availability question about the market as a whole -> Market Conditions (9).'),
    ('9 vs 10', 'Market supply/demand question with no ethical framing -> Market Conditions (9). Scalper or reseller behaviour with ethical or normative framing -> Reseller & Scalper Behavior (10).'),
    ('8 vs 10', 'Poster is personally asking where to sell their own cards -> Platform & Marketplace Navigation (8). Post is about scalpers/resellers as a community phenomenon -> Reseller & Scalper Behavior (10).'),
    ('11 vs 13', 'Protecting individual cards from physical damage -> Card Physical Care (11). Organising, displaying, or building a collection -> Collecting Practice (13).'),
    ('2 vs 13', 'Motivation is learning to play the game -> Game Rules & Getting Started (2). Motivation is building or starting a collection -> Collecting Practice (13).'),
    ('3 vs 7', 'Factual question about set contents or odds with no purchase decision -> Card & Set Knowledge (3). Active decision about whether to buy or open a product -> Investment Advice (7).'),
]

for col_idx, width in [(1, 12), (2, 90)]:
    ws2.column_dimensions[get_column_letter(col_idx)].width = width

for row_idx, (pair, rule) in enumerate(decisions, 1):
    for col_idx, val in enumerate([pair, rule], 1):
        cell = ws2.cell(row=row_idx, column=col_idx, value=val)
        cell.alignment = WRAP
        cell.border = BORDER
        if row_idx == 1:
            cell.font = HEADER_FONT
            cell.fill = HEADER_FILL
    ws2.row_dimensions[row_idx].height = 45

ws2.freeze_panes = 'A2'

wb.save('/Volumes/Mary\'s Passport/thesis_pokemontcg/data/codebook/topic_codebook.xlsx')
print('Saved: /Volumes/Mary\'s Passport/thesis_pokemontcg/data/codebook/topic_codebook.xlsx')
