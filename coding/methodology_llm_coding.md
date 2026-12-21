# Full Methods Pipeline
## Collecting Cards, Seeking Answers — r/PokemonTCG Thesis

---

## The Core Analytical Story

This thesis answers three questions in sequence, each layer building on the last:

**RQ1 — Are people exchanging more?**
Of all posts in r/PokemonTCG 2016–2026, what proportion are exchange posts
(seeking information) vs. publish posts (sharing content)? Does this share
change over time?

**RQ2 — What are people exchanging about?**
Among exchange posts, what topics dominate? How is information-seeking
distributed across gameplay, collecting, and market orientations?

**RQ3 — Which themes are growing?**
How does the orientation of exchange posts shift over time? Specifically,
is market-oriented information-seeking growing disproportionately relative
to collecting and gameplay — and if so, when?

**What the analysis reveals (finding, not premise):**
RQ3 shows a disproportionate growth in market-oriented information-seeking over
time. The rise of grading, scalping, and sealed investment discourse — and the
institutionalisation of weekly pricing megathreads from 2021 — are interpreted
in the discussion through financialization literature. Financialization is the
interpretation of what the data shows, not the design of how it was collected.

**Theoretical anchors:**
- Hektor (2003) — exchange/publish distinction as the unit of analysis
- Stebbins (2009) — collecting/playing/market orientations as serious leisure framework
- Financialization literature — contextualises the market shift as a broader phenomenon

**Analytical approach:**
Directed content analysis (Hsieh & Shannon, 2005): deductive at the activity
level (Hektor's framework), inductive at the topic level (20 topics from
hand-coding). Topics are grouped into three themes — Gameplay, Collecting,
Market — derived from orientation labels. This is theoretically driven thematic
analysis, not purely descriptive topic modelling.

---

---

## Step 1 — Data Collection ✓

821,860 posts (title and body), January 2016 to April 2026, collected via the
Arctic Shift archive. Stored in two tables — posts_extended (2016–2019) and
posts (2020–2026) — both collected the same way, on [DATE TO FILL].
Some posts have since been deleted by users or moderators; these are retained
as flagged rows but excluded from analysis.

**See:** `data_pipeline_flowchart.png` — visualises all steps from collection to
final analysis dataset.

**Defend with:**
- Proferes et al. (2021) — Reddit as research data
- Arctic Shift — cite project/website directly
- One sentence on deleted posts (no citation needed)

---

## Step 2 — Cleaning ✓

Non-destructive: flag columns added, rows never deleted. Analysis uses `is_clean = 1`.

**Counts:**
- Total collected: 821,860
- Deleted / removed: 132,725
- Bots: 611
- Megathreads: 276 (see below)
- **Clean posts (is_clean = 1): 688,528**

**What counts as clean:**
- Not deleted or removed (`[deleted]`, `[removed]`, empty body excluded)
- Not a bot/mod account

**Megathreads — reported separately, not excluded from counts:**
276 posts were flagged as weekly megathreads based on title keywords
("Weekly Pricing/Buying/Selling/Grading", "weekly discussion", etc.).
These are excluded from the main post pipeline (unit of analysis = one post = one
information act; megathreads aggregate many acts into one post).

However, megathread existence is reported as a **structural finding**:
zero megathreads existed 2016–2020; a weekly "Pricing/Buying/Selling/Grading"
megathread was introduced in 2021 (n=51) and maintained at ~52/year through 2025.
This institutionalisation of market-oriented discussion infrastructure provides
structural corroboration of the financialization trend identified in RQ3.

No citation needed for cleaning rules — describe clearly so someone else could repeat them.

---

## Step 3 — Open-Coding Sample ✓

550 posts: 50 per year, 2016–2026, stratified by year and flair bucket,
seeds 42 and 43. Hand-coded: activity, what_it_does, serves.
192 exchange posts identified; 358 publish / doesn't fit / other.

**Why 50 per year:**
Selected as feasible for single-researcher manual coding across 11 years
(550 posts total). Provides 92% probability of observing any category present
in ≥5% of posts per year (1 − 0.95⁵⁰ = 0.923).

**Why stratified by year (not proportional):**
High-volume years (e.g. 2021) would otherwise dominate the sample. Since the
research question concerns change over time, equal representation per year
treats year as the unit of analysis — consistent with the longitudinal design
of RQ3.

