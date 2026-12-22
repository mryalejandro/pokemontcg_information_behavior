# Questions for Advisor
*Running list — add before each meeting, check off after.*

---

## To do before submission — flag for advisor

- [ ] **Codebook ablation** (Halterman & Keith Stage 3): systematically remove components of the codebook (definitions, examples, clarifications) to test which parts drive classifier performance. Low priority if time is short — flag as future work if skipped.
- [ ] **Per-year CIs**: 2017–2019 have slightly wider 99% CIs (±5.6–6.1%) than 2020–2025 (±4.3%) due to smaller community size. Worth noting explicitly in limitations.

---

## Classifier validity & soft labels

**Context:** The topic classifier (Qwen 3.8 Flash, zero-shot) achieves κ=0.680 against human coding (n=318). Top-1 accuracy is 71.1%, but top-2 accuracy is 85.2% and avg P(correct class) = 0.584. Following Halterman & Keith (2026), I'm framing the probabilistic output (topic shares) as a methodological strength rather than just a workaround.

**Questions:**
1. Is top-2 accuracy / avg P(correct class) an acceptable supplement to κ in a methodology section, or does the examiner expect κ as the sole validity metric?
2. The classifier uses soft labels (probability distributions) rather than hard assignments for analysis. Is this framing — that soft labels capture genuine ambiguity better than hard labels — defensible as a contribution, or will it read as making a virtue of a necessity?
3. Halterman & Keith (2026) show instruction-tuning (LoRA fine-tuning on hand-labeled examples) gives up to 55% relative F1 improvement. Should I attempt this before submission, or is it sufficient to flag as future work given the time constraint?

---

## Citation gap — constitutive argument

**Context:** The key theoretical argument in the discussion (§5.5) is that information seeking is not just a symptom of community values but constitutive of them — what a community asks about shapes what becomes meaningful. The only verified citation for this is Talja et al. (2005). Wilson (1999) and Savolainen (1995) were removed after reading them — wrong direction of causality.

**Questions:**
4. Is Talja et al. (2005) alone sufficient to anchor this constructionist argument, or do I need a second citation? Candidates: Tuominen & Savolainen (1997) "Social constructionist approach to the study of information use as discursive action" (in ISIC 1996 proceedings) — have not been able to access it yet.
5. Is the constitutive argument too strong a claim for a master's thesis, or is it appropriate as a theoretical discussion point (not a tested hypothesis)?

---

## Rare topic validity (topics 9, 10, 12)

**Context:** Topics 9 (market conditions, n=5 in validation), 10 (reseller/scalper, n=3), and 12 (card aesthetics, n=18) have very small validation samples. I've flagged these in limitations.

**Questions:**
6. Should I collapse topics 9 and 10 into a single "market conditions/reseller" category for RQ2/RQ3, or keep them separate and just note the thin validation?
7. At what validation n would you consider a topic's classification reliable enough to include in longitudinal analysis without heavy caveating?

---

## Longitudinal analysis framing

**Context:** RQ3 asks how information exchange shifted 2016–2025. The main expected finding is growth in market-oriented topics (4, 7, 8, 9, 10) post-2020.

**Questions:**
8. If the shift post-2020 persists through 2022–2025 (doesn't revert after the boom), is "structural change" the right language, or is that overclaiming?
9. Is it appropriate to use the word "financialization" as the primary framing, or should I hedge it as "increased market orientation" given that the data is information-seeking, not financial transactions?

---

## Soft labels / probabilistic output

**Context:** The LLM outputs a probability distribution over 13 topics (not a hard label). I'm using top-1 for primary analysis and the distribution to flag low-confidence posts. The error analysis shows most misclassifications are boundary cases between adjacent topics, not random errors.

**Questions:**
11. Is framing the probabilistic output as capturing genuine ambiguity (rather than just model uncertainty) defensible without opening a full literature strand on soft labels / annotation disagreement?
12. If I need a citation for this: Plank et al. (2014) "Linguistically debatable or just plain wrong?" (ACL) is the key paper arguing annotator disagreement = signal not noise. Worth finding, or is Halterman & Keith (2026) sufficient?
13. Should I use the full probability distribution in the longitudinal analysis (e.g., weighted proportion of market-topic probability mass per year) rather than hard top-1 counts? Or is that overcomplicating it?

---

## Scope & contribution

10. The thesis contribution is framed as: (a) first large-scale computational study of IB in a TCG community; (b) LLM + codebook pipeline for hobby IB research; (c) empirical evidence of financialization in information-seeking data; (d) extension of Hartel et al. (2016) to online scale. Is this contribution framing proportionate for a master's thesis, or is any one of these overclaiming?
