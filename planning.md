# TakeMeter Planning — r/nba Discourse Classifier

## Community

**r/nba** — the primary NBA discussion subreddit (~8M members). Discourse is highly varied: game threads produce raw emotional reactions, dedicated posts range from stat-heavy arguments to baseless hot takes. The community actively polices discourse quality (calling out "bad takes"), making the distinction between analysis, hot takes, and reactions culturally meaningful — not just an academic exercise.

Why it's a strong fit: posts are text-heavy, the discourse patterns are stable and recognizable, and the three core modes (argue, assert, react) map onto real community distinctions that regulars use explicitly.

---

## Label Taxonomy

### `analysis`
**Definition:** The post makes a structured argument supported by specific, verifiable evidence — statistics, historical comparisons, play-by-play observations, or tactical reasoning. The argument would hold even if you stripped the opinion framing.

**Example 1:**
> "Jokić's assist-to-turnover ratio this postseason (7.2:1) is the best by any center in the last 20 years per Basketball-Reference. His playmaking in the pick-and-roll isn't just effective — it's historically anomalous."

**Example 2:**
> "The Warriors' defensive rating drops 8 points when Draymond sits. That's not just lineup math — it's the same pattern we saw in 2019 and 2022. Their drop-coverage scheme collapses without his IQ at the nail."

**Uncertain case:** Post cites one stat but uses it rhetorically rather than building an argument around it. → See edge case rules below.

---

### `hot_take`
**Definition:** A bold, confident opinion stated without supporting evidence. The post asserts a claim — often provocative or contrarian — but does not argue for it. The post might be right, but it relies on assertion rather than reasoning.

**Example 1:**
> "LeBron is not a top-5 player of all time. Jordan, Kareem, Magic, Bird, and Duncan all had better careers. This isn't even controversial if you actually watch basketball."

**Example 2:**
> "The Knicks will win a championship before the Lakers rebuild works. Book it."

**Uncertain case:** Post states a take and includes one supporting stat. → See edge case rules below.

---

### `reaction`
**Definition:** An immediate emotional response to a specific recent event (game result, trade, injury, play). The post is expressing a feeling in the moment — hype, frustration, disbelief. Little to no argument is made; the post is anchored to a specific moment.

**Example 1:**
> "CURRY WITH THE STEPBACK THREE AT THE BUZZER OMG I CANNOT BREATHE"

**Example 2:**
> "Can't believe they traded him. This is such a bad move. I'm done with this team rn"

**Uncertain case:** A reaction post that adds a brief argument ("this trade is bad because..."). → See edge case rules below.

---

## Hard Edge Cases & Decision Rules

### Edge case 1: One-stat hot take
Post: *"LeBron is overrated — his playoff win rate against top-seeded opponents is below .500."*

Could be `hot_take` (bold claim, accusatory framing) or `analysis` (cites a stat).

**Rule:** If the stat is the centerpiece of a structured argument (i.e., it would prove the point even without the opinion framing), label `analysis`. If the stat is decorative — used to sound credible but not actually doing logical work, especially if the claim is disproportionate to the evidence — label `hot_take`. Single cherry-picked stats supporting an extreme claim → `hot_take`.

### Edge case 2: Reaction with a mini-argument
Post: *"That trade is insane. You don't give up three first-rounders for a player on the wrong side of 30. Bad move."*

Could be `reaction` (emotional response to news) or `hot_take` (bold assertion with no real evidence).

**Rule:** If the post is primarily expressing an emotional response to a specific event and any reasoning is incidental (1–2 sentences, no elaboration), label `reaction`. If the post's primary purpose is asserting an opinion (even about an event) without evidence, label `hot_take`. The anchor matters — if remove the event reference and the post loses its meaning, it's `reaction`.

### Edge case 3: Analysis framed emotionally
Post: *"I'm so sick of people sleeping on Tatum. 28 PPG, 8 RPG, 4 APG on 47/38/85 splits in the playoffs this year. He's a top-5 player and it's not close."*