**Saturation confirmed empirically:**
All 20 topic categories emerged by post 220 of the 550-post sample (exchange
post #68 out of 192). The subsequent 330 posts produced no new categories,
confirming theoretical saturation well before the sample was exhausted.

**Defend with:**
- Stratified sampling: Krippendorff (2018), *Content Analysis*.
- 50 per year: binomial probability — no citation needed, it is a calculation.
  🔴 Verify Riffe, Lacy & Fico for content analysis sampling if reviewer pushes back.
- Saturation: Saunders et al. (2018), *Quality & Quantity*.
- Codebook structure: MacQueen et al. (1998).

---

## Step 4 — Codebook ✓

**Level 1 — Activity (deductive):**
Hektor's (2003) activities applied deductively.
Codes: exchange / publish / doesn't fit / other.
Note: instruct is folded into publish — Hektor (2003, p. 128) whose advertisement
example is publishing; Hartel et al. (2016) on instruct's three meanings and
the blurring on social media.

**Level 2 — Topics (inductive):**
13 topics built inductively from hand-coding 192 exchange posts.
Each topic entry in the LLM prompt contains four components, following the
machine-readable codebook format recommended by Heseltine & Küçük (2024):
1. Label — topic name
2. Definition — one-sentence description of what the topic covers
3. Positive example — a real post title illustrating the topic
4. Negative clarification — explicit statement of what does NOT belong
   (e.g., "NOT this topic: asking what a card is worth → topic 4")

The negative clarification component is specifically added to address a known
limitation of LLM coders: surface-level keyword matching that causes
over-assignment of frequent labels. By explicitly stating what each topic is
not, the prompt forces the model to distinguish similar adjacent categories
(e.g., Card & Set Knowledge vs Card Value; Collecting Practice vs Card Physical Care).

This prompt structure also follows the one-shot recommendation of Heseltine &
Küçük (2024), who found that adding one example per category produced the
largest single improvement in LLM classification performance.

**Defend with:**
- Mixing deductive + inductive coding: Hsieh & Shannon (2005), *Qualitative Health
  Research* — "directed" content analysis for level 1, "conventional" for level 2.
- Applying Hektor's activities as a deductive audit: Hartel et al. (2016).
- Folding instruct into publish: Hektor (2003, p. 128) + Hartel et al. (2016).
- Codebook structure: MacQueen et al. (1998), "Codebook development for team-based
  qualitative analysis", *Cultural Anthropology Methods*.
- Machine-readable codebook format with negative clarifications: Heseltine & Küçük (2024),
  "Codebook LLMs: Evaluating LLMs as Measurement Tools for Political Science Concepts." 🔴 verify full citation
- One-shot prompting: Heseltine & Küçük (2024); also supported by
  combining codebook with GPT-3 paper (verify author/year). 🔴 verify full citation

---

## Step 5 — Codebook Review & Freeze (IN PROGRESS — blocker)

Review with supervisor: merge, split, rename, or drop topics. Then freeze.
Orientation is coded per post — a topic's usual orientation is only a hint,
because the same topic (e.g. grading) can serve collecting or market depending
on the post.

**Defend with:**
- Freezing before validation: O'Connor & Joffe (2020), "Intercoder reliability in
  qualitative research", *International Journal of Qualitative Methods*.
- Why orientation is coded per post: own argument + Stebbins (2009) as the basis
  for the orientation categories (hobbyist/collector vs. dealer/market line).

---

## Step 6 — Validation Sample ✓ (drawn — pending hand-coding)

220 posts drawn from the clean corpus, stratified by year (20 per year,
2016–2026), excluding all 550 posts used in codebook construction.
Drawn with random.seed(99). Never used in codebook construction.

**The 220-post validation sample is the anchor for all reliability checks.
Everything in Steps 6–8 uses these same 220 posts.**

---

### Labelled data summary

| Sample | n | Purpose | Labels coded |
|---|---|---|---|
| Codebook sample | 550 | Build the codebook | Activity + topic + orientation |
| Validation sample | 220 | Validate the classifier | Activity + topic + orientation (researcher) |
| Second coder subset | 50 | Human-human reliability check | Activity + theme only |

---

### Classifier options — activity and topic (Steps 7–8)

Three automated classifiers are compared on the 220-post validation sample.
These are **alternatives** — all three run on the validation set, the one
with the best kappa against researcher hand-codes is used for the full corpus.
A different winner is possible for each task.

| Option | How it works | Training data | Cost (full corpus) |
|---|---|---|---|
| sklearn TF-IDF + Logistic Regression | Bag-of-words trained on 550 hand-coded posts | 550 posts | Free |
| Zero-shot BART (facebook/bart-large-mnli) | Matches post text to topic descriptions via NLI; no training | None | Free (local) |
| Claude Haiku API | LLM prompted with full codebook; no training | None | ~$360 activity / ~$250 topics |

**Why consider free alternatives:**
Activity classification (exchange vs publish) is a binary text classification
task with strong lexical signal. A bag-of-words classifier trained on 550 labeled
posts is a standard, defensible approach (Grimmer & Stewart 2013). Zero-shot
classification via NLI is appropriate where predefined label descriptions can be
provided without training data (Yin, Hay & Roth 2019). The kappa comparison on
the 220-post validation sample determines which approach best replicates human
judgment — the method choice is empirically decided, not assumed.

**Topic classification specifically:**
Regardless of which classifier is used, topic classification uses soft coding —
each exchange post receives a probability distribution across all 13 topics
summing to 1.0. This is preserved in all three options (sklearn predict_proba,
zero-shot normalised NLI scores, LLM explicit distributions).

---

### Four kappa comparisons — all use the same 220 posts

| # | Who vs who | n | Labels compared | What it proves |
|---|---|---|---|---|
| 1 | Researcher vs Classifier — activity | 220 | exchange / publish / doesnt_fit / other | Classifier replicates researcher activity codes at scale |
| 2 | Researcher vs Classifier — topic + orientation | 89 exchange posts | Top topic + orientation | Classifier replicates researcher topic codes |
| 3 | Researcher vs Second Coder — activity + theme | 50 | Activity + theme | Codebook is usable by an independent human |
| 4 | Second Coder vs Classifier — activity + theme | 50 | Activity + theme | Classifier replicates an independent human, not just the researcher |

Note on n for comparison 2: 220 posts × ~40% exchange rate = 89 exchange posts
(exact count from researcher hand-codes). Thin topic categories (n<5) reported
with caution.

---

### Validation results (comparisons 1 and 2) ✓

**Activity classifier — sklearn TF-IDF + Logistic Regression (winner)**

| Comparison | n | κ | Interpretation |
|---|---|---|---|
| Researcher vs sklearn — activity | 220 | 0.708 | Substantial |

sklearn was selected over zero-shot BART (κ = 0.557) and Claude Haiku for
activity classification: free, deterministic, kappa substantially above the
0.60 substantial threshold.

---

**Topic classifier — Claude Haiku API (winner for topics)**

Topic classification requires a probability distribution across 13 categories.
sklearn predict_proba on 13 fine-grained topics with limited training data
produced unreliable distributions. Claude Haiku with the full codebook prompt
(examples + negative clarifications) was selected.

| Measure | n | κ / agreement | Interpretation |
|---|---|---|---|
| Top topic (strict) | 88 | 0.569 | Moderate |
| Orientation — direct label (strict) | 89 | 0.687 | Substantial |
| Orientation — derived theme shares (strict) | 89 | 0.701 | Substantial |
| Orientation — soft-match (primary OR secondary) | 89 | 88.8% | — |

**Topic kappa (0.569) in context:**
With 13 categories, chance agreement is ~7.7% (1/13). Achieving 61.4% observed
agreement is a substantial jump above chance. Of the 34 topic mismatches, 71%
were within-theme — the classifier and researcher agreed on orientation but
differed on fine-grained topic. The main boundary difficulty was 13↔3
(Collecting Practice vs Card & Set Knowledge), accounting for 21% of all
mismatches. These two topics share collecting orientation, so this boundary
issue does not affect RQ3 findings.

**Orientation — two validation approaches:**

Orientation was validated two ways because orientation is used differently
in analysis:

1. **Direct label** — the LLM outputs one of: collecting / gameplay / market /
   unclear. Compared directly against researcher's primary label (κ = 0.687).

2. **Derived theme shares** — the LLM's 13 topic probability shares are summed
   within each theme (market topics: 4,5,7,8,9,10; gameplay: 1,2; collecting:
   3,6,11,12,13) and the dominant theme is taken as orientation (κ = 0.701).
   This is the operationalisation used in RQ3 — validating it directly is more
   meaningful than validating the hard label alone.

**Dual orientation labels and soft-match:**

Twenty-one of 89 exchange posts (24%) were assigned dual orientation labels
by the researcher during hand-coding, reflecting genuine semantic overlap at
the collecting/market boundary — for example, a post asking whether to get a
card graded before selling serves both a collecting and a market purpose
simultaneously. Following Marchal et al. (2022), who argue that annotators
"can disagree and still both be right" when items are inherently ambiguous, a
soft-match comparison was also calculated: LLM agreement with either the
primary or secondary researcher label was treated as concordant. Under
soft-match, agreement was 88.8%, with only one post (1.1%) failing to match
either label. The dominant source of strict disagreement is label ambiguity
inherent to the content rather than classifier error. Marchal et al. (2022)
note that soft-match observed agreement does not correct for inflated chance
agreement in multi-label scenarios — it should be read as an upper-bound
complement to the conservative strict kappa, not a replacement.

**Defend with:**
- Multi-label annotation reliability: Marchal, Scholman, Yung & Demberg (2022),
  *Proceedings of COLING*, pages 3659–3668.
- Single-truth assumption challenged: Plank, Hovy & Søgaard (2014), ACL.
- Kappa benchmarks: Cohen (1960); Landis & Koch (1977)

---

**What second coder codes:**
- Activity: exchange / publish / doesnt_fit / other
- Theme (exchange posts only): gameplay / collecting / market / unclear
- Given: post title + body, brief instructions, quick decision shortcuts
- NOT given: researcher's codes, codebook topics, or any prior labels

**Why 50 posts:**
50 posts is the minimum recommended by Riffe, Lacy & Fico (2014) for
intercoder reliability in content analysis. At ~35% exchange rate, 50 posts
yields ~17 exchange posts for theme kappa — sufficient for a stable estimate.

**Replicability — all steps are fully reproducible:**
- draw_validation_sample.py: random.seed(99), fixed query, documented
- build_second_coder_sheet.py: random.seed(77), fixed selection (50 posts)
- All classifiers: deterministic (sklearn fixed seed; BART deterministic;
  Haiku temperature=0 with pinned model version)
- All raw classifier outputs saved to CSV before analysis
- Re-running any script on the same inputs produces identical outputs

**Defend with:**
- Holding the sample out: Törnberg (2024); Pangakis, Wolken & Fasching (2023)
- Three-way kappa design: Gilardi, Alizadeh & Kubli (2023) for LLM-as-coder
- Supervised text classification: Grimmer & Stewart (2013), *Political Analysis*
- Zero-shot NLI classification: Yin, Hay & Roth (2019) 🔴 verify citation
- Second coder: O'Connor & Joffe (2020)
- Stratified validation sample: Krippendorff (2018)
- Kappa benchmarks: Cohen (1960); Landis & Koch (1977)

---

## Step 7 — Activity Classification: All 688k Posts ✓

**Who did what:**
The activity framework (exchange / publish) is the researcher's decision,
derived deductively from Hektor (2003). The researcher hand-coded 550 posts
to establish and validate this framework. The winning classifier (sklearn
TF-IDF + Logistic Regression, κ = 0.708) applied that framework at scale.

Every post is labelled: exchange / publish / doesnt_fit / other.
Gives **RQ1 shares** and identifies exchange posts for Step 8.

**Results (classifier_activity_fullcorpus.csv):**
- Total clean posts classified: 688,528
- Exchange: 268,024 (38.9%)
- Publish: 420,504 (61.1%)

**Pipeline:**
1. ✓ sklearn classifier run on all 688k clean posts
2. ✓ Exchange posts extracted → input for Step 8
3. Publish posts: counted for RQ1 but not topic-coded (outside theoretical scope)

**Reproducibility:** sklearn, random_state=42, trained on 550-post codebook
sample. Raw output saved to classifier_activity_fullcorpus.csv.

---

## Step 8 — Topic Classification: Exchange Posts Only (classifier validated — full corpus pending)

**Who did what:**
Topic derivation was done inductively by the researcher — 13 topics emerged
from hand-coding 192 exchange posts (conventional content analysis, Hsieh &
Shannon 2005). The researcher constructed the codebook, wrote definitions and
boundary rules, and made all merging and naming decisions. The winning
classifier from Step 6 applies the researcher's codebook to the full exchange
post corpus. The intellectual work is the researcher's; the classifier
provides scale and soft-coded probability distributions.

**Method: soft coding via probabilistic topic assignment**

Activity classification (Step 7) uses hard coding — each post receives one
label. This is appropriate because exchange/publish is binary by design.

Topic classification uses soft coding — each exchange post receives a
probability distribution across 13 topics summing to 1.0. This is appropriate
because information-seeking posts frequently serve multiple purposes: a post
asking "should I grade this before selling?" is genuinely both Card Grading
and Platform & Marketplace. Forcing a single label loses real signal.

Soft coding is preserved across all three classifier options:
- sklearn: predict_proba() gives a calibrated probability distribution
- Zero-shot BART: per-label NLI scores normalised to sum to 1.0
- Claude Haiku: explicitly prompted to output shares summing to 1.0

**How distributions are used in analysis:**
- Categorical counts (RQ2 topic table): top topic per post (argmax of shares)
- Theme-level aggregation (RQ3): sum of all topic shares within each theme
  per post, aggregated by year

For each exchange post the classifier outputs:
- 13 topic shares summing to 1.0
- One orientation label: collecting / gameplay / market / unclear

Validated on 89 exchange posts from the validation sample.
Top topic kappa = 0.569 (moderate); orientation kappa = 0.701 derived /
0.687 direct (both substantial). See Step 6 validation results for full detail.
Thin topics (n<5) flagged — reported with caution if kappa unreliable.

**Full corpus plan:** stratified sample of 500 posts/year × 11 years = 5,500
posts from the 268,024 exchange posts. Stratified by year to ensure equal
representation for RQ3 longitudinal trend analysis.

**Reproducibility:** Claude Haiku claude-haiku-4-5-20251001, temperature=0.
Raw outputs saved to CSV before analysis. Run date to be recorded.

**Defend with:**
- Soft coding / label ambiguity: Plank (2022), EMNLP; Davani, Díaz &
  Prabhakaran (2022), *TACL*. Cited for why a post can serve several purposes —
  not as proof that LLM shares are accurate.
- LLM-based probabilistic topic assignment: Pham, Hoyle, Sun, Resnik & Iyyer
  (2024), TopicGPT, NAACL. *(verify venue)*
- Hard vs. soft coding distinction: search "soft labeling content analysis",
  "mixed membership text classification", "probabilistic coding qualitative"
- Reproducibility (versioning, temperature, raw outputs): Törnberg (2024).

---

## Step 9 — Analysis (pending)

**RQ1 — Are people exchanging more?**
Exchange vs. publish share by year across full 688k corpus.
Unit: all clean posts. Shows whether participation shifted from sharing to asking.

**RQ2 — What are people exchanging about?**
Topic distribution and orientation across all exchange posts.
Presented as: (1) topic frequency table, (2) three-theme breakdown
(Gameplay / Collecting / Market) with n and % per theme.
Unit: exchange posts only.

**RQ3 — Which themes are growing?**
Market-oriented exchange share by year.
- Topic shares and market orientation share by year (line chart)
- Logistic regression: market orientation (yes/no) on year — odds ratios +
  predicted probabilities
- Robustness check: same regression on asking-type topics only
- Structural corroboration: megathread institutionalisation from 2021
- Periods described using Google Trends

Note: publish posts are context for RQ1 but fall outside the theoretical scope
of information-seeking behaviour. They are reported but not topic-coded.

**Defend with:**
- Logistic regression + odds ratios: Hosmer, Lemeshow & Sturdivant (2013),
  *Applied Logistic Regression*.
- Periods: Google Trends, cited with access date.
  🔴 Still needed: rerun Google Trends with a fixed baseline term.
- Robustness checks: standard practice, no citation needed — explain why it was run.

---

## Step 10 — Write-Up (pending)

Methods, results, discussion.
Discussion interprets results with Wilson (1999), financialization literature,
and Akerlof (1970).

**Figures:**
- RQ1 activity chart
- RQ2 topic table
- RQ3 trend line + regression

**Ethics** (stated in methods):
- Public data
- No usernames reported
- Quotes paraphrased
- Deleted posts never quoted word for word

**Defend with:**
- franzke et al. (2020), AoIR Internet Research: Ethical Guidelines 3.0
- Proferes et al. (2021)

---

## Open Items 🔴

1. Fill in data collection date (Step 1)
2. Citation for oversampling rare categories in validation (Step 6)
3. Google Trends rerun with fixed baseline term (Step 9)
4. Verify Pham et al. (2024) TopicGPT venue — NAACL or other (Step 8)
5. Brady & Islam (2026) — could not verify this exists; do not cite until confirmed
6. Nagaraj Rao et al. (2025) QuaLLM — could not verify this exists; do not cite until confirmed
7. ✓ Second coder complete — 50 posts (30 + 20), kappas calculated
8. Supervisor sign-off on codebook (Step 5 — current blocker)
9. Run full corpus topic classification — 5,500 stratified sample (Step 8)
10. Verify Heseltine & Küçük (2024) — two papers may be conflated; check full citations for both "Combining Codebook with GPT-3" and "Codebook LLMs" papers (Step 4)
11. Marchal et al. (2022) citation confirmed: Proceedings of COLING, pages 3659–3668 ✓
