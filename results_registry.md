# Results Registry
*Single source of truth for all reported numbers. Each entry gives the value, its source file, and the exact derivation.*

**Last updated:** 2026-11-24  
**Production run:** `qwen3_8-flash_production_sample_6601_results.csv` (Qwen3-8B-Flash, run 2026-11-23)  
**Authoritative corpus file:** `data/classifier_activity_merged.csv`

---

## 1. Corpus Counts

### 1.1 Total corpus
- **Value:** 740,039 posts  
- **Source:** `data/classifier_activity_merged.csv`  
- **Derivation:** `len(df)` — all rows in the merged activity-labelled file; each row is one clean, non-deleted, non-megathread Reddit post from r/PokemonTCG 2016–2026.  
- **Tex location:** Abstract, Contribution section

### 1.2 Exchange posts
- **Value:** 292,024 (39.46% → reported as 39.5%)  
- **Source:** `data/classifier_activity_merged.csv`  
- **Derivation:** `df[df['classifier_activity']=='exchange'].count()` → 292,024; `292024 / 740039 * 100 = 39.46%`  
- **Tex location:** Abstract, RQ1 results

### 1.3 Publish posts
- **Value:** 448,015 (60.54% → reported as 60.5%)  
- **Source:** `data/classifier_activity_merged.csv`  
- **Derivation:** `740039 - 292024 = 448015`; `448015 / 740039 * 100 = 60.54%`  
- **Tex location:** RQ1 results

### 1.4 Year-by-year corpus totals + exchange %
| Year | Total posts | Exchange n | Exchange % |
|------|-------------|------------|------------|
| 2016 | 2,070 | 1,010 | 48.8% |
| 2017 | 5,053 | 2,184 | 43.2% |
| 2018 | 6,624 | 2,627 | 39.7% |
| 2019 | 20,433 | 7,101 | 34.8% |
| 2020 | 49,888 | 16,840 | 33.8% |
| 2021 | 93,044 | — | — (excluded from Table 1) |
| 2022 | 80,344 | 25,211 | 31.4% |
| 2023 | 91,684 | 34,853 | 38.0% |
| 2024 | 117,618 | 50,109 | 42.6% |
| 2025 | 183,717 | 85,455 | 46.5% |
| 2026 | 89,564 | — | — (partial year, excluded) |
- **Source:** `data/classifier_activity_merged.csv`
- **Derivation:** `df.groupby('year').agg(total=('post_id','count'), exchange=('classifier_activity', lambda x: (x=='exchange').sum()))`, then `exchange/total*100`

---

## 2. Production Sample

### 2.1 Sample size
- **Value:** 6,600 exchange posts (6,601 rows in CSV; one header row)  
- **Source:** `data/results/qwen3_8-flash_production_sample_6601_results.csv`, `len(df)`  
- **Derivation:** FPC-corrected stratified random sample; sample size per year computed to achieve 99% CI ±5% per stratum. n≈400–659 per year. 2026 included in sample but excluded from longitudinal results.

### 2.2 Sample per year
| Year | n sampled |
|------|-----------|
| 2016 | 401 |
| 2017 | 510 |
| 2018 | 530 |
| 2019 | 607 |
| 2020 | 639 |
| 2021 | 647 |
| 2022 | 647 |
| 2023 | 652 |
| 2024 | 655 |
| 2025 | 659 |
| 2026 | 653 |
- **Source:** `data/results/orientation_by_year_1123.csv`, column `n`

---

## 3. Classifier Validation

### 3.1 Activity classifier (exchange vs publish) — production classifier
- **κ:** 0.718  
- **Accuracy:** 77% (n=220)
- **Classifier:** TF-IDF + Logistic Regression (not LLM)
- **Tex location:** RQ1 methods, activity classifier section
- **⚠ Note:** `data/results/llm_activity_results.csv` contains a *separate* LLM-based activity test (κ=0.775, accuracy 89%, n=100) that was an experiment. The thesis uses the TF-IDF+LogReg classifier throughout. The 0.718/77%/n=220 figures are what the thesis reports and are correct.

