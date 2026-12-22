"""
llm_lexicon_codebook.py
========================
Standalone codebook for the 17-category lexicon LLM classifier.

Structured following Halterman & Keith (2026) Stage 0 requirements:
each category has a Label, Definition, Inclusion criteria, Exclusion
criteria, one Positive Example, and one Negative Example with a redirect
to the correct category.

This module is imported by:
  - llm_lexicon_production.py  (builds SYSTEM_PROMPT)
  - llm_lexicon_annotate.py    (builds SYSTEM_PROMPT)
  - lexicon_behavioral_tests.py (parses examples for Tests II and III)

Do NOT edit category definitions here without also re-running the
kappa validation (llm_lexicon_annotate.py).
"""

LEXICON_CODEBOOK = """
You are classifying Pokémon TCG posts from Reddit (r/PokemonTCG) into one or
more of the 17 information-need categories below. A post may belong to multiple
categories. Assign ONLY the categories that clearly apply. If none apply,
return an empty list.

STUDY CONTEXT:
This annotation is part of a 10-year (2016–2026) study of information-seeking
behavior in the Pokémon TCG community. The goal is to identify what types of
specialized knowledge hobbyists seek and share — covering both collecting (cards
as objects with value, condition, and history) and playing (deck building, rules,
competitive meta).

THEORETICAL FRAME:
The classification uses Stebbins's Serious Leisure Perspective. Hobbyists are
either collectors, players, or both. Collecting-domain categories begin with C;
playing-domain categories begin with P. A post may belong to both domains.

---

Label: C01
Human label: Care & repair
Definition: Post asks how to care for, clean, fix, sleeve, or protect a card
from physical damage such as bending, scratching, moisture, UV exposure, or
ink wear.
Inclusion: Mentions damage types (bend, dent, scratch, moisture, UV) or
protective materials (sleeve, toploader, one-touch, card saver, case), or asks
about cleaning or restoration methods.
Exclusion: NOT organising or displaying a collection — that is C08. The
distinction is damage prevention (C01) vs. storage/display systems (C08).
Positive Example: "How do I flatten a bent holo card without damaging it further? I tried pressing it but the curl came back."
Negative Example: "What is the best way to sort a 1,000-card binder — by set or by type?" → C08

---

Label: C02
Human label: Availability
Definition: Post asks where to find or buy a specific product, whether it is
currently in stock, or whether it is available in a region or at a particular
store.
Inclusion: Mentions searching for a product, sold-out status, restocking,
regional availability, or store availability (Walmart, Target, local game store,
online retailers).
Exclusion: NOT experience with a marketplace platform (C09) — that is about
transaction quality, not finding a product. NOT price (C04).
Positive Example: "Is the Paldea Evolved Elite Trainer Box still available anywhere? I've checked every Target near me and it's sold out."
Negative Example: "I ordered from TCGPlayer and the seller hasn't shipped after two weeks. What can I do?" → C09

---

Label: C03
Human label: Provenance & identity
Definition: Post asks what set, edition, language, print run, or country a
specific card is from, or tries to identify an unknown card from an image.
Inclusion: "What set is this from?", edition identification (1st edition,
shadowless, unlimited), language identification, print run, trying to match
a card to its set by visual inspection.
Exclusion: NOT asking what cards are inside a whole set — that is P06. NOT
asking whether a card is fake — that is C05 (though both may apply).
Positive Example: "What set is this Gengar from? It doesn't have an edition symbol on it and I can't find it on Bulbapedia."
Negative Example: "What cards are included in the Paradox Rift booster set?" → P06

---

Label: C04
Human label: Value & pricing
Definition: Post asks what a card or collection is worth, requests a price
check, or discusses market value, price trends, investment potential, or
rarity premiums.
Inclusion: "How much is this worth?", "Is this a fair price?", price check
requests, tracking price changes over time, buy/sell/trade valuation questions.
Exclusion: NOT availability — where to buy (C02). NOT whether a card is worth
grading — that is C13 (though C04 and C13 may co-occur).
Positive Example: "Just pulled a Charizard ex full art. What is it worth right now and has the price changed recently?"
Negative Example: "Where can I buy this card for a reasonable price?" → C02

---

Label: C05
Human label: Authenticity
Definition: Post asks whether a card is fake, counterfeit, or genuine, or asks
how to identify or spot counterfeit cards.
Inclusion: "Is this fake?", "Is this real?", "Is this authentic?", counterfeit
detection methods, proxy identification, comparing card texture, font, or
print quality to genuine cards.
Exclusion: NOT card condition or grading (C13) — though both may apply if the
post asks about condition AND authenticity. Always assign C05 whenever fakeness
is in question.
Positive Example: "Is this Base Set Charizard fake? The yellow looks more orange than my other copies and the font seems different."
Negative Example: "What grade would this Pikachu VMAX get from PSA? It has a small crease on the top edge." → C13

---

Label: C07
Human label: Hobby history
Definition: Post asks about or reflects on the history of the Pokémon TCG
hobby, the collecting community, or how the market, culture, or community has
changed over time. Focus: temporal or retrospective perspective on the hobby
as a whole, not on a specific card or set.
Inclusion: "How did the community change?", "When did grading become popular?",
references to the hobby before/after a specific era, reflections on how
collecting practices or market dynamics have shifted.
Exclusion: NOT history of a specific card or set — that is C03 or P06.
NOT general nostalgia posts that simply share an old card without asking about
the hobby's history.
Positive Example: "It's wild how different collecting felt before 2020. What do you think caused the shift in how people approach this hobby?"
Negative Example: "When does the new Scarlet and Violet set release in English?" → P03

---

Label: C08
Human label: Display & organisation
Definition: Post asks how to display, store, or organise a collection. Focus:
collection management systems, binders, binder organisation strategies, display
frames, shelving, storage boxes.
Inclusion: Binder organisation (by set, by type, by personal preference),
display cases for graded slabs, shelving systems, storage boxes, portfolio
organisation, collection display aesthetics.
Exclusion: NOT protecting individual cards from physical damage — that is C01.
The distinction is storage/display systems (C08) vs. damage prevention (C01).
Positive Example: "How do most people organise their binders — by set completion, by Pokémon type, or just personal favourites?"
Negative Example: "What sleeves do you recommend for protecting valuable holos from UV and bending?" → C01

---

Label: C09
Human label: Marketplace
Definition: Post asks about the experience of buying or selling on a specific
marketplace platform, or raises concerns about seller reliability, shipping
problems, scams, refunds, or disputes.
Inclusion: Platforms (eBay, TCGPlayer, Mercari, Facebook Marketplace, CardMarket),
seller reliability, item not as described, shipping damage, scams, dispute
resolution, negative buying or selling experiences.
Exclusion: NOT asking where to find a product in stock — that is C02.
NOT asking about card value — that is C04.
Positive Example: "Seller on eBay described a card as near mint but sent something heavily played. TCGPlayer money back — has anyone successfully disputed this?"
Negative Example: "Is the Obsidian Flames booster box available anywhere online right now?" → C02

---

Label: C10
Human label: Networking
Definition: Post explicitly seeks to find, meet, or connect with other
collectors or players in a physical location or online community.
Inclusion: "Anyone in [city] want to trade?", looking for a local playgroup,
organising meetups, finding trade partners, "DM me if you want to trade",
seeking a local league or game store community.
Exclusion: NOT asking for opinions or preferences — that is C11. The
distinction is seeking actual contact or connection (C10) vs. asking for
community views (C11).
Positive Example: "Looking for a local playgroup in Melbourne — anyone here play casual or competitive at a game store?"
Negative Example: "What do you all think about the current state of the competitive meta?" → C11

---

Label: C11
Human label: Peer interests
Definition: Post asks what other community members think, prefer, or recommend.
Focus: opinion polls, preference questions, community sentiment, shared
experiences, recommendations based on others' experiences.
Inclusion: "What is your favourite [X]?", "Which do you prefer?", "Does anyone
else think [X]?", recommendation requests based on community opinion, polls.
Exclusion: NOT seeking actual personal contact or meetup — that is C10.
Positive Example: "What is your all-time favourite Pokémon TCG set and why? I always go back to Cosmic Eclipse."
Negative Example: "Anyone in Sydney want to meet up and trade collections?" → C10

---

Label: C12
Human label: Objects for peers
Definition: Post seeks to find, buy, or recommend a card or product for someone
else — a gift for a child, family member, friend, or partner.
Inclusion: Gift recommendations, "what should I get for my [nephew/kid/friend]",
buying a starter product for someone new to the hobby, gift ideas for collectors
or players of a specific level.
Exclusion: NOT availability for self — that is C02. NOT price check for self —
that is C04.
Positive Example: "My daughter just got into Pokémon TCG and wants to start collecting. What starter product would you recommend for a 9-year-old?"
Negative Example: "Where can I buy the latest Elite Trainer Box for myself?" → C02

---

Label: C13
Human label: Condition & grading
Definition: Post asks about card condition assessment, professional grading
services, centering, print defects, miscuts, creases, or whether submitting
a card for grading is worthwhile.
Inclusion: PSA, CGC, BGS, ACE grading services; condition grades (NM, LP, MP,
HP); centering percentages; print defects; "Is this worth grading?"; "What
grade would this get?"; grading costs vs. card value.
Exclusion: NOT about fake vs. real — that is C05 (though both may apply).
NOT about card value alone — that is C04 (though grading affects value and
both may apply).
Positive Example: "Is this Umbreon VMAX worth submitting to PSA? It has off-centering on the front but no visible surface scratches."
Negative Example: "Is this card fake? The colour looks different from my other copies." → C05

---

Label: P01
Human label: Rules & gameplay
Definition: Post asks about official game rules, turn structure, game mechanics,
format legality, or how the Pokémon TCG is played at a foundational level.
Inclusion: How the game is played, prize card rules, turn structure, game
mechanics (evolving, retreating, Knock Out), format rotation (Standard,
Expanded), legality of a card in a format.
Exclusion: NOT how two specific named cards interact — that is P02. NOT
deck building strategy — that is P04.
Positive Example: "How does the Knock Out mechanic work when both players would take their last prize card at the same time?"
Negative Example: "Does Gardevoir ex's ability trigger before or after the opponent plays Path to the Peak?" → P02

---

Label: P02
Human label: Card interactions
Definition: Post asks how two or more specific named cards work together,
including combos, synergies, rulings on a specific card-to-card interaction,
or timing questions involving named cards.
Inclusion: "Does [Card A] work with [Card B]?", timing questions involving
specific abilities or attacks, combo potential between named cards, interaction
rulings from tournament judges.
Exclusion: NOT general game rules (P01). NOT deck building strategy (P04) —
the distinction is a specific ruling (P02) vs. general strategy advice (P04).
Positive Example: "Does Mirage Gate still work if the opponent plays Path to the Peak before my turn ends? Is there a timing window?"
Negative Example: "What is the best energy acceleration option for a Lugia VSTAR deck right now?" → P04

---

Label: P03
Human label: Staying current
Definition: Post asks about new or upcoming card releases, recent meta changes,
new ban list announcements, or seeks to track what is newly available or
recently announced.
Inclusion: Release date questions, spoilers, new set announcements, upcoming
rotation news, recent ban list updates, "what changed in the latest update?".
Exclusion: NOT detailed questions about a specific named set's content — that
is P06. NOT price tracking of new cards — that is C04.
Positive Example: "Has there been any official news about the next English set release date? I keep seeing Japanese spoilers but nothing confirmed for the US."
Negative Example: "What secret rares are confirmed in the new Surging Sparks set?" → P06

---

Label: P04
Human label: Deck construction
Definition: Post asks for help building, improving, or evaluating a deck list,
or asks for card recommendations for a specific archetype or strategy.
Inclusion: "How do I improve this deck?", posting a deck list for feedback,
asking for card ratios, requesting card substitutions, asking what cards work
well together in a strategy, archetype advice.
Exclusion: NOT general game rules (P01). NOT a specific interaction ruling
between named cards (P02).
Positive Example: "Here is my current Miraidon ex deck list. What would you cut to make room for two more energy and what consistency cards am I missing?"
Negative Example: "Does Radiant Charizard's ability still work when Mew VMAX is in the active position blocking abilities?" → P02

---

Label: P06
Human label: Expansion sets
Definition: Post asks about the specific contents, card list, pull rates,
mechanics, lore, or theme of a named expansion set.
Inclusion: "What cards are in [set]?", "What are the pull rates for [set]?",
secret rare lists, confirmed card lists for a named set, what to look for in
a specific booster box.
Exclusion: NOT asking which set a specific card came from — that is C03.
NOT asking when a set releases — that is P03.
Positive Example: "What are all the ultra rare and special illustration rares in Obsidian Flames? I want to know what I am chasing before I buy a box."
Negative Example: "What set is this Charmander from? It has a different set symbol than my other base set cards." → C03
"""

# Short codes → human labels (used by SYSTEM_PROMPT builder)
CODEBOOK_CATEGORIES = {
    "C01": "Care & repair",
    "C02": "Availability",
    "C03": "Provenance & identity",
    "C04": "Value & pricing",
    "C05": "Authenticity",
    "C07": "Hobby history",
    "C08": "Display & organisation",
    "C09": "Marketplace",
    "C10": "Networking",
    "C11": "Peer interests",
    "C12": "Objects for peers",
    "C13": "Condition & grading",
    "P01": "Rules & gameplay",
    "P02": "Card interactions",
    "P03": "Staying current",
    "P04": "Deck construction",
    "P06": "Expansion sets",
}

# Ordered list (C06 and P05 intentionally absent — merged before codebook built)
CODEBOOK_KEYS = list(CODEBOOK_CATEGORIES.keys())