Could be `hot_take` (confident assertion) or `analysis` (specific stats).

**Rule:** If the post provides a battery of specific stats that would justify the conclusion independently of the emotional framing, label `analysis`. Emotional wrapper does not disqualify a post from being `analysis` — the evidence content determines the label.

---

## Data Collection Plan

**Source:** Reddit public API (no auth required via `reddit.com/r/nba.json` or PRAW).

**Targets:**
- `analysis`: 70 examples — collect from top posts of the month, "discussion" flairs, and "film room" threads
- `hot_take`: 70 examples — collect from controversial-sorted posts, debate threads, "unpopular opinion" posts
- `reaction`: 70 examples — collect from game threads, trade/injury news threads, live reaction posts

**Total target:** 210 examples (buffer of 10 for discards)

**If a label is underrepresented after collection:** Pull additional examples from that label's strongest source (e.g., more game threads for `reaction`, more film room posts for `analysis`). Do not pad with borderline examples — it is better to have 60 clean examples than 70 noisy ones.

**Split:** 70% train / 15% validation / 15% test (handled by Colab notebook automatically).

---

## Evaluation Metrics

**Primary metric: per-class F1 score**
Accuracy alone is misleading on a 3-class task — a model that predicts `reaction` 100% of the time would score ~33% accuracy, which looks acceptable without per-class breakdown. F1 (harmonic mean of precision and recall) per class tells us whether the model is actually learning each distinction.

**Secondary metric: confusion matrix**
Reveals directional error patterns — e.g., is the model confusing `hot_take` with `analysis` specifically? A directional bias points to which boundary needs more data or tighter definitions.

**Also reported:** Overall accuracy for comparison with the Groq zero-shot baseline.

**Not sufficient alone:** Accuracy. A 3-class balanced dataset has a 33% random baseline — we need to show all three classes are being learned, not just that the majority class is being predicted.

---

## Definition of Success

The classifier is **genuinely useful** if:
- All three per-class F1 scores are ≥ 0.65
- Overall accuracy exceeds the Groq zero-shot baseline by at least 10 percentage points
- No single class has F1 < 0.50 (a dead class means one distinction is not learned)

**Acceptable for deployment** in a community tool: overall accuracy ≥ 70% and all per-class F1 ≥ 0.60.

**Not acceptable:** Fine-tuned model performing worse than or equal to the zero-shot baseline — that signals a data or labeling problem worth diagnosing before deploying anything.

---

## AI Tool Plan

### 1. Label stress-testing
Before annotating 200 examples, provide the three label definitions and the edge case rules to an LLM and ask it to generate 10 posts that sit at the boundary between two labels. If any generated posts can't be cleanly classified using the existing rules, tighten the definitions before annotating.

### 2. Annotation assistance
Use Groq (`llama-3.3-70b-versatile`) to pre-label all collected posts before manual review. Provide the full label definitions and edge case rules in the prompt. Review and correct every pre-assigned label — do not accept any label without reading the post. Track pre-labeled examples in a `prelabeled` column in the CSV (1 = AI pre-labeled, then human-reviewed; 0 = human-labeled directly). Disclose in README.

### 3. Failure analysis
After fine-tuning, paste all misclassified examples into an LLM and ask it to identify common themes: label pair confused, post length, sarcasm, topic-driven vs. structure-driven errors. Verify every identified pattern by re-reading the examples manually. Include confirmed patterns (and any the LLM got wrong) in the evaluation report.

---

## Hard Annotation Decisions Log

*(Fill in as you annotate — at least 3 required for submission)*

| Post excerpt | Labels considered | Decision | Reason |
|---|---|---|---|
| TBD | | | |

---

## Stretch Features Planned

- [ ] Inter-annotator reliability (have one other person label 30+ examples)
- [ ] Error pattern analysis (systematic failure mode writeup)
- [ ] Deployed interface (Gradio or Streamlit)
