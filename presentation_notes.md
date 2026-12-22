# Presentation Notes
## Master's Thesis: Information Behavior in the Pokémon TCG Community on Reddit
Last updated: 30 Nov 2026

> This file is a scratchpad for building the presentation. Not polished prose — talking points, arguments, numbers, and answers to likely questions. Add freely.

---

## 1. The opening hook (what is this study about)

**What to avoid:** Do NOT open with "the COVID market boom changed Pokémon TCG." That makes it sound like a financialization study.

**What to say instead:**
- Pokémon TCG on Reddit is a large, active hobby community — 1.4 million members, 10 years of posts
- Information science has mostly studied information as a way to solve problems (work, health). Kari & Hartel (2007) argue we overlook the pleasurable side of life — hobbies
- This study asks: what does information behavior look like in a hobby community? What do people ask, share, and care about?
- The twist: Pokémon cards also have monetary value. So does financial logic enter the information behavior of a "hobby" community?

**One-sentence thesis:**
> This study examines what hobbyists seek and share on r/PokemonTCG, finding that financial topics dominate information exchange — which challenges Stebbins's claim that financial return is a weak reward in serious leisure.

---

## 2. Why this community / why Reddit

- r/PokemonTCG: 1.4M members, January 2016 to November 2026 — 10 years of data
- Two hobbyist types in one place: players (deck building, game rules) and collectors (cards as objects, as investments)
- Reddit gives you both asking posts and showing posts — both sides of information behavior
- Scale: 740,039 posts after collection. Too big for interviews or manual coding alone — needs computational methods

---

## 3. Theoretical framework (keep this simple in the presentation)

Three theories, one research line — all connected through Jenna Hartel:

| Theory | Plain-language job | In this study |
|---|---|---|
| Kari & Hartel (2007) | Why study hobbies at all? LIS ignored pleasure | Frame — returns in discussion |
| Stebbins: Serious Leisure Perspective | What a hobby looks like — specialized knowledge, rewards, costs | Main theory — drives all 3 RQs |
| Hektor (via Hartel, Cox & Griffin 2016) | How people deal with information — asking, showing, answering | Activity classifier (exchange vs publish) |

**The glue:** Hartel co-wrote Kari & Hartel, brought Stebbins into LIS, and combined Stebbins with Hektor. One research line.

**Stebbins key point for defense:**
- Serious leisure = long-term, skilled, meaningful free-time pursuit
- Hobbyists stay because rewards outweigh costs
- Financial return is listed as a reward — but Stebbins says it is WEAK in serious leisure
- This study tests that claim at scale

---

## 4. Research questions (one slide each)

**RQ1:** What forms of information activity dominate r/PokemonTCG?
- Exchange (seeking) vs publish (sharing)
- Theory: Hektor's activity typology

**RQ2:** What topics and orientations characterise information exchange?
- 13 topics, 3 orientations: market / collecting / gameplay
- Theory: Stebbins — effort to gain specialized knowledge

**RQ3:** How did information exchange shift longitudinally 2016–2026?
- Topic proportions by year
- Theory: Stebbins — financial return; Abrahamse et al. (2026) financialization hypothesis

---

## 5. Methods — the three tasks (THIS IS WHERE YOU CAN TELL THE JOURNEY)

### Task 1: Activity classification (exchange vs publish)
**What it is:** Classify all 740k posts as exchange (asking for information) or publish (sharing content)

**Journey:**
1. Logistic Regression + TF-IDF → κ=0.718, accuracy=77% (decent baseline)
2. SVM basic (TF-IDF only) → κ=0.649 (worse — no feature engineering)
3. SVM extended (4 feature types) → κ=0.762, accuracy=88.6% (final)

**Why SVM extended:**
- Based on Zhao & Mei (2013) feature typology: lexical + WordNet synonyms + POS tags + metadata
- Strong surface signals in the task (question marks, "help", "just pulled") favor linear classifiers
- Ran 740k posts in ~5 minutes
- The classifier is a preprocessing filter — its job is to identify the right population for topic analysis, not to be the finding itself

**Numbers:**
- Training: 550 hand-coded posts
- Validation: 220 held-out posts, κ=0.762
- Result: 266,496 exchange posts (36.0%), 473,543 publish posts (64.0%)

---

### Task 2: Topic modeling (finding the 13 topics)
**What it is:** Discovering what topics exist in this community — before any classification

**Journey:**
1. LDA (Latent Dirichlet Allocation) → bad. Topics were incoherent word lists with no interpretable meaning
2. BERTopic → tried extensively, more coherent than LDA but topics couldn't be mapped cleanly to Stebbins framework
3. Abandoned unsupervised entirely → hand-coded a 13-topic codebook through thematic analysis to saturation

