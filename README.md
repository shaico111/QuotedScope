# QuotedScope

**Mixed-Intent Detection with Per-Intent Status Tagging for Banking Support Messages**

Undergraduate HIT course project (LLM Course 5) on large language models for natural language processing. Authors: Liza and Shai.

> The project was reframed after the lecturer's feedback on the proposal presentation. The original single-intent design (choosing the active one of two requests) is superseded. The reviewed research design is [MIDTERM_PLAN.md](MIDTERM_PLAN.md). The current implementation and plan are in [docs/PLAN_2026-12-10.md](docs/PLAN_2026-12-10.md), and the midterm report draft is [docs/MIDTERM_REPORT_DRAFT.md](docs/MIDTERM_REPORT_DRAFT.md).

## Problem

Intent classifiers are usually trained on data that assume one intent per message, as BANKING77 does. A real customer turn often mentions several banking matters, each in a different state: something already done, something wanted now, something for later, something explicitly not wanted. A router needs to know **which** intents are present **and** what state each one is in.

**Task.** Given one English customer message (chat, email or phone-call style), output a set of **0–3 intents from a fixed subset of 12 BANKING77 labels**, with one state for each:

| State | Status | Polarity | Timing | Meaning |
| --- | --- | --- | --- | --- |
| DONE | done | — | — | already resolved; nothing more needed |
| DECLINED | open | not_want | — | the customer explicitly refuses an action the bank could take |
| NOW | open | want | now | wanted now, including a current question or an unresolved problem |
| LATER | open | want | later | wanted, but postponed to a later time, step or condition |

**Scope (midterm).** The scope covers 12 topics: 6 action, 3 problem and 3 info. No two of them come from the same confusable BANKING77 family. DECLINED exists only for the action topics. The full table is in the [annotation guide](docs/annotation_guide.md).

**A real example from the training data** (`train-s0031`, generated, accepted by the blind reader):

> "Hey, I got my new card activated already, so that part's sorted. I also sent a transfer this morning, but if it hasn't gone through by later today I may want to cancel it. The bigger issue is my card payment just got declined at checkout even though I thought everything should be fine — can you tell me why?"

```json
{"intents": [{"label": "activate_my_card", "state": "DONE"},
             {"label": "cancel_transfer", "state": "LATER"},
             {"label": "declined_card_payment", "state": "NOW"}]}
```

**Limitations.**

- English only, 0–3 intents per message, single turns.
- The data are synthetic and in-distribution: dev and test are generated the same way as the training data.
- A human-written test is planned.

## Current approach

