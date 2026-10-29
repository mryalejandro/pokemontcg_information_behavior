# Methodologies — October

*Last updated: 2026-10-29*

---

## Data Cleaning

Cleaning is handled by `clean.py`, which adds flag columns to the database without deleting any rows. Every decision is recorded and reversible.

**Four steps, run once before any analysis:**

1. **Known bot accounts** — posts and comments authored by explicitly known bots (e.g. AutoModerator, BotDefense) are flagged `is_bot=1`, `is_clean=0`. Exact name match only — no inference.
2. **Deleted / removed content** — rows where `selftext` or `body` equals `[deleted]` or `[removed]`, or `author = '[deleted]'`, are flagged `is_deleted_content=1`, `is_clean=0`. Rows are kept because the timestamp and thread context are still valid signals.
3. **Megathread posts** — weekly stickied threads (Pricing, Buying/Selling, Grading, General Questions) are flagged `is_megathread=1`. Kept in the database; downstream analysis can include or exclude them.
4. **Empty comment bodies** — comments with a blank or whitespace-only `body` are flagged `is_empty_body=1`, `is_clean=0`.

**How to run:**
```bash
python clean.py --db pokemontcg.db --dry-run   # preview counts
python clean.py --db pokemontcg.db             # apply flags
```

**Status as of 2026-10-25:** `clean.py` has not yet been run. All flag columns are at schema defaults.

**Posts** (782,043 total)

| Reason flagged | Count | % |
| --- | --- | --- |
| Deleted / removed content | 178,636 | 22.8% |
| Megathread posts | 130 | 0.02% |
| Bot-authored | 611 | 0.08% |
| **Remaining clean** | **~602,666** | **~77.1%** |

**Comments** (6,557,048 total)

| Reason flagged | Count | % |
| --- | --- | --- |
| Deleted / removed body | 187,413 | 2.9% |
| Empty body | 10 | 0% |
| Bot-authored | 65,870 | 1.0% |
| Under deleted posts (orphaned) | 698,182 | 10.6% |
| **Remaining clean** | **~5,605,573** | **~85.5%** |

**Decision on orphaned comments:** comments whose parent post is deleted are excluded from analysis. Without the post text, they cannot be assigned to a topic — they are effectively orphaned. This is not a loss of usable data; deleted posts have no text to model.

All downstream analysis (topic modelling, sentiment) should filter to `is_clean = 1`.

---

## Text Content and Character Counts

SQLite `TEXT` columns have no character limit — all text is stored in full with no API truncation. Measured on the live database:

| Field | Max chars | Avg chars | Notes |
| --- | --- | --- | --- |
| `posts.title` | 307 | 51 | Always present |
| `posts.selftext` | 35,499 | 275 | NULL for image/link posts |
| `comments.body` | 9,673 | 122 | Short on average |

**Implications for topic modelling:**
- Comments average 122 characters — short enough that LDA's per-document word-count assumptions break down. This is one reason BERTopic is preferred.
- For posts, `title + selftext` should be concatenated as the input document. Many posts are image or link posts where `selftext` is NULL and the title is the only text.
- A minimum token filter (e.g. exclude documents under 5 tokens after preprocessing) is appropriate for both corpora.

---

## Topic Modelling — Posts (BERTopic)

Topic modelling is applied to posts. BERTopic is the method because it handles short and variable-length texts well, requires no pre-specified number of topics, and clusters by semantic meaning rather than word co-occurrence.

### Document construction

r/PokemonTCG is predominantly an image-sharing community: 79.7% of clean posts are image or link posts (`is_self=0`) with no body text — only a title. Running BERTopic exclusively on text posts would discard the majority of the corpus. Instead, a two-stage approach is used to assign topics to all posts while keeping the topic space clean:

**Stage 1 — Fit on text posts (topic discovery)**

BERTopic is fitted on self-text posts only (`is_self=1`, n=132,956, 20.3% of clean posts). These posts have `title + selftext` as the document and contain enough text for reliable semantic clustering. This is where the topic space is defined — what the topics *are* is determined entirely by text posts.

**Stage 2 — Assign image posts via transform() (topic assignment)**

Image posts (`is_self=0`) have no body text. To assign them to a topic, a pseudo-document is constructed from the post's comments:

```
image post document = title + top 5 comments (ranked by score)
```

This document is passed to BERTopic's `transform()` method, which assigns the post to the nearest existing topic without modifying the topic definitions. If an image post has no comments, the title alone is used; low-confidence assignments default to noise (topic -1).

Comments are used here solely as a proxy for what the image post is about — the topic space itself remains defined by text posts. This avoids circularity: topics are not shaped by the comments that will later be analysed for sentiment.

