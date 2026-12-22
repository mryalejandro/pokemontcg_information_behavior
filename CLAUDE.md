# Master's Thesis Project: Information Behavior in the Pokémon TCG Community on Reddit

This file gives Claude Code the full background for this project. Read it fully before starting any work.
Last updated: 20 Nov 2026. This version replaces all earlier CLAUDE.md files.

⚑ MAJOR REDESIGN since Nov 3 version — RQs, methods, and data all changed. Ignore anything below that contradicts this header section.

## About me and how to work with me

- I'm a master's student in **Innovation**. My thesis draws on information science (LIS), especially information behavior research.
- **Deadline: ~2 weeks remaining** as of 20 Nov 2026.
- I get overwhelmed when given too much at once. **Explain things simply, one step at a time, check with me before big steps.**
- **My weak spot is the theoretical framework and linking theories together.** Keep the links visible.
- Previous design (BERTopic, GoEmotions, sentiment, old RQs) is ABANDONED. Do not reference it.

## The data

- **One subreddit:** r/PokemonTCG — players and collectors, ~1.4M members.
- **10 years of posts:** January 2016 – November 1, 2026. Collected via Arctic Shift API.
- **650,475 posts** after cleaning and deduplication. Stored in SQLite: `pokemontcg.db` on external SSD.
- **249,900 exchange posts** (38.4% of corpus) — the population for Stage 2 topic classification.
- 2026 is a partial year (Jan–Nov 1); treated as such in longitudinal analysis.

## NORTH STAR — what this thesis is trying to do
Last refined: 3 Nov 2026

**The underlying question:**
Has financial logic taken over a hobby community — and can we see it through how people seek and share information?

**The thesis argument:**
Pokémon TCG on Reddit presents itself as a hobby community, but the information people seek and share tells a different story. Financial logic — prices, grading, investment, scalpers — dominates or runs as an undertone through the community's information behavior. This study uses information science and the Serious Leisure Perspective to examine what that reveals about the nature of this hobby.

**Information science + serious leisure together:**
Serious leisure tells you what a hobby should look like — skilled, meaningful, pursued for its own sake. Information science tells you how to read a community through what people actually ask, share, and feel. Together they let you ask: does this community's information behavior match what a serious leisure hobby is supposed to be — or does something else drive it?

**The payoff:**
Stebbins didn't account for hobbies where financial return is not weak but central. Pokémon TCG might be that case. If the information behavior of this community is financially driven — in its topics, its questions, its emotional tone — that tells us something new about what serious leisure looks like when money is involved.

---

## Study design in one paragraph

Information science has mostly studied information as a way to solve problems, neglecting the pleasurable side of life (Kari & Hartel, 2007). This study examines the Pokémon TCG community on Reddit — a hobby where pleasure and problems meet, and where cards also have strong money value. Using the **Serious Leisure Perspective** (Stebbins) as the main framework, together with **Hektor's information activities** (via Hartel, Cox & Griffin, 2016), it asks what specialized knowledge hobbyists seek and share, through which information activities, and what rewards and costs come with it — including whether financial return (normally a weak reward in serious leisure) is actually central here.
Methods: **BERTopic** topic modeling + **asking/showing/answering classifier** + **sentiment analysis** + **qualitative reward/cost reading** + small manual check.
(Social network analysis and GoEmotions were considered and dropped.)

## How the three theories fit together

| Theory | Its job | In plain words |
|---|---|---|
| **Kari & Hartel (2007)** | **WHY** study this | LIS ignored pleasure. Hobbies are where pleasure lives. |
| **Stebbins: Serious Leisure Perspective** | **WHAT** to look at | Hobbies need *specialized knowledge*; people stay because *rewards* outweigh *costs*. Financial return is theorized as weak — this study tests that. |
| **Hektor (via Hartel, Cox & Griffin 2016)** | **HOW** people deal with information | The actions: asking (seeking), showing (publishing), answering (instructing). |

**The glue is Jenna Hartel.** She co-wrote Kari & Hartel (2007), brought Stebbins into LIS (2003), and combined Stebbins with Hektor (2016). One research line, not random theories.

Kari & Hartel is the **frame** (the "why") — not its own RQ, but returns in the discussion: is information in this hobby mostly pleasure (showing, rewards) or problems (asking, costs)? Does financial return pull a pleasurable hobby toward problems?