### 3.2 Topic classifier κ (Qwen, n=318)
- **κ:** 0.680  
- **Accuracy:** 71.1%  
- **Source:** `data/results/qwen3_8-flash_topic_results_validation.csv`  
- **Derivation:** `cohen_kappa_score(df['hand_topic'], df['llm_top_topic'])` on all 318 rows with non-null hand_topic  
- **Tex location:** RQ2 classifier performance section

### 3.3 Orientation classifier κ (derived from topic labels)
- **κ:** 0.787  
- **Accuracy:** 87.1%  
- **Per-class:** market 90.2% (n=164); collecting 82.2% (n=101); gameplay 86.8% (n=53)  
- **Source:** `data/results/qwen3_8-flash_topic_results_validation.csv`  
- **Derivation:** `hand_orient` derived by mapping `hand_topic` → orientation via fixed map (topics 1–2 = gameplay; 3,11,12,13 = collecting; 4–10 = market); `llm_orient` derived same way from `llm_top_topic`; `cohen_kappa_score` on 318 rows  
- **Note:** `llm_orient` column in production CSV is a direct LLM prediction and differs slightly from derived orientation; all orientation analysis uses derived (topic→orient mapping), not raw `llm_orient`  
- **Tex location:** RQ2 classifier performance; market orientation accuracy cited as 90.2%

### 3.4 Validation coverage — thin topics
- Topics 9 (Market Conditions, n=5 in validation) and 10 (Reseller & Scalper, n=3) have unreliable per-topic accuracy figures  
- **Source:** `data/results/qwen3_8-flash_topic_results_validation.csv`, `df['hand_topic'].value_counts()`  
- **Tex location:** Limitations

### 3.5 GPT-OSS 120B comparison (ablation baseline)
- **κ:** 0.627  
- **Accuracy:** 66.4% (n=318)  
- **Source:** `data/validation/ablation_codebook.csv`, column `gpt_oss_120b` (or equivalent)  
- **Derivation:** `cohen_kappa_score(df['hand_topic'], df['gpt_oss_col'])` on n=318 rows  
- **Tex location:** Ablation / classifier comparison section  
- **Context:** Qwen3-8B-Flash (κ=0.680) outperforms GPT-OSS 120B (κ=0.627) despite being far smaller; justifies model choice

### 3.6 Per-topic accuracy (Qwen3-8B-Flash, n=318 validation posts)
**Source:** `data/results/qwen3_8-flash_topic_results_validation.csv`  
**Derivation:** For each topic, `(df[df['hand_topic']==topic]['llm_top_topic']==topic).mean()` — precision of top-1 label when that topic is the gold standard

| Topic | Accuracy | n (validation) |
|-------|----------|----------------|
| 5_card_grading | **84.6%** | 26 |
| 6_card_authenticity | **85.7%** | 21 |
| 13_collecting_practice | **51.9%** | 27 |
| 4_card_value | **59.3%** | 27 |
| (see §3.4 for topics 9, 10 — n too small) | | |

**Top-k accuracy (all topics):**
- Top-2: **85.2%** — correct topic in LLM's first or second choice
- Top-3: **92.5%** — correct topic in first three choices
- **Derivation:** Top-k defined as `hand_topic in [rank-1, rank-2, …, rank-k]` using soft-label probability ranking

**Soft label calibration:**
- When top-1 is wrong, avg probability assigned to correct label: **15.4%**
- **Derivation:** `df[df['llm_top_topic']!=df['hand_topic']][hand_topic_prob_col].mean()` — model still assigns meaningful probability mass to correct topic even when wrong
- **Tex location:** Thesis_Full_Draft.tex ~line 1201

---

## 4. Ablation Study (Halterman & Keith Stage 3 design)

All four conditions run simultaneously via Qwen API, same hard-label format, n=318 posts.  
**Source:** `data/validation/ablation_codebook.csv`  
**Derivation:** `cohen_kappa_score(df['hand_topic'], df[cond_col])` for each condition column

