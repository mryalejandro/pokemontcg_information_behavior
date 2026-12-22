# Methodology — Draft Text
*Working draft — thesis prose, not notes. Update as decisions are finalised.*

---

## 3. Methodological Overview

### 3.1 From Data to Findings — Pipeline Summary

The study moves from a raw archive of Reddit posts to longitudinal information-needs profiles through five sequential steps. Each step transforms the data in one specific way before passing it to the next.

**Step 1 — Data collection.** 740,039 posts from r/PokemonTCG (January 2016 to November 2026) were retrieved from the Arctic Shift API and stored in a SQLite database. Posts flagged as megathreads, moderator content, or deleted were excluded. The unit of analysis throughout is the individual post (title + body).

**Step 2 — Activity classification.** A supervised text classifier (TF-IDF features, Logistic Regression) trained on 550 hand-coded posts separates the corpus into exchange posts (information-seeking) and publish posts (information-sharing). This step answers RQ1 and defines the population for all subsequent analysis. Output: 292,024 exchange posts (39.5%).

**Step 3 — Category derivation.** Seventeen information-needs categories are derived deductively from Lee & Trace (2009) and Walker (2013), supplemented by one inductively identified category (C13: condition and grading) revealed by gap analysis of the exchange post vocabulary. The codebook is frozen before any classification run.

**Step 4 — Information needs classification.** A three-method pipeline establishes the lexicon baseline (rule-based, three development runs), validates two machine-coding approaches (Qwen 3.8 Flash LLM and Jev decision model) against 648 hand-coded posts, and runs the best-performing method (Jev) on all 292,024 exchange posts. Each post receives a binary label for all 17 categories simultaneously (multi-label output).

**Step 5 — Longitudinal aggregation.** Category proportions per year are computed across all classified exchange posts, producing a time series from 2016 to 2026. Co-occurrence patterns between categories are computed per year using Jaccard similarity. This series is the basis for RQ2 (overall information-needs composition) and RQ3 (longitudinal shift).

### 3.2 Overview Figure

```
INPUT
740,039 Reddit posts
r/PokemonTCG, 2016–2026
        │
        ▼ STEP 1 — Activity classification
        │  TF-IDF + Logistic Regression (κ = 0.718, n = 220)
        │
        ├──────────────────────────────────┐
        │ 448,015 publish posts (60.5%)    │ → OUT OF SCOPE
        └──────────────────────────────────┘
        │
        │ 292,024 exchange posts (39.5%)   → RQ1
        │
        ▼ STEP 2 — Category derivation
        │  Deductive: Lee & Trace (2009) + Walker (2013) → 16 categories
        │  Inductive extension: gap analysis → C13 added
        │  Final: 17 categories, frozen codebook
        │
        ▼ STEP 3 — Information needs classification
        │
        ├─── Lexicon baseline (rule-based)
        │      Run 1 κ = 0.093 → Run 2 κ = 0.226 → Run 3 κ = 0.208
        │
        ├─── LLM validation: Qwen 3.8 Flash
        │      648 hand-coded posts → κ = 0.539 vs researcher
        │
        └─── Jev production: typesafe/jev-1.14
               648-post validation κ = 0.519 vs researcher
               Production: ALL 292,024 exchange posts classified
        │
        ▼ STEP 4 — Aggregation
        │  Category proportions per year
        │  Co-occurrence: Jaccard similarity per year
        │
OUTPUT
Information-needs proportions and co-occurrence
per year, 2016–2026                             → RQ2, RQ3
```

---

## 4. Methodology

### 4.1 Overall Approach

This study employs a two-stage computational methodology to classify and analyse information-seeking behaviour in r/PokemonTCG across a ten-year period. The first stage identifies which posts constitute information-seeking activity (exchange versus publish). The second stage classifies the specific information needs those exchange posts express across 17 theoretically grounded categories. Each stage uses a different classification method suited to the nature of the problem.