- **Data.** [BANKING77](https://huggingface.co/datasets/PolyAI/banking77) source utterances seed controlled assignments (topics, states, style, tone). Each message is produced by a bounded loop:
  1. GPT-5.4 Mini writes the message.
  2. Local checks run.
  3. Gemini 3 Flash reads it **blind**: it sees only the message and the topic definitions, never the assignment.
  4. On a mismatch, the writer gets one repair, then the message is rejected.

  Evaluation data is read in full and then annotated blind by both team members.
- **Model A (detector).** A DistilBERT multi-label classifier with **77** sigmoid outputs. It is trained on the BANKING77 single-intent utterances plus the generated mixed-intent messages. It predicts at most 3 labels at a global threshold tuned on dev_tune.
- **Model B (tagger).** A DistilBERT cross-encoder on `intent [SEP] message`, with three masked heads for status, polarity and timing, decoded into the four states.
- **Controlled comparison (RQ2).** Matched standard (S: reworded, all states kept) and counterfactual (CF: exactly one state flipped) training arms are built from the same 135 base messages.
- **Baselines evaluated so far:** single-intent DistilBERT, majority state, and cue-word rules. Clause-split and Qwen2.5-1.5B zero-shot are implemented in [scripts/baselines.py](scripts/baselines.py) and planned for the final round.
- **Why DistilBERT:** two small fine-tuned encoders fit one RTX 4080, train in about a minute per run (so 3 seeds × 3 arms is affordable), and match the course requirement of trained models rather than prompting only.

## Research questions and status

| Question | Status (10 Dec 2026) |
| --- | --- |
| **RQ1.** How accurately does the two-stage pipeline detect intents and tag their states; which states are hard? | Preliminary dev results (one seed) |
| **RQ2.** Does counterfactual training data improve state tagging on contrast pairs, compared with an equally sized standard set? | Preliminary comparison on 6 adjudicated pairs: direction favours CF (also before adjudication), one seed, not yet confirmed |

## Results (run 1, preliminary)

Dev set: 56 generated standard messages (96 intents) and 6 contrast pairs. Gold = the assignment confirmed by the blind reader, a full read, and **blind double human annotation with joint adjudication** (10 Dec; state κ 0.89 before adjudication, 19 items adjudicated, 10 rejected). One training seed. Full aggregates: [results/run1/](results/run1/).

| Area | System | Result |
| --- | --- | --- |
| Detection | single-intent baseline / **Model A** (micro-F1) | 0.487 / **0.830** (Model A precision 0.913, recall 0.760) |
| Tagging with gold intents | majority / cue rules / **Model B** main / S / CF (state accuracy) | 0.552 / 0.740 / **0.854 / 0.896 / 0.906** |
| End to end | A + B main / S / CF (tuple micro-F1) | 0.670 / 0.739 / 0.750 |
| RQ2 | whole-pair accuracy on 6 adjudicated contrast pairs: S vs CF | 0/6 vs 4/6; CF − S = +0.67, 95% CI +0.33 to +1.00 (6 pairs, one seed; before adjudication, 14 pairs: +0.36, CI −0.07 to +0.71) |

## Run it from a clean clone

Tested with Python 3.12.10 on Windows 11 with an RTX 4080 (CUDA 12.8).

1. **Environment**

   ```powershell
   python -m venv .venv
   .venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cu128
   .venv\Scripts\python -m pip install -r requirements.txt
   .venv\Scripts\python -m ipykernel install --user --name quotedscope --display-name "QuotedScope (.venv)"
   ```

   On Linux or macOS, use `.venv/bin/python`, and install the PyTorch build that matches your hardware.

2. **API key** (needed only for notebook 02). Copy `.env.example` to `.env` and put your own OpenRouter key in it, or set the `OPENROUTER_API_KEY` environment variable. Never commit `.env`.

3. **Tests:**

   ```powershell
   .venv\Scripts\python -m pytest tests
   ```

4. **Notebooks.** The whole pipeline runs from the notebooks, in order, with the *QuotedScope (.venv)* kernel: data preparation, generation, EDA, training, evaluation and the demo. The model and figure code is in the notebook cells; `scripts/` holds the shared infrastructure they call (schema, API client, generation loop, baseline rules, scoring). All run outputs go to the git-ignored `data/pipeline/<RUN>/`. Use a **new `RUN` name** whenever you change prompts, specs or generation settings: cached API calls are keyed by item id within a run.

   | Notebook | Does | Needs |
   | --- | --- | --- |
   | [01_build_specs](notebooks/01_build_specs.ipynb) | downloads BANKING77 and writes the source partition (first run only); private assignments for train, dev_tune, dev_eval and contrast pairs | — |
   | [02_generate](notebooks/02_generate.ipynb) | write → local checks → blind read → one repair; funnel, failures, spend (per-run cap ~$3; `SMOKE_ONLY` for a pipeline check) | step 2 |
   | [03_export_review](notebooks/03_export_review.ipynb) | datasets, S/CF arms, data-quality audit, curation, blind review sheets | a manual read (see below) |
   | [04_eda](notebooks/04_eda.ipynb) | exploratory data analysis: 8 figures, each with what it shows and what it changed; writes `results/<RUN>/eda/` | 03 |
   | [05_review_agreement](notebooks/05_review_agreement.ipynb) | annotation format check, inter-annotator agreement, adjudication | two filled sheets |
   | [06_train_evaluate](notebooks/06_train_evaluate.ipynb) | baselines, Model A and A-12, Model B (main / S / CF) with their training code, scoring, per-topic results, RQ2, writes `results/<RUN>/` | a GPU |
   | [07_demo](notebooks/07_demo.ipynb) | one message through Model A and Model B step by step; the presentation diagrams in `visuals/` | 06 |

   **Manual step: curation of dev_eval.** Every evaluation message is read by a person before anyone annotates it. Notebook 03 writes `data/pipeline/<RUN>/datasets/dev_eval_all.jsonl`.
   1. Read each message there.
   2. Create `data/pipeline/<RUN>/curation.json`:

      ```json
      {"reviewed": ["dev_eval-s0000", "..."], "rejected": {"dev_eval-s0007": "reason"}}
      ```

      `reviewed` lists every id you read. `rejected` maps an id to its reason; rejecting either half of a contrast pair drops the whole pair.
   3. Re-run notebook 03.

   Unread messages are held out of dev_eval, and no review sheets are written while any message is unread. Filled sheets are never overwritten.

   **Manual step: blind annotation.** Each annotator fills `review/dev_eval_annotation_<name>.xlsx` alone, following [docs/annotation_guide.md](docs/annotation_guide.md). Notebook 05 then checks the format, computes agreement and lists the items for joint adjudication. After the joint decisions, re-run notebooks 03, 04 and 06.

## Licences and synthetic data

- **BANKING77** is used under CC-BY-4.0. Raw files are downloaded, not committed.
- **Current generation (run 1, Dec 2026).** `openai/gpt-5.4-mini` on provider `openai/flex` (writer) and `google/gemini-3-flash-preview` on `google-vertex/global` (blind reader), through OpenRouter, with data collection denied. The exact parameters are in [results/run1/generation_summary.json](results/run1/generation_summary.json). All generated messages are synthetic. Only aggregates are published here.
- **Earlier pilot: Built with Llama.** Llama 3.1 8B Instruct, under the [Llama 3.1 Community License](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE).

## Repository map

| Path | Content | Status |
| --- | --- | --- |
| [docs/PLAN_2026-12-10.md](docs/PLAN_2026-12-10.md), [docs/MIDTERM_REPORT_DRAFT.md](docs/MIDTERM_REPORT_DRAFT.md) | current status, plan, midterm report | **current** |
| [notebooks/](notebooks/), [scripts/qs/](scripts/qs/) | the seven notebooks (the pipeline); shared code: specs, export and audit (`pipeline.py`), agreement (`review.py`), API client (`openrouter.py`), figure style (`plotstyle.py`) | **current** |
| [scripts/](scripts/) | called from the notebooks: baselines (`baselines.py`, `train_single_intent.py`), scoring (`evaluate.py`), partition (`task2_partition.py`) | **current**; `generate_*`, `export_v2.py`, `audit_v2.py`, `pilot_evaluate.py` and `task3_timing_batch.py` are older generation code still imported by `scripts/qs/` and the tests |
| [results/run1/](results/run1/), [results/interim/](results/interim/) | public aggregates of run 1; training configs and logs | **current** |
| [docs/annotation_guide.md](docs/annotation_guide.md) | labelling rules (v1, 12-topic scope) | **current** |
| [tests/](tests/) | offline tests (`python -m pytest tests`) | **current** |
| [docs/references.md](docs/references.md), [docs/feedback_log.md](docs/feedback_log.md) | references with verification status; lecturer and reviewer-bot feedback | **current** |
| [MIDTERM_PLAN.md](MIDTERM_PLAN.md) | reviewed research design (v4.17); generation and scope superseded by the Dec 10 plan | design reference |
| [data/manifests/](data/manifests/), [reports/task2_partition.md](reports/task2_partition.md) | source partition and leakage audit | **current** |
| [prompts/](prompts/), [configs/](configs/) | prompts, label tables and cue pools read by the generation code | **current** (earlier versions kept where the code still loads them) |
| [slides/](slides/) | `midterm.pptx` / `midterm.pdf` (12 slides + 6 backup); `proposal.pptx` / `proposal.pdf` (original single-intent design) | **current** / superseded |
| [docs/QuotedScope Literature.docx](<docs/QuotedScope Literature.docx>) | literature review (Word) | reference |

**Try one message:** notebook [07_demo](notebooks/07_demo.ipynb) (after notebook 06 has trained the models). `show("...")` prints Model A's top scores and threshold, the detected intents, Model B's three head decisions for each intent, the decoded state and the final JSON. The scores are uncalibrated model scores, not probabilities of being correct.

**Earlier pilots.** The Dec 5–7 generation pilots (Llama 3.1 8B; closed as negative results), their annotation sheets, task lists and hand-off notes were removed from `main` to keep it navigable. They stay in the history: see [commit 388eac9](https://github.com/shaico111/QuotedScope/tree/388eac9) (`reports/task3/`, `outputs/`, `TASKS.md`, `WORK_PLAN.md`, `docs/HANDOFF.md`).

**Still to add before the final submission:** a visual abstract, team contributions, a data card and a licence file for the code.