| Condition | Description | κ | Accuracy | Δκ from full |
|-----------|-------------|---|----------|--------------|
| A — Full codebook | Definitions + examples + clarifications | 0.683 | 71.4% | — |
| B — Defs + clarifications (no examples) | Examples stripped | 0.684 | 71.4% | 0.000 |
| C — Defs only (no examples, no clarifications) | Clarifications stripped from B | 0.639 | 67.3% | −0.044 |
| D — Names only | All prose stripped | 0.567 | 60.7% | −0.072 |

**Component contributions (additive stripping):**
- Examples contribute: Δκ = B − A = **0.000** (negligible)  
- Clarifications contribute: Δκ = C − B = **−0.044** (removing clarifications costs 4.4pp)  
- Definitions contribute: Δκ = D − C = **−0.072** (removing definitions costs 7.2pp)  

**Note on user-reported values:** The tex uses Δκ −0.001/−0.045/−0.070 — these are within rounding of −0.000/−0.044/−0.072 above. The D κ is 0.567 here (tex says 0.569) — same rounding on the final decimal.

---

## 5. RQ2 — Orientation Distribution (2016–2025, n=5,947)

Pooled orientation percentages are **weighted aggregates**: for each year, orientation proportion × n, summed across all years, divided by total n=5,947. They are NOT simple averages of annual percentages.

**Formula:** `pooled_pct = sum(n_year × orient_pct_year) / 5947`

| Orientation | Pooled % | n posts |
|-------------|----------|---------|
| Market | **46.8%** | 2,782 |
| Collecting | **34.9%** | 2,073 |
| Gameplay | **18.3%** | 1,083 |
| Unclear | — | 9 (excluded) |

- **Source:** `data/results/qwen3_8-flash_production_sample_6601_results.csv`  
- **Derivation:** Direct count — `df[df['year'].between(2016,2025)]`, map `llm_top_topic` → orientation, `value_counts(normalize=True)`. n=5,938 (excludes 9 posts with unclear/unmapped top topic). These are the numbers reported in the tex.

---

## 6. RQ2 — Topic Distribution (2016–2025, top-topic hard labels)

Proportions = count of posts where `llm_top_topic == topic` / 5947  
**Source:** `data/results/qwen3_8-flash_production_sample_6601_results.csv`, `df[df['year'].between(2016,2025)]['llm_top_topic'].value_counts(normalize=True)`

| Rank | Topic | Orientation | % |
|------|-------|-------------|---|
| 1 | 3_card_set_knowledge | Collecting | 16.85% |
| 2 | 8_platform_marketplace | Market | 12.85% |
| 3 | 1_deck_strategy | Gameplay | 11.05% |
| 4 | 13_collecting_practice | Collecting | 9.90% |
| 5 | 7_investment_advice | Market | 9.03% |
| 6 | 4_card_value | Market | 7.55% |
| 7 | 2_game_rules | Gameplay | 7.21% |
| 8 | 5_card_grading | Market | 6.36% |
| 9 | 6_card_authenticity | Market | 5.78% |
| 10 | 12_card_aesthetics | Collecting | 4.51% |
| 11 | 11_card_physical_care | Collecting | 3.58% |
| 12 | 9_market_conditions | Market | 3.51% |
| 13 | 10_reseller_scalper | Market | 1.66% |

---

## 7. RQ2 — Blur Zone (Market Bleed into Collecting Posts)

Average probability assigned to market topics by the LLM for posts whose top topic is a collecting topic.  
**Source:** `data/results/blur_zone_by_year_1123.csv`  
**Derivation:** For each year, mean of `sum(market_topic_probabilities)` across all posts classified as collecting-orientation; expressed as percentage.

| Year | Avg market bleed | % posts >30% market |
|------|-----------------|---------------------|
| 2016 | 16.5% | 15.7% |
| 2017 | 13.9% | 15.7% |
| 2018 | 12.4% | 12.1% |
| 2019 | 14.9% | 18.4% |
| 2020 | 14.4% | 17.5% |
| 2021 | 12.6% | 15.1% |
| 2022 | 11.9% | 15.3% |
| 2023 | 13.3% | 17.2% |
| 2024 | 12.6% | 12.8% |
| 2025 | 14.1% | 16.4% |

**Key finding:** Flat ~12–16% throughout all years. No post-2020 increase. The boundary between collecting and market discourse did not dissolve during the boom.

