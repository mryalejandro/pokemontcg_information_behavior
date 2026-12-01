"""
word_freq_trends.py
===================
Conceptual content analysis (word frequency) on r/PokemonTCG exchange posts.
Validation check against LLM topic classifications.

Steps:
  1. Load exchange post IDs from activity CSV (merged, 2016–2026)
  2. Pull title + selftext from DB
  3. Tokenize, remove stopwords + domain-generic words
  4. Show top 50 words overall
  5. Track year-over-year frequency of topic word groups
  6. Save charts + CSV

Output:
  word_freq_top50.csv
  word_freq_trends.csv
  word_freq_top50.png
  word_freq_trends.png
"""

import csv
import re
import sqlite3
from collections import Counter, defaultdict

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np

ACTIVITY_CSV = "/Users/mary-annealejandro/Downloads/classifier_activity_merged.csv"
DB_PATH      = "/Volumes/Mary's Passport/thesis_pokemontcg/thesis_pokemon.db"
OUT          = "/Users/mary-annealejandro/Downloads/"

# ── Stopwords ─────────────────────────────────────────────────────────────────
ENGLISH_STOPWORDS = {
    "i","me","my","myself","we","our","ours","ourselves","you","your","yours",
    "yourself","yourselves","he","him","his","himself","she","her","hers",
    "herself","it","its","itself","they","them","their","theirs","themselves",
    "what","which","who","whom","this","that","these","those","am","is","are",
    "was","were","be","been","being","have","has","had","having","do","does",
    "did","doing","a","an","the","and","but","if","or","because","as","until",
    "while","of","at","by","for","with","about","against","between","into",
    "through","during","before","after","above","below","to","from","up","down",
    "in","out","on","off","over","under","again","further","then","once","here",
    "there","when","where","why","how","all","both","each","few","more","most",
    "other","some","such","no","nor","not","only","own","same","so","than",
    "too","very","s","t","can","will","just","don","should","now","d","ll","m",
    "o","re","ve","y","ain","aren","couldn","didn","doesn","hadn","hasn",
    "haven","isn","ma","mightn","mustn","needn","shan","shouldn","wasn",
    "weren","won","wouldn","like","would","could","one","also","get","got",
    "want","know","think","going","go","make","see","look","need","really",
    "anyone","anyone","someone","something","anything","everything","anyone",
    "us","any","even","much","many","new","first","last","two","three","never",
    "still","back","give","find","try","let","use","way","well","ok","okay",
    "hi","hey","thanks","thank","help","please","lol","im","ive","id","its",
    "doesnt","dont","cant","wont","didnt","thats","its","heres","youre",
    "theyre","were","whats","ive","im","its","theyve",
}

# Domain-generic words — ubiquitous across ALL topics, carry no signal
DOMAIN_STOPWORDS = {
    "pokemon","card","cards","tcg","ptcg","set","sets","pack","packs",
    "booster","box","etb","collection","game","games","play","playing",
    "pull","pulled","pulls","opening","opened","open","bought","buy",
    "sell","selling","sold","trade","trading","traded","post","reddit",
    "sub","subreddit","anyone","people","lot","time","thing","things",
    "good","great","bad","nice","pretty","just","really","actually",
    "already","probably","maybe","definitely","basically","right","left",
    "getting","got","wanted","wanted","need","needed","trying","tried",
    "looking","found","found","put","put","come","came","came","take",
    "taken","took","made","make","making","used","using","day","week",
    "month","year","years","ago","long","little","bit","lot","way",
    "new","old","big","small","local","online","store","shop","lgs",
    "english","japanese","japanese","jp","en","us","uk","ca",
}

def tokenize(text):
    text = (text or '').lower()
    text = re.sub(r'http\S+|www\.\S+', ' ', text)
    text = re.sub(r'[^a-z\s]', ' ', text)
    tokens = text.split()
    return [t for t in tokens
            if len(t) > 2
            and t not in ENGLISH_STOPWORDS
            and t not in DOMAIN_STOPWORDS]


# ── Topic word groups ─────────────────────────────────────────────────────────
# Narrow, unambiguous vocabulary per topic
TOPIC_WORDS = {
    "Grading":           {"psa","bgs","cgc","grading","graded","grade","slab","slabs",
                          "submission","submit","pop","beckett","cgc"},
    "Reseller/Scalper":  {"scalper","scalpers","scalping","flipper","flippers",
                          "reseller","resellers","reselling","flip","flipping",
                          "markup","overpriced","retail"},
    "Card Value":        {"worth","value","price","prices","priced","pricing",
                          "tcgplayer","ebay","market","tcg","tcgp"},
    "Authenticity":      {"fake","fakes","fake","counterfeit","misprint","misprints",
                          "proxy","proxies","authentic","genuine","real"},
    "Platform/Mktpl":    {"ebay","tcgplayer","mercari","facebook","marketplace",
                          "shipping","ship","shipped","seller","buyer","listing"},
    "Gameplay/Deck":     {"deck","decks","deckbuilding","meta","competitive",
                          "tournament","standard","expanded","rotation","ban",
                          "strategy","synergy","consistency"},
}

# ── Load exchange post IDs by year ────────────────────────────────────────────
print("Loading exchange post IDs from activity CSV...")
exchange_ids = defaultdict(set)
with open(ACTIVITY_CSV, encoding='utf-8') as f:
    for row in csv.DictReader(f):
        if row['classifier_activity'] == 'exchange':
            exchange_ids[row['year']].add(row['post_id'])