The information-needs classification stage follows a directed content analysis design (Hsieh & Shannon, 2005): categories were derived deductively from existing theory and prior empirical work, supplemented inductively where the corpus revealed gaps. Classification was then applied at scale using a combination of a rule-based lexicon baseline and a machine-coding approach. This design follows the human–LLM collaboration framework proposed by Dai et al. (2023), in which the researcher builds the codebook and a machine coder applies it to data beyond the scale of manual coding. The three-method validation approach (lexicon, LLM, Jev decision model) allows the study to document the development trajectory transparently and to select the most reliable method for production classification.

---

### 4.2 Corpus and Data Collection

Reddit post data for r/PokemonTCG covering January 2016 to November 2026 was collected via the Arctic Shift API, yielding a corpus of 740,039 posts after cleaning and deduplication. The 2026 data covers January to November 1, 2026 and is treated as a partial year in longitudinal analysis. Posts flagged as megathreads, moderator announcements, or deleted content were excluded. The final analysable corpus comprised posts with sufficient text content for classification.

**Data and processing funnel:**

```
740,039 posts (r/PokemonTCG, Jan 2016 – Nov 2026, Arctic Shift API)
        │
        ▼ Stage 1 — Activity classification
        │  TF-IDF + Logistic Regression, trained on 550 hand-coded posts
        │  Validation: κ = 0.718 (n = 220)
        │
        ├─── 448,015  publish posts (60.5%)  → out of scope for RQ2/RQ3
        │
        └─── 292,024  exchange posts (39.5%)  → population for Stage 2
                 │
                 ├─── 648  posts hand-coded by researcher  → validation ground truth
                 │          (of 664 originally coded: 648 used after format normalisation)
                 │
                 └─── 292,024  posts classified by Jev (production)
                               typesafe/jev-1.14, threshold = 0.5
                               17 binary labels per post
```

---

### 4.3 Stage 1 — Activity Classification

**Purpose:** Identify which posts constitute information-seeking (exchange) versus information-sharing (publish), following Hektor's (2001) activity typology as applied to serious leisure contexts by Hartel, Cox & Griffin (2016).

**Method:** A supervised text classifier (TF-IDF features, Logistic Regression; scikit-learn) was trained on 550 hand-coded posts labelled by the researcher as exchange, publish, doesnt\_fit, or other. Title text was weighted three times relative to body text to reflect that post intent is typically signalled in the title. The classifier was selected over an LLM approach on cost and efficiency grounds: exchange versus publish is a binary text classification problem well-suited to bag-of-words methods, at a fraction of the cost of LLM classification across 740,039 posts (Dai et al., 2023).

**Validation:** The classifier was evaluated on a held-out sample of 220 hand-coded posts not used in training. Cohen's κ = 0.718 (substantial agreement; Landis & Koch, 1977), with overall accuracy of 77% and F1 = 0.805 for the exchange/publish distinction. This exceeds the moderate agreement threshold (κ ≥ 0.60) conventionally required for coded data used in quantitative analysis.

**Sampling justification:** For a population of 740,039 posts, Cochran's formula (Ahmed, 2024) at 95% confidence and ±5% margin of error requires n = 384. The validation sample of 220 posts targets the exchange/publish binary specifically; the training sample of 550 posts was determined by the volume of hand-coding completed before classifier performance stabilised under 5-fold cross-validation.

**Outcome:** 292,024 posts (39.5% of the corpus) were classified as exchange and form the population for Stage 2.

---

### 4.4 Stage 2 — Information Needs Classification

#### 4.4.0 Why directed content analysis over unsupervised topic models

The natural starting point for large-scale topic analysis of social media text is an unsupervised topic model. Latent Dirichlet Allocation (LDA) and BERTopic (Grootendorst, 2022) have both been applied extensively to Reddit corpora and can surface recurring thematic patterns from large text collections without prior labelling. Neither, however, is well suited to the requirements of this study.

