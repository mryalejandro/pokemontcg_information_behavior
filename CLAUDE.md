# Master's Thesis Project: Information Behavior in the Pokémon TCG Community on Reddit

This file gives Claude Code the full background for this project. Read it fully before starting any work.

## About me and how to work with me

- I'm a master's student in library and information science (information behavior research).
- **Deadline: about 4 weeks** for the final thesis writing AND the final presentation (as of 29 Oct 2026).
- I'm comfortable doing the work, but I get overwhelmed when given too much at once.
  **Explain things simply, one step at a time, and check with me before big steps.**
- I prefer mostly computational analysis (because of time), with a small amount of manual/qualitative work.
- Full research proposal (living doc): https://claude.ai/artifact/CgTV8tj3NjcjgC6Dthwtfb

## The data (IMPORTANT: first thing to inspect)

- **One subreddit** about the Pokémon Trading Card Game (both collecting and playing discussions).
- **About 6 years** of posts and comments, already collected.
- Stored in **my own database** on my **external hard drive**.
- Database type, schema, and size are **not yet documented**. The first task is to inspect them.
- **Key requirement:** each comment must link to the post it belongs to (e.g. `link_id` / `post_id`),
  so comments can inherit their post's topic. Verify this early.

## Study design in one paragraph

Using the **Serious Leisure Perspective** (Stebbins) as the theoretical framework, this study examines how
Pokémon TCG hobbyists on Reddit (collectors, players, and people who are both) seek and share information,
and what emotions come with it. It focuses on two parts of the framework: **the effort to gain specialized
knowledge** and **the rewards and costs** that keep people in a hobby. Methods: **topic modeling** (BERTopic)
+ **emotion analysis** (GoEmotions-based model) + a small manual check.
(Social network analysis was considered and dropped in favor of emotion analysis.)

## Research questions

| RQ | Question | Theory | Method |
|---|---|---|---|
| RQ1 | What kinds of knowledge do Pokémon TCG hobbyists seek and share on Reddit? | Effort to gain specialized knowledge | BERTopic on posts + reading ~20 posts per topic |
| RQ2 | What emotions accompany information seeking (posts) and sharing (comments), and how do they differ across knowledge topics? | Rewards and costs | Emotion model on posts and comments, grouped by topic |
| RQ3 | How do the emotional rewards and costs of collecting and playing differ? | Rewards and costs; collectors vs. players | Compare collecting topics vs. playing topics |

## Theoretical framework (short version)

**Serious Leisure Perspective (Stebbins 1982, 2007)**
- Serious leisure = a long-term, skilled, meaningful free-time pursuit (vs. casual leisure).
- Hobbyist subtypes include **collectors** and **players of games**. This community has both.
- Six qualities: perseverance, leisure career, **effort to gain specialized knowledge**,
  **durable benefits (rewards)**, unique ethos/social world, strong identification. The study focuses on the two in bold.
- People stay because **rewards outweigh costs**:
  - Rewards: personal enrichment, self-expression, self-gratification, accomplishment, social belonging.
  - Costs: disappointments, dislikes, tensions.
- In LIS: Hartel (2003) brought it into information research; Hartel, Cox & Griffin (2016) review the field.
  Kari & Hartel (2007): information science should study pleasurable information experiences, not only problems.
  Hobby studies: Case (2009, coin collectors), Lee & Trace (2009, online rubber duck collectors).