**Why hand-coding:**
- Unsupervised models find statistical patterns, not theoretically meaningful categories
- The codebook needed to map to Stebbins (gameplay / collecting / market) — that required human judgment
- Read posts across years, across flairs, until no new topics emerged (saturation)

**What LDA is (plain language):** An algorithm that finds patterns in word co-occurrence. Tell it "find me 20 topics" and it groups words that appear together. Problem: "rare" + "worth" + "PSA" might cluster together, but so might completely unrelated words that happen to co-occur.

**What BERTopic is (plain language):** Uses transformer embeddings to group similar posts first, then extracts keywords per cluster. Much better than LDA because it understands meaning, not just word counts. Still unsupervised — you can't control what comes out.

---

### Task 3: Topic classification (applying the codebook at scale)
**What it is:** Given the 13-topic codebook, classify 6,563 posts into topics

**Journey:**
1. BART zero-shot (facebook/bart-large-mnli) → bad. Labels like "Card Value" too vague — no community context
2. LLM (Qwen 3.8 Flash via Together.ai) with full codebook → good

**Why LLM:**
- Full codebook in the prompt: definitions, examples, clarifications per topic
- LLM can handle community-specific nuance ("is this fake" = Card Authenticity, not Card Value)
- Validated: κ=0.694 topic-level, κ=0.820 orientation-level

**What BART zero-shot is (plain language):** A model trained to decide "does this sentence entail this label?" Used for classification without any training examples. Problem: needs clear, specific label descriptions. Generic topic names don't give it enough to work with.

**Production sample:** 6,563 posts, stratified by year (2016–2026), ~400–892 posts per year

---

## 6. Key results

### RQ1 — Activity split
- 36.0% exchange (266,496 posts), 64.0% publish (473,543 posts)
- The community shares more than it asks — consistent with Savolainen (2011b) finding blogs used more for sharing

### RQ2 — Orientation distribution (all years combined)
- Market: 47.6%
- Collecting: 34.8%
- Gameplay: 17.6%
- Market topics dominate information exchange

### RQ2 — Topic distribution (top topics to mention)
[ADD top 3-5 topics by volume here when finalised]

### RQ3 — Longitudinal shift
- χ²=763.37, Cramér's V=0.241, n=6,563 — statistically significant shift
- **2016: gameplay dominant (45.2%)** — the community starts as a players' community
- Post-2020 (Boom 1): market orientation surges
- Boom 1 OR=1.726, Plateau OR=1.579, Boom 2 OR=1.660 (all vs quiet 2016–2019)
- Market never retreats to pre-2020 levels
- Reseller/scalper topic (topic 10): Boom 2 OR=4.865 — largest single shift

---

## 7. Discussion — the theoretical argument (3 moves)

**Move 1 — Stebbins confirmed (mostly):**
The community's information exchange covers specialized knowledge exactly as Stebbins predicts: card rules, deck building, card care, set knowledge. Hobbyists invest in learning.

**Move 2 — Stebbins challenged (the key finding):**
Financial return is NOT a weak reward here. Market topics account for 47.6% of information exchange. Prices, grading, fakes, scalpers — these are what people ask about most. Stebbins didn't anticipate hobbies where the asset has real monetary value.

**Move 3 — Kari & Hartel confirmed:**
The higher thing (collecting for pleasure) has become a lower thing (managing an investment). The Pokémon TCG community's information behavior shows financial logic running through a hobby that presents itself as leisure. This is exactly the transformation Kari & Hartel warned about.

**One-sentence argument for the whole thesis:**
> Pokémon TCG on Reddit looks like a hobby community but its information exchange is dominated by financial logic — which challenges Stebbins's serious leisure framework and illustrates Kari & Hartel's concern that higher things can become lower things when money enters.

---

## 8. Limitations (have these ready)

- **Activity classifier accuracy (88.6%):** Some misclassification. But the classifier is a filter, not a finding — small errors don't alter topic distributions meaningfully.
- **Sample not full corpus:** 6,563 posts from 266k exchange posts. Stratified by year, so longitudinal comparisons are valid. But topics with low annual volume may have noisy estimates.
- **2026 partial year:** Jan–Nov 1 only. Included but noted throughout.
- **Lurking invisible:** Hektor's browse/monitor activities can't be captured from post data. A limitation of using Reddit data.
- **Platform effects:** Reddit norms (upvoting, flair) shape what gets posted. Not a neutral sample of all hobbyist information behavior.
- **LLM classification:** Qwen 3.8 Flash is a commercial model. Replication requires API access and model availability.

