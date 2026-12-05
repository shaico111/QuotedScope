# QuotedScope

**Mixed-Intent Detection with Per-Intent Status Tagging for Banking Support Messages**

Undergraduate HIT course project on large language models for natural language processing. Authors: Liza and Shai.

> The project was reframed after the lecturer's feedback on the proposal presentation. The previous single-intent design (choosing the active one of two requests) is superseded. The detailed, reviewed plan is [MIDTERM_PLAN.md](MIDTERM_PLAN.md).

## Problem

Intent classifiers are usually trained on data that assume one intent per message, as BANKING77 does. A real customer turn often mentions several banking topics, each in a different state: something already done, something wanted now, something for later, something explicitly not wanted. A router needs to know **which** intents are present **and** what state each one is in.

**Task.** Given one English customer message (20–120 words), output the set of 0–3 BANKING77 intents it contains and, for each one, its state:

| State | Status | Polarity | Timing | Example |
| --- | --- | --- | --- | --- |
| DONE | done | — | — | "I already activated my card." |
| DECLINED | open | not_want | — | "I'm not looking to close my account." |
| NOW | open | want | now | "Can you change my PIN today?" |
| LATER | open | want | later | "After that, I'd like to order a physical card." |

## Planned approach

- **Data.** Natural multi-intent messages will be generated from [BANKING77](https://huggingface.co/datasets/PolyAI/banking77) source utterances with Llama 3.1 8B Instruct (through the OpenRouter API, bf16), under a controlled specification (number of intents, states, styles, cue phrases). Evaluation records will be human-validated by the team.
- **Model A (detector).** DistilBERT multi-label classifier over the 77 intents.
- **Model B (tagger).** DistilBERT that takes `intent + message` and predicts status, polarity and timing.
- **Baselines.** Single-intent DistilBERT, clause-split classifier, cue-word rules, majority state, Qwen2.5-1.5B-Instruct zero-shot.
- **Compute.** All training and local inference on one RTX 4080 (16 GB) desktop; data generation through OpenRouter (budget ≤ $10).

## Research questions

- **RQ1.** How accurately does the two-stage pipeline detect intents and tag their states; which states are easy and which are hard?
- **RQ2.** Does counterfactual training data (the same message with one intent's state changed) make Model B rely less on surface cues such as "last week", compared with an equally sized standard training set?

## Planned evaluation

Intent detection (micro/macro-F1, exact set, zero-intent errors), attribute tagging with gold intents (decoded per-attribute accuracy, 4-state macro-F1, confusion matrix), end-to-end tuple F1, and robustness on contrast pairs, misleading-cue probes, held-out styles and a human-written test.

## Repository map

| Path | Content |
| --- | --- |
| [MIDTERM_PLAN.md](MIDTERM_PLAN.md) | Full midterm plan, reviewed by the course reviewer bot |
| [TASKS.md](TASKS.md), [WORK_PLAN.md](WORK_PLAN.md) | Dated tasks and course milestones |
| [docs/annotation_guide.md](docs/annotation_guide.md) | Labeling rules (provisional until task 1b) |
| [docs/references.md](docs/references.md) | References with verification status |
| [docs/feedback_log.md](docs/feedback_log.md) | Lecturer and reviewer feedback and our responses |
| [prompts/](prompts/), [configs/](configs/) | Generation prompt and configuration (provisional) |
| [slides/proposal/](slides/proposal/) | Proposal presentation (original single-intent design) |
| [docs/QuotedScope Literature.docx](<docs/QuotedScope Literature.docx>) | Literature review (Word) |

## Status

Task 1 (provisional design) is complete. Data generation, training and results are pending. See [TASKS.md](TASKS.md).
