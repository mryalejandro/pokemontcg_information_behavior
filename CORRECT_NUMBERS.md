# Correct Numbers Reference
Generated 2026-12-16. Use this file when updating thesis_draft_1215.tex.

---

## Activity Classifier (MiniLM + 4feat + LogReg)
**Kappa:** κ = 0.868, n = 220  
**Source:** `results_registry_minilm.md` §3.1 — confirmed  
**Full corpus:** 740,039 posts total

| Year | Total | Exchange | Exchange % | Publish |
|------|-------|----------|------------|---------|
| 2016 | 2,070 | 1,011 | 48.8% | 1,059 |
| 2017 | 5,053 | 2,152 | 42.6% | 2,901 |
| 2018 | 6,624 | 2,568 | 38.8% | 4,056 |
| 2019 | 20,433 | 6,835 | 33.5% | 13,598 |
| 2020 | 49,888 | 16,809 | 33.7% | 33,079 |
| 2021 | 93,044 | 23,425 | 25.2% | 69,619 |
| 2022 | 80,344 | 25,957 | 32.3% | 54,387 |
| 2023 | 91,684 | 34,712 | 37.9% | 56,972 |
| 2024 | 117,618 | 49,196 | 41.8% | 68,422 |
| 2025 | 183,717 | 80,252 | 43.7% | 103,465 |
| 2026* | 89,564 | 39,115 | 43.7% | 50,449 |
| **Total** | **740,039** | **282,032** | **38.1%** | **458,007** |

*2026 = partial year (January–November 2026)

---

## Validation Sample Sizes
- Jev vs researcher: n = 647
- Qwen vs researcher: n = 648
- Lexicon vs researcher (Run 2): n = 500
- Lexicon vs researcher (Run 3): n = 664

---

## Classifier Kappa Values
| Classifier | Overall κ | n |
|---|---|---|
| Lexicon Run 1 | 0.093 | — |
| Lexicon Run 2 | 0.226 | 500 |
| Qwen vs researcher | 0.539 | 648 |
| Jev vs researcher | 0.519 | 647 |
| Jev vs Qwen (inter-classifier) | 0.660 | 647 |
| Activity classifier (MiniLM) | 0.868 | 220 |

---

## Jev Production Run — RECONCILED ✅
**Status:** Complete. 51,279 new posts classified, 61,254 removed, final output = 282,032.  
**Output file:** `data/results/llm_lexicon_reconciled.csv`

### Year counts after reconciliation (CONFIRMED 2026-12-16)
| Year | Jev seeking posts |
|------|------------------|
| 2016 | 1,011 |
| 2017 | 2,152 |
| 2018 | 2,568 |
| 2019 | 6,835 |
| 2020 | 16,809 |
| 2021 | 23,425 |
| 2022 | 25,957 |
| 2023 | 34,712 |
| 2024 | 49,196 |
| 2025 | 80,252 |
| 2026* | 39,115 |
| **Total** | **282,032** |

---

## Topic Category Proportions (CONFIRMED 2026-12-16) ✅
C11_peer_interests EXCLUDED from all reporting — redefined in Jev prompt as broad "community opinion seeking", not Lee & Trace C11; κ=0.036 (unreliable); fires on 74.3% of posts.

### Abstract numbers (Priority 9)
- Collector-dominant: **60.0%** of seeking posts (old thesis: 81.0% — WRONG, was inflated by C11)
- Player share overall: **13.3%** of seeking posts (old thesis: 35.8% — WRONG)
- Player share 2016: **36.8%**
- Player share 2025: **10.6%** (old: 9.4%)
- C13 grading 2016: **6.8%** of collector posts (old: 3.3%)
- C13 grading 2025: **28.3%** of collector posts (old: 19.6%)
- C13 grading 2020: **26.1%** of collector posts
- Null (no category): **30.5%** of all seeking posts

### Category proportions (% of ALL seeking posts) — Priority 5
- C01 care & repair: 4.2%
- C02 availability: 9.6%
- C03 provenance: 5.1%
- C04 value & pricing: 18.7%
- C05 authenticity: 7.1%
- C07 hobby history: 1.7%
- C08 display & organisation: 4.5%
- C09 marketplace: 7.1%
- C10 networking: 1.4%
- C12 peer gift seeking: 2.1%
- C13 condition & grading: 15.0%
- P01 rules: 1.4%
- P02 card interactions: 0.6%
- P03 staying current: 2.6%
- P04 deck construction: 3.5%
- P06 expansion sets: 5.8%

Full tables and pgfplots coordinates: data/results/thesis_numbers_jev_reconciled.txt

---

## What Needs Updating in thesis_draft_1215.tex After Re-run

### Priority 1 — 292,007 → 282,032 (13 prose locations + 1 table caption + 1 table cell)
Lines: 851, 1223, 1345, 1367, 1417, 1479, 1544, 1574, 1587/1589, 1661, 1687, 2096, 2456

### Priority 2 — tab:hobbyist_year (lines 1675–1687)
All 44 cells: N column (year counts), Collector %, Player %, Null % for all 11 years + totals row

### Priority 3 — tab:collector_year (lines 1713–1723)
121 cells: C01, C02, C03, C04, C05, C07, C08, C09, C10, C12, C13 × 11 years

### Priority 4 — tab:player_year (lines 1801–1805)
55 cells: P01, P02, P03, P04, P06 × 11 years

### Priority 5 — All \val{} tags (~90 instances)
Lines 1818–3371 — all percentage values in prose and Discussion/Conclusion

### Priority 6 — fig:key_cats pgfplots coordinates (lines 1752–1778)
66 coordinate pairs for C04, C13, P04, C02, C05, C09

### Priority 7 — tab:cooccurrence (lines 1598–1614)
11 pairs: n_both, Jaccard, Lift values

### Priority 8 — tab:abs_hobbyist Appendix A (lines 3351–3361 + prose 3369–3374)
Estimated absolute counts per year for Collector-type and Player-type

### Priority 9 — Abstract (lines 132–137)
60.0%, 13.3%, 10.6%, [recalc 17–24% range], 6.8%→28.3%, [recalc player range] — no \val{} tags here

### Notes
- 282,032 is the correct exchange post count for activity classification (Table 5.1)
- 282,032 is also the correct Jev input after reconciliation
- The old Jev run used 292,007 posts from an older TF-IDF classifier pipeline — do NOT use these numbers
- 2026 is a partial year throughout (January–November 2026)
- Activity classifier κ = 0.868 confirmed from results_registry_minilm.md
