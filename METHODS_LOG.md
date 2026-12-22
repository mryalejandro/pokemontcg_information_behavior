# Methods Log — Pokémon TCG Thesis
# Every decision, script run, parameter choice, and result recorded here.
# Use this to write your methods chapter — it's your audit trail.

---

## STATUS SUMMARY (as of Nov 5, 2026)

### FINAL — in thesis, done, keep
| Step | Method | Status |
|---|---|---|
| Step 1 | Data collection (Arctic Shift API) | DONE — final |
| Step 2 | Cleaning (non-destructive flagging) | DONE — final |
| Step 3 | Flair classification (community labels as ground truth) | DONE — final, primary categorisation |
| Step 10 | Yearly BERTopic (all text posts, 2020–2026) | DONE — final, financialization arc |
| Step 12 | Word frequency by flair | DONE — final, vocabulary evidence |
| Step 13 | Flair classifier (TF-IDF+LogReg for no-flair posts) | DONE — final, extends corpus coverage |
| Step 14 | Yearly BERTopic on Discussion posts only | DONE — final, deliberative discourse arc |
| Step 15 | Discourse shift (finance vs hobby %) | DONE — preliminary, word lists need grounding (see note) |

### PENDING — still needs to be done
| Step | Method | What to do |
|---|---|---|
| Step 16 | Manual topic labeling (39 BERTopic topics) | Mary labels each topic as finance/hobby/neutral — MOST DEFENSIBLE discourse shift method |
| Step 17 | Sentiment analysis (twitter-roberta) | Run on Discussion + Help/Question — do finance posts skew more negative over time? |
| — | Second coder + Cohen's Kappa | Hand-code ~200 Discussion posts, get second coder, compute Kappa |
| — | Visualisations | Flair distribution over time, discourse shift plot, BERTopic proportion chart |
| — | Literature grounding | Ground financialization arc in hobby commodification literature |

### NOT USED / ABANDONED
| Method | Why abandoned |
|---|---|
| LDA | Tried and rejected — bag-of-words, short text problem, jumbled topics. Kept in DB as reference only. |
| BERTopic on image posts (assign_image_topics.py) | Completed (68.7% assigned) but supplementary only — image posts have no body text, topics inferred from comments which is methodologically weaker |
| k40 BERTopic v1/v2/v3 topic reduction (reduce_topics_ro.py) | Exploratory — superseded by flair as primary categorisation. Can cite as supplementary evidence but not primary method. |
| discourse_shift.py word lists | Preliminary only — word lists researcher-defined with no literature grounding. REPLACE with BERTopic topic counts (Step 16) or ground in prior literature before including in thesis. |

### NOTE ON BERTopic ROLE
BERTopic is NOT your primary method — flair is. BERTopic is supplementary evidence for the financialization arc. The yearly BERTopic results (Steps 10, 14, 14b) provide qualitative illustration of discourse shift, not the quantitative measure. The quantitative measure will come from Step 16 (topic labeling → category counts per year).

---

## LOGICAL CHAIN — How the methods link to one another

### Track 1: Building a complete, categorized corpus
```
Data collection (654k posts, 3.5M comments)
        ↓ output: raw SQLite database
Cleaning → non-destructive flagging removes noise
        ↓ output: is_clean flag — trustworthy corpus
Flair labels (280k posts) → community-applied ground truth
        ↓ output: link_flair_text on 46% of posts
Flair classifier (TF-IDF + LogReg) → predicts labels for remaining 54%
        ↓ output: post_type_labels table — EVERY post now labelled
```
**Why this matters:** Without the classifier, 327k posts have no category. Any analysis by flair would be systematically biased toward earlier years (flaired posts more common early on). The classifier output is the foundation every subsequent analysis filters on.