## Research questions (CURRENT — finalised Nov 2026)

| RQ | Question | Method |
|---|---|---|
| RQ1 | What forms of information activity dominate r/PokemonTCG? | Activity classifier (TF-IDF + LogReg); exchange vs. publish split across full corpus |
| RQ2 | What topics and orientations characterise information exchange in r/PokemonTCG? | LLM topic classification (13-topic codebook); soft label probability distributions |
| RQ3 | How did information exchange shift longitudinally 2016–2025? | Stratified sample by year; topic proportions per year; financialization hypothesis |

**Theoretical framing:**
- Hektor (2001) activity typology: exchange (seeking) vs. publish (sharing) — via Hartel, Cox & Griffin (2016)
- Serious Leisure Perspective (Stebbins 1982, 2007): three participant types — players, collectors, market-oriented (Kristanto et al. 2026)
- Financialization hypothesis: CCG communities show intensified market orientation post-2020 (Abrahamse et al. 2026; Pompei & Nonino 2026)
- Human-LLM collaboration framework: Dai et al. (2023); Halterman & Keith (2026); Çelebi & Penczynski (2026)

## Theoretical framework (chapter 4 structure)

**4.1 Starting point: pleasure, not only problems (Kari & Hartel, 2007)**
- LIS favored "lower things" (problems, work) and neglected "higher things" (pleasurable, profound).
- The line is not fixed: a higher thing can turn into a lower one (music → work for a professional; collecting → investing/flipping for a Pokémon trader).

**4.2 Main theory: Serious Leisure Perspective (Stebbins 1982, 2007)**
- Serious leisure = long-term, skilled, meaningful free-time pursuit.
- Hobbyist types: **collectors** and **players of sports and games**. This community has both.
- Six qualities; focus on: **effort to gain specialized knowledge** and **durable benefits (rewards and costs)**.
- Hartel (2003): hobbies are information-rich — bridge into LIS.

**4.3 Concept 1: effort to gain specialized knowledge → RQ1**
- What hobbyists need to know: value, condition, grading, authenticity, rarity, rules, deck building, set knowledge.

**4.4 Concept 2: rewards and costs → RQ3**
- **Personal rewards:** personal enrichment, self-actualization, self-expression, self-image, self-gratification, re-creation, **financial return**.
- **Social rewards:** social attraction, group accomplishment, contribution to the group.
- **Costs:** disappointments, dislikes, tensions.
- **Key hook: financial return.** Stebbins treats it as weak. In Pokémon TCG, cards are assets. What happens when financial return is strong? This is the theoretical contribution.

**4.5 Concept 3: information activities (Hektor 2001, via Hartel, Cox & Griffin 2016) → RQ2**

| Hektor activity | On r/PokemonTCG |
|---|---|
| Search & retrieve / exchange | Asking posts ("Is this fake?", "What's this worth?", "Help me build a deck") |
| Dress + publish | Showing posts (pulls, collections, achievements) |
| Instruct | Answering comments |
| Browse / monitor / unfold | Reading/lurking — invisible in post data → limitation |

**4.6 Summary table:** concept → definition → how measured → RQ.

## Literature review: the story (a funnel)

Each section answers a question that raises the next one. Narrow from broad IB → online communities → pleasure/hobbies → serious leisure → this study.

| Section | Question it answers | Key readings | Gap it opens |
|---|---|---|---|
| 1. Information behavior: seeking, sharing, and online communities | What does LIS study, and how did the internet change it? | Wilson 1999, 2000; Savolainen 1995; Pilerot 2012; Shah et al. 2009; Rosenbaum & Shachaf 2010; Savolainen 2011a, 2011b | Most studies focus on work, health, practical problems. Sharing gets less attention than seeking. Online communities are now recognized places for both — but mostly studied for problems, not hobbies. |
| 2. Bridge: from problems to pleasure | Why turn to leisure? | Kari & Hartel 2007 | Pleasurable information behavior is under-studied. Short section — gateway into leisure theory. |
| 3. Serious leisure in information science | What tools exist for studying hobby information? | Stebbins 2007; Hartel 2003; Hartel, Cox & Griffin 2016; Weber 2025 | Hektor + serious leisure is rarely applied, almost never on large online data. |
| 4. Hobbyist information studies | What do we already know? | Case 2009; Lee & Trace 2009; Fulton 2009; Cox et al. 2008; Prigoda & McKenzie 2007 | Mostly small, offline, interview-based, one hobbyist type. Financial return barely discussed. |
| 5. Trading card games and Reddit | Why this case? | Walker 2013; Taiwan PTCG thesis 2020; Proferes et al. 2021 | TCGs studied as leisure, not as information behavior. Reddit rarely used for hobby IB research. |

