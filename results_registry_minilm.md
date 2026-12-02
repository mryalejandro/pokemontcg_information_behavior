# Results Registry — MiniLM + LogReg Classifier
*Single source of truth for all reported numbers. Each entry gives the value, its source file, and the exact derivation.*

**Last updated:** 2026-12-02 (locked to run2)
**Activity classifier:** `classifier_activity_fullcorpus_minilm_logreg4.csv` (4 feat + MiniLM static embeddings + LogReg, κ=0.868)
**Production run:** `qwen_minilm_6594_results.csv` — **RUN 2 CANONICAL, n=6,594, zero exclusions**
**Replaces:** `results_registry_svm.md` (SVM extended, κ=0.762)

**Orientation method:** topic-based mapping — argmax topic → orientation via fixed codebook rule:
- Gameplay: topics 1–2
- Collecting: topics 3, 11, 12, 13
- Market: topics 4–10

---

## 1. Corpus Counts

### 1.1 Total corpus
- **Value:** 740,039 posts
- **Source:** `classifier_activity_fullcorpus_minilm_logreg4.csv`
- **Derivation:** `len(df)` — same input corpus as SVM run; unchanged
- **Status:** ✅ VERIFIED

### 1.2 Exchange posts
- **Value:** 282,032 (38.1%)
- **Source:** `classifier_activity_fullcorpus_minilm_logreg4.csv`
- **Derivation:** `df[df['classifier_activity']=='exchange'].count()` → 282,032; `282032/740039*100 = 38.1%`
- **Status:** ✅ VERIFIED

### 1.3 Publish posts
- **Value:** 458,007 (61.9%)
- **Derivation:** `740039 - 282032 = 458007`
- **Status:** ✅ VERIFIED

### 1.4 Year-by-year corpus totals + exchange counts
- **Status:** ✅ VERIFIED

| Year | Total posts | Exchange n | Exchange % |
|------|-------------|------------|------------|
| 2016 | 2,070 | 1,011 | 48.8% |
| 2017 | 5,053 | 2,152 | 42.6% |
| 2018 | 6,624 | 2,568 | 38.8% |
| 2019 | 20,433 | 6,835 | 33.5% |
| 2020 | 49,888 | 16,809 | 33.7% |
| 2021 | 93,044 | 23,425 | 25.2% |
| 2022 | 80,344 | 25,957 | 32.3% |
| 2023 | 91,684 | 34,712 | 37.9% |
| 2024 | 117,618 | 49,196 | 41.8% |
| 2025 | 183,717 | 80,252 | 43.7% |
| 2026* | 89,564 | 39,115 | 43.7% |
| **Total** | **740,039** | **282,032** | **38.1%** |

*2026 = partial year (Jan–Nov 1).

---

## 2. Production Sample

### 2.1 Sample size
- **Value:** 6,594 (run 2 — canonical)
- **Note:** Run 1 had 5 API failures (n=6,589) and is superseded. All thesis figures use run 2 (n=6,594).
- **Status:** ✅ VERIFIED

### 2.2 Sample per year
| Year | n sampled |
|------|-----------|
| 2016 | 401 |
| 2017 | 508 |
| 2018 | 528 |
| 2019 | 605 |
| 2020 | 639 |
| 2021 | 646 |
| 2022 | 648 |
| 2023 | 652 |
| 2024 | 655 |
| 2025 | 659 |
| 2026 | 653 |
| **Total** | **6,594** |

---

## 3. Classifier Validation

### 3.1 Activity classifier (exchange vs publish)
- **κ:** 0.868 | **Accuracy:** 93.6% | **n validation:** 220 (drawn independently of 550 training posts, zero overlap)
- **Classifier:** 4 feature types (TF-IDF, WordNet, POS, metadata) + MiniLM static embeddings + Logistic Regression
- **Status:** ✅ VERIFIED

### 3.2 Topic classifier κ (Qwen, n=333 effective validation set)
- **κ (topic):** 0.729 | **Accuracy (topic):** 75.7%
- **κ (orientation):** 0.826 | **Accuracy (orientation):** 89.2%
- **Derivation:** 363 drawn (FPC 95% CI ±5%, N=6,594, proportional stratification, seed=99); 30 excluded (insufficient context); κ on 333 matched pairs
- **Status:** ✅ VERIFIED

### 3.3 Ablation study (n=318, same LLM, 4 conditions)

| Condition | κ | Agreement | Δκ vs full |
|-----------|---|-----------|------------|
| A — Full codebook | 0.683 | 71.4% | — |
| B — Defs + clarifications (no examples) | 0.684 | 71.4% | +0.001 |
| C — Definitions only | 0.639 | 67.3% | −0.044 |
| D — Names only | 0.567 | 60.9% | −0.116 |

- **Source:** `data/validation/ablation_codebook.csv`
- **Status:** ✅ VERIFIED

### 3.4 LLM classification consistency (run 1 vs run 2)
- **Topic κ:** 0.877 (observed agreement 88.9%)
- **Orientation κ:** 0.920 (observed agreement 95.1%)
- **n matched pairs:** 6,589 (run 1 had 5 failures; matched on post_id)
- **Status:** ✅ VERIFIED