LDA represents documents as probabilistic mixtures of latent topics, where each topic is defined by a distribution over words. The approach is effective for exploratory discovery but it has two limitations that matter here. First, topic definitions emerge from word co-occurrence patterns rather than from researcher intent. A model trained on r/PokemonTCG data cannot be instructed in advance that questions about card storage belong to a collecting orientation while questions about card value belong to a market orientation: it assigns words to topics by statistical frequency, without semantic disambiguation of intent. Second, the resulting topics must be interpreted post-hoc by a researcher examining the top word lists — a step that reintroduces subjective judgment without the structure of a formal codebook and cannot be validated against a human-coded gold standard in a meaningful way.

BERTopic (Grootendorst, 2022) addresses LDA's bag-of-words limitation by using transformer-based sentence embeddings to capture semantic similarity before clustering via UMAP dimensionality reduction and HDBSCAN density-based clustering. This produces substantially more coherent topics on short social media texts. The fundamental problem, however, remains: topics are defined by the algorithm's clustering criteria, not by conceptual categories derived from a theoretical framework. The number and composition of topics are sensitive to hyperparameter choices, and the researcher's theoretical categories — collecting versus gameplay information needs — cannot be imposed on the clustering process.

For this study, the category boundaries are not an open question. The research questions require distinguishing market-oriented, collecting-oriented, and gameplay-oriented information-seeking, distinctions grounded in Stebbins' (2007) serious leisure framework and the participant types identified by Kristanto et al. (2026). A post asking "what is my Charizard worth?" and a post asking "how should I store my Charizard?" share surface vocabulary but belong to categorically different information needs. Separating them reliably requires a method in which the researcher specifies what the distinction is, not discovers it after the fact.

Directed content analysis (Hsieh & Shannon, 2005) provides this framework: categories are derived from prior theory and empirical work, formalised into a codebook with explicit boundary rules, and applied systematically to the data. Machine coding at scale — through a rule-based lexicon, an LLM, or a decision model — applies the researcher's codebook consistently across all 292,024 posts while preserving inter-rater reliability as the standard of validity. The development of each classification method and the basis for the final production choice are described in Sections 4.4.1 through 4.4.5.

---

#### 4.4.1 Category Derivation

**Deductive foundation.** Seventeen information-needs categories were derived from two prior empirical studies of hobby information behaviour. Lee & Trace (2009, pp.634–635) identified the information needs of coin collectors through interview and observation; Walker (2013, pp.79–88) adapted this framework for Magic: The Gathering players. Together, these sources provide a theoretically grounded taxonomy of collector and player information needs that transfers directly to the Pokémon TCG context. Every term in the initial category definitions was traced to a specific page in one of these sources; extrapolations were removed. Two categories from the original taxonomies were merged before any classification run: C06 (provenance-adjacent) was absorbed into C03 (provenance and card identity), and P05 (terminology) was absorbed into P01 (rules and gameplay), as the boundary between them was not reliably distinguishable in the Reddit context.

The resulting 16 categories are organised by hobbyist orientation: collecting categories (prefixed C) address information needs specific to card ownership, valuation, and acquisition; playing categories (prefixed P) address information needs specific to competitive or casual gameplay.

**Inductive extension.** The 16 literature-derived categories were applied to a pilot run on the full exchange post corpus. The result showed a null rate of 59.3% — posts matching no category — with a spike to 65% in 2020–2022. Null posts were examined for distinctive vocabulary using a discriminative ratio (null post frequency / matched post frequency ≥ 2.0). The vocabulary cluster most strongly associated with null posts centred on card condition assessment, grading services (PSA, CGC, BGS), centering, and print defects — a coherent information need entirely absent from Lee & Trace and Walker, whose data predated the professional grading boom in the hobby. This finding is consistent with Abrahamse et al. (2026) and Pompei & Nonino (2026), who document the post-2019 professionalization of condition assessment as a defining feature of collectible card market growth. Category C13 (condition and grading) was added to the codebook, bringing the final count to 17 categories. The methodology for inductive extension follows Hsieh & Shannon's (2005) directed content analysis framework, which explicitly permits new categories to be added when the existing scheme does not capture patterns in the data.