- Savolainen (2014): emotions motivate information seeking.
- Optional: Kuhlthau (1991) Information Search Process, uncertainty/anxiety → confidence
  (could be shown via the original poster's follow-up comments: nervous question → relief/gratitude).

**Proposed mapping: Stebbins → GoEmotions categories** (confirm with me before using)

| Stebbins concept | Type | Emotion categories |
|---|---|---|
| Self-gratification | Reward | joy, amusement, excitement |
| Accomplishment, self-image | Reward | pride |
| Social belonging | Reward | gratitude, approval, caring |
| Disappointments | Cost | disappointment, sadness |
| Dislikes | Cost | annoyance, anger, disgust |
| Tensions | Cost | nervousness, fear, confusion |

**Unit design:** posts = information *seeking* (asking); comments = information *sharing* (answering).
Topics come from posts; each comment inherits its post's topic.

## Analysis plan (technical)

### Step 0: Inspect the database
- Identify the DB type, list tables/collections and columns, count rows.
- Confirm the fields: post id, title, body, author, created timestamp, score; comment id, body, author,
  timestamp, score, **link/post id** (and parent id if available, for the optional Kuhlthau analysis).
- Report back to me in plain language before doing anything else.

### Step 1: Cleaning
- Remove bots (AutoModerator and other obvious bots), `[deleted]`/`[removed]` text, and empty posts.
- **Anonymize usernames** (stable codes like `U00001`) in all outputs.
- Keep the original DB untouched. Write cleaned data to new tables or files.

### Step 2: Topic modeling (RQ1)
- **BERTopic** on posts, default settings to start (time is short).
- Input: post title + body. For image-only or very short posts, consider adding top comments.
- Keep hobby terms (PSA, BGS, CGC, alt art, holo, 1st edition, meta, deck, pull, etc.).
  Use a custom stopword list in the vectorizer, not aggressive preprocessing.
- If 6 years is too large to run quickly, use a **random sample of posts** and document it.
- Outputs: topic list with top words and sizes, ~20 representative posts per topic (for me to read and label),
  and a column classifying each topic as **collecting / playing / shared** (I decide the labels).
- Assign every comment its post's topic.

### Step 3: Emotion analysis (RQ2, RQ3)
- A pretrained **GoEmotions** model from Hugging Face (e.g. a RoBERTa model fine-tuned on GoEmotions;
  check which is current and well-used). 27 emotions + neutral, multi-label.
  Derive positive/negative/neutral and reward/cost groupings from it.
- Run on posts AND comments. Truncate long texts to the model's limit; batch on GPU if available.
- Watch hobby slang: "sick pull", "this card is broken", "insane" can be positive.
- RQ2: emotion distribution and reward vs. cost share per topic; posts vs. comments.
- RQ3: the same, collecting topics vs. playing topics.
- Optional (if time): emotion trends by year across the 6 years.

### Step 4: Manual check (small qualitative part)
- Me reading ~20 posts per topic (from Step 2).
- **Validation:** random sample of ~200 posts + comments; I label emotions by hand; compare with the model
  (percent agreement / Cohen's kappa), and list common errors (slang, sarcasm). Build me a simple
  spreadsheet for this labeling.
- Paraphrase examples; never quote verbatim with usernames.

## Outputs I need for the thesis and presentation
- Clean tables (CSV) and clear charts: topic sizes, collecting/playing/shared breakdown,
  emotion distribution per topic, reward vs. cost per topic, posts vs. comments, collecting vs. playing,
  (optional) emotions over time.
- A short plain-language summary of each result that I can turn into thesis text.

## 4-week plan
1. **Week 1:** inspect DB, clean data, check comment→post links. I write the theory chapter (proposal Section 4).
2. **Week 2:** BERTopic (RQ1). I read and label topics and write the methods chapter.
3. **Week 3:** emotion analysis (RQ2, RQ3) + manual check of ~200 items. I write the findings chapter.
4. **Week 4:** discussion, conclusion, slides, rehearse, submit.
- **If behind:** skip the optional parts (yearly trends, Kuhlthau follow-ups). RQ1 + RQ2 is still a complete thesis.

## Ethics
- Anonymize all usernames; report results at the aggregate (topic) level.
- Paraphrase example posts so they can't be found by searching Reddit.
- Never modify or delete the original database.

## Key references (written from memory; verify details before citing)
- Stebbins, R. A. (1982). Serious leisure: A conceptual statement. *Pacific Sociological Review, 25*(2).
- Stebbins, R. A. (2007). *Serious leisure: A perspective for our time*. Transaction.
- Hartel, J. (2003). The serious leisure frontier in LIS: Hobby domains. *Knowledge Organization, 30*(3/4).
- Hartel, J., Cox, A. M., & Griffin, B. L. (2016). Information activity in serious leisure. *Information Research, 21*(4).
- Kari, J., & Hartel, J. (2007). Information and higher things in life. *JASIST, 58*(8).
- Case, D. O. (2009). Serial collecting as leisure, and coin collecting in particular. *Library Trends, 57*(4).
- Lee, C. P., & Trace, C. B. (2009). The role of information in a community of hobbyist collectors. *JASIST, 60*(3).
- Savolainen, R. (2014). Emotions as motivators for information seeking. *LISR, 36*(1).
- Kuhlthau, C. C. (1991). Inside the search process. *JASIS, 42*(5).
- Demszky, D., et al. (2020). GoEmotions: A dataset of fine-grained emotions. *ACL 2020*.
- Grootendorst, M. (2022). BERTopic. arXiv:2203.05794.

## First message to start with
"Read CLAUDE.md. Then help me with Step 0: inspect my database and explain its structure to me simply."
