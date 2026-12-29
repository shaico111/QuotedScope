# QuotedScope

**Which banking requests appear in one customer message, and what state is each one in?**

HIT course project, *Large Language Models for NLP* (LLM Course 5). Liza and Shai.

| Presentation | PowerPoint | PDF |
| --- | --- | --- |
| Final (Jan 2027): 17 slides + 5 Q&A, Hebrew speaker notes | [slides/final.pptx](slides/final.pptx) | [slides/final.pdf](slides/final.pdf) |
| Midterm (Dec 2026): 16 slides + 3 Q&A, Hebrew speaker notes | [slides/midterm.pptx](slides/midterm.pptx) | [slides/midterm.pdf](slides/midterm.pdf) |
| Proposal (Nov 2026): original single-intent design | [slides/proposal.pptx](slides/proposal.pptx) | [slides/proposal.pdf](slides/proposal.pdf) |

Full write-up: [docs/midterm_report.md](docs/midterm_report.md). Detector study (77 or 12 outputs): [docs/model_a_scope_investigation.md](docs/model_a_scope_investigation.md).

The speaker notes cite `HANDOFF_SUMMARY.md` and `tables/…`; both are in [results/model_a_scope/handoff/](results/model_a_scope/handoff/). The `predictions/…` files hold message text and are not published. Earlier versions of the midterm deck are in the git history: the run1 version with the 77-output detector (commit `22b5fe0`) and the 19-slide draft from the detector study (commit `f245e10`).

---

## The problem

Intent classifiers are usually trained as if every message has one intent (BANKING77 does this). Real customer messages often mention several matters, each in a different state. A router has to know **which** topics are present **and** what the customer wants for each one.

**Input:** one English customer message (chat, email or phone style).
**Output:** 0–3 topics from 12 BANKING77 labels, each with one state.

| State | Meaning |
| --- | --- |
| `NOW` | wanted now: a question, a request or an unresolved problem |
| `LATER` | wanted, but at a later time, step or condition |
| `DONE` | already resolved; nothing more needed |
| `DECLINED` | the customer explicitly refuses an action the bank could take (action topics only) |

**Example** (generated training message `train-s0031`):

> "Hey, I got my new card activated already, so that part's sorted. I also sent a transfer this morning, but if it hasn't gone through by later today I may want to cancel it. The bigger issue is my card payment just got declined at checkout even though I thought everything should be fine — can you tell me why?"

```json
{"intents": [{"label": "activate_my_card",      "state": "DONE"},
             {"label": "cancel_transfer",       "state": "LATER"},
             {"label": "declined_card_payment", "state": "NOW"}]}
```

**What changed since the proposal.** The proposal asked a model to choose the one active request out of two. After the lecturer's feedback, the task became detecting every topic and tagging the state of each. [docs/changes_since_proposal.md](docs/changes_since_proposal.md) lists each piece of feedback and what changed.

## How it works

![Inference pipeline](visuals/pipeline_inference_a12.png)

- **Model A (detector):** DistilBERT multi-label classifier with 12 sigmoid outputs, one per topic. BANKING77 utterances of other topics train it to output nothing. It keeps at most 3 labels above a threshold tuned on the tuning split (0.15). Why it changed from 77 outputs: [docs/model_a_scope_investigation.md](docs/model_a_scope_investigation.md).
- **Model B (tagger):** DistilBERT cross-encoder on `topic [SEP] message`, with three heads (status, polarity, timing) decoded into the four states.
- **Research question 2:** two training sets of equal size are built from the same 135 base messages. **S** rewords each message and keeps every state; **CF** flips exactly one state. Does CF teach Model B to follow the state change?

**Data.** No public dataset labels several intents with a state for each, so we generate one:

![Data generation](visuals/pipeline_generation.png)

1. A script draws topics, states, style and tone, seeded by BANKING77 utterances.
2. GPT-5.4 Mini writes the message; local checks confirm each label is supported by a quote.
3. Gemini 3 Flash reads it **blind** (message + topic definitions only). On a mismatch the writer gets one repair; otherwise the message is rejected.
4. Every evaluation message is read by a person, then annotated blind by both of us and adjudicated jointly (state κ = 0.89 before adjudication).

| Split | Messages |
| --- | --- |
| Train | 454 = 184 base + 135 paraphrases (S) + 135 state flips (CF) |
| Dev, tuning | 35 |
| Dev, evaluation (after human review) | 68 = 56 standard + 6 contrast pairs |

## Results (development data, training seed 13, preliminary)

Evaluated on the 56 adjudicated standard dev messages (96 topic mentions) and 6 contrast pairs. Source files: [results/run1-a12/](results/run1-a12/) (current detector), [results/run1/](results/run1/) (run1: taggers, and the earlier 77-output detector).

| What | Baseline | Ours |
| --- | --- | --- |
| Topic detection, micro-F1 | single-intent DistilBERT (12 topics) 0.632 | **Model A 0.989** (5-seed mean 0.979) · run1 77-output 0.830 |
| State tagging with correct topics, accuracy | majority 0.552 · cue rules 0.740 | **Model B** 0.854 · S 0.896 · CF **0.906** |
| End to end, (topic, state) micro-F1 | — | A + B 0.842 · S 0.884 · CF **0.905** |
| Contrast pairs fully correct (RQ2) | S 0/6 | **CF 4/6** (sign test p = 0.125) |