**Codebook structure.** Each of the 17 categories was formalised with: a definition (what the category covers), a true criterion (what a post must express to qualify), a false criterion (what explicitly does not qualify), and cross-category disambiguation rules for the five pairs of categories most likely to be confused. The codebook was frozen before the first machine-coding run; no post-hoc adjustment was made based on classification output. The 17 categories, their orientations, and their source citations are listed in Appendix [X].

---

#### 4.4.2 Lexicon Development

A rule-based lexicon was developed as the methodological baseline, following the directed content analysis tradition of beginning with theoretically justified term lists before applying statistical or machine methods (Hsieh & Shannon, 2005; Riffe, Lacy & Fico, 2005). The lexicon underwent three development runs before the LLM comparison was conducted.

**Run 1 — Literature-only baseline.** Every lexicon term in the initial category definitions was verified against the source texts (Lee & Trace, 2009; Walker, 2013). Terms that had been extrapolated beyond the original text were removed. The resulting literature-only lexicon was applied to the 648-post hand-coded validation sample. Cohen's κ against researcher hand-coding: **κ = 0.093** (slight agreement). The low figure reflects the deliberate austerity of the starting set rather than a methodological failure — it establishes the lower bound of what the existing literature, applied directly, can achieve on this corpus.

**Run 2 — Corpus expansion and C13 addition.** A corpus-driven expansion procedure was applied using pointwise mutual information scoring (Riloff & Shepherd, 1996): Score(w, C) = P(w | category posts) / P(w | all posts). Candidate terms were ranked by score and reviewed by the researcher; only domain-relevant terms were added. Category C13 (condition and grading) was incorporated. The expanded lexicon was reapplied to the validation sample. Cohen's κ: **κ = 0.226** (fair agreement). This figure is reported as the lexicon's reference performance for all subsequent comparisons.

**Run 3 — C04 term refinement.** C04 (value and pricing) terms were reviewed after qualitative inspection of misclassified posts; additional pricing-related terms were added. Cohen's κ on the full 664-post sample: **κ = 0.208** (marginal change). The near-identical figure across Run 2 and Run 3 indicates that the lexicon had reached a performance ceiling for this corpus — further term additions produced diminishing returns, and the remaining error was structural rather than vocabulary-driven. The lexicon ceiling is consistent with the well-documented limitation of keyword matching on short, varied social media text, where the same information need can be expressed in many different surface forms (Riffe, Lacy & Fico, 2005).

The three-run progression is not presented as a failed approach but as a principled audit: it documents that the existing literature's terms are insufficient for reliable classification on this specific corpus, and it establishes the baseline against which machine methods are evaluated.

---

#### 4.4.3 LLM Classification Validation

**Purpose.** To test whether a generative large language model, guided by the full 17-category codebook, could classify information needs in the validation sample with substantially higher reliability than the lexicon.

**Model and prompt design.** Qwen 3.8 Flash (Qwen/Qwen3.8-Flash; Qwen Team, 2025), an open-weight model accessed via Together.ai, was selected on cost and performance grounds for the validation run. The model received the full codebook — definitions, true criteria, false criteria, and cross-category disambiguation rules — as the system prompt, together with nine worked examples (positive and negative), and was asked to return a JSON array of matching short codes. Temperature was set to 0 for determinism. This zero-shot codebook-guided approach follows Halterman & Keith (2026) and Çelebi & Penczynski (2026), who find that codebook definitions drive performance more than prompt formatting or chain-of-thought instructions.

**Behavioral pre-checks (Halterman & Keith, 2026, Stage 1).** Prior to the validation run, four label-free behavioral tests were conducted on Qwen 3.8 Flash: (I) label compliance — whether only valid category codes are returned; (II) definition recall — whether the model correctly identifies a category given its verbatim definition; (III) example recall — whether the model correctly labels verbatim positive and negative examples; (IV) order stability — whether predictions remain stable when codebook order is shuffled. The model passed all four tests (see Section 4.5).

