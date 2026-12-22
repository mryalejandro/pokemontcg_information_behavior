"""
lexicon_ner.py
Lexicon-based content analysis on exchange posts.
Dictionary grounded in:
  - Walker (2013): player information needs (rules/format, deck building,
    competitive/meta)
  - Lee & Trace (2009): collector information needs (card value, authentication,
    grading/condition, acquisition)
  - Abrahamse, Berghman & Schaap (2026): rarity/variants and set completion
    as collector knowledge domains in CCGs (card game collecting)
  - Case (2009): price guides, grading photographs, auction knowledge in
    collecting (corroborates value and grading categories)

Runs on all exchange posts from the classifier output CSV (title only).
Outputs counts per category per year.
"""

import re
import pandas as pd

CSV = "/Volumes/Mary's Passport/thesis_pokemontcg/data/results/classifier_activity_fullcorpus_minilm_logreg4.csv"

# -----------------------------------------------------------------------
# Lexicon — grounded in literature
# -----------------------------------------------------------------------
# Each entry has: source(s), description, patterns.
# Patterns are matched case-insensitively with word boundaries where needed.
# Multi-word phrases matched as substrings after lower-casing.
# One match per category per post is enough (set-based).

LEXICON = {

    # -------------------------------------------------------------------
    # PLAYER information needs — Walker (2013)
    # Walker identifies three knowledge domains for TCG players:
    #   (1) rules and format knowledge, (2) deck construction, (3) competitive
    # -------------------------------------------------------------------

    "rules_format": {
        "source": "Walker (2013)",
        "description": "Rules, game mechanics, and format legality questions",
        "patterns": [
            r"\bstandard\b",          # format name
            r"\bexpanded\b",          # format name
            r"\bunlimited\b",         # format name
            r"\brotation\b",          # cards rotating out of format
            r"\brotating\s+out\b",
            r"\bbanned\b",            # ban list knowledge
            r"\bban\s+list\b",
            r"\bformat\s+legal\b",
            r"\bformat\b",            # generic format question
            r"\blegality\b",
            r"\brules?\b",            # rules questions
            r"\bruling\b",
            r"\bhow\s+does\b",        # mechanic questions
            r"\bhow\s+do\s+i\s+play\b",
            r"\bability\b",           # card ability ruling
            r"\battack\s+damage\b",
        ],
    },

    "deck_building": {
        "source": "Walker (2013)",
        "description": "Deck construction, card choices, and synergy questions",
        "patterns": [
            r"\bdeck\s*list\b",
            r"\bdecklist\b",
            r"\bbuild\s+a?\s+deck\b",
            r"\bdeck\s+build\b",
            r"\bmy\s+deck\b",
            r"\bdeck\s+help\b",
            r"\brate\s+my\s+deck\b",
            r"\bcard\s+choices?\b",
            r"\bsynergy\b",
            r"\bconsistency\b",
            r"\btech\s+card\b",
            r"\bsideboard\b",
            r"\b60[\s\-]card\b",
            r"\bdraw\s+engine\b",
            r"\bwhich\s+cards?\b",
        ],
    },

    "competitive": {
        "source": "Walker (2013)",
        "description": "Tournament play, competitive meta, and rankings",
        "patterns": [
            r"\bregionals?\b",
            r"\blocals?\b",
            r"\bnationals?\b",
            r"\bworlds?\b",
            r"\bworld\s+championship\b",
            r"\bmeta\b",
            r"\btournament\b",
            r"\bcompetitive\b",
            r"\bleg?itimate\s+ladder\b",
            r"\btop\s+cut\b",
            r"\btier\s+[0-9]\b",
            r"\bbest\s+deck\b",
            r"\bmost\s+played\b",
            r"\bev\b",                # event (competitive shorthand)
            r"\bchampionship\b",
        ],
    },

    # -------------------------------------------------------------------
    # COLLECTOR information needs — Lee & Trace (2009), Case (2009),
    #   Abrahamse et al. (2026)
    # -------------------------------------------------------------------

    "card_value": {
        "source": "Lee & Trace (2009); Case (2009)",
        "description": "Card pricing, market value, and financial worth questions. "
                       "Lee & Trace (2009): collectors need information to help with "
                       "the acquisition of objects — pricing is central to this. "
                       "Case (2009): price guides are core information resources in collecting.",
        "patterns": [
            r"\bworth\b",
            r"\bvalue\b",
            r"\bprice\s+check\b",
            r"\bpc\b",                # common Reddit shorthand for price check
            r"\bhow\s+much\b",
            r"\bprice\b",
            r"\bprices\b",
            r"\bmarket\s+(?:price|value)\b",
            r"\bgoing\s+for\b",
            r"\bsell\s+for\b",
            r"\bwhat(?:'s|\s+is)\s+(?:this|it|a|the)\s+worth\b",
        ],
    },

    "authentication": {
        "source": "Lee & Trace (2009); Case (2009)",
        "description": "Fake detection and card authenticity. "
                       "Lee & Trace (2009): authenticating objects is a core collector knowledge domain. "
                       "Case (2009): photographs used for identification and authenticity verification.",
        "patterns": [
            r"\bfake\b",
            r"\bcounterfeit\b",
            r"\bproxy\b",
            r"\bfake\s+or\s+real\b",
            r"\breal\s+or\s+fake\b",
            r"\bauthentic\b",
            r"\blegit\b",
            r"\bbootleg\b",
            r"\bhow\s+to\s+tell\b",   # "how to tell if fake"
            r"\bis\s+this\s+real\b",
            r"\bis\s+this\s+fake\b",
        ],
    },

    "grading_condition": {
        "source": "Lee & Trace (2009); Case (2009)",
        "description": "Card grading services and physical condition assessment. "
                       "Lee & Trace (2009): knowing condition and grading of objects is a core "
                       "collector knowledge domain. Case (2009): photographs used for grading "
                       "and identification are key information resources in collecting.",
        "patterns": [
            r"\bpsa\b",               # Professional Sports Authenticator
            r"\bbgs\b",               # Beckett Grading Services
            r"\bcgc\b",               # CGC Cards
            r"\bgma\b",               # GMA Grading
            r"\bmint\b",
            r"\bnear\s+mint\b",
            r"\b(?:nm|lp|mp|hp|dm)\b",   # condition grades
            r"\bcondition\b",
            r"\bgrading\b",
            r"\bgrade\b",
            r"\bworth\s+grading\b",
            r"\bsubmit\s+to\s+psa\b",
            r"\bcenter(?:ing)?\b",    # card centering
            r"\bprint\s+line\b",
            r"\bscratch(?:es)?\b",
        ],
    },

    "acquisition": {
        "source": "Lee & Trace (2009)",
        "description": "How and where to obtain cards. "
                       "Lee & Trace (2009): acquisition of objects that bring pleasure and joy "
                       "is one of the two primary roles of information in collecting.",
        "patterns": [
            r"\blooking\s+for\b",
            r"\b(?:lf|wtb|wts|wtt)\b",   # common trade/buy/sell shorthands
            r"\bwant\s+to\s+buy\b",
            r"\bwant\s+to\s+trade\b",
            r"\bwant\s+to\s+sell\b",
            r"\bwhere\s+(?:can|do)\s+i\s+(?:buy|find|get)\b",
            r"\bwhere\s+to\s+buy\b",
            r"\bwhere\s+to\s+get\b",
            r"\bwhere\s+to\s+find\b",
            r"\btrading\b",
            r"\bfor\s+sale\b",
            r"\bfor\s+trade\b",
            r"\bpurchase\b",
        ],
    },

    "rarity_variants": {
        "source": "Abrahamse, Berghman & Schaap (2026)",
        "description": "Knowledge about card rarity tiers, print runs, and special variants. "
                       "Abrahamse et al. (2026): CCG collectors must understand rarity "
                       "dimensions — print-run, rarity designation, and alternative versions "
                       "(foils, alt arts, special treatments) — which together determine "
                       "scarcity and value.",
        "patterns": [
            r"\bholo\b",              # holo rares
            r"\breverse\s+holo\b",
            r"\bfull\s+art\b",
            r"\balt(?:ernate)?\s+art\b",
            r"\bspecial\s+illustration\b",
            r"\bsecret\s+rare\b",
            r"\bultra\s+rare\b",
            r"\brainbow\s+rare\b",
            r"\bgold\s+(?:card|rare)\b",
            r"\b1st\s+edition\b",
            r"\bfirst\s+edition\b",
            r"\bshadowless\b",
            r"\bfoil\b",
            r"\bprint\s+run\b",
            r"\bpull\s+rate\b",
            r"\bpull\s+odds\b",
            r"\billustration\s+rare\b",
            r"\bex\s+card\b",
            r"\bgx\b",
            r"\bvmax\b",
            r"\bvstar\b",
        ],
    },

    "set_completion": {
        "source": "Abrahamse, Berghman & Schaap (2026); Case (2009)",
        "description": "Knowledge needed to complete a set or collection. "
                       "Abrahamse et al. (2026): completionists are a distinct collector type "
                       "whose primary goal is a complete set; set completion is a core "
                       "motivating knowledge domain in CCG collecting. "
                       "Case (2009): serial collectors organize around completing series.",
        "patterns": [
            r"\bcomplete\s+(?:the\s+)?set\b",
            r"\bcomplet(?:ing|ed)\s+(?:my\s+)?(?:set|collection|binder)\b",
            r"\bmaster\s+set\b",
            r"\bmissing\s+(?:card|only|just|the)\b",
            r"\blast\s+card\b",
            r"\bneed\s+(?:for\s+)?(?:my\s+)?(?:set|collection|binder)\b",
            r"\bfull\s+set\b",
            r"\ball\s+cards\b",
            r"\bfinish(?:ing)?\s+(?:my\s+)?(?:set|collection)\b",
            r"\bset\s+completion\b",
        ],
    },

}