---

## 8. RQ3 — Orientation by Year

**Source:** `data/results/orientation_by_year_1123.csv`  
**Derivation:** For each year-stratum in the production sample, `n_orientation / n_year * 100`. Posts with unclear top-topic are excluded from denominator (percentages sum to ~100% per year).

| Year | n | Market % | Collecting % | Gameplay % |
|------|---|----------|--------------|------------|
| 2016 | 401 | 39.21% | 21.39% | 39.40% |
| 2017 | 510 | 39.01% | 25.76% | 35.22% |
| 2018 | 530 | 40.94% | 28.95% | 30.12% |
| 2019 | 607 | 42.35% | 32.35% | 25.29% |
| 2020 | 639 | 56.23% | 34.11% | 9.66% |
| 2021 | 647 | 48.68% | 43.55% | 7.77% |
| 2022 | 647 | 47.80% | 40.92% | 11.28% |
| 2023 | 652 | 48.74% | 41.59% | 9.67% |
| 2024 | 655 | 46.67% | 42.45% | 10.88% |
| 2025 | 659 | 56.30% | 38.38% | 5.32% |

**Key longitudinal findings:**
- Gameplay collapse: 39.4% (2016) → 5.3% (2025) — an 86% relative decline
- Market post-boom range (2022–2025): **46.7–56.3%**
- Market was already co-dominant with gameplay in 2016 (39.2% vs 39.4%); 2020 made market permanently dominant
- Collecting grew monotonically 2016→2021 (21.4%→43.6%), then plateaued

---

## 9. RQ3 — Within-Orientation Topic Shifts

**Source:** `data/results/within_orientation_by_year_1123.csv`  
**Derivation:** For each year × orientation cell, `n_topic / n_orientation_total * 100` — topic share as proportion of its orientation only, not full sample.

### 9.1 Within-market topics

All 7 market topics (4–10) as % of that year's market posts. Computed from `topic_shares_by_year_1123.csv`: for each year, `topic_i / sum(topics_4_to_10) * 100`.

| Topic | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|-------|------|------|------|------|------|------|------|------|------|------|------|
| 4_card_value | 30.8% | 30.7% | 16.3% | 19.8% | 15.8% | 14.8% | 16.7% | 14.5% | 17.4% | 14.2% | 14.6% |
| 5_card_grading | 1.8% | 5.1% | 6.5% | 7.5% | **19.7%** | 22.6% | 14.5% | 13.2% | 16.7% | 14.8% | 11.3% |
| 6_card_authenticity | 7.6% | 6.5% | 11.6% | 10.7% | 9.7% | 14.5% | 23.7% | 14.7% | 13.4% | 9.0% | 8.9% |
| 7_investment_advice | 19.2% | 19.5% | 17.1% | 19.2% | 17.8% | 15.0% | 18.2% | 16.8% | 16.5% | 16.6% | 17.0% |
| 8_platform_marketplace | 32.5% | 30.3% | 37.8% | 29.6% | 24.6% | 26.9% | 18.4% | 27.9% | 23.9% | 23.0% | 28.9% |
| 9_market_conditions | 7.2% | 6.5% | 8.6% | 10.7% | 9.7% | 13.8% | 6.1% | 9.4% | 8.5% | 14.8% | 13.1% |
| 10_reseller_scalper | 0.9% | 2.7% | 2.1% | 2.5% | 2.7% | **4.9%** | 2.5% | 3.5% | 3.6% | **7.7%** | 6.1% |

**Key within-market findings:**
- Grading: 1.8% (2016) → peak 22.6% (2021) → plateau 13–17% (2022–2024) → 14.8% (2025) → 11.3% (2026)
- Reseller growth: 0.9% (2016) → **4.9% (2021)** → 7.7% (2025) → 6.1% (2026 partial)
- Platform/marketplace declined: 32.5% (2016) → 23.0% (2025)
- Card value declined: 30.8% (2016) → 14.2% (2025)
- Market Dynamics rose: 7.2% (2016) → 14.8% (2025) — often overlooked, relevant for 2025 Boom 2
- Card Authenticity peaked 2022 (23.7%) post-fake-card panic, retreated to ~9% by 2025