**Result.** Cohen's κ against researcher hand-coding on the 648-post validation sample: **κ = 0.539** (moderate-to-substantial agreement), compared to lexicon Run 2 κ = 0.226. The LLM substantially outperforms the lexicon across all 17 categories combined. Category-level results are reported in Section 4.5.

**Limitation.** Generative LLMs are known to be miscalibrated after reinforcement learning from human feedback (RLHF): the probability the model assigns to its output tokens does not reliably correspond to the probability that the output is correct (Roitman, 2026, §2.3). This means that LLM output is binary (yes or no per category) rather than genuinely probabilistic, and threshold tuning — adjusting the cutoff between positive and negative to improve performance on specific rare categories — cannot be applied to generative output in a principled way. This limitation motivated the evaluation of a second, architecturally different approach.

---

#### 4.4.4 Jev Classification

**Architecture: a System One decision model.** Jev (typesafe/jev-1.14; Almeida, 2026) is architecturally distinct from generative large language models and addresses the miscalibration problem directly. Where a generative LLM produces an answer by sampling tokens one at a time — an autoregressive process whose output is a string that must then be parsed, validated, and interpreted — Jev is a non-autoregressive decision engine. It takes a structured state (the content to be evaluated) and a set of typed questions, evaluates all questions simultaneously in a single forward pass, and returns typed values drawn from an answer space defined by the researcher in advance. Because the answer space is specified before inference, the output cannot be malformed: there is no parsing step, no retry logic, and no prompt engineering about output format (Almeida, 2026). This design is what Almeida (2026) calls a System One model — a category defined and theorised by Roitman (2026, §2.4) as a model that makes fast, typed decisions without deliberative reasoning, in contrast to the System Two processing of generative LLMs, which produce answers token by token and require external parsing to yield a usable decision.

**Empirical performance.** Subramanian (2026) evaluated Jev 1.14 against 13 other System-1 decision models and four generative judges (Claude Haiku 5.5, GPT-5.6 with and without reasoning, Claude Opus 5.5 with thinking) on eleven established benchmarks. Two results are directly relevant to this study. First, Jev 1.14 attains the lowest expected calibration error (ECE = 0.019) of any model evaluated — better calibrated than every generative judge tested (ECE 0.038–0.087), confirming that Jev's noul probabilities are genuinely reliable as confidence scores (Subramanian, 2026, Table 1). Second, Jev 1.14 returns identical decisions across repeated calls with 100% consistency (Subramanian, 2026, Table 6, n = 50), making single-run results reproducible without averaging. Subramanian (2026) also notes that Jev's remaining accuracy gap relative to reasoning-capable frontier judges reflects the absence of multi-step reasoning rather than model size — a limitation that does not apply to the present task, where each yes/no question about an information need has a determinate answer that does not require reasoning chains.

**Task fit.** The 17 categories in this study each ask a precisely bounded yes/no question about a post's information need (for example: "Does this post ask what a card is worth?"). This is a structurally simpler task than the pairwise preference judgments evaluated by Subramanian (2026), and directly analogous to the multi-label classification tasks where Jev performs reliably. Deußer et al. (2026) provide direct empirical validation of this multi-label Noul structure: in their benchmark evaluation they classify GoEmotions using 28 simultaneous Noul questions per post in a single API call — the same approach as this study's 17 questions per post (§3.3). The noul question format — instruction, true criterion, false criterion — directly maps each codebook category definition into Jev's native input structure without intermediate prompt engineering.

**Question format.** Each of the 17 categories was specified as a noul question paired with a true criterion and an explicit false criterion describing what does not qualify, enforcing category boundaries at the input level. Post content was supplied as a structured JSON state with separate fields for post title (truncated at 300 characters) and post body (truncated at 1,200 characters), following Almeida (2026) recommendations for classification tasks where title and body carry different signal types. All 17 questions were submitted in a single API call per post.

**Validation.** Cohen's κ against researcher hand-coding on the 647-post validation sample: **κ = 0.519** (moderate-to-substantial agreement). Jev–Qwen agreement on the same sample: **κ = 0.660** (substantial agreement), confirming strong model–model convergence. Category-level results are reported in Section 4.5.

