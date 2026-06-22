# TakeMeter — r/nba Discourse Classifier

A fine-tuned text classifier that categorizes r/nba Reddit posts into three discourse types: **analysis**, **hot_take**, and **reaction**. Built as Project 3 for CodePath AI201.

---

## Community

**r/nba** (~8M members) is the primary NBA discussion subreddit. It produces a wide range of discourse quality: game threads filled with live reactions, debate posts full of unsubstantiated hot takes, and occasional stat-heavy analytical breakdowns. The community itself distinguishes between these modes — regulars call out "bad takes" and upvote "actually substantive" posts — making this a naturally grounded classification task.

Why it works for a classifier: posts are text-heavy, the three discourse modes are stable and recognizable, and the distinction maps to real community values rather than an arbitrary external taxonomy.

---

## Label Taxonomy

| Label | Definition | Example 1 | Example 2 |
|---|---|---|---|
| `analysis` | Structured argument using specific, verifiable evidence (stats, historical comparison, tactical observation) | "Jokić's assist-to-turnover ratio this postseason (7.2:1) is the best by any center in the last 20 years per BBall-Ref..." | "The Warriors' defensive rating drops 8 points when Draymond sits. Same pattern in 2019 and 2022..." |
| `hot_take` | Bold, confident opinion stated without supporting evidence; asserts rather than argues | "LeBron is not a top-5 player of all time. Jordan, Kareem, Magic, Bird, and Duncan all had better careers." | "The Knicks will win a championship before the Lakers rebuild works. Book it." |
| `reaction` | Immediate emotional response to a specific recent event; expressing a feeling, not making an argument | "CURRY WITH THE STEPBACK THREE AT THE BUZZER OMG I CANNOT BREATHE" | "Can't believe they traded him. This is such a bad move. I'm done with this team rn" |

**Key decision rule:** A single cherry-picked stat supporting an extreme claim → `hot_take`. A reaction post with 1–2 sentences of incidental reasoning → `reaction`. Emotional framing around a battery of specific stats → `analysis`.

---

## Data Collection

**Source:** Reddit public JSON API (`reddit.com/r/nba.json`) — no authentication required. Collected via `scrape.py`.

**Collection strategy:**
- `analysis`: top/month posts, film room threads, discussion flairs
- `hot_take`: controversial-sorted posts, "unpopular opinion" searches, debate threads
- `reaction`: new posts, game thread searches, trade/injury news posts

**Labeling process:** Posts were pre-labeled using Groq `llama-3.3-70b-versatile` with full label definitions and edge case rules in the system prompt. Every pre-assigned label was manually reviewed and corrected before use. Pre-labeled status tracked in `prelabeled` column.

**Label distribution:**

| Label | Count |
|---|---|
| analysis | 71 |
| hot_take | 74 |
| reaction | 72 |
| **Total** | **217** |

**Difficult-to-label examples:**

| Post excerpt | Labels considered | Decision | Reason |
|---|---|---|---|
| "[SiriusXM] Chris Haynes on Giannis Antetokounmpo: From what I'm hearing this could drag on into free..." | hot_take, reaction | reaction | It is a news update/reaction rather than a bold subjective claim. |
| "Spurs and Knicks in the 1st Quarters of the Finals 158 - 101. Spurs and Knicks in the 4th Quarters..." | reaction, analysis | analysis | Despite emotional framing, it relies heavily on specific quarter-by-quarter stats. |
| "Is trading Jaylen Brown for Giannis even worth it for the Celtics? I feel like they should just run..." | analysis, hot_take | hot_take | Although it discusses team strategy, it lacks concrete stats and relies on assertion. |

---

## Fine-Tuning Approach

**Base model:** `distilbert-base-uncased` (HuggingFace)

**Training setup:** Google Colab free T4 GPU; HuggingFace `transformers` + `datasets` + `scikit-learn`

**Dataset split:** 70% train / 15% validation / 15% test (handled by Colab notebook)

**Hyperparameter decisions:**

| Parameter | Value | Reason |
|---|---|---|
| Epochs | 3 | Default for small datasets to prevent overfitting on ~200 examples |
| Learning rate | 2e-5 | Default; suitable for fine-tuning BERT-family models on small datasets |
| Batch size | 16 | Fits comfortably in Colab T4 GPU memory |

---

## Baseline

**Model:** Groq `llama-3.3-70b-versatile`, zero-shot (no task-specific training)

**Prompt used:**
```
You are a precise text classifier for r/nba Reddit posts.

Classify each post into EXACTLY ONE of these three labels:

analysis — structured argument using specific, verifiable evidence (stats, historical comparisons, tactical observations).
hot_take — bold, confident opinion stated without supporting evidence.
reaction — immediate emotional response to a specific recent event.

Decision rules:
- A single cherry-picked stat supporting an extreme claim → hot_take
- A reaction post with incidental reasoning → reaction
- Emotional framing around a battery of specific stats → analysis

Respond with ONLY the label: analysis, hot_take, or reaction.
```

**How results were collected:** Ran every test-set example through the Groq API via Colab Section 5; parsed model output to extract label; computed accuracy and per-class metrics.

---

## Evaluation Report

### Overall Accuracy

| Model | Accuracy |
|---|---|
| Groq zero-shot baseline | 0.727 |
| Fine-tuned DistilBERT | 0.485 |