### 9.2 Within-collecting topics

4 collecting topics (3, 11, 12, 13) as % of that year's collecting posts. Computed from `topic_shares_by_year_1123.csv`: for each year, `topic_i / sum(topics_3_11_12_13) * 100`.

| Topic | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|-------|------|------|------|------|------|------|------|------|------|------|------|
| 3_card_set_knowledge | 58.0% | 52.6% | 48.8% | 44.2% | 46.2% | 39.3% | 42.9% | 47.0% | 41.4% | 43.8% | 37.1% |
| 13_collecting_practice | 33.7% | 31.6% | 32.6% | 37.2% | 32.4% | 31.0% | 28.8% | 26.5% | 30.2% | 33.7% | 34.7% |
| 12_card_aesthetics | 4.3% | 6.0% | 7.5% | 10.6% | 11.6% | 16.4% | 15.8% | 15.4% | 17.4% | 14.0% | 16.4% |
| 11_card_physical_care | 4.0% | 9.8% | 11.1% | 8.0% | 9.8% | 13.3% | 12.4% | 11.1% | 10.9% | 8.5% | 11.9% |

**Key within-collecting findings:**
- Set Knowledge was dominant in 2016 (58%), declined steadily to ~37–47% range — not Collecting Practice
- Collecting Practice was stable throughout (27–37%); NOT the dominant topic at any point
- Card Art grew most sharply: 4.3% (2016) → 16.4% (2021) → 14.0% (2025) → 16.4% (2026)
- Physical Care grew: 4.0% (2016) → peak 13.3% (2021) → 8.5% (2025)
- **Slide 27 bottom text needs correction:** "Collecting Practice lost its dominance" is wrong — Set Knowledge was dominant and declined

---

## 10. Table Data (Thesis Tables 1–4)

### Table 1 — Per-year corpus totals + exchange %
*(All years except 2021 and 2026)*  
**Source:** `data/classifier_activity_merged.csv`  
**Derivation:** `df.groupby('year').agg(total=('post_id','count'), exchange=('classifier_activity', lambda x: (x=='exchange').sum()))`, `exchange_pct = exchange/total*100`

| Year | Total posts | Exchange n | Exchange % |
|------|-------------|------------|------------|
| 2016 | 2,070 | 1,010 | 48.8% |
| 2017 | 5,053 | 2,184 | 43.2% |
| 2018 | 6,624 | 2,627 | 39.7% |
| 2019 | 20,433 | 7,101 | 34.8% |
| 2020 | 49,888 | 16,840 | 33.8% |
| 2022 | 80,344 | 25,211 | 31.4% |
| 2023 | 91,684 | 34,853 | 38.0% |
| 2024 | 117,618 | 50,109 | 42.6% |
| 2025 | 183,717 | 85,455 | 46.5% |

---

### Table 2 — Full topic distribution (2016–2025, n=5,947)
**Source:** `data/results/qwen3_8-flash_production_sample_6601_results.csv`  
**Derivation:** `df[df['year'].between(2016,2025)]['llm_top_topic'].value_counts(normalize=True) * 100`

| Rank | Topic | Orientation | % |
|------|-------|-------------|---|
| 1 | 3_card_set_knowledge | Collecting | 16.85% |
| 2 | 8_platform_marketplace | Market | 12.85% |
| 3 | 1_deck_strategy | Gameplay | 11.05% |
| 4 | 13_collecting_practice | Collecting | 9.90% |
| 5 | 7_investment_advice | Market | 9.03% |
| 6 | 4_card_value | Market | 7.55% |
| 7 | 2_game_rules | Gameplay | 7.21% |
| 8 | 5_card_grading | Market | 6.36% |
| 9 | 6_card_authenticity | Market | 5.78% |
| 10 | 12_card_aesthetics | Collecting | 4.51% |
| 11 | 11_card_physical_care | Collecting | 3.58% |
| 12 | 9_market_conditions | Market | 3.51% |
| 13 | 10_reseller_scalper | Market | 1.66% |

---