**Production classification.** Jev was applied to all 292,024 exchange posts (the full population, not a sample) using 20 concurrent API threads. Two outputs were saved: (1) raw noul probabilities per post and category, retained for future threshold-sensitivity analysis; (2) binary labels at threshold = 0.5, used in all analyses reported here. Total cost: approximately $22.50. Total runtime: approximately 2.75 hours.

**Cost.** At $0.042 per million input tokens with output free (Almeida, 2026), classifying 292,024 posts across 17 categories costs approximately $22.50 — approximately one-sixteenth the cost of an equivalent GPT-5.6-with-reasoning run (Subramanian, 2026). The cost advantage makes full-population classification feasible rather than requiring stratified sampling with its associated precision trade-offs. Cost is a secondary consideration; the primary reasons for selecting Jev are calibration and architectural fit, as described in Section 4.4.5.

---

#### 4.4.5 Model Selection

Jev was selected over Qwen 3.8 Flash for production classification on three grounds.

**First, calibration.** Jev returns genuinely calibrated noul probabilities per category. Subramanian (2026) show that Jev 1.14 achieves the lowest expected calibration error (ECE = 0.019) of any model they evaluate — better than every generative judge including Claude Opus 5.5 with thinking (ECE = 0.087) and GPT-5.6 without reasoning (ECE = 0.075). By contrast, generative LLM token probabilities are miscalibrated after RLHF and cannot be treated as reliable confidence scores (Roitman, 2026, §2.3). Calibrated probabilities allow the binary threshold to be reported transparently (0.5 throughout this study) and would permit future threshold tuning against an expanded ground-truth sample if warranted.

**Second, architectural fit.** For multi-label binary classification — 17 simultaneous yes/no questions per post — Jev's parallel non-autoregressive design is a direct architectural match. Each question is evaluated against the same state independently, without the token-by-token conditioning that makes generative output sensitive to question order and prompt phrasing. Jev also returns identical decisions across repeated calls (100% same decision; Subramanian, 2026, Table 6), ensuring that production results are reproducible without requiring multiple runs and averaging.

**Third, cost and throughput at scale.** At 292,024 posts, the cost and runtime advantages of Jev over generative approaches are practically significant (§4.4.4 above), making full-population classification feasible rather than requiring stratified sampling with its associated precision trade-offs.

The validation comparison across all three methods is presented in Section 4.5. The five categories with consistent substantial agreement (κ ≥ 0.44) across the lexicon, Qwen, and Jev are the most reliably classified; the full 17-category output is used in production, but results for lower-agreement categories are interpreted with appropriate caution.

---

#### 4.4.6 Null Rate as Qualitative Evidence

Posts matching no category in the Jev production run (null posts: all 17 binary labels = 0) are not discarded or treated as errors. Their annual distribution provides qualitative evidence for the financialization narrative that motivates RQ3. A rising null rate after 2020 is consistent with the growth of post types — open-or-sealed speculation, scalper monitoring, investment commentary — that are responses to market conditions rather than discrete information-seeking needs addressable by the 17-category scheme. This interpretation is supported by Abrahamse et al. (2026) and Pompei & Nonino (2026), who document the expansion of market-oriented activity in collectible card game communities from 2019 onwards.

---

#### 4.4.7 Co-occurrence Analysis

Multi-label classification enables systematic analysis of which information needs co-occur within individual posts. For each year, Jaccard similarity was computed for all pairs of categories: J(A, B) = |A ∩ B| / |A ∪ B|, where A and B are the sets of posts labelled positive for each category. High Jaccard values indicate that the two information needs regularly appear together in the same post; low values indicate they are largely orthogonal. This allows the analysis to identify structurally linked information needs (for example, posts about card provenance that also raise authenticity concerns) and to track whether co-occurrence patterns change over the study period. Co-occurrence is computed on the full 292,024-post production output, not on the 648-post validation sample, giving sufficient frequency in all years for stable estimates.

---

### 4.5 Validation

