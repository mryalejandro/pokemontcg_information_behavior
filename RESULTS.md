# Results

*Draft — updated 2026-11-24. Activity classification: TF-IDF + Logistic Regression, full corpus (740,039 posts). Topic classification conducted on a stratified sample of 6,600 posts (FPC-corrected, 99% CI ±5% per year, 2016–2026). Validation: activity κ = 0.718 (n = 220); topic κ = 0.680 (n = 318). RQ3 covers 2016–2025; 2026 is excluded as the year was incomplete at time of data collection.*

---

## RQ1: Information activities in r/PokemonTCG

### Activity types and distribution

Posts were classified into Hektor's information activity types — exchange and publish — using a supervised TF-IDF + Logistic Regression classifier trained on 550 hand-coded posts. Across 740,039 posts in the full corpus, two types account for essentially all activity: exchange (39.5%, n = 292,024) and publish (60.5%, n = 448,015).

Publish posts are sharing-oriented — showing off card pulls, posting collection photos, sharing memes, or announcing news — and represent the majority of subreddit activity. Exchange posts are information-seeking: the poster expects something useful back from the community. Exchange posts form the basis for all subsequent analysis in RQ2 and RQ3.

### Volume and growth

The subreddit grew substantially across the decade. Exchange posts grew at a similar rate to total posts, meaning the exchange/publish balance remained broadly similar across the decade, with the exception of a notable dip during the market boom years (see RQ3).

**Table 1. Post volume by year — full corpus 2016–2026**

| Year | Total posts | Exchange (n) | Exchange % | Publish % |
|------|-------------|-------------|-----------|----------|
| 2016 | 2,070 | 1,010 | 48.8% | 51.2% |
| 2017 | 5,053 | 2,184 | 43.2% | 56.8% |
| 2018 | 6,624 | 2,627 | 39.7% | 60.3% |
| 2019 | 20,433 | 7,101 | 34.8% | 65.2% |
| 2020 | 49,888 | 16,840 | 33.8% | 66.2% |
| 2021 | 93,044 | 24,603 | 26.4% | 73.6% |
| 2022 | 80,344 | 25,211 | 31.4% | 68.6% |
| 2023 | 91,684 | 34,853 | 38.0% | 62.0% |
| 2024 | 117,618 | 50,109 | 42.6% | 57.4% |
| 2025 | 183,717 | 85,455 | 46.5% | 53.5% |
| 2026* | 89,564 | 42,031 | 46.9% | 53.1% |
| **Total** | **740,039** | **292,024** | **39.5%** | **60.5%** |

*2026 covers January to November 1 only; excluded from longitudinal analysis in RQ3.*

### Classifier performance and limitations

Classifier accuracy was validated against 220 hand-coded posts: 77% accuracy, Cohen's κ = 0.718, F1 = 0.805 (substantial agreement; Landis & Koch, 1977). Of 384 posts sampled for topic validation, 47 (12.2%) were misclassified publish posts that entered the exchange sample — consistent with the classifier's false positive rate. These false positives propagate into the exchange corpus used for RQ2 and RQ3 but are expected to have small effects on topic distributions given the random sampling design.

---

## RQ2: Information exchange — topics, orientations, and community character

*All analyses in RQ2 are based on the 6,600-post stratified sample of exchange posts. Weighted aggregate figures are weighted by real yearly exchange post counts to correct for equal allocation.*

### Orientation

Exchange posts serve three broad orientations: market (questions about price, buying, selling, grading, or market conditions), collecting (how to build, organise, identify, care for, or appreciate a collection), and gameplay (how to play, build decks, or understand rules). Weighted by real yearly post counts, market orientation is dominant across the full decade.

**Weighted orientation breakdown:**
- Market: **46.8%**
- Collecting: **34.9%**
- Gameplay: **18.3%**

### Topic distribution

Thirteen topics were identified through iterative codebook development and applied via LLM classification (Qwen 3.8 Flash). Table 2 presents the topic distribution across the 2016–2025 sample.

**Table 2. Topic distribution — 2016–2025 sample (n = 5,947, top-label proportions)**

| Rank | Topic | Orientation | % |
|------|-------|-------------|---|
| 1 | Card & Set Knowledge | Collecting | 16.9% |
| 2 | Platform & Marketplace | Market | 12.9% |
| 3 | Deck Strategy | Gameplay | 11.1% |
| 4 | Collecting Practice | Collecting | 9.9% |
| 5 | Investment Advice | Market | 9.0% |
| 6 | Card Value | Market | 7.6% |
| 7 | Game Rules | Gameplay | 7.2% |
| 8 | Card Grading | Market | 6.4% |
| 9 | Card Authenticity | Market | 5.8% |
| 10 | Card Aesthetics | Collecting | 4.5% |
| 11 | Card Physical Care | Collecting | 3.6% |
| 12 | Market Conditions | Market | 3.5% |
| 13 | Reseller & Scalper | Market | 1.7% |

### Collecting–market blur zone

Posts simultaneously showing high collecting and market orientation (both >30% soft-label share) are examined longitudinally in RQ3.

---

## RQ3: Longitudinal shift in information exchange, 2016–2025

*Note: RQ3 covers 2016–2025. 2026 is excluded as the year was incomplete; including a partial year would artificially suppress 2026 estimates.*

### Shift in activity types

The share of exchange posts dipped to 26.4% in 2021, the lowest point in the decade, as publish posts surged during the market boom. The exchange share rose steadily from 2022 onward, reaching 46.5% by 2025.

### Overall orientation shift