---

## 4. RQ2 — Topic Distribution (all 11 years, n=6,594)

- **Source:** `qwen_minilm_6594_results.csv`, `llm_top_topic` column
- **Status:** ✅ VERIFIED (computed 2026-12-02)

| Rank | Topic | Orientation | n | % |
|------|-------|-------------|---|---|
| 1 | 3_card_set_knowledge | Collecting | 1,119 | 17.0% |
| 2 | 8_platform_marketplace | Market | 818 | 12.4% |
| 3 | 1_deck_strategy | Gameplay | 665 | 10.1% |
| 4 | 7_investment_advice | Market | 639 | 9.7% |
| 5 | 13_collecting_practice | Collecting | 610 | 9.3% |
| 6 | 4_card_value | Market | 575 | 8.7% |
| 7 | 6_card_authenticity | Market | 465 | 7.1% |
| 8 | 5_card_grading | Market | 441 | 6.7% |
| 9 | 2_game_rules | Gameplay | 440 | 6.7% |
| 10 | 11_card_physical_care | Collecting | 297 | 4.5% |
| 11 | 12_card_aesthetics | Collecting | 271 | 4.1% |
| 12 | 9_market_conditions | Market | 184 | 2.8% |
| 13 | 10_reseller_scalper | Market | 70 | 1.1% |

**Orientation raw counts (topic-based):**
- Market: 3,192 (48.4%)
- Collecting: 2,297 (34.8%)
- Gameplay: 1,105 (16.8%)

---

## 5. RQ2 — Weighted Aggregate Orientation

- **Status:** ✅ VERIFIED (computed 2026-12-02)
- **Method:** per-year exchange N (§1.4) × per-year orientation % (§6), summed

| Scope | Market | Collecting | Gameplay |
|-------|--------|------------|----------|
| 2016–2026 (all, **used in thesis**) | **52.6%** | **38.6%** | **8.8%** |
| 2016–2025 (excl partial 2026) | 52.7% | 38.1% | 9.1% |

**Thesis uses the 2016–2026 figures: Market 52.6%, Collecting 38.6%, Gameplay 8.8%.**

---

## 6. RQ3 — Orientation by Year

- **Status:** ✅ VERIFIED (computed 2026-12-02 from run2)
- **Source:** `qwen_minilm_6594_results.csv`, topic-based orientation mapping

| Year | n | Market % | Collecting % | Gameplay % |
|------|---|----------|--------------|------------|
| 2016 | 401 | 41.6% | 15.7% | 42.6% |
| 2017 | 508 | 38.0% | 23.2% | 38.8% |
| 2018 | 528 | 36.0% | 29.4% | 34.7% |
| 2019 | 605 | 42.0% | 29.1% | 28.9% |
| 2020 | 639 | 55.6% | 33.3% | 11.1% |
| 2021 | 646 | 50.9% | 41.8% | 7.3% |
| 2022 | 648 | 49.2% | 41.8% | 9.0% |
| 2023 | 652 | 49.5% | 40.8% | 9.7% |
| 2024 | 655 | 53.9% | 36.8% | 9.3% |
| 2025 | 659 | 56.4% | 38.2% | 5.3% |
| 2026* | 653 | 51.6% | 41.7% | 6.7% |

*2026 partial year.

---

## 7. RQ3 — Within-Orientation Topic Shifts

- **Status:** ✅ VERIFIED (computed 2026-12-02 from run2)
- **Source:** `qwen_minilm_6594_results.csv`

### Within-Market (% of market-oriented posts per year)

| Year | Card Value | Grading | Authenticity | Investment | Platform/Mkt | Mkt Conditions | Reseller |
|------|-----------|---------|--------------|------------|--------------|----------------|---------|
| 2016 | 37.1% | 0.6% | 5.4% | 21.0% | 33.5% | 1.8% | 0.6% |
| 2017 | 30.6% | 3.6% | 9.3% | 18.7% | 32.1% | 4.7% | 1.0% |
| 2018 | 15.3% | 5.3% | 11.6% | 22.6% | 39.5% | 4.7% | 1.1% |
| 2019 | 17.7% | 8.7% | 10.6% | 22.8% | 33.1% | 6.7% | 0.4% |
| 2020 | 14.4% | 20.3% | 18.3% | 20.3% | 20.8% | 4.2% | 1.7% |
| 2021 | 14.3% | 10.3% | 20.7% | 18.5% | 21.0% | 10.0% | 5.2% |
| 2022 | 20.1% | 14.4% | 22.6% | 17.2% | 21.9% | 3.4% | 0.3% |
| 2023 | 13.0% | 16.7% | 20.1% | 21.1% | 24.1% | 4.3% | 0.6% |
| 2024 | 17.8% | 22.9% | 13.0% | 22.9% | 17.3% | 4.2% | 1.7% |
| 2025 | 14.0% | 20.7% | 11.0% | 15.1% | 26.3% | 8.3% | 4.6% |
| 2026 | 18.1% | 11.0% | 9.5% | 22.0% | 27.0% | 8.0% | 4.5% |