**The story in one paragraph (for the opening):**
> Information science has mostly studied information as a way to solve problems, especially at work. Online communities have made it easier than ever for people to seek and share information about their interests. Kari and Hartel argue that the field overlooks the pleasurable side of life, such as hobbies. The Serious Leisure Perspective, brought into information science by Hartel and combined with Hektor's information activities, gives tools to study this side. Hobby studies so far show that hobby information is pleasurable and social, but they are small, offline, and rarely consider money. Pokémon TCG on Reddit brings these gaps together: a large online hobby with collectors and players, and with strong financial stakes. This study therefore asks…

**Note-taking per reading (4 things):** main concept; hobby and method; main finding; which RQ it supports.

## Detailed methods per RQ

### RQ1 — Specialized knowledge topics
**Theory:** Stebbins — effort to gain specialized knowledge. Hobbyists must learn domain-specific knowledge to progress in serious leisure. The topics this community discusses = the knowledge landscape of the hobby.

**Methods:**
1. BERTopic on 131k text posts (is_self=1) — DONE, 0% noise after outlier reduction
2. Use top 5 comments (by score) of each image post → feed into saved BERTopic model via `model.transform()` → assigns topics to ~470k image posts → all 600k posts have a topic
3. Reduce 715 topics → ~30 topics using BERTopic hierarchical merging
4. Mary reads ~20 example posts per topic → writes a plain English label (e.g. "PSA grading questions", "deck building for beginners", "fake card detection")
5. Mary assigns each topic a category: **collecting** / **playing** / **shared**
6. Output goes into `posts_topic_final` table with topic_id, topic_label, topic_category

**Outputs:**
- Table: ~30 topics with size (post count), label, category
- Bar chart: topic sizes ranked
- Pie/bar chart: collecting vs. playing vs. shared breakdown
- These topics are the backbone of RQ2 and RQ3

---

### RQ2 — Information activities and community response
**Theory:** Hektor (via Hartel, Cox & Griffin 2016) — information activities in serious leisure: asking (search & retrieve / exchange), showing (dress + publish), answering (instruct). Not all posts are seeking — many are publishing. Comments are answering.

**Methods:**
1. Classify every post (all 600k) as **asking**, **showing**, or **other** using a rule-based classifier:
   - Flair signals: "Help/Question" → asking; "Pulls", "Collection", "Mail Day" → showing
   - Title signals → asking: question marks, "is this", "worth", "fake", "real", "help", "how", "should i", "can i", "what is", "does anyone"
   - Title signals → showing: "pulled", "finally", "just got", "look at", "my collection", "check out", "completed", "first time"
   - Validate on a random sample of ~100 posts before applying to full dataset
2. All comments = **answering** (Hektor: instruct) — no classifier needed
3. Analyze community response per post type:
   - Average number of comments: asking vs. showing (do people rush to answer questions?)
   - Average score (upvotes): asking vs. showing (do showing posts get more upvotes but less discussion?)
   - Sentiment of comments on asking posts vs. showing posts (is the community more positive when answering vs. when reacting to a show?)
4. Break down asking/showing share per topic — which topics are mostly asking communities? Which are mostly showing?
5. Compare across collecting vs. playing topics

**Outputs:**
- Table: asking vs. showing count and % per topic
- Chart: asking vs. showing share per topic (stacked bar)
- Chart: average comment count asking vs. showing
- Chart: average upvote score asking vs. showing
- Chart: comment sentiment on asking vs. showing posts
- Key finding to look for: showing posts get upvotes (social reward), asking posts get comments (knowledge exchange)

---

### RQ3 — Emotional tone, rewards, costs, and financial return
**Theory:** Stebbins — rewards (personal enrichment, self-gratification, accomplishment, social belonging, **financial return**) and costs (disappointments, dislikes, tensions). Stebbins theorizes financial return as a **weak reward** in serious leisure. This study tests that claim at scale using sentiment as a proxy: positive sentiment → rewards, negative sentiment → costs.

