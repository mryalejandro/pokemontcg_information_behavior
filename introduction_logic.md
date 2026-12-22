# Introduction Logic & Draft
*Working document — motivation, hook, gap, RQs*

---

## The financialization motivation paragraph

**Where it goes:** Introduction, after establishing the community and before stating the RQs. It answers: why this community, why now, why does the shift in information seeking matter?

**Draft:**
> The Pokemon TCG community did not emerge in a vacuum. Card collecting hobbies have always contained a financial dimension — Case (2009) notes that coin collectors routinely track the monetary value of their collections as part of participation, not despite it. In CCG collecting specifically, participants operate on a dual consumption-investment logic simultaneously: collecting for intrinsic meaning while tracking financial value, "at times paradoxically" (Abrahamse et al., 2026). Physical cards appreciate significantly over time and are traded as alternative assets with documented price dynamics (Pompei & Nonino, 2026).
>
> However, the post-2020 period marked a documented intensification of this financial dimension. Abrahamse et al. (2026) document an acceleration of market orientation in CCG communities — driven partly by COVID-19 lockdowns, viral social media content, and speculative buying — that brought new participants whose primary orientation was financial rather than hobbyist. This shift has been covered in mainstream media (Cronkite News, 2025) and documented empirically in secondary market price data (Pompei & Nonino, 2026).
>
> Whether this intensification is visible in the *information seeking* of community members — in what they ask about, in what proportions, and how those proportions changed over the decade — has not been studied. This thesis addresses that gap.

**Sources:** Case (2009); Abrahamse et al. (2026); Pompei & Nonino (2026); Cronkite News (2025)

**What this paragraph does NOT do:**
- Does not claim Pokemon TCG became financialized (that is a finding, not a premise)
- Does not use thesis data to motivate the thesis (circular reasoning)
- Does not assert the market dimension increased — only that it has been documented in the literature

---

## RQs (confirmed, do not sharpen further)

- **RQ1:** What forms of information seeking occur in r/PokemonTCG, and how are they distributed?
- **RQ2:** What topics does information seeking address?
- **RQ3:** How did the composition of information seeking shift between 2016 and 2025?

RQs are exploratory. The financialization narrative is one possible interpretation of RQ3 findings — it goes in the Discussion, not the RQs.

---

## Gap statement (to develop)

No longitudinal, large-scale study of information seeking in a TCG community exists. No application of Hektor's typology in a serious leisure context at this scale. No empirical tracking of the market/non-market balance in information seeking over time. This study addresses all three.

**To verify:** search to confirm no one has applied Hektor + Mansourian to a TCG community before submitting this claim.

---

## Back burner — things to write