### Per-Class Metrics (Fine-Tuned Model)

| Label | Precision | Recall | F1 |
|---|---|---|---|
| analysis | 0.46 | 1.00 | 0.63 |
| hot_take | 0.50 | 0.36 | 0.42 |
| reaction | 1.00 | 0.09 | 0.17 |

### Per-Class Metrics (Groq Baseline)

| Label | Precision | Recall | F1 |
|---|---|---|---|
| analysis | 0.58 | 1.00 | 0.73 |
| hot_take | 1.00 | 0.36 | 0.53 |
| reaction | 0.90 | 0.82 | 0.86 |

### Confusion Matrix (Fine-Tuned Model)

|  | Predicted: analysis | Predicted: hot_take | Predicted: reaction |
|---|---|---|---|
| **True: analysis** | 11 | 0 | 0 |
| **True: hot_take** | 7 | 4 | 0 |
| **True: reaction** | 6 | 4 | 1 |

![Confusion Matrix](confusion_matrix.png)

### Wrong Predictions Analysis

**Example 1:**
- Post: A true "hot take" post about a player being overrated.
- True label: hot_take | Predicted: analysis
- Analysis: DistilBERT heavily over-predicted the `analysis` label (predicting it 24 times out of 33). It likely learned to associate any post of moderate length with "analysis" instead of actually understanding the semantic lack of evidence.

**Example 2:**
- Post: A true "reaction" post expressing shock at a recent game event.
- True label: reaction | Predicted: analysis
- Analysis: The model only correctly predicted a `reaction` post ONCE in the entire test set. It completely failed to learn the features of a reaction, likely due to the dataset being too small (only ~50 training examples per class).

**Example 3:**
- Post: A true "reaction" post complaining about a referee decision.
- True label: reaction | Predicted: hot_take
- Analysis: The model confused the emotional intensity of a reaction for the confident assertion of a hot take, showing that without deep reasoning capabilities, separating these two subjective categories is very difficult for a small model.

### Sample Classifications

| Post (truncated) | True Label | Predicted | Confidence | Notes |
|---|---|---|---|---|
| "The face of the league in the 2040s was born sometime during Wemby's rookie season. LeBron was born..." | hot_take | analysis | 0.37 | Over-predicted `analysis` due to length/structure. |
| "[Charania] The Oklahoma City Thunder are finalizing a trade to send guard Aaron Wiggins to the At..." | reaction | analysis | 0.40 | Completely missed the standard format of a news/reaction post. |
| "Trae Young says he regrets not playing through injury in the 2021 ECF: If what I know now I wou..." | reaction | hot_take | 0.34 | Confused an emotional regret/reaction for an unsubstantiated hot take. |

### Reflection: What the Model Learned vs. What I Intended

The fine-tuned DistilBERT model clearly failed to learn the semantic boundaries between the categories, suffering a massive regression compared to the zero-shot Groq baseline (48.5% vs 72.7%). 

Looking at the confusion matrix, DistilBERT essentially learned a degenerate strategy: it predicted `analysis` for 72% of the test set (24 out of 33 times). Because my dataset was perfectly balanced, this resulted in 100% recall for `analysis`, but terrible precision (0.46) and absolutely abysmal performance on `reaction` (0.09 recall). DistilBERT likely latched onto superficial features like text length or specific punctuation marks, failing to grasp the underlying argumentative structure that the 70B parameter Groq model understood intrinsically.

---

## Spec Reflection

**One way the spec helped:** Clearly defining the boundary rules (e.g. "a single cherry-picked stat = hot take") made the manual labeling and correction process significantly faster and more objective.

**One way implementation diverged:** I had to implement a 2.1 second sleep timer in the Groq API pre-labeling script to respect the free tier rate limits (30 requests per minute).

---

## AI Usage

**Instance 1 — Pre-labeling:** Used Groq `llama-3.3-70b-versatile` to pre-label all collected posts via `prelabel.py`. Provided full label definitions and edge case rules. Manually reviewed and corrected every label. Found the model struggled most with distinguishing between emotional reactions and unsubstantiated hot takes.

**Instance 2 — Failure analysis:** I used Gemini to help me parse the confusion matrix output from Colab. It helped me calculate the precision/recall metrics for the Fine-Tuned model directly from the raw confusion matrix image so I could populate the README tables.

---

## Repository Structure

```
├── planning.md          # Design thinking, label taxonomy, edge case rules
├── README.md            # This file
├── scrape.py            # Reddit scraper (public API, no auth)
├── prelabel.py          # Groq pre-labeling script
├── rnba_labeled.csv     # Final labeled dataset (200+ examples)
├── evaluation_results.json   # Downloaded from Colab
└── confusion_matrix.png      # Downloaded from Colab
```

## How to Reproduce

1. `pip install requests groq`
2. `python scrape.py` — collects ~250 r/nba posts to `rnba_raw.csv`
3. `GROQ_API_KEY=your_key python prelabel.py` — pre-labels with Groq, outputs `rnba_prelabeled.csv`
4. Manually review and correct labels in `rnba_prelabeled.csv`, save as `rnba_labeled.csv`
5. Upload `rnba_labeled.csv` to the Colab notebook, run Sections 1–6