### Track 2: Understanding what people talk about
```
BERTopic embeddings (131k text posts)
        ↓ output: bertopic_embeddings.npy — semantic vector per post
Topic modeling → 39 topics = vocabulary clusters in this community
        ↓ output: posts_bertopic_text_ro_reduced_v2 table
Yearly BERTopic (all text posts) → how clusters shift 2020→2026
        ↓ output: bertopic_by_year_all_v3.csv
        ↓ ← FILTERED BY post_type_labels (Track 1 output)
Yearly BERTopic on Discussion only → deliberative discourse arc
        ↓ output: bertopic_by_year_discussion_v3.csv
Yearly BERTopic on Help/Question only → information seeking arc
        ↓ output: bertopic_by_year_help_question_v3.csv (PENDING)
        ↓
Manual topic labeling → assigns finance/hobby/neutral to each topic
        ↓ output: labelled topic CSV
Count posts per category per year → quantitative discourse shift
        ↓ output: discourse shift chart (THE answer to RQ2/RQ3)
```
**Why Discussion AND Help/Question:** They represent the two core information behaviour modes. Discussion = information sharing and sensemaking (what people think). Help/Question = information seeking (what people don't know). Comparing their financialization arcs directly answers RQ3 — do different information behaviour types financialize differently?

### Track 3: Supporting vocabulary evidence
```
post_type_labels (Track 1) + raw posts
        ↓
Word frequency by flair → characteristic vocabulary per category
        ↓ output: word_freq_flair_year.csv
Discourse shift (finance vs hobby %) → vocabulary proportions over time
        ↓ output: discourse_shift_*.csv
```
**Why this matters:** Triangulation. If BERTopic (Track 2) says grading discourse grew after 2021, word frequency independently shows "PSA", "grade", "CGC" rising in the counts. Two methods pointing to the same finding is stronger than one.

### Track 4: Emotional dimension (PENDING)
```
post_type_labels (Track 1) + topic labels (Track 2)
        ↓
Sentiment analysis (twitter-roberta) on Discussion + H/Q posts
        ↓ output: sentiment score per post
Aggregate by flair + topic category + year
        ↓ output: are finance-topic posts more negative over time?
```
**Why this matters:** Vocabulary shift tells you *what* changed. Sentiment tells you *how people felt about it*. The community frustration visible in scalper BERTopic topics (2025) would show up as increasing negativity in Discussion posts — that's the emotional arc of financialization.

---

## HOW METHODS ANSWER EACH RQ

| RQ | What answers it | Key outputs |
|---|---|---|
| **RQ1:** What types of information behaviour exist and how are they distributed? | Flair distribution (Track 1) + classifier extending no-flair posts | post_type_labels counts by year; flair % over time |
| **RQ2:** How did community discourse shift 2020–2026? Is there financialization? | Yearly BERTopic all posts (Track 2) + topic labeling + discourse shift | bertopic_by_year_all_v3.csv → labelled topic counts per year |
| **RQ3:** Do Discussion and Help/Question show different financialization patterns? | Yearly BERTopic filtered to Discussion + H/Q separately (Track 2 × Track 1) | bertopic_by_year_discussion_v3.csv vs bertopic_by_year_help_question_v3.csv |

**The critical dependency:** RQ3 only exists because Track 1 and Track 2 intersect. Without the classifier you cannot filter BERTopic to Discussion/H/Q posts with confidence. Without BERTopic you cannot see what those posts are actually about. The methods are not parallel — they build a pyramid, with the labelled corpus at the base.

---

## NEXT STEPS (in order of priority)

1. **Run yearly BERTopic on Help/Question** (immediate — 10 min)
   ```bash
   python3 bertopic_by_year.py --db thesis_pokemon.db --flair "Help/Question"
   ```
   Output: `bertopic_by_year_help_question_v3.csv` — needed for RQ3

2. **Manual topic labeling** (Mary's job — most urgent for defence)
   Open `bertopic_topics_ro_reduced_k40_v2.csv` + `bertopic_topics_ro_reduced_examples_k40_v2.csv`
   Label each of 39 topics: finance / hobby / neutral
   Then do same for Discussion and H/Q yearly topics
   This is what makes the discourse shift quantitative and defensible

3. **Second coder + Cohen's Kappa**
   Hand-code ~200 Discussion posts as finance/hobby/neutral together
   Compute Kappa → goes in methods section 3.6.2

4. **Sentiment analysis**
   Build `run_sentiment.py` using cardiffnlp/twitter-roberta
   Run on Discussion + H/Q posts only (not full corpus — too slow)
   Answers: do finance-topic posts get more negative over time?

5. **Visualisations**
   - Flair distribution over time (stacked bar)
   - Finance/hobby topic proportion per year (Discussion vs H/Q side by side)
   - Sentiment by topic category per year

6. **Literature grounding**
   Ground financialization arc in prior work — hobby commodification, Warde (2005) on consumption practices, Stebbins on serious leisure, prior work on online fan/collector communities

---

## Step 0: Database Inspection
**Date:** Oct 2026
**Script:** `load_and_inspect.py`
**Result:**
- SQLite database: `thesis_pokemon.db`
- ~600k posts, ~3.5M comments, 6 years (2020–2026), one subreddit: r/PokemonTCG
- Comments link to posts via `link_id` field — verified working
- Posts have: id, title, selftext, author_fullname, created_utc, link_flair_text, score, num_comments, is_self
- Comments have: id, body, author_fullname, created_utc, score, link_id (→ parent post)

---

## Step 1: Cleaning
**Date:** Oct 2026
**Script:** `clean.py --db thesis_pokemon.db`
**What it does:**
- Flags bots (AutoModerator + known bot accounts) → `is_bot = 1`
- Flags deleted/removed content → `is_deleted_content = 1`
- Flags megathreads → `is_megathread = 1`
- Flags empty posts → `is_empty_body = 1`
- Sets `is_clean = 1` for posts/comments that pass all filters
- NON-DESTRUCTIVE: original rows never deleted, only flags added
**Result:** is_clean posts ready for analysis. Usernames kept as `author_fullname` (anonymized hash, not real username).

---

## Step 2: Preprocessing for Topic Modeling
**Date:** Oct 2026
**Script:** `preprocess_bertopic.py --db thesis_pokemon.db`
**Decision:** Filter to `is_self = 1` (text posts only) for topic modeling.
**Why:** 79.7% of posts are image/link posts with almost no text. BERTopic needs text to discover topics. Image posts are handled separately in Step 4.
**Preprocessing steps:** lowercase, remove URLs, remove Reddit mentions (r/... u/...), remove non-ASCII, collapse whitespace. No lemmatization, no stopword removal (BERTopic uses embeddings — heavy preprocessing hurts quality).
**Result:** 131,944 posts inserted into `posts_bertopic_text` table. 1,012 skipped (<5 tokens).

---

## Step 3: BERTopic — Embedding
**Date:** Oct 2026
**Script:** `run_bertopic.py --db thesis_pokemon.db`
**Model:** `all-MiniLM-L6-v2` (sentence-transformers) — 384-dimensional embeddings
**Why this model:** Fast, widely used for short text, good semantic capture for informal language.
**Output:** `bertopic_embeddings.npy` (131,944 × 384 matrix), `bertopic_embeddings_index.npy` (post_id order)
**Note:** Embeddings are deterministic — same text always produces same vector. Cached for all subsequent runs.

---

## Step 4: BERTopic — Topic Modeling (mcs=50, first run)
**Date:** Oct 2026
**Script:** `run_bertopic.py --db thesis_pokemon.db --min-cluster-size 50`
**Pipeline:** UMAP (384D → 5D, random_state not set) → HDBSCAN (min_cluster_size=50) → c-TF-IDF
**Result:** 1,132 topics, 47.5% noise (posts assigned topic=-1)
**Problem:** Too many topics, too much noise. Not usable.
**Decision:** Re-run with lower min_cluster_size.

---

## Step 5: BERTopic — Topic Modeling (mcs=20, main run)
**Date:** Oct 2026
**Script:** `run_bertopic.py --db thesis_pokemon.db --min-cluster-size 20`
**Result:** 715 topics, 51.7% noise
**Problem:** Noise rate still too high. Half the corpus has no topic assigned.
**Root cause:** Short Reddit posts don't form dense enough clusters for HDBSCAN. Image posts (no body text) are especially problematic.
**Decision:** Use `reduce_outliers()` to reassign noise posts.
**Model saved to:** `bertopic_model_mcs20/`

---

## Step 6: BERTopic — Why LDA Was Tried and Rejected
**Date:** Oct/Nov 2026
**Scripts:** `run_lda.py --mode explore`, `run_lda.py --mode final --k 20/25/30/35`

**Why LDA was tried:**
- BERTopic's 51.7% noise rate meant half the corpus had no topic. LDA assigns every document to a topic — no noise.
- LDA is fully reproducible (no UMAP randomness).

**Why LDA was rejected:**
1. **Bag-of-words:** LDA only counts word co-occurrence, ignoring meaning. "Sick pull" and "pack opening" point to the same concept but share no words — LDA misses this.
2. **Short text problem:** LDA needs long documents for reliable co-occurrence. Reddit posts average ~15-20 words. Not enough signal.
3. **Jumbled topics:** Top words like `buy best looking start collecting guys advice place singles hey` are co-occurring words but don't point to a single coherent concept. Hard to label meaningfully.
4. **Coherence scores:** Best coherence c_v = 0.6081 (K=30) — borderline acceptable for short informal text, but topic interpretability was poor in practice.

**Conclusion:** BERTopic topics were more interpretable to a human reader, which matters more for thesis validity than coherence scores alone. LDA results kept as backup in `posts_lda` table and `lda_topics_k*.csv` files.

---

## Step 7: BERTopic — Outlier Reduction
**Date:** Oct 2026
**Script:** `reduce_outliers_bertopic.py --db thesis_pokemon.db --threshold 0.0`
**Method:** `strategy="embeddings"` — each noise post's embedding vector compared to topic centroids via cosine similarity; assigned to nearest topic.
**Why threshold=0.0:** Assigns all noise posts. No posts left unassigned.
**Result:**
- Noise before: 68,206 (51.7%)
- Noise after: 0 (0.0%)
- Posts reassigned: 68,206
- Table: `posts_bertopic_text_ro` (ro = reduced outliers)
- Original `posts_bertopic_text` untouched
**Note:** `was_noise` column in `posts_bertopic_text_ro` flags reassigned posts (1 = was noise, 0 = original assignment). This allows sensitivity analysis — results can be reported with and without reassigned posts.

---

## Step 8: Image Post Topic Assignment
**Date:** Nov 3-4, 2026
**Script:** `assign_image_topics.py`
**Method:** For each image post (is_self=0), take top 5 comments by score, concatenate into one text, feed into saved BERTopic model via `model.transform()` → assigns topic.
**Why top 5 comments:** Comments discuss what the image shows. A Pulls post with comments "PSA worthy!", "sick holo", "what set?" → model correctly assigns a collecting/grading topic.
**Performance fix:** Original script did 521k individual DB queries (one per post) using REPLACE() in WHERE clause — prevented index use, ran for 6+ hours without completing. Rewrote to do ONE bulk scan of comments table, build in-memory dict {post_id: [top 5 bodies]}, then iterate. Completed in ~2 hours.
**Result:**
- Total image posts: 521,392
- Assigned topics: 358,051 (68.7%)
- No usable comments: 163,341 (31.3%) → topic_id = NULL
  - Of unassigned: 80,026 (52%) had neither comments nor flair — no signal at all
  - 73,653 (48%) had flair but no comments — partial signal only
**Output:** `posts_image_topics` table (post_id, topic_id, n_comments_used, created_utc, link_flair_text)
**Limitation to note in thesis:** Topics for image posts are inferred from comments, not the post itself. Posts with no comments cannot be assigned a topic.

---

## Step 9: Topic Reduction
**Date:** Nov 3, 2026
**Script:** `reduce_topics_ro.py`
**Method:** BERTopic hierarchical topic merging — merges most similar topics first until target N is reached. Similarity measured by c-TF-IDF topic vectors.
**Coherence sweep results (nr_topics → actual → c_v coherence):**
- 20 → 19 → 0.4505
- 25 → 24 → 0.4395
- 30 → 29 → 0.4429
- 35 → 34 → 0.4441
- 40 → 39 → 0.4512 ← selected (highest coherence)

**Note on coherence scores:** C_v scores of 0.44–0.45 are below typical thresholds for long-document corpora. This is expected for short social media text where sparse word co-occurrence limits coherence metrics. Topic quality was assessed primarily through manual inspection of top words and representative post titles.

**V1 run (k40):** Initial output dominated by "buy/booster/box/deck" across nearly all 39 topics — these terms appear in almost every TCG post regardless of actual subject matter, masking subtopic variation.

**V2 run (k40_v2):** Re-ran with "buy", "booster", "box", "deck" added to domain stopword list to suppress transactional surface terms and surface underlying discussion content. This is the primary representation used for topic labeling and analysis.

**Decision rationale:** The dominance of transactional terms in V1 is itself a substantive finding — it reflects the community's heavy purchase-orientation. However V2 representations are needed for human-readable topic labels and for distinguishing subtopics within the transactional majority.

**Output:**
- `bertopic_topics_ro_reduced_k40_v2.csv` — 39 topics with suppressed transactional stopwords
- `bertopic_topics_ro_reduced_examples_k40_v2.csv` — 5 example post titles per topic
- `posts_bertopic_text_ro_reduced_v2` — DB table, 131,944 rows
- `bertopic_model_mcs20_reduced_k40_v2/` — saved model

---

## Step 10: BERTopic Yearly Analysis
**Date:** Nov 4, 2026
**Script:** `bertopic_by_year.py`
**Method:** Trained a separate BERTopic model per year (2020-2026) using cached embeddings. Each year filtered from `posts_bertopic_text_ro`. Fixed random_state=42 in UMAP for reproducibility. Reduced to 15 topics per year for comparability. Three stopword versions run:
- v1: English stopwords only (card/pokemon included) → `bertopic_by_year_all.csv`
- v2: + card, cards, pokemon suppressed → `bertopic_by_year_all_v2.csv`
- v3: + contraction fragments (im, dont, just, like, etc.) suppressed → `bertopic_by_year_all_v3.csv` ← primary

**Posts per year (text posts only):**
- 2020: 11,249 | 2021: 14,756 | 2022: 13,736 | 2023: 18,157 | 2024: 24,308 | 2025: 41,481 | 2026: 8,257

**Key finding — financialization arc:**
- Scalpers: appear 2020 (7.6%), spike 2021 (14.9%), never drop below 12% through 2026
- PSA/grading: absent 2020, born 2021 (3.2%), explode 2022 (17.1%), permanent thereafter
- Prices explicitly named: only appears as a topic in 2026 (`price_tcgplayer_prices_gamestop`)
- T0 catch-all grows: 39.5% (2020) → 67.1% (2026) — community discourse becoming less diverse

**Limitation:** Text posts only (131,944 / 20% of corpus). Image posts not included in yearly topic analysis.
**Output:** `bertopic_by_year_all_v3.csv` — columns: year, topic_id, count, top_words

---

## Step 11: Flair Volume Analysis
**Date:** Nov 4, 2026
**Method:** SQL query on `posts` table grouping by year + flair_group (Pulls / Help/Question / Discussion / Competitive / Collection / Giveaways / Other / No Flair)
**Coverage:** All 521,392 image posts (is_self=0, is_clean=1)

**Key finding — Help/Question explosion:**
- Help/Question: 3,007 (2020) → 19,101 (2025) — 6x growth
- Discussion: 1,437 (2020) → 10,409 (2025) — 7x growth
- Pulls: stable at ~25-30% of flaired posts across all years
- Competitive: never breaks 1% of image posts in any year
- No Flair: largest and fastest-growing category (20,303 in 2020 → 73,602 in 2025)

---

## Step 12: Word Frequency by Flair
**Date:** Nov 4, 2026
**Script:** `word_freq_by_flair.py`
**Method:** Tokenize post titles + selftext (text posts), titles only (image posts). Remove English stopwords + domain stopwords + contraction fragments. Count top 30 words per flair group.

**Key finding — vocabulary contrast:**
- Pulls: `pulled, opened, today, luck, finally, happy` — celebratory, past tense, emotional
- Help/Question: `buy, should, worth, looking, find, wondering` — uncertain, future-tense, financial
- Competitive: `deck, energy, play, turn, damage, ball` — completely distinct vocabulary, different subgroup
- Collection: `complete, completed, master, japanese, full` — serious completionists, tiny group (322 posts)

**Help/Question word shift by year:**
- 2020-2021: `worth, fake, real` dominate — "is this card real/worth anything?"
- 2024-2025: `grade, psa, grading` move up — anxiety shifts from authenticity to grading value
- Mirrors financialization arc found in yearly BERTopic

**Output files:**
- `word_freq_flair_lifetime.csv` — top 30 words per flair, all posts, all years
- `word_freq_flair_year.csv` — top 30 words per flair per year, all posts
- `image_flair_frequency_year.csv` — top 30 words per flair per year, image posts only (titles)

---

## Step 13: Flair-Based Post Classification (Classifier for No-Flair Posts)
**Date:** Nov 5, 2026
**Script:** `classify_post_type.py --db thesis_pokemon.db`
**Method:** TF-IDF (ngram 1-2, max 50k features, sublinear_tf) + Logistic Regression (class_weight='balanced', C=1.0). Trained on flaired posts as ground truth. Stratified 80/20 split ensures proportional class representation in train/test despite severe class imbalance.
**Labels:** Pulls, Help/Question, Discussion, Giveaways, Competitive, Collection — actual community flair names, not imposed categories.
**Why these labels:** Community-applied flairs are ground truth. Mapping to external frameworks (e.g. Hektor) would impose researcher categorization on community-defined discourse. Flair names are used as-is.
**Performance (test set n=56,118):**
- Pulls: F1=0.87 | Help/Question: F1=0.81 | Giveaways: F1=0.75
- Discussion: F1=0.56 | Competitive: F1=0.24 | Collection: F1=0.09
- Overall accuracy: 77.4%
**Why Discussion/Competitive/Collection score lower:** These are semantically overlapping categories. Competitive is a topic-specific subset of Help/Question (strategy questions). Collection is a topic-specific subset of Discussion/Pulls (sharing content). The classifier cannot distinguish them from the broader category because the speech act is the same — only the subject matter differs. Treated as indicative only in analysis.
**Why no-flair posts matter:** ~50% of posts have no flair. Excluding them would bias the corpus toward earlier years (flaired posts more common early on). Classifier extends coverage while being transparent about confidence.
**Output:**
- `classifier_test_results.csv` — test set predictions + actuals
- `classifier_noflair_predictions.csv` — 327,017 no-flair predictions with confidence scores
- `classifier_tfidf_logreg.joblib` — saved model (vectorizer + clf + labels)
- DB table `post_type_labels` — all posts (flaired + predicted) with label, source, confidence

---

## Step 14: Yearly BERTopic on Discussion Posts
**Date:** Nov 5, 2026
**Script:** `bertopic_by_year.py --db thesis_pokemon.db --flair Discussion`
**Method:** Same as Step 10 (yearly BERTopic) but filtered to Discussion-labelled posts only (flaired + predicted). Join on `post_type_labels.label = 'Discussion'`.
**Why Discussion specifically:** Discussion is the community's deliberative space — where opinions form, concerns are expressed, norms are debated. It is the purest signal of collective information behavior and community sensemaking. Pulls vocabulary (hit, pulled, pack) would dominate and drown out the deliberative signal in a full-corpus analysis.
**Theoretical justification:** In information behavior terms, Discussion maps to information sharing and community sensemaking (Dervin's sense-making theory; Chatman's small world theory). Help/Question maps to information seeking. Focusing on Discussion isolates the community's interpretive and evaluative discourse.
**Posts per year (Discussion only):**
- 2020: ~1,900 | 2021: ~5,100 | 2022: ~3,900 | 2023: ~5,200 | 2024: ~11,000 | 2025: ~26,000 | 2026: ~5,000
**Key finding — financialization arc in Discussion:**
- 2020: set-focused (Hidden Fates, Champions Path), scalpers emerging, binder/collection discourse
- 2021: boom collapse — almost everything absorbed into one giant catch-all topic
- 2022-23: art/quality debates, grading, specific set releases (Van Gogh, Obsidian Flames)
- 2025: scalpers dominate (2,693 posts in top topic), Prismatic Evolutions frenzy, vending machines
- 2026: scalpers + Pokemon Center queue/access problems as dominant community concern
**Output:** `bertopic_by_year_discussion_v3.csv`

---

## Step 15: Discourse Shift Analysis (Finance vs Hobby Vocabulary)
**Date:** Nov 5, 2026
**Script:** `discourse_shift.py --db thesis_pokemon.db --flair [Discussion|Pulls|Help/Question]`
**Method:** For each year, counts raw frequency of predefined finance and hobby word sets within all tokens for that flair. Reports count, % of total tokens, and finance/hobby ratio.
**Word sets:**
- Finance: scalper/scalpers/scalping, grading/graded/grade, PSA/CGC/BGS, price/prices, invest/investing/investment, resell/reseller, profit, value, speculation, market, flip/flipping
- Hobby: binder/binders, collection/collecting/collector, art/artwork/illustration, favorite/favourite, sleeve/sleeves, display, nostalgia/nostalgic/childhood, fun/enjoy/enjoyment, love/loved, beautiful/gorgeous, trade/trading
**IMPORTANT LIMITATION:** Word lists are researcher-defined and must be justified or replaced. Options for defence:
  1. Ground in prior literature — find paper with validated finance/hobby word sets for online communities
  2. Derive from data — hand-code sample of Discussion posts as finance/hobby, extract characteristic words
  3. Replace with BERTopic topic counts — label Discussion topics as finance/hobby/neutral, count posts per category per year (most defensible — categories emerge from data not researcher)
**Results across flairs:**
- Discussion finance/hobby ratio: 0.70 (2020) → peaks 0.90 (2025) — clearest arc
- Pulls: ratio never exceeds 0.26 — finance vocabulary barely present, as expected
- Help/Question: already finance-leaning in 2020 (ratio=1.05, people asking about card values/authenticity), dips during boom, creeps back
**Output:**
- `discourse_shift_discussion.csv`, `discourse_shift_pulls.csv`, `discourse_shift_help_question.csv`
- `discourse_shift_words_*.csv` — per-word breakdown

---

## Step 16: Topic Labeling (PENDING — Mary's job)
**Date:** Nov 2026
**What to do:** Open `bertopic_topics_ro_reduced_k40_v2.csv` + `bertopic_topics_ro_reduced_examples_k40_v2.csv`. For each of 39 topics:
1. Read top words (use as hint only — often misleading)
2. Read 5 example post titles (these are what actually matter)
3. Write a plain English label (e.g. "PSA grading questions")
4. Assign category: finance / hobby / neutral
**Why this is defensible:** Categories emerge from the data (BERTopic clustering), researcher only labels them — transparent, auditable, can get Cohen's Kappa with second coder on ~20% of labels.
**Output:** Filled-in CSV → used to count posts per category per year → discourse shift plot

---

## Step 17: Sentiment Analysis (PENDING)
**Date:** Nov 2026
**Script:** `run_sentiment.py` (to be built)
**Model:** `cardiffnlp/twitter-roberta-base-sentiment-latest` — 3-class: positive / neutral / negative
**Why this model:** Trained on Twitter/social media text — handles informal language, slang, abbreviations better than general models.
**Priority target:** Discussion + Help/Question posts about finance-related topics — do posts about scalpers/grading express more negative sentiment over time?
**IMPORTANT:** Run on a sample first (10k posts, 50k comments) to check runtime before committing to full 654k posts + 3.5M comments job.
**Output:** sentiment scores per post and comment. Aggregate by flair category, topic label, and year.

---

## Decisions log (key choices and why)

| Decision | Choice | Why |
|---|---|---|
| Topic model | BERTopic (not LDA) | More interpretable topics for short Reddit text; embedding-based |
| Noise handling | reduce_outliers (embeddings strategy) | Assigns all posts without re-training; preserves original assignments |
| Image posts | Comments-based assignment | Only text signal available for image posts |
| Sentiment model | cardiffnlp/twitter-roberta | Trained on social media; handles slang |
| Post type method | Flair primary + rule-based supplement | Flair is community-applied and highly reliable; rules cover unflaired posts |
| Topic count | k=40 (actual 39) | Highest coherence (0.4512) in sweep; manual inspection confirmed distinct topics |
| BERTopic role | Exploratory/supplementary | Post length limits topic quality; flair provides cleaner primary categorization |
| Primary categorization | Flair groups | Community-applied, clean, maps directly to Hektor's asking/showing framework |
| Yearly analysis | Separate model per year | Allows vocabulary shift detection; fixed random_state=42 for reproducibility |
| Stopwords | English + domain + fragments | Suppress ubiquitous TCG terms to surface meaningful subtopic vocabulary |

---

## What exists where — file inventory

### DB Tables
| Table | Contents | Rows |
|---|---|---|
| `posts` | All posts, master table | ~654k clean |
| `comments` | All comments | ~3.5M |
| `posts_bertopic_text` | Text posts preprocessed for BERTopic | 131,944 |
| `posts_bertopic_text_ro` | Text posts with topic assignments (outlier-reduced) | 131,944 |
| `posts_bertopic_text_ro_reduced` | Text posts with 39 reduced topics (v1) | 131,944 |
| `posts_bertopic_text_ro_reduced_v2` | Same with buy/booster/box/deck suppressed | 131,944 |
| `posts_bertopic_text_ro_reduced_v3` | Same with collecting/collection also suppressed | 131,944 |
| `posts_image_topics` | Image post topic assignments via comments | 511,730 |
| `posts_lda` | LDA topic assignments (rejected method, kept for reference) | — |

### Key CSV Files
| File | Contents |
|---|---|
| `bertopic_topics_ro_reduced_k40_v2.csv` | 39 reduced topics, top words (primary labeling sheet) |
| `bertopic_topics_ro_reduced_examples_k40_v2.csv` | 5 example post titles per topic |
| `bertopic_by_year_all_v3.csv` | Topics per year 2020-2026, cleaned stopwords |
| `word_freq_flair_lifetime.csv` | Top 30 words per flair, lifetime, all posts |
| `word_freq_flair_year.csv` | Top 30 words per flair per year, all posts |
| `image_flair_frequency_year.csv` | Top 30 words per flair per year, image posts only |
| `lda_topics_k20/25/30/35.csv` | LDA topics at various K (rejected method) |
| `bertopic_by_year_discussion_v3.csv` | Discussion-only yearly BERTopic topics 2020-2026 |
| `discourse_shift_discussion.csv` | Finance vs hobby vocabulary % in Discussion by year |
| `discourse_shift_pulls.csv` | Finance vs hobby vocabulary % in Pulls by year |
| `discourse_shift_help_question.csv` | Finance vs hobby vocabulary % in Help/Question by year |
| `discourse_shift_words_*.csv` | Per-word breakdowns for each flair |
| `classifier_test_results.csv` | Classifier test set predictions vs actuals |
| `classifier_noflair_predictions.csv` | 327k no-flair post predictions with confidence |

### Saved Models
| File | Contents |
|---|---|
| `bertopic_model_mcs20/` | Original BERTopic model (715 topics) |
| `bertopic_model_mcs20_reduced_k40_v2/` | Reduced 39-topic model (primary) |
| `classifier_tfidf_logreg.joblib` | TF-IDF + LogReg flair classifier |

### DB Tables (updated)
| Table | Contents | Rows |
|---|---|---|
| `post_type_labels` | All posts with flair label (source: flair or predicted) + confidence | ~607k |