### Within-Collecting (% of collecting-oriented posts per year)

| Year | Card & Set Knowledge | Physical Care | Aesthetics | Collecting Practice |
|------|---------------------|---------------|------------|---------------------|
| 2016 | 58.7% | 1.6% | 4.8% | 34.9% |
| 2017 | 54.2% | 11.0% | 4.2% | 30.5% |
| 2018 | 51.6% | 10.3% | 10.3% | 27.7% |
| 2019 | 52.8% | 14.8% | 8.0% | 24.4% |
| 2020 | 54.9% | 10.8% | 11.7% | 22.5% |
| 2021 | 47.4% | 16.3% | 11.5% | 24.8% |
| 2022 | 49.4% | 15.9% | 11.4% | 23.2% |
| 2023 | 50.0% | 13.9% | 14.3% | 21.8% |
| 2024 | 44.0% | 10.8% | 13.3% | 32.0% |
| 2025 | 50.8% | 12.7% | 9.5% | 27.0% |
| 2026 | 36.4% | 13.2% | 19.1% | 31.2% |

### Within-Gameplay (% of gameplay-oriented posts per year)

| Year | Deck Strategy | Game Rules |
|------|--------------|------------|
| 2016 | 60.8% | 39.2% |
| 2017 | 59.9% | 40.1% |
| 2018 | 65.6% | 34.4% |
| 2019 | 56.0% | 44.0% |
| 2020 | 66.2% | 33.8% |
| 2021 | 57.4% | 42.6% |
| 2022 | 51.7% | 48.3% |
| 2023 | 47.6% | 52.4% |
| 2024 | 62.3% | 37.7% |
| 2025 | 54.3% | 45.7% |
| 2026 | 77.3% | 22.7% |

---

## 8. Market Orientation Regressions

- **Status:** ✅ VERIFIED
- **Source:** `rq3_regression_results.txt` + derived from §6 counts

### Chi-square (period × orientation)
- χ²(6) = 776.51, p < .001, Cramér's V = 0.243, n = 6,594
- Periods: pre-2020 (2016–2019), Boom 1 (2020–2021), Plateau (2022–2023), Boom 2 (2024–2026)

### Logistic regression — market orientation

**Model 1: Year (continuous)**
- OR = 1.063 per year, p < .001

**Model 2: Period dummies (reference = pre-2020)**

| Period | OR | p |
|--------|-----|---|
| Boom 1 (2020–2021) | 1.646 | < .001 |
| Plateau (2022–2023) | 1.424 | < .001 |
| Boom 2 (2024–2026) | 1.730 | < .001 |

### Topic-level regressions
- Card value ~ year: OR = 0.999, p = 0.49 (NOT significant — no trend)
- Reseller/scalper: boom period increase confirmed qualitatively; specific ORs not reported in thesis

---

## 9. Key Narrative Numbers (locked)

All of these appear verbatim in thesis text and trace directly to run2:

| Claim | Value | Source |
|-------|-------|--------|
| 2016 gameplay share | 42.6% | §6 |
| 2016 market share | 41.6% | §6 |
| 2016 collecting share | 15.7% | §6 |
| 2020 market spike | 55.6% | §6 |
| 2020 gameplay collapse | 11.1% | §6 |
| 2025 gameplay | 5.3% | §6 |
| 2026 gameplay | 6.7% | §6 |
| 2016 grading within market | 0.6% | §7 |
| 2020 grading within market | 20.3% | §7 |
| 2016 reseller within market | 0.6% | §7 |
| 2025 reseller within market | 4.6% | §7 |
| 2016 set knowledge within collecting | 58.7% | §7 |
| Weighted market aggregate | 52.6% | §5 |
| Weighted collecting aggregate | 38.6% | §5 |
| Weighted gameplay aggregate | 8.8% | §5 |
| Grading plateau range (2022–2023 only) | 14.4%–16.7% | §7 |
| Market range 2022–2026 (49.2–56.4%) | same range holds for 2022–2025 (excl. partial 2026) | §6 |

---

## 10. Absolute Gameplay Post Counts (Estimated)

- **Method:** per-year exchange N × gameplay % from §6

| Year | Exchange N | Gameplay % | Est. gameplay posts |
|------|-----------|------------|---------------------|
| 2016 | 1,011 | 42.6% | ~431 |
| 2017 | 2,152 | 38.8% | ~835 |
| 2018 | 2,568 | 34.7% | ~891 |
| 2019 | 6,835 | 28.9% | ~1,975 |
| 2020 | 16,809 | 11.1% | ~1,866 |
| 2021 | 23,425 | 7.3% | ~1,710 |
| 2022 | 25,957 | 9.0% | ~2,336 |
| 2023 | 34,712 | 9.7% | ~3,367 |
| 2024 | 49,196 | 9.3% | ~4,575 |
| 2025 | 80,252 | 5.3% | ~4,253 |

**Key finding:** absolute gameplay volume grew ~10x (431 → 4,253) even as its share collapsed from 42.6% to 5.3%.
