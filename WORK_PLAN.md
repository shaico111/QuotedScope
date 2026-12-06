# QuotedScope - Work Plan

Undergraduate HIT course project on large language models for natural language processing. Authors: Liza and Shai.

Repository: [shaico111/QuotedScope](https://github.com/shaico111/QuotedScope). Updated 2026-12-05 for plan v4.17. The detailed and reviewed plan is [MIDTERM_PLAN.md](MIDTERM_PLAN.md); dated tasks are in [TASKS.md](TASKS.md).

## 1. Project summary

QuotedScope detects 0–3 BANKING77 intents in a natural customer message and tags each one with its state (DONE, DECLINED, NOW, LATER) using two fine-tuned DistilBERT models: a multi-label detector (Model A) and a per-intent tagger (Model B). A matched experiment tests whether counterfactual training data reduce reliance on surface cues. See [README.md](README.md).

## 2. How the project evolved

| Date | Stage | What changed |
| --- | --- | --- |
| 2026-11 | Proposal | Single-intent design: choose the active one of two requests (Role-Swap benchmark, D0–D3 augmentation) |
| Proposal presentation | Lecturer feedback | Broaden to mixed intents with per-intent attributes; two models; avoid a "last week" detector ([feedback log](docs/feedback_log.md)) |
| 2026-12-05 | Midterm plan v4.9 | Reframed design; all earlier methodological safeguards kept; approved by the course reviewer bot with no remaining issues |
| 2026-12-05 | Plan v4.10–v4.17 | Compute: Llama 3.1 8B generation through OpenRouter (pinned bf16 provider, ≤ $10); all training and local inference on an RTX 4080 desktop |
| 2026-12-06 | Task 3 closeout | One stronger candidate failed the frozen probe and group-validity gates. Annotation and production are paused. The proposed interim scope needs team and instructor approval. [Closeout](reports/task3/stronger_candidate_closeout.md) |

## 3. Course milestones and requirements

| Milestone | Course weight per proposal materials | Evidence to prepare |
| --- | --- | --- |
| Proposal presentation | Feedback and approval | Use case, formal task, related work, data and models, evaluation and feasible schedule |
| Interim presentation (2026-12-13) | 20% | Refined problem, comparison of at least three papers, data and EDA, working baseline, initial metrics, error analysis, completion plan |
| Final presentation (2027-01-07) | 40% | Reproducible methodology, fine-tuning and baseline results, success criteria, error analysis and limitations |
| GitHub submission (2027-01-17) | 40% | README, slides, permitted data samples, access instructions, code, configurations, dependencies and reproducible results |

## 4. Phases

| Phase | Tasks | Window |
| --- | --- | --- |
| Design | 1, 2, 3, 1b | 12-05 – 12-08 |
| Interim data | 4, 5, 8a | 12-08 – 12-09 |
| Interim models and analysis | 6a, 6b, 7, 8b, 9 | 12-09 – 12-11 |
| Interim deck | 10 | 12-12 – 12-13 |
| Final data | 11, 12, 13 | 12-12 – 12-20 |
| Final experiments | 14a, L, 14b, 16 | 12-21 – 01-03 |
| Delivery | 17 | 01-04 – 01-17 |

## 5. Methodological guardrails

- Source-disjoint train, dev-tuning, dev-evaluation and test partitions; model selection on dev-tuning only.
- Every evaluation record human-validated: blind double review for the dev-evaluation and generated test sets; author label plus one blind reviewer for the human-written test; one reviewer for the dev-tuning set. Training data are screened automatically and audited by sampling.
- Test pools are not scored by any method before the experiment lock.
- S and CF arms matched on specs, sources, intent sets and instance counts; residual differences reported.
- Report actual sample sizes, agreement, rejections and negative or inconclusive results.

## 6. Open questions

- Confirm presentation slots and the submission cutoff.
- Confirm that two fine-tuned DistilBERT models meet the course's model requirement.
- Create an OpenRouter account with a $10 credit cap and accept the Llama 3.1 licence terms before task 3.