**Why top 5 comments by score:**
Top-scored comments are the most upvoted by the community and tend to be substantive (e.g. identifying a card's condition or set) rather than low-effort reactions. Five is a practical ceiling that captures the core conversation without introducing tangent replies. This is a parameter choice; sensitivity to 3 vs 10 comments could be tested as a robustness check.

**Validation using flair:**
A subset of image posts carry explicit flair labels (e.g. "Pulls", n=121,072; "Competitive", n=1,319; "Collection", n=308). After transform() assignment, these flaired posts serve as partial ground truth: if "Pulls" posts predominantly map to collection/opening topics and "Competitive" posts map to deck-building topics, this provides empirical evidence that transform() assignments are meaningful.

**Post counts after document construction:**

| Post type | n | Document |
|---|---|---|
| Text posts (`is_self=1`) | 132,956 | title + selftext |
| Image posts with ≥1 comment (`is_self=0`) | ~390,000 | title + top 5 comments |
| Image posts, no comments (`is_self=0`) | ~71,000 | title only → likely noise |

### How BERTopic works (plain language)

BERTopic runs four steps in sequence:

1. **Embed** — each post is converted into 384 numbers that represent its meaning. Posts about similar things end up with similar numbers. This is done by a pretrained language model (`all-MiniLM-L6-v2`).

2. **UMAP (dimension reduction)** — 384 numbers per post is too many to cluster meaningfully. UMAP compresses them down to 5 numbers per post, while keeping similar posts close together and different posts far apart. Think of it like flattening a globe onto a map — you lose some detail but the overall shape is preserved.

3. **HDBSCAN (clustering)** — once posts are in 5-dimensional space, HDBSCAN finds dense clouds of nearby posts and calls each cloud a topic. Posts too spread out to belong to any cloud are labelled noise (topic -1). Unlike LDA or k-means, HDBSCAN does not need to be told how many topics to find.

4. **c-TF-IDF (keyword extraction)** — for each cluster, this finds the words that appear often in that topic but rarely across all others. These become the topic keywords (e.g. "grading, PSA, grade, worth" for a grading topic).

### Pipeline steps

1. **Filter** — `is_clean = 1` AND `is_self = 1` posts only → `posts_bertopic_text` (n=131,944)
2. **Preprocess** — lowercase; remove URLs, `r/...`/`u/...` mentions, non-ASCII; collapse whitespace; exclude documents under 5 tokens
3. **Embed** — `sentence-transformers/all-MiniLM-L6-v2`; embeddings cached to `bertopic_embeddings.npy` after first run to avoid re-computing
4. **UMAP** — n_neighbors=15, n_components=5, min_dist=0.0, metric=cosine
5. **HDBSCAN** — min_cluster_size=50, min_samples=10; posts with no cluster → topic -1 (noise)
6. **c-TF-IDF** — extracts top keywords per cluster
7. **Reduce topics** — similar topics are merged down to a target count chosen by coherence scoring (see Validation below)
8. **Transform image posts** — `model.transform()` assigns image posts to nearest topic using comment-enriched pseudo-documents
9. **Inspect and label** — manually read top keywords and ~20 representative posts per topic; assign human-readable labels (collector / player / shared)

**Scripts:**
- `preprocess_bertopic.py` — filters is_self=1, populates `posts_bertopic_text`
- `run_bertopic.py` — fits BERTopic on text posts, saves model and embeddings
- `reduce_topics.py` — merges topics to target count, updates DB
- `transform_image_posts.py` — to be built; assigns image posts via transform()

### Validation

Three layers of validation are used:

**1. Coherence score (c_v) — quantitative**
Coherence measures how semantically similar the top keywords within each topic are. A score closer to 1 means the words genuinely belong together; a low score means the topic is incoherent. BERTopic is run and topics are reduced to several candidate counts (20, 30, 40, 50). The count with the highest coherence — or the "elbow" where coherence stops improving — is selected. This provides a data-driven justification for the number of topics reported.

**2. Manual inspection — qualitative**
For each topic, the top keywords and ~20 representative posts are read and a human-readable label is assigned. This is a required step in topic modelling: the model produces mathematical clusters; the researcher determines whether they are meaningful. Topics that are incoherent or redundant are merged or discarded at this stage. Labels are also classified as *collecting*, *playing*, or *shared* for RQ3.

**3. Flair-based check — external**
A subset of image posts carry explicit community flair labels (e.g. "Pulls", n=121,072; "Competitive", n=1,319). After transform() assignment, these flaired posts are checked: if "Pulls" posts predominantly map to collection/opening topics and "Competitive" posts to deck-building topics, this provides independent evidence that the transform() assignments are sensible.

---

## Comments — Sentiment and Polarization

Comments are reserved for a separate analytical layer focused on **how** the community reacts, not **what** it talks about. Two directions under consideration:

**Sentiment analysis** — score each comment's emotional tone (positive / negative / neutral). Transformer-based models are preferred over lexicon methods (e.g. VADER) because they handle context, sarcasm, and domain-specific language better. A fine-tuned Reddit or social media model would be most appropriate.

**Polarization** — measure disagreement or divergence within comment threads. Possible operationalizations:
- Variance in sentiment scores within a thread
- Ratio of high-controversy comments (`controversiality = 1`)
- Embedding-based divergence between replies in a thread

**Relationship to posts:** comments are linked to posts via `link_id`. Once posts are topic-labelled, comment sentiment and polarization can be examined per topic — e.g. do certain topics generate more polarized discussion?

**Status:** methodology not yet finalized. Decisions needed on sentiment model choice and polarization operationalization.