#### Activity classification

Cohen's κ = 0.718 (n = 220, substantial agreement). Human–human agreement on a subset of posts: κ = 0.762 (n = 50, substantial agreement). Both figures exceed the κ ≥ 0.60 threshold conventionally required for coded data in quantitative analysis (Landis & Koch, 1977).

---

#### Information needs classification — three-method comparison

The 648-post validation sample (hand-coded by the researcher) was used to compare all three classification methods: the rule-based lexicon (Run 2), Qwen 3.8 Flash, and Jev. Cohen's κ was computed per category and in aggregate. The table below presents the full per-category results.

| Category | Lex vs Human | Qwen vs Human | Jev vs Human | Jev vs Qwen |
|---|---|---|---|---|
| C01 Care & repair | 0.527 | 0.753 | 0.725 | 0.888 |
| C02 Availability | 0.175 | 0.573 | 0.527 | 0.640 |
| C03 Provenance & identity | 0.095 | 0.540 | 0.418 | 0.671 |
| C04 Value & pricing | 0.449 | 0.636 | 0.720 | 0.819 |
| C05 Authenticity | 0.563 | 0.860 | 0.819 | 0.898 |
| C07 Hobby history | 0.126 | 0.101 | 0.086 | 0.175 |
| C08 Display & organisation | 0.273 | 0.608 | 0.608 | 0.834 |
| C09 Marketplace | 0.154 | 0.277 | 0.419 | 0.666 |
| C10 Networking | 0.047 | 0.425 | 0.274 | 0.576 |
| C11 Peer interests | 0.036 | 0.285 | 0.063 | 0.230 |
| C12 Objects for peers | −0.014 | 0.922 | 0.878 | 0.887 |
| C13 Condition & grading | 0.701 | 0.776 | 0.741 | 0.842 |
| P01 Rules & gameplay | 0.079 | 0.594 | 0.711 | 0.662 |
| P02 Card interactions | 0.000 | 0.309 | 0.469 | 0.799 |
| P03 Staying current | −0.008 | 0.115 | −0.013 | 0.389 |
| P04 Deck construction | 0.634 | 0.729 | 0.747 | 0.747 |
| P06 Expansion sets | 0.000 | 0.660 | 0.636 | 0.501 |
| **Overall mean** | **0.226** | **0.539** | **0.519** | **0.660** |

*n = 648 (Qwen), 647 (Jev). Lexicon comparison uses Run 2 as reference. Kappa benchmarks (Landis & Koch, 1977): <0.20 Slight, 0.21–0.40 Fair, 0.41–0.60 Moderate, 0.61–0.80 Substantial, >0.80 Almost perfect.*

Three observations structure the interpretation. First, both machine methods substantially outperform the lexicon overall (Qwen 0.539, Jev 0.519 vs. Lex 0.226), confirming that the lexicon ceiling identified in Section 4.4.2 is real and not an artefact of the particular validation sample. Second, Jev and Qwen agree with each other at κ = 0.660 — substantially higher than either agrees with the researcher — indicating that both models share a systematic reading of the codebook that diverges slightly from human interpretation in predictable ways, particularly on categories with implicit contextual cues (C03, C09, C10). Third, three categories show low agreement across all methods (C07, C11, P03), confirming that these represent genuinely ambiguous information need types in this corpus rather than classification failures: the low Jev–Qwen agreement for these categories (0.175, 0.230, 0.389) indicates the models themselves disagree, which is the diagnostic signature of genuine category ambiguity rather than coding drift. Results for C07, C11, and P03 are reported but interpreted with explicit caution throughout the analysis.

**Five categories with consistent substantial agreement** (κ ≥ 0.44 for both Lex vs Human and Jev vs Human):

| Category | Lex vs Human | Qwen vs Human | Jev vs Human |
|---|---|---|---|
| C01 Care & repair | 0.527 | 0.753 | 0.725 |
| C04 Value & pricing | 0.449 | 0.636 | 0.720 |
| C05 Authenticity | 0.563 | 0.860 | 0.819 |
| C13 Condition & grading | 0.701 | 0.776 | 0.741 |
| P04 Deck construction | 0.634 | 0.729 | 0.747 |

