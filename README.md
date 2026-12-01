# Information Behaviour in r/PokemonTCG (2016–2026)

Master's thesis — Innovation, 2026
**Mary-Anne Alejandro**

---

## Overview

This repository contains the full analysis pipeline and data outputs for a computational study of information behaviour in the Pokémon TCG community on Reddit. The study examines 740,039 posts from r/PokemonTCG spanning January 2016 to November 2026, using the Serious Leisure Perspective (Stebbins) and Hektor's information activity typology as theoretical frameworks.

**Three research questions:**
- RQ1: What forms of information activity dominate r/PokemonTCG? (exchange vs. publish)
- RQ2: What topics and orientations characterise information exchange?
- RQ3: How did information exchange shift longitudinally, 2016–2026?

---

## Repository structure

```
coding/          Pipeline scripts (data collection → classification → analysis)
data/
  codebook/      13-topic codebook (Excel)
  hand_coding/   Hand-coded validation sample (333 posts)
  results/       Final classifier and topic classification outputs
  validation/    Behavioural tests, ablation study, validation results
thesis_draft_1201.tex   Full thesis source (LaTeX)
thesis_draft_1201.pdf   Compiled thesis
```

---

## Pipeline summary

| Stage | Script | Output |
|---|---|---|
| 1 | — | Raw corpus via Arctic Shift API (not redistributed) |
| 2 | — | Hand-coded sample (`data/hand_coding/`) |
| 3 | `coding/activity_classifier_svm_extended.py` | `data/results/classifier_activity_fullcorpus_minilm_logreg4.csv` |
| 4 | `coding/llm_topic_batch.py` | Codebook (`data/codebook/topic_codebook.xlsx`) |
| 5 | `coding/llm_topic_together.py` | `data/results/qwen_minilm_6594_results.csv` |
| 6 | `coding/rq3_analysis.py` | `data/results/rq3_regression_results.txt` |

---

## Key results

- **38.1%** of posts are exchange (information-seeking); **61.9%** are publish (information-sharing)
- Market orientation dominates (48.8%), followed by collecting (34.4%) and gameplay (16.8%)
- Market orientation grew significantly across the decade: χ²(6) = 776.51, p < .001, Cramér's V = 0.243
- Gameplay was the dominant orientation in 2016 (43.0%) and had collapsed to 5.5% by 2025

---

## Data

Raw Reddit data is not redistributed in this repository. The corpus was collected via the [Arctic Shift API](https://arctic-shift.photon-reddit.com) and stored in a local SQLite database. The files in `data/` contain only post IDs, titles, body text, and classifier/hand-coding labels — no usernames.

---

## Requirements

```
pip install -r requirements.txt
```

Models accessed via Together.ai API (`TOGETHER_API_KEY` environment variable required for LLM classification steps).

---

## Citation

Alejandro, M.-A. (2026). *What a hobby community asks: Information behaviour in r/PokemonTCG, 2016–2026* [Master's thesis]. 