The detector configuration was chosen using these development messages, so the detection and end-to-end numbers are optimistic. The project's test sets are not built yet, and the official BANKING77 test split is not used.

The RQ2 direction favours CF, but with 6 pairs and one seed this is not yet a confirmed effect. The final round uses three seeds and a larger sealed test, including human-written messages.

## Repository structure

```
QuotedScope/
├── slides/          presentations, each as .pptx and .pdf
├── notebooks/       the whole pipeline, run in order 01 → 07
├── scripts/         shared code the notebooks call
│   ├── qs/          generation loop and writer/reader prompts (pipeline.py), detector, annotation agreement, schema, API client, plot style
│   ├── model_a_scope*.py   the 77-vs-12 detector study
│   ├── baselines.py, train_single_intent.py, evaluate.py, task2_partition.py
├── configs/         refusable actions and cue-word pools
├── data/manifests/  BANKING77 source partition and leakage audit (no message text)
├── results/         run1 metrics and EDA (run1/), current detector on run1 (run1-a12/), detector study (model_a_scope/)
├── visuals/         pipeline diagrams
├── docs/            midterm report, detector study, changes since the proposal, annotation guide, references, literature review
└── tests/           offline tests
```

| Notebook | Does |
| --- | --- |
| [01_build_specs](notebooks/01_build_specs.ipynb) | downloads BANKING77, partitions sources, writes the private assignments for every split |
| [02_generate](notebooks/02_generate.ipynb) | write → local checks → blind read → one repair; funnel and spend (needs an API key) |
| [03_export_review](notebooks/03_export_review.ipynb) | datasets, S/CF arms, data audit, curation, blind annotation sheets |
| [04_eda](notebooks/04_eda.ipynb) | exploratory analysis: figures with what each shows and what it changed |
| [05_review_agreement](notebooks/05_review_agreement.ipynb) | annotation checks, inter-annotator agreement, adjudication list |
| [06_train_evaluate](notebooks/06_train_evaluate.ipynb) | baselines, Model A, Model B (main / S / CF), scoring, per-topic results, RQ2 |
| [07_demo](notebooks/07_demo.ipynb) | one message through Model A and Model B, step by step |

## Run it

Tested with Python 3.12 on Windows 11 with an RTX 4080 (CUDA 12.8).

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m ipykernel install --user --name quotedscope --display-name "QuotedScope (.venv)"
.venv\Scripts\python -m pytest tests
```

On Linux or macOS use `.venv/bin/python` and the PyTorch build for your hardware. Notebook 02 needs an OpenRouter key: copy `.env.example` to `.env` and fill in `OPENROUTER_API_KEY` (never commit `.env`). Paid calls are also refused unless the environment variable `QS_ALLOW_PAID_API=1` is set.

Run the notebooks in order with the *QuotedScope (.venv)* kernel. Run outputs go to the git-ignored `data/pipeline/<RUN>/`; use a new `RUN` name whenever prompts or settings change.

<details>
<summary>Two manual steps between notebooks 03 and 06</summary>

**Curation.** Notebook 03 writes `data/pipeline/<RUN>/datasets/dev_eval_all.jsonl`. Read every message and create `data/pipeline/<RUN>/curation.json`:

```json
{"reviewed": ["dev_eval-s0000", "..."], "rejected": {"dev_eval-s0007": "reason"}}
```

Rejecting either half of a contrast pair drops the pair. Re-run notebook 03. Unread messages stay out of dev, and no annotation sheets are written while any message is unread.

**Blind annotation.** Each annotator fills `review/dev_eval_annotation_<name>.xlsx` alone, following [docs/annotation_guide.md](docs/annotation_guide.md). Notebook 05 checks the sheets, computes agreement and lists items for joint adjudication. Then re-run notebooks 03, 04 and 06.

</details>

## Data and licences

- **BANKING77**, CC-BY-4.0. Downloaded by notebook 01, not committed.
- **Generated messages** are synthetic: `openai/gpt-5.4-mini` (writer) and `google/gemini-3-flash-preview` (blind reader) through OpenRouter, with data collection denied. Exact settings: [results/run1/generation_summary.json](results/run1/generation_summary.json). Only aggregates are published here.
- **Limitations:** English only, single turns, 0–3 topics; dev is generated the same way as training data. A human-written test set is planned.

## Branches

`main` holds only what the project needs today. The working history stays on the other branches:

| Branch | Contents |
| --- | --- |
| [`midterm`](https://github.com/shaico111/QuotedScope/tree/midterm) | full development history: the closed Dec 5–7 Llama generation pilots and their annotation sheets, earlier plans and working notes, the Hebrew script and Q&A sheet, the earlier 28-slide deck |
| [`proposal-kit`](https://github.com/shaico111/QuotedScope/tree/proposal-kit) | proposal-stage planning material |
| [`model-a-scope`](https://github.com/shaico111/QuotedScope/tree/model-a-scope) | the detector study as it was developed (merged into `main`) |

**Still to add before the final submission** (course [GitHub submission guide](https://www.apartsin.com/teaching/guides/github-submission.html)): a visual abstract, team members and contributions, a `LICENSE` file, sample data files, and the final slides.