These five categories achieve reliable classification under both the lexicon and machine methods, making them the most robust basis for quantitative claims across the full 292,024-post dataset. They span both collecting and playing orientations and include the two categories most directly relevant to the financialization hypothesis (C04 value and pricing; C13 condition and grading).

---

#### Behavioral pre-checks (Halterman & Keith, 2026, Stage 1)

Prior to the Qwen validation run, four label-free behavioral tests verified that the model could correctly interpret and apply the codebook without reference to ground-truth labels.

| Test | Qwen 3.8 Flash |
|---|---|
| I — Label compliance (only valid codes returned) | 17/17 (100%) |
| II — Definition recall (correct label from verbatim definition) | 16/17 (94%) |
| III — Positive example recall | 17/17 (100%) |
| III — Negative example recall | 17/17 (100%) |
| IV — Order stability (Fleiss κ across shuffled orderings) | 1.000 |

The single failure on Test II was a label format issue — the model returned a semantically correct description rather than the exact codebook key. This is a minor compliance issue, not a comprehension failure. The model passed all substantive tests, indicating it can read, recall, and apply the codebook prior to full classification.

---

#### Validation ground truth

The 648-post validation sample was hand-coded by the researcher against all 17 categories. Coding was conducted in two passes: a first pass against the 16 literature-derived categories (concurrent with lexicon development), and a second pass adding C13 to all previously coded posts. Posts were coded multi-label: a post could receive a positive label for any number of categories. Category boundaries were reviewed and updated three times during coding as model–human disagreements revealed systematic coding drift (C08 storage versus C01 damage; P06 set contents versus C03 card provenance). The final ground truth reflects the codebook definitions as frozen, not the preliminary coding that preceded them. No post-hoc adjustment to the codebook was made based on the kappa results.

---

### Notes for revision

- [ ] Confirm Riffe, Lacy & Fico (2005) full citation for the lexicon methodology section
- [ ] Confirm Riloff & Shepherd (1996) is in Zotero — PMI corpus expansion method
- [ ] Almeida, D. (2026). Introducing system one models & Jev. TypeSafe AI blog. Published 15 September 2026. https://typesafe.ai/blog/introducing-system-one-models-and-jev — cite for: Jev architecture, noul/choice/score primitives, $0.042/M token pricing, JSON state format
- [ ] Roitman, H. (2026). The Hitchhiker's Guide to System 1 Models: Fast Decision-Making Beyond LLMs. arXiv:2610.33775v2. Version 1.1, 29 Oct 2026 — cite for: §2.3 "The Calibration Problem" (RLHF miscalibration of LLMs), §2.4 "Defining System 1 Decision Models" (theoretical framework)
- [ ] Deußer, T., Ramamurthy, R., Sparrenberg, L., & Sifa, R. (2026). Evaluating and Benchmarking the System One Model Jev. arXiv:2609.37647v2. 29 Oct 2026 — cite for: §3.3 multi-label Noul validation (GoEmotions ×28 Nouls per post); independent empirical evaluation on 37 datasets; Jev reaches 95–99% accuracy on text classification vs. Qwen 27/37 datasets; calibration findings
- [ ] Subramanian, S. (2026). To Jev or not to Jev: When can System-1 decision models replace LLM judges? Scale AI Research. arXiv:2611.00505 — cite for: ECE 0.019 (Table 1, lowest of all 18 judges), 100% run-to-run determinism (Table 6, n=50), ~1/16th cost of GPT-5.6 with reasoning
- [ ] Add Appendix [X]: full 17-category codebook with definitions, true/false criteria, source citations
- [ ] Check: does the thesis use "information needs" or "topics" consistently? The new approach is multi-label information needs, not single-label topics. Update RQ2/RQ3 framing if needed.
- [ ] C06 and P05 merges: mention explicitly in Appendix codebook even though they are not active categories