- [x] Full introduction draft
- [x] Community description paragraph (r/PokemonTCG, 1.4M members)
- [x] Contribution statement (3 things this study does that haven't been done)

## Contribution statement (draft — 24 Nov 2026)

This study makes three contributions that prior work has not achieved together.

**First, scale and longitudinal depth.** Prior hobbyist information studies are small, qualitative, and cross-sectional. This study classifies 6,600 exchange posts drawn from a stratified ten-year sample of a 650,000-post corpus, making it the largest longitudinal study of information behavior in an online hobby community. The scale makes it possible to track how the composition of information seeking shifts year by year — a question that one-snapshot studies cannot ask.

**Second, a validated human-LLM classification pipeline for theoretically motivated topic coding.** Existing computational approaches to online community analysis rely on unsupervised topic models, which discover statistical patterns but cannot impose theoretically motivated distinctions. This study operationalizes a researcher-developed 13-topic codebook — derived from the Serious Leisure Perspective — through open-weight language models with formal inter-rater reliability validation (Cohen's κ = 0.680 at topic level, κ = 0.787 at orientation level). A codebook component ablation demonstrates that definitions are the load-bearing element of such pipelines. The pipeline and validation design provide a replicable model for researchers seeking to combine theoretical grounding with computational scale.

**Third, an empirical test of Stebbins' financial return claim in a commodity-intensive hobby.** Stebbins (2007) characterizes financial return as a weak reward in serious leisure. This study provides direct longitudinal evidence from a community where the objects of the hobby carry real and volatile monetary value. The finding that market-oriented information seeking dominated across the full decade (46.8% of exchange posts in the weighted aggregate) — and remained dominant even before the 2020 boom — challenges that characterization and extends the serious leisure framework to account for commodity-intensive hobbies where financial and hobbyist logics coexist as the normal condition rather than the exception.

---

## Introduction draft (v2 — 24 Nov 2026)

Every community has questions it asks. What those questions are — and what they are about — tells us something about what that community values. Information seeking is not merely a tool for finding answers; it is, as Talja et al. (2005) argue, constitutive of meaning: what a community collectively asks about shapes what becomes significant within it. This makes information behavior a particularly powerful window into community life, not just a record of what people wanted to know, but evidence of what mattered enough to ask.

Hobby communities make this especially visible. Stebbins (1982, 2007) argues that what distinguishes serious leisure from casual participation is the sustained effort to acquire specialized knowledge — the domain-specific expertise that marks belonging and enables meaningful engagement over time. Hartel (2003) brought this claim into information science, proposing that hobby communities are information-rich environments that the field had the tools to study but had largely overlooked. The implication is that the knowledge a hobby community collectively seeks is not incidental to the hobby — it defines what the hobby is at any given moment. If the character of that knowledge seeking shifts, something in the hobby has shifted too.

The Pokémon Trading Card Game offers a compelling case to examine this. Since its launch in 1996, the game has sustained an active global community of players and collectors across Discord servers, Facebook groups, local game stores, and online forums. Among these platforms, Reddit offers particular advantages as a research site: it is public, persistently archived, and has been established as a valid source for studying community information behavior (Proferes et al., 2021). The subreddit r/PokemonTCG, with over 1.4 million members, functions as a catch-all community rather than a topically filtered one. Gameplay questions, collecting advice, grading inquiries, price checks, and authentication requests all coexist in a single space. This makes it possible to observe the natural internal composition of information seeking — the balance between different kinds of questions — without a selection artifact that a topic-specific community would introduce.

This community also sits at a theoretically interesting intersection. Card collecting hobbies have always had a financial dimension: Case (2009) notes that coin collectors track the monetary value of their collections as a routine part of participation, not despite it. In the Pokémon TCG specifically, Abrahamse et al. (2026) describe participants as operating on a dual consumption-investment logic — collecting for intrinsic meaning while tracking financial value simultaneously, at times paradoxically. Physical cards appreciate significantly over time and are traded as alternative assets with documented price dynamics (Pompei & Nonino, 2026). The post-2020 period saw a documented intensification of this financial dimension, driven by COVID-19 lockdowns, viral media content, and speculative entry into the market (Abrahamse et al., 2026). How much of the community's day-to-day information seeking reflects that financial dimension — relative to recreational, competitive, and collecting concerns — and whether that balance changed over the decade, has not been studied.

No study has examined that question at scale or over time. Research on information behavior in hobby communities remains largely qualitative, small-scale, and cross-sectional (Mansourian, 2020): studies capture snapshots of who hobbyists are as information seekers, what they value, how they share. What is missing is a longitudinal, large-scale account of how information seeking changes as a hobby itself changes. Hektor's (2003) typology of information activities, applied to serious leisure by Hartel, Cox and Griffin (2016), provides a framework for classifying what community members do with information — seeking it through exchange posts, publishing it through sharing posts. Applied to ten years of community data, that framework makes it possible to track not just what a community asks about, but how the composition of its asking shifts year by year. This study draws on 650,475 posts from r/PokemonTCG spanning January 2016 to November 2026 to do exactly that.

This study therefore asks:

- **RQ1:** What forms of information activity dominate r/PokemonTCG, and how are they distributed?
- **RQ2:** What topics and orientations characterise information exchange in r/PokemonTCG?
- **RQ3:** How did the composition of information exchange shift between 2016 and 2025?

The questions are exploratory and descriptive. The financialization hypothesis — that the documented post-2020 market intensification is visible in a shift toward market-oriented information seeking — is one possible interpretation of the longitudinal findings, examined in the Discussion. Chapter 2 situates this study within the information behavior literature and introduces the theoretical framework. Chapter 3 describes the data, classification pipeline, and validation approach. Chapter 4 presents the results. Chapter 5 discusses their implications for information science and serious leisure theory.

---

## Limitations & Future Work (notes)

**Limitations:**
- Single subreddit scope — findings specific to r/PokemonTCG; Reddit skews younger, English-speaking, likely male; not generalizable to Facebook groups, Discord servers, local game stores, non-English communities
- Reddit demographic biases affect who posts and what gets upvoted — the visible information seeking may not represent all community members equally

**Study design justification (methodology, not limitations):**
- r/PokemonTCG chosen as a catch-all community that does not pre-filter by topic orientation — gameplay, collecting, trading, grading, discussion all coexist
- This is a strength for measuring natural internal composition of information seeking; a topic-specific subreddit (e.g. r/PokemonTCGinvestors) would trivially show high market content and reveal nothing about distribution
- The non-trivial finding is possible precisely because the community doesn't predetermine it

**Future work:**
- Compare r/PokemonTCG with topic-specific communities (investment, grading, collecting subreddits) — would reveal whether composition differences reflect community-level specialization or broader cultural shifts in the hobby
- Extend to non-English communities and non-Reddit platforms
- Longitudinal study post-2025 to track whether market orientation continues, plateaus, or recedes
