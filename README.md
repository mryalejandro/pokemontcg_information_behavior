# Information Behaviour in r/PokemonTCG (2016–2026)

Master's thesis — Innovation, 2026
**Mary-Anne Alejandro**

---

## Overview

This repository contains the full analysis pipeline and data outputs for a computational study of information behaviour in the Pokémon TCG community on Reddit. The study examines 740,039 posts from r/PokemonTCG spanning January 2016 to November 2026, using the Serious Leisure Perspective (Stebbins), Hektor's information activity typology, and Kari & Hartel (2007) as theoretical frameworks.

**Three research questions:**
- RQ1: What is the balance of seeking and sharing posts in r/PokemonTCG across 2016–2026?
- RQ2: What information needs characterise seeking posts in r/PokemonTCG?
- RQ3: How did that distribution shift longitudinally between 2016 and 2026?

---

## Repository structure

```
coding/          Final pipeline scripts (see Pipeline summary below)
data/
  codebook/      Category codebook (Excel)
  hand_coding/   Hand-coded samples (activity labels + validation labels)
  results/       Final production outputs (Jev classification, thesis numbers)
  validation/    Behavioural tests and validation results
drafts/
  dec14/1221/    thesis_draft_1221.pdf — final compiled thesis
```

---

## Pipeline summary

| Stage | Script | Output |
|---|---|---|
| 1 | — | Raw corpus via Arctic Shift API (not redistributed) |
| 2 | — | Hand-coded activity labels (`data/hand_coding/`) |
| 3 | `coding/tfidf_category_classifier.py` | Activity classifier (κ = 0.868); `data/classifier_activity_merged.csv` |
| 4 | `coding/lexicon_production_run.py` + `coding/null_post_analysis.py` | Lexicon validation; C13 inductive addition |
| 5 | `coding/llm_lexicon_production_jev.py` + `coding/reconcile_jev.py` | `data/results/llm_lexicon_reconciled.csv` |
| 6 | `coding/generate_thesis_numbers.py` | `data/results/thesis_numbers_jev_reconciled.txt` |

---

## Key results

- **38.1%** of posts are seeking (information exchange); **61.9%** are sharing (publish)
- **60.0%** of seeking posts carry collector information needs; **13.3%** carry player needs
- C04 (value & pricing) is the dominant collector category every year (25.7–46.8%)
- C13 (condition & grading) grew from 6.8% of collector posts in 2016 to 28.3% in 2025
- Player-type seeking fell from 36.8% (2016) to 10.0% (2026) of all seeking posts

---

## Data

Raw Reddit data is not redistributed in this repository. The corpus was collected via the [Arctic Shift API](https://arctic-shift.photon-reddit.com) and stored in a local SQLite database. Files in `data/` contain only post IDs, titles, body text, and classifier/hand-coding labels — no usernames.

---

## Requirements

```
pip install -r requirements.txt
```

LLM classification steps use the Together.ai API (`TOGETHER_API_KEY` environment variable required). Jev production uses the Noul API.

---

## Citation

Alejandro, M.-A. (2026). *Catching knowledge: Information needs in r/PokemonTCG, 2016–2026* [Master's thesis].