**Methods:**
1. Run sentiment model (`cardiffnlp/twitter-roberta-base-sentiment-latest`) on all posts → positive / neutral / negative per post
2. Run same sentiment model on all comments → positive / neutral / negative per comment
3. Aggregate per topic: % positive posts, % neutral posts, % negative posts; same for comments
4. **Financial spotlight:** identify financially-oriented topics from RQ1 labels (expected: prices, grading, fakes, scalpers, buying/selling) → compare their sentiment distribution to recreational topics (expected: pulls, collections, deck building) → if financial topics are more negative, Stebbins's "weak reward" claim is challenged
5. **Qualitative layer:** while reading ~20 posts per topic (RQ1 reading), note the dominant Stebbins reward or cost type — gives sentiment scores a theoretical name
   - Reward types: self-gratification, accomplishment, social belonging, financial return
   - Cost types: disappointment, tension, annoyance/dislikes
6. **Collecting vs. playing comparison:** group topics by RQ1 category → compare average sentiment between collecting and playing topics
7. **Comment vs. post comparison:** does the community respond more positively or negatively than the original poster? (e.g. anxious question about fakes → reassuring answers)
8. Optional: sentiment trends by year — did financial negativity grow after 2020 (COVID-era scalper boom)?

**Outputs:**
- Chart: sentiment per topic sorted most positive → most negative (bar chart with % positive/negative)
- Chart: financial topics vs. recreational topics sentiment comparison
- Chart: collecting topics vs. playing topics sentiment comparison
- Chart: post sentiment vs. comment sentiment per topic (are answers more positive than questions?)
- Table: topic → label → category → % positive → % negative → dominant reward/cost (Stebbins term)
- Key finding to look for: financial topics cluster at the negative end → challenges Stebbins's weak reward claim → this is the theoretical contribution

---

### Discussion section — how outputs connect back to theory

**RQ1 → Stebbins:** The topics you find ARE the specialized knowledge landscape. Name them in Stebbins's terms: knowledge about value and grading = financial knowledge; knowledge about rules and deck building = technical/competitive knowledge; knowledge about pulls and sets = cultural/community knowledge.

**RQ2 → Hektor:** Show the balance of asking vs. showing per topic. Key argument: this community is not just seeking information — it is also actively publishing (showing). Savolainen (2011b) found blogs used more for sharing than asking; this study can show whether Reddit's r/PokemonTCG follows the same pattern or differs by topic.

**RQ3 → Stebbins + Kari & Hartel:** If financial topics are negative, that's the "higher thing becoming a lower thing" (Kari & Hartel) — collecting for pleasure turning into work/stress when money is involved. This connects all three theories in the discussion: the hobby is mostly pleasurable (Stebbins rewards dominate), BUT financial return topics are where costs concentrate, which challenges Stebbins and confirms Kari & Hartel's concern about lower vs. higher things.

**How to discuss each RQ's outputs:**

RQ1 — Topic table + charts
Present the ~30 topics and say: "These are the knowledge types this community cares about." Name them using Stebbins's language — specialized knowledge about value, authenticity, technique, community culture. The collecting/playing/shared breakdown shows this community is not just one hobbyist type — it's both, which is rare in the literature.