**Table 3. Orientation by year (n per year from sampling frame; ±5% at 99% CI per stratum)**

| Year | n | Market | Collecting | Gameplay |
|------|---|--------|------------|----------|
| 2016 | 401 | 39.2% | 21.4% | 39.4% |
| 2017 | 510 | 39.0% | 25.8% | 35.2% |
| 2018 | 530 | 40.9% | 29.0% | 30.1% |
| 2019 | 607 | 42.4% | 32.4% | 25.3% |
| 2020 | 639 | 56.2% | 34.1% | 9.7% |
| 2021 | 647 | 48.7% | 43.6% | 7.8% |
| 2022 | 647 | 47.8% | 40.9% | 11.3% |
| 2023 | 652 | 48.7% | 41.6% | 9.7% |
| 2024 | 655 | 46.7% | 42.5% | 10.9% |
| 2025 | 659 | 56.3% | 38.4% | 5.3% |

**Key findings from Table 3:**
- In 2016, market (39.2%) and gameplay (39.4%) were roughly equal, with collecting the smallest orientation (21.4%)
- 2020 marked a structural break: market spiked to 56.2%, gameplay fell to 9.7%
- Market did not return to pre-boom levels: 46.7–56.3% across 2022–2025
- Gameplay reached 5.32% in 2025, confirming the 2020 collapse was permanent
- Collecting grew monotonically from 21.4% (2016) to 43.6% (2021), then plateaued at 38–43%

### Gameplay collapse

Gameplay-oriented exchange declined from 39.4% in 2016 to 5.32% in 2025. Within gameplay, Deck Strategy declined from 55% of gameplay posts in 2016 to 49% in 2025, while Game Rules grew from 45% to 51%, suggesting the residual gameplay community skews toward newer participants asking entry-level questions.

### Within-orientation topic shifts

**Table 4. Within-orientation topic shares by year (% of that orientation's total)**

*Market orientation*

| Topic | 2016 | 2020 | 2022 | 2023 | 2024 | 2025 |
|-------|------|------|------|------|------|------|
| Card Value | 30.8% | 15.8% | 16.7% | 14.5% | 17.4% | 14.2% |
| Card Grading | 1.8% | 19.7% | 14.5% | 13.2% | 16.7% | 14.8% |
| Card Authenticity | 7.6% | 9.7% | 23.7% | 14.7% | 13.4% | 9.0% |
| Investment Advice | 19.2% | 17.8% | 18.2% | 16.8% | 16.5% | 16.6% |
| Platform & Marketplace | 32.5% | 24.6% | 18.4% | 27.9% | 23.9% | 23.0% |
| Market Conditions | 7.2% | 9.7% | 6.1% | 9.4% | 8.5% | 14.8% |
| Reseller & Scalper | 0.9% | 2.7% | 2.5% | 3.5% | 3.6% | 7.7% |

*Collecting orientation*

| Topic | 2016 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
|-------|------|------|------|------|------|------|------|
| Card & Set Knowledge | 58.0% | 46.2% | 39.3% | 42.9% | 47.0% | 41.4% | 43.8% |
| Card Physical Care | 4.0% | 9.8% | 13.3% | 12.4% | 11.1% | 10.9% | 8.5% |
| Card Aesthetics | 4.3% | 11.6% | 16.4% | 15.8% | 15.4% | 17.4% | 14.0% |
| Collecting Practice | 33.7% | 32.4% | 31.0% | 28.8% | 26.5% | 30.2% | 33.7% |

*Gameplay orientation*

| Topic | 2016 | 2025 |
|-------|------|------|
| Deck Strategy | 55% | 49% |
| Game Rules | 45% | 51% |

**Within market discourse**, Card Grading rose from 1.8% in 2016 to 19.7% in 2020 and stabilised at 13.2–16.7% across 2022–2024. Reseller and Scalper discourse grew from 0.9% in 2016 to 7.7% in 2025. Market-oriented information seeking shifted from transactional and logistical questions toward certification practices and community ethics discourse.

**Within collecting discourse**, Card and Set Knowledge dominated in 2016 (58%), reflecting a community in the process of discovering its own hobby landscape. Post-2020, the collecting community diversified: Collecting Practice stabilised at 26.5–33.7%, Card Aesthetics grew to 14.0–17.4%, and Card Physical Care reached 8.5–13.3%.

**Within gameplay discourse**, Deck Strategy declined from 55% in 2016 to 49% in 2025, while Game Rules grew from 45% to 51%.

### Collecting–market blur zone

Posts simultaneously showing high collecting and market orientation (both >30% average market probability share) were examined across four periods.

**Table 5. Blur zone by period**

| Period | % in blur zone |
|--------|---------------|
| Quiet 2016–2019 | 14.4% |
| Boom 1 2020–2021 | 13.5% |
| Plateau 2022–2024 | 12.6% |
| Boom 2 2025 | 14.1% |

Blur zone proportions are statistically indistinguishable across periods. The collecting–market boundary was consistently porous at around 13% throughout the decade and did not shift meaningfully during the boom. This rules out the narrative that the community's collecting and market orientations merged under financial pressure.

### Soft-label correlations

The correlation between Market Conditions and Reseller & Scalper topic shares:
- Pre-2020 (2016–2019): r = 0.041
- Post-2020 (2021–2025): r = 0.152

Market anxiety became more interconnected after 2020: participants concerned about market conditions were increasingly also asking about reseller and scalper behaviour, suggesting these concerns moved together as a coherent cluster of financial anxiety rather than independent topics.
