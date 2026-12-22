# Conclusion — Working Draft
*Short chapter. Answers: what did you find, why does it matter, what comes next.*

---

## 6. Conclusion

### 6.1 Summary of findings

This study examined ten years of information-seeking behavior on r/PokemonTCG, classifying 740,039 posts by activity type and a stratified sample of exchange posts by topic and orientation. RQ1 found that 39.5% of all posts were exchange posts (292,024 posts), confirming that r/PokemonTCG is an information-rich environment in the sense Hartel (2003) proposed — knowledge-seeking is structural to this community, not incidental. The majority of posts (60.5%) were publish posts: showing, not asking, is the dominant mode of participation. Hektor's typology of information activities applies cleanly to this online hobby context.

RQ2 found that market was the dominant orientation of information exchange across the full decade (46.8% of exchange posts in the weighted aggregate), with collecting at 34.9% and gameplay at 18.3%. In 2016, market (39.2%) and gameplay (39.4%) were roughly equal and together accounted for the majority of exchange activity, with collecting the smallest orientation (21.4%). The community was not a pure hobby community from the start: financial navigation was the largest category of information exchange from the first year of data. Within collecting, set knowledge questions dominated in 2016 (58%), reflecting a community still discovering its own hobby landscape.

RQ3 found that 2020 was a structural break with two permanent effects. Gameplay orientation, which had been 39.4% of exchange in 2016 and essentially equal to market, fell to 9.7% in 2020 and reached 5.32% by 2025. Market orientation spiked to 56.2% in 2020 and did not return to pre-boom levels, ranging from 46.7% to 56.3% across 2022–2025. What also changed was the character of market discourse: grading questions surged from 1.8% to 19.7% in 2020 and remained at 13–17% through the plateau, and reseller and scalper questions grew from 0.9% to 7.7% by 2025. The collecting orientation grew and diversified throughout — from a set-knowledge-dominant community in 2016 toward a more varied collecting practice, with aesthetics and physical care growing substantially post-2020.

---

### 6.2 Contribution

This study makes two contributions. The first is empirical and theoretical: it provides large-scale longitudinal evidence that financial return is not a weak reward in serious leisure when the hobby involves commodity objects with volatile monetary value. Market-oriented information seeking was the dominant orientation throughout the decade (46.8% weighted aggregate) — not an intrusion into a pure hobby community but the largest single category of information exchange from the first year of data. This challenges Stebbins' (2007) characterisation directly and extends the serious leisure framework to account for commodity-intensive hobbies where financial and hobbyist logics coexist as the normal condition rather than the exception.

The second contribution is methodological. The study demonstrates a validated human-LLM pipeline for large-scale topic classification in information behavior research: a researcher-developed codebook, tested against hand-coded data (κ=0.680 at topic level, κ=0.787 at orientation level), applied via open-weight language models at a scale manual coding could not reach. The codebook component ablation shows that definitions are the load-bearing element of such pipelines, with practical implications for researchers designing similar workflows. The probabilistic output — soft topic shares rather than hard labels — captures genuine ambiguity in the data and enables orientation-level analysis with higher reliability than top-1 classification alone.

---

### 6.3 Implications

For information science, the findings confirm that large-scale hobby communities on Reddit are tractable research sites for information behavior studies when hybrid human-LLM methods are used. Prior work in this tradition relied on small samples, interviews, and single hobbyist types. This study shows that the patterns Hartel (2003) and Hartel, Cox and Griffin (2016) identified in smaller contexts hold at scale — and that scale reveals longitudinal dynamics, such as the 2020 gameplay collapse and the shifting character of market discourse, that would be invisible to qualitative methods alone.

For serious leisure theory, the persistent market orientation finding suggests that Stebbins' reward framework needs refinement for commodity-intensive hobbies. Financial return should be treated as a variable rather than a constant — weak in some hobby contexts, structurally central in others — with the determining factor being whether the objects of the hobby carry real and volatile monetary value. The collapse of the gameplay community after 2020 also points to a gap in the framework: Stebbins describes the rewards and qualities of individual participation but does not account for how shifts in community composition change the information environment for participants who remain.

For researchers studying online communities, the longitudinal topic data show that information-seeking patterns are a sensitive early signal of community identity shifts. The gradual decline of gameplay-oriented exchange from 2016 to 2019 — before the 2020 collapse — suggests the gameplay community was already shrinking before the boom made it visible. Tracking what a community collectively asks about over time may reveal structural changes in composition before they become apparent in membership statistics or qualitative observation.

---

### 6.4 Future directions

The most direct extensions are methodological: instruction-tuning the classifier on the existing 318 labeled posts, extending classification to comment threads to capture the answering side of exchange, and testing sensitivity to model scale. Substantively, comparing r/MagicTCG and r/yugioh using the same pipeline would determine whether the persistent market orientation found here is specific to Pokémon TCG or structural across commodity-based TCG communities. Linking longitudinal topic data to card price indices would test whether market-oriented information seeking leads or lags financial market movements — a question about whether communities construct financialization or merely respond to it.

---

### 6.5 Closing statement

Pokémon TCG presents itself as a hobby — a game, a collecting pursuit, a source of nostalgia and community. What ten years of its members' questions reveal is something more complicated: a community where financial logic was never absent, where market navigation was part of the knowledge landscape from the beginning, and where the 2020 boom did not introduce money so much as it amplified a dynamic already present. The gameplay community was already in decline before 2020 and did not return after the boom. Whether it left because the subreddit's information environment became less hospitable to its concerns, or migrated to other spaces, or simply reflected a broader shift in who plays the game, the data cannot say. What the data show is that it shrank, and that what remained is a collecting community and a market community sharing a platform, their boundary occasionally more porous but mostly intact, each asking what it has always asked. Stebbins argued that serious leisure is defined by what participants find meaningful enough to invest effort in learning. The information r/PokemonTCG sought over ten years answers that question: for most of its members, most of the time, what was worth knowing was how the market worked — and alongside that, always, how to collect within it.