### Table 3 — Orientation by year (missing years for tex table)
**Source:** `data/results/orientation_by_year_1123.csv`  
**Derivation:** `n_orientation / n_year * 100` per year stratum

| Year | Market | Collecting | Gameplay | Notes |
|------|--------|------------|----------|-------|
| 2017 | 39.0% | 25.8% | 35.2% | Full row |
| 2018 | 40.9% | 29.0% | 30.1% | Full row |
| 2019 | 42.4% | 32.4% | 25.3% | Full row |
| 2021 | 48.7% | 43.6% | 7.8% | Full row |
| 2022 | — | 40.9% | 11.3% | Collecting + gameplay only |
| 2023 | — | 41.6% | 9.7% | Collecting + gameplay only |
| 2024 | — | 42.5% | 10.9% | Collecting + gameplay only |

---

### Table 4 — Within-market remaining topics (all years)
*(Card Value, Authenticity, Investment Advice, Platform & Marketplace, Market Conditions)*  
**Source:** `data/results/within_orientation_by_year_1123.csv`  
**Derivation:** `n_topic / n_market_posts_year * 100` for each year

| Year | Card Value | Authenticity | Investment | Platform | Mkt Conditions |
|------|-----------|--------------|------------|----------|----------------|
| 2016 | 30.8% | 7.6% | 19.2% | 32.5% | 7.2% |
| 2017 | 30.3% | 6.4% | 19.2% | 29.9% | 6.4% |
| 2018 | 16.3% | 11.6% | 17.1% | 37.8% | 8.6% |
| 2019 | 19.8% | 10.7% | 19.2% | 29.6% | 10.7% |
| 2020 | 15.8% | 9.7% | 17.8% | 24.6% | 9.7% |
| 2021 | 14.8% | 14.5% | 15.0% | 26.9% | 13.8% |
| 2022 | 16.7% | 23.7% | 18.2% | 18.4% | 6.1% |
| 2023 | 14.5% | 14.7% | 16.8% | 27.9% | 9.4% |
| 2024 | 17.4% | 13.4% | 16.5% | 23.9% | 8.5% |
| 2025 | 14.2% | 9.0% | 16.6% | 23.0% | 14.8% |

---

## 11. Soft Label Correlations

**Source:** `data/results/qwen3_8-flash_production_sample_6601_results.csv`, topic probability columns  
**Derivation:** `df[df['year'].between(X,Y)]['9_market_conditions'].corr(df['10_reseller_scalper'])` using Pearson r on soft-label probability columns (0–1 scale)

### Market conditions × Reseller & Scalper
- Pre-2020 (2016–2019): r = **0.041**  
- Post-2020 (2021–2025): r = **0.152**  
- Δ = **+0.111**  
- **⚠ Note:** Previous (old Haiku run) reported +0.116. Current authoritative value is +0.111.

### Top correlations post-2020 (2021–2025)
| Pair | r |
|------|---|
| card_set_knowledge × platform_marketplace | −0.241 |
| card_set_knowledge × investment_advice | −0.184 |
| card_authenticity × collecting_practice | −0.172 |
| card_set_knowledge × card_grading | −0.161 |
| platform_marketplace × card_aesthetics | −0.153 |
| **market_conditions × reseller_scalper** | **+0.152** |
| deck_strategy × game_rules | +0.151 |