---

## 9. Likely defense questions and answers

**Q: Why SVM over a transformer model like BERT?**
The task has strong surface-level signals — question marks, words like "help" and "just pulled." These favor linear classifiers with feature engineering. The SVM extended achieved κ=0.762, exceeding conventional thresholds. At 700,000 posts, computational feasibility also mattered — the SVM completed full-corpus classification in under five minutes. The classifier also serves as a preprocessing filter; small accuracy differences would not meaningfully alter the topical findings downstream.

**Q: Why not fine-tune BERT on your 550 training posts?**
550 examples is a small dataset for fine-tuning transformers — overfitting is a real risk. The SVM with feature engineering is better suited to small training data and binary tasks with strong surface signals.

**Q: Why LLM for topic classification instead of a trained classifier?**
The codebook has 13 categories with nuanced definitions — a trained classifier would need thousands of labeled examples per category. LLMs can apply complex codebooks from a prompt. The codebook itself (definitions + examples + clarifications) is the methodological contribution; the LLM is the tool that applies it at scale.

**Q: Why hand-code the codebook instead of using BERTopic output?**
Unsupervised models find statistical patterns, not theoretically meaningful categories. The codebook needed to map to Stebbins's framework (gameplay / collecting / market) — that required human judgment about what constitutes a theoretically distinct information need. BERTopic topics couldn't be reliably mapped.

**Q: Isn't 47.6% market orientation just because of COVID?**
The longitudinal data show market orientation was already present before COVID (37.1% in 2016–2019). The COVID-era boom accelerated it, but the orientation never retreated. And 2016 data show gameplay was once dominant (45.2%) — the shift is real and structural, not just a pandemic blip.

**Q: How do you know the LLM classified correctly?**
Validated against 337 hand-coded posts not used in codebook development. κ=0.694 at topic level, κ=0.820 at orientation level. Orientation-level agreement is almost perfect (Landis & Koch 1977). Topic-level agreement is substantial.

**Q: What is the Serious Leisure Perspective?**
Stebbins (1982, 2007) defines serious leisure as a long-term, skilled, meaningful free-time pursuit — different from casual leisure (TV, pub) in that it requires effort, generates specialized knowledge, and offers durable rewards. Hobbyists stay because rewards outweigh costs. The rewards include personal enrichment, social belonging, and — importantly — financial return, which Stebbins treats as weak. This study tests that assumption.

---

## 10. Slide structure ideas (rough)

1. Title slide
2. Why study hobbies? (Kari & Hartel hook)
3. Why Pokémon TCG on Reddit? (the case)
4. Theoretical framework (3 theories, 1 table)
5. Research questions (3 RQs)
6. Data (corpus, timeline visual)
7. Methods overview (3 tasks diagram)
8. Activity classification (journey + result)
9. Topic modeling → codebook (journey + 13 topics)
10. Topic classification (LLM + κ)
11. RQ1 results (exchange 36% / publish 64%)
12. RQ2 results (orientation distribution)
13. RQ3 results (longitudinal chart — market rise)
14. Discussion move 1 (Stebbins confirmed)
15. Discussion move 2 (Stebbins challenged)
16. Discussion move 3 (Kari & Hartel)
17. Limitations
18. Conclusion / contribution

---

## 11. Contributions (three, say all three in defense)

**1. Theoretical**
Challenges Stebbins's (2007) claim that financial return is a weak reward in serious leisure. At scale, financial topics dominate information exchange in a hobby community — suggesting that when hobby assets have real monetary value, financial return is not weak but central. Also illustrates Kari and Hartel's (2007) higher/lower thing transformation: a pleasurable hobby pulled toward cost and stress when money enters.

**2. Empirical**
One of the largest longitudinal studies of information behavior in an online hobby community in LIS: 740,039 posts, 10 years, two hobbyist types (players and collectors) in one dataset. Most prior hobby IB studies are small, offline, and interview-based. This study shows what is possible with large-scale Reddit data.

**3. Methodological**
Demonstrates a replicable pipeline for studying information needs in online communities: (1) supervised activity classification to separate seeking from sharing, (2) inductive codebook construction, (3) LLM-based classification with human validation. The pipeline is transparent, validated (κ reported at each step), and adaptable to other online hobby communities or subreddits.

---

## 12. Things still to add

- [ ] Top 5 topics by volume (once finalised)
- [ ] Exact per-year market % numbers for the narrative (2016, 2020, 2025, 2026)
- [ ] Any visual ideas for the methods diagram
- [ ] One example post per orientation (paraphrased) to make it concrete for audience
- [ ] Update production numbers once LogReg full-corpus run completes