# Pre-compile patterns
COMPILED = {
    cat: [re.compile(p, re.IGNORECASE) for p in info["patterns"]]
    for cat, info in LEXICON.items()
}

PARTICIPANT_TYPE = {
    "rules_format":      "player",
    "deck_building":     "player",
    "competitive":       "player",
    "card_value":        "collector",
    "authentication":    "collector",
    "grading_condition": "collector",
    "acquisition":       "collector",
    "rarity_variants":   "collector",
    "set_completion":    "collector",
}


# -----------------------------------------------------------------------
def match_post(text):
    """Return set of category labels that match in this text."""
    matched = set()
    for cat, patterns in COMPILED.items():
        for pat in patterns:
            if pat.search(text):
                matched.add(cat)
                break   # one match per category is enough
    return matched


# -----------------------------------------------------------------------
def main():
    print("Loading exchange posts ...")
    df = pd.read_csv(CSV)
    exchange = df[df["classifier_activity"] == "exchange"].copy()
    print(f"  {len(exchange):,} exchange posts\n")

    # Apply lexicon
    print("Matching lexicon ...")
    exchange["matched_cats"] = exchange["title"].fillna("").apply(match_post)

    # Expand to one row per category match
    rows = []
    for _, row in exchange.iterrows():
        for cat in row["matched_cats"]:
            rows.append({
                "year":  row["year"],
                "cat":   cat,
                "ptype": PARTICIPANT_TYPE[cat],
            })

    hits = pd.DataFrame(rows)
    total_matched = exchange["matched_cats"].apply(bool).sum()
    print(f"  Posts matching at least one category: {total_matched:,} "
          f"({100*total_matched/len(exchange):.1f}%)\n")

    # ---- Overall category counts ----------------------------------------
    print("=== Category counts (all years) ===")
    cat_counts = hits.groupby(["ptype","cat"]).size().reset_index(name="n")
    cat_counts = cat_counts.sort_values(["ptype","n"], ascending=[True, False])
    for _, r in cat_counts.iterrows():
        print(f"  [{r['ptype']:9s}] {r['cat']:20s}  {r['n']:6,}")

    # ---- Year × participant type -----------------------------------------
    print("\n=== Player vs Collector need mentions by year ===")
    year_ptype = (hits.groupby(["year","ptype"])
                      .size()
                      .unstack(fill_value=0)
                      .reindex(columns=["player","collector"], fill_value=0))
    year_ptype["total_exchange"] = (exchange.groupby("year").size()
                                            .reindex(year_ptype.index, fill_value=0))
    year_ptype["player_pct"]    = 100 * year_ptype["player"]    / year_ptype["total_exchange"]
    year_ptype["collector_pct"] = 100 * year_ptype["collector"] / year_ptype["total_exchange"]
    print(year_ptype[["player","player_pct","collector","collector_pct","total_exchange"]]
          .rename(columns={"player_pct":"pl_%","collector_pct":"co_%"})
          .round(1).to_string())

    # ---- Year × individual category proportions -------------------------
    print("\n=== Category % of exchange posts by year ===")
    all_cats = list(LEXICON.keys())
    year_totals = exchange.groupby("year").size().rename("total")
    cat_by_year = {}
    for cat in all_cats:
        mask = exchange["matched_cats"].apply(lambda s: cat in s)
        cat_by_year[cat] = exchange[mask].groupby("year").size()
    cat_df = pd.DataFrame(cat_by_year).fillna(0).astype(int)
    cat_df["total"] = year_totals
    for cat in all_cats:
        cat_df[f"{cat}_%"] = (100 * cat_df[cat] / cat_df["total"]).round(1)
    pct_cols = [f"{c}_%" for c in all_cats]
    print(cat_df[pct_cols + ["total"]].to_string())

    # ---- Example posts per category -------------------------------------
    print("\n=== Example posts per category ===")
    for cat in LEXICON:
        mask = exchange["matched_cats"].apply(lambda s: cat in s)
        sample = exchange[mask]["title"].head(3).tolist()
        print(f"\n  [{PARTICIPANT_TYPE[cat]}] {cat}  (source: {LEXICON[cat]['source']})")
        for t in sample:
            print(f"    • {t[:100]}")


if __name__ == "__main__":
    main()