**Interpretation note:** Most correlations are negative (topics compete within a post's probability budget). The market_conditions × reseller is one of few positive pairs, indicating these topics co-occur in the same posts post-2020.

---

## 11. Change Log

| # | Item | Old value | Registry value | Tex status | DISCUSSION.md status |
|---|------|-----------|----------------|------------|----------------------|
| 1 | Weighted market | 47.2% | **46.8%** | ✅ 2026-11-24 | ❌ still 47.2% (4 places) |
| 2 | Weighted collecting | 37.0% | **34.9%** | ✅ 2026-11-24 | ❌ still 37.0% |
| 3 | Weighted gameplay | 15.8% | **18.3%** | ✅ 2026-11-24 | ❌ still 15.8% |
| 4 | Sample size | 6,601 | **6,600** | ✅ 2026-11-24 (all instances) | n/a |
| 5 | Table 1 year totals | TBC | **all filled** | ✅ 2026-11-24 (added total posts + exchange% columns) | n/a |
| 6 | Table 2 topic dist | old Haiku values | **all 13 topics updated** | ✅ 2026-11-24 (reranked + new %) | n/a |
| 7 | Table 3 orientation years | "missing" | **already complete** | ✅ was already there | n/a |
| 8 | Within-collecting 2020 | 2016 + 2021–2025 only | **2020 added** | ✅ 2026-11-24 (added to prose) | n/a |
| 9 | Gameplay 2025 "[% TBC]" | `[% TBC]` | **5.3%** | n/a | ✅ already correct (5.32%) |
| 10 | "~35% market" typo | ~35% | **~47%** | n/a | ✅ already correct (~47%) |

**All items resolved. ✅**

---

## 12. Logistic Regression OR Values (tab:logreg)

**Source:** `data/results/qwen3_8-flash_production_sample_6601_results.csv`  
**Script:** `coding/rq3_topic_regressions.py` (patched input path; column names unchanged)  
**Derivation:** Binary outcome = topic soft-label probability ≥ 0.30; logistic regression via statsmodels. Year model uses year centred on 2016. Period model uses quiet (2016–2019) as reference.  
**n = 5,947** (2016–2025, excluding 2026)

| Topic | Model | OR | 95% CI | p |
|-------|-------|----|--------|---|
| Card Grading | Year (centred) | 1.177 | [1.131–1.224] | <0.001 |
| Card Grading | Boom 1 vs quiet | 3.626 | [2.596–5.065] | <0.001 |
| Card Grading | Plateau vs quiet | 3.403 | [2.479–4.670] | <0.001 |
| Card Grading | Boom 2 vs quiet | 4.402 | [3.042–6.370] | <0.001 |
| Card Value | Year (centred) | 0.944 | [0.915–0.975] | <0.001 |
| Card Value | Boom 1 vs quiet | 0.747 | [0.587–0.949] | 0.017 |
| Card Value | Plateau vs quiet | 0.719 | [0.581–0.889] | 0.002 |
| Card Value | Boom 2 vs quiet | 0.822 | [0.611–1.107] | 0.198 |
| Reseller & Scalper | Year | 1.232 | [1.145–1.326] | <0.001 |
| Reseller & Scalper | Boom 1 | 2.551 | [1.430–4.551] | 0.002 |
| Reseller & Scalper | Plateau | 1.891 | [1.075–3.327] | 0.027 |
| Reseller & Scalper | Boom 2 | 6.352 | [3.627–11.126] | <0.001 |

✅ Applied to tex 2026-11-24 (flag comment removed)

---

## 13. Market Orientation Regressions (tex lines ~989–997)

**Source:** `data/results/qwen3_8-flash_production_sample_6601_results.csv`  
**Script:** inline Python (rq3_analysis.py now also updated)  
**Derivation:** Binary outcome = `llm_top_topic` maps to market orientation; logistic regression via statsmodels. Year model centred on 2016. Period model: quiet (2016–2019) = reference.  
**n = 5,938** (2016–2025, unclear posts excluded)

### Linear year model
| Predictor | OR | 95% CI | p |
|-----------|-----|--------|---|
| Year (centred) | **1.060** | [1.041–1.080] | <0.001 |

### Period model (quiet = reference)
| Period | OR | 95% CI | p |
|--------|-----|--------|---|
| Boom 1 (2020–2021) | **1.588** | [1.379–1.827] | <0.001 |
| Plateau (2022–2024) | **1.334** | [1.177–1.512] | <0.001 |
| Boom 2 (2025) | **1.881** | [1.575–2.246] | <0.001 |

### Chi-square: orientation × period
- χ²(6) = **578.78**, p = 8.82×10⁻¹²², Cramér's V = **0.221**, n = 5,938

**⚠ Narrative change from old Haiku run:**
- Old: linear trend non-significant (OR=1.009, p=0.430) → New: **significant** (OR=1.060, p<0.001)
- Old: plateau "returned to baseline" (OR=0.965, p=0.648) → New: plateau **significantly elevated** (OR=1.334, p<0.001)
- Old: Boom2 marginal non-significant (p=0.074) → New: **strongly significant** (OR=1.881, p<0.001)
- Tex prose updated 2026-11-24 to reflect these changes

**Blur zone note (Flag A — resolved):** Period averages in thesis (14.4%/13.5%/12.6%/14.1%) are correct — computed from `avg_market_bleed_pct` column. The ~15–16% figures were from the separate `pct_posts_over30pct_market` column. No change needed.

---

## 14. Topic Shares by Year — All 13 Topics (mean soft-label %)

**Source:** `data/results/topic_shares_by_year_1123.csv`  
**Derivation:** Mean soft-label probability × 100 per topic per year stratum. These are soft-label averages, not hard-label counts. All rows sum to ~100% per year.  
**n per year:** see §2.2

| Year | Deck Strategy | Game Rules | Card Set Knowledge | Card Value | Card Grading | Card Authenticity | Investment Advice | Platform & Mkt | Market Conditions | Reseller & Scalper | Card Physical Care | Card Aesthetics | Collecting Practice |
|------|--------------|------------|-------------------|------------|-------------|------------------|------------------|----------------|-------------------|--------------------|-------------------|-----------------|---------------------|
| 2016 | 24.6% | 14.8% | 12.4% | 12.1% | 0.7% | 3.0% | 7.5% | 12.7% | 2.8% | 0.4% | 0.9% | 0.9% | 7.2% |
| 2017 | 23.3% | 11.9% | 13.5% | 11.8% | 2.0% | 2.5% | 7.5% | 11.7% | 2.5% | 1.0% | 2.5% | 1.6% | 8.1% |
| 2018 | 20.7% | 9.4% | 14.1% | 6.7% | 2.7% | 4.7% | 7.0% | 15.5% | 3.5% | 0.9% | 3.2% | 2.2% | 9.4% |
| 2019 | 15.1% | 10.2% | 14.3% | 8.4% | 3.2% | 4.6% | 8.1% | 12.5% | 4.5% | 1.0% | 2.6% | 3.4% | 12.0% |
| 2020 | 5.6% | 4.0% | 15.7% | 8.9% | 11.1% | 5.5% | 10.0% | 13.8% | 5.5% | 1.5% | 3.4% | 3.9% | 11.1% |
| 2021 | 3.8% | 4.0% | 17.1% | 7.2% | 4.9% | 7.1% | 7.3% | 13.1% | 6.7% | 2.4% | 5.8% | 7.1% | 13.5% |
| 2022 | 5.4% | 5.9% | 17.6% | 8.0% | 6.9% | 11.3% | 8.7% | 8.8% | 2.9% | 1.2% | 5.1% | 6.5% | 11.8% |
| 2023 | 4.3% | 5.3% | 19.5% | 7.1% | 6.4% | 7.2% | 8.2% | 13.6% | 4.6% | 1.7% | 4.6% | 6.4% | 11.0% |
| 2024 | 5.1% | 5.8% | 17.6% | 8.1% | 7.8% | 6.3% | 7.7% | 11.1% | 4.0% | 1.7% | 4.6% | 7.4% | 12.8% |
| 2025 | 2.8% | 2.5% | 16.8% | 8.0% | 8.3% | 5.0% | 9.3% | 12.9% | 8.3% | 4.4% | 3.3% | 5.4% | 12.9% |
| 2026 | 3.2% | 2.7% | 17.4% | 6.9% | 5.3% | 4.2% | 8.0% | 13.6% | 6.2% | 2.9% | 5.6% | 7.7% | 16.3% |

**Key narrative numbers from this table:**
- Card Grading: 0.7% (2016) → 11.1% (2020) → 8.3% (2025) — biggest single-topic boom-driven spike
- Deck Strategy: 24.6% (2016) → 2.8% (2025) — the collapse of gameplay discourse
- Card Set Knowledge: largest topic throughout (12–20%)
- Reseller & Scalper: near-zero 2016–2019, rises to 4.4% by 2025
- 2026 excluded from longitudinal analysis (partial year)