years = sorted(exchange_ids.keys())
print(f"  {sum(len(v) for v in exchange_ids.values()):,} exchange posts across {len(years)} years")

# ── Tokenize per year — query DB year by year ─────────────────────────────────
print("Tokenizing by year (querying DB directly)...")
conn = sqlite3.connect(DB_PATH)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

tokens_by_year = {}
for yr in years:
    ids = list(exchange_ids[yr])
    yr_tokens = []
    # fetch in chunks of 500
    for i in range(0, len(ids), 500):
        chunk = ids[i:i+500]
        ph = ','.join('?'*len(chunk))
        for table in ('posts', 'posts_extended'):
            cur.execute(f"SELECT title, selftext FROM {table} WHERE id IN ({ph})", chunk)
            for r in cur.fetchall():
                yr_tokens.extend(tokenize((r['title'] or '') + ' ' + (r['selftext'] or '')))
    tokens_by_year[yr] = yr_tokens
    print(f"  {yr}: {len(yr_tokens):,} tokens")

conn.close()

all_tokens = [t for toks in tokens_by_year.values() for t in toks]

# ── Top 50 overall ────────────────────────────────────────────────────────────
print("\n=== TOP 50 WORDS (all years, exchange posts) ===")
top50 = Counter(all_tokens).most_common(50)
for rank, (word, count) in enumerate(top50, 1):
    print(f"  {rank:2d}. {word:<20} {count:,}")

with open(f"{OUT}word_freq_top50.csv", 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['rank','word','count'])
    for rank, (word, count) in enumerate(top50, 1):
        w.writerow([rank, word, count])

# ── Year-over-year topic word frequency ──────────────────────────────────────
print("\n=== TOPIC WORD FREQUENCY BY YEAR (per 10,000 tokens) ===")
print(f"{'Topic':<20} " + " ".join(f"{yr:>6}" for yr in years))

trend_rows = []
topic_trends = {}
for topic, words in TOPIC_WORDS.items():
    row = [topic]
    freqs = []
    for yr in years:
        toks = tokens_by_year[yr]
        total = len(toks)
        count = sum(1 for t in toks if t in words)
        freq = (count / total * 10000) if total else 0
        row.append(f"{freq:.1f}")
        freqs.append(freq)
        trend_rows.append({'year': yr, 'topic': topic, 'freq_per_10k': round(freq, 2),
                           'count': count, 'total_tokens': total})
    topic_trends[topic] = freqs
    print(f"  {topic:<20} " + " ".join(f"{v:>6}" for v in row[1:]))

with open(f"{OUT}word_freq_trends.csv", 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['year','topic','freq_per_10k','count','total_tokens'])
    w.writeheader()
    w.writerows(trend_rows)

# ── Charts ────────────────────────────────────────────────────────────────────
COLORS = {
    "Grading":          "#C0392B",
    "Reseller/Scalper": "#E67E22",
    "Card Value":       "#8E44AD",
    "Authenticity":     "#2980B9",
    "Platform/Mktpl":   "#27AE60",
    "Gameplay/Deck":    "#F39C12",
}

# Top 50 bar chart
fig, ax = plt.subplots(figsize=(14, 7))
words_top, counts_top = zip(*top50)
ax.barh(range(len(words_top)), counts_top, color='#2C3E50', alpha=0.8)
ax.set_yticks(range(len(words_top)))
ax.set_yticklabels(words_top, fontsize=9)
ax.invert_yaxis()
ax.set_xlabel("Total occurrences (exchange posts, all years)")
ax.set_title("Top 50 words — r/PokemonTCG exchange posts\n(after removing stopwords + domain-generic words)", fontsize=12)
ax.xaxis.set_major_formatter(mtick.FuncFormatter(lambda x, _: f'{int(x):,}'))
plt.tight_layout()
plt.savefig(f"{OUT}word_freq_top50.png", dpi=150)
plt.close()
print(f"\nSaved: word_freq_top50.png")

# Trend lines (per 10k tokens)
year_ints = [int(y) for y in years]
fig, axes = plt.subplots(2, 3, figsize=(15, 8), sharey=False)
axes = axes.flatten()

for ax, (topic, freqs) in zip(axes, topic_trends.items()):
    color = COLORS.get(topic, '#333')
    ax.plot(year_ints, freqs, marker='o', color=color, linewidth=2, markersize=5)
    ax.fill_between(year_ints, freqs, alpha=0.1, color=color)
    ax.set_title(topic, fontsize=12, fontweight='bold', color=color)
    ax.set_xticks(year_ints)
    ax.set_xticklabels([str(y)[2:] for y in year_ints], fontsize=8)
    ax.set_ylabel("Freq per 10k tokens", fontsize=8)
    ax.grid(axis='y', alpha=0.3)
    # annotate first and last
    ax.annotate(f"{freqs[0]:.1f}", (year_ints[0], freqs[0]),
                textcoords="offset points", xytext=(4, 4), fontsize=8, color=color)
    ax.annotate(f"{freqs[-1]:.1f}", (year_ints[-1], freqs[-1]),
                textcoords="offset points", xytext=(4, 4), fontsize=8, color=color)

fig.suptitle("Topic word frequency over time — r/PokemonTCG exchange posts\n(per 10,000 tokens, stopwords + domain words removed)",
             fontsize=12)
plt.tight_layout()
plt.savefig(f"{OUT}word_freq_trends.png", dpi=150)
plt.close()
print(f"Saved: word_freq_trends.png")
print(f"\nSaved CSVs: word_freq_top50.csv, word_freq_trends.csv")
print("\nDone.")