RQ2 — Asking/showing + comment behavior charts
Present the balance per topic and say: "This community doesn't just seek information — it also publishes." Topics like pulls and collections are mostly showing (Hektor's dress + publish). Topics like grading and fakes are mostly asking (search & retrieve). The comment/upvote comparison shows HOW the community responds differently — questions get answered (knowledge exchange), showing posts get liked (social reward). That directly maps to Stebbins's social rewards.

RQ3 — Sentiment charts + topic table with reward/cost labels
Sort topics from most positive to most negative and say: "Most of the community's discourse is positive or neutral — rewards dominate." Then zoom in: financial topics sit at the negative end. That's the argument — financial return isn't a weak reward, it's where the costs are. Connect back to Kari & Hartel: the hobby is a "higher thing" but money pulls it toward "lower things." That's the theoretical contribution — one paragraph, very clean.

**The key synthesis move (RQ2 + RQ3 together):**
Showing posts are positive (self-gratification reward — Stebbins). Asking posts about money/fakes/grading are negative (cost/tension — Stebbins). The community's pleasure lives in sharing; its stress lives in financial knowledge-seeking. This is the whole thesis argument in one sentence. Use this to open the discussion section.

**The one-paragraph thesis argument (for discussion opening):**
> This study set out to examine how Pokémon TCG hobbyists seek and share specialized knowledge on Reddit, and what rewards and costs come with it. The results show a community engaged in a wide range of knowledge activities — from asking questions about card authenticity to publishing collection achievements — consistent with both Hektor's information activities and Stebbins's effort to gain specialized knowledge. Most topics carry positive or neutral sentiment, supporting Stebbins's view of serious leisure as reward-rich. However, financially-oriented topics — prices, grading, fakes, and scalpers — cluster at the negative end of the sentiment spectrum, suggesting that financial return is not a weak reward but a significant source of cost. This finding challenges Stebbins (2007) and aligns with Kari and Hartel's (2007) warning that higher things can become lower things when money enters the picture.

## Analysis pipeline — current state (as of 20 Nov 2026)

### ✅ Stage 1 — Activity classification (RQ1)
- Classifier: TF-IDF + Logistic Regression (scikit-learn), trained on 550 hand-coded posts
- Validation: Cohen's κ = 0.718 (n=220), accuracy 77%, F1=0.805
- Full corpus classified: 249,900 exchange posts (38.4%), 400,575 publish posts (61.6%)
- Key file: `classifier_tfidf_logreg.joblib`

### ✅ Stage 2 — Codebook construction
- 13 topics derived inductively via thematic analysis to saturation
- Three orientations: gameplay (topics 1–2), collecting (topics 3,6,11–13), market (topics 4–10)
- Codebook stored in: `coding/llm_topic_batch.py` (CODEBOOK + TOPIC_KEYS)
- Codebook frozen before any LLM classification run

### ✅ Stage 1 behavioral tests (Halterman & Keith 2026 framework)
- Tested on GPT-OSS 120B and Qwen 3.8 Flash via Together.ai
- Both models passed all 4 tests (label compliance, definition recall, example recall, order stability)
- Results saved: `data/validation/stage1_behavioral_tests_gpt-oss-120b.csv` and `stage1_behavioral_tests_qwen3_8-flash.csv`
- Results recorded in `methodology_draft.md` Section 4.5

### 🔄 Stage 2 — LLM validation (IN PROGRESS as of 20 Nov 2026)
- Validation sample: 318 hand-coded posts from `data/hand_coding/Coding_1120_384_all.csv`
- Running simultaneously on two models:
  - GPT-OSS 120B (`openai/gpt-oss-120b`) via Together.ai
  - Qwen 3.8 Flash (`Qwen/Qwen3.8-Flash`) via Together.ai
- Output CSVs: `data/results/gpt-oss-120b_topic_results_validation.csv` and `qwen3_8-flash_topic_results_validation.csv`
- Script: `coding/llm_topic_together.py --model [gpt-oss|qwen]`
- **NEXT: compute Cohen's κ for both models; choose production model; run production classification**

### 🔲 Stage 3 — Production classification
- 7,887 posts stratified sample (2016–2026, ~400–892/year)
- Run winning model from validation on full stratified sample
- Output: topic proportions per year → feeds RQ2 and RQ3

### 🔲 Stage 4 — Ablation study
- Script: `coding/ablation_codebook.py`
- Three conditions: full codebook / no codebook / names only
- Compares κ across conditions to show codebook adds value

## Key scripts
- `coding/llm_topic_together.py` — Stage 2 validation and production classification
- `coding/stage1_behavioral_tests.py` — Stage 1 behavioral tests
- `coding/ablation_codebook.py` — Ablation study
- `coding/llm_topic_batch.py` — CODEBOOK and TOPIC_KEYS (source of truth)
- `rq2_regression.py` — RQ2 analysis
- `rq3_analysis.py` — RQ3 longitudinal analysis (if separate)

## Thesis chapter files
- `introduction_logic.md` — notes + 1 draft paragraph
- `LIT_REVIEW.md` — all sources, notes-level, not prose yet
- `methodology_draft.md` — **most complete, actual thesis prose**
- `RESULTS.md` — prose draft dated Nov 17
- `DISCUSSION.md` — structured placeholders (created Nov 20)
- `CONCLUSION.md` — structured placeholders (created Nov 20)

## Pending decisions / flags
- ✅ Heck et al. (2026) — CONFIRMED HALLUCINATION (24 Nov 2026). Removed from all .md files. Replaced with Pompei & Nonino (2026) for price/asset claims, Abrahamse et al. (2026) for CCG category claims, Cronkite News (2025) for competitive infrastructure.
- ⚑ Cohen's κ for topic classification pending — placeholder in methodology_draft.md Section 4.5
- ⚑ Section 3 (why LLM over BERTopic/LDA) referenced in methodology but not written yet
- ⚑ Intro and lit review are notes-level, need prose writing
- ⚑ Post-run fixup needed: normalize hand_topic format in validation CSVs, recompute match_topic

## Outputs needed
- CSV + charts: topic sizes, collecting/playing breakdown, asking vs. showing per topic, comment behavior per post type, sentiment per topic, reward/cost per topic, collecting vs. playing.
- Plain-language summary of each result for thesis text.

## Ethics
- Anonymize all usernames in all outputs.
- Paraphrase example posts — never quote verbatim with usernames.
- Never modify or delete the original database.
- Document data provenance; check with supervisor and ethics board.

## Key references
- Case, D. O. (2009). Serial collecting as leisure, and coin collecting in particular. *Library Trends, 57*(4), 729–752.
- Cox, A. M., Clough, P. D., & Marlow, J. (2008). Flickr: A first look at user behaviour in the context of photography as serious leisure. *Information Research, 13*(1).
- Fiesler, C., Zimmer, M., Proferes, N., Gilbert, S., & Jones, N. (2024). Remember the human. *PACMHCI, 8*(GROUP), 1–33.
- Fulton, C. (2009). Quid pro quo: Information sharing in leisure activities. *Library Trends, 57*(4), 753–768.
- Grootendorst, M. (2022). BERTopic: Neural topic modeling with a class-based TF-IDF procedure. arXiv:2203.05794.
- Hartel, J. (2003). The serious leisure frontier in LIS: Hobby domains. *Knowledge Organization, 30*(3/4), 228–238.
- Hartel, J., Cox, A. M., & Griffin, B. L. (2016). Information activity in serious leisure. *Information Research, 21*(4), paper 728.
- Hektor, A. (2001). *What's the use? Internet and information behavior in everyday life* [Doctoral dissertation, Linköping University].
- Kari, J., & Hartel, J. (2007). Information and higher things in life. *JASIST, 58*(8), 1131–1147.
- Lee, C. P., & Trace, C. B. (2009). The role of information in a community of hobbyist collectors. *JASIST, 60*(3), 621–637.
- Loureiro, D., et al. (2022). TimeLMs: Diachronic language models from Twitter. *ACL 2022*, 251–260.
- Pilerot, O. (2012). LIS research on information sharing activities. *Journal of Documentation, 68*(4), 559–581.
- Prigoda, E., & McKenzie, P. J. (2007). Purls of wisdom. *Journal of Documentation, 63*(1), 90–114.
- Proferes, N., Jones, N., Gilbert, S., Fiesler, C., & Zimmer, M. (2021). Studying Reddit. *Social Media + Society, 7*(2).
- Rosenbaum, H., & Shachaf, P. (2010). A structuration approach to online communities of practice. *JASIST, 61*(9), 1933–1944.
- Savolainen, R. (1995). Everyday life information seeking. *LISR, 17*(3), 259–294.
- Savolainen, R. (2011a). Requesting and providing information in blogs and discussion forums. *Journal of Documentation, 67*(5), 863–886.
- Savolainen, R. (2011b). Asking and sharing information in the blogosphere. *LISR, 33*(1), 73–79.
- Shah, C., Oh, S., & Oh, J. S. (2009). Research agenda for social Q&A. *LISR, 31*(4), 205–209.
- Stebbins, R. A. (1982). Serious leisure: A conceptual statement. *Pacific Sociological Review, 25*(2), 251–272.
- Stebbins, R. A. (2007). *Serious leisure: A perspective for our time*. Transaction.
- Walker, E. P. (2013). *Amateur wizards: Exploring involvement in Magic: The Gathering as serious leisure* [Master's thesis, Memorial University of Newfoundland].
- Weber, J. R. (2025). Hektor's framework, embodiment and superabundance in research on information activities in serious leisure. *Information Research, 30*(1).
- Wilson, T. D. (1999). Models in information behaviour research. *Journal of Documentation, 55*(3), 249–270.
- Wilson, T. D. (2000). Human information behavior. *Informing Science, 3*(2), 49–55.
