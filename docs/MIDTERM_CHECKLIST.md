# Midterm readiness check (10 December 2026)

This file checks our midterm material against two sources:

- **Sasha's midterm guide** ([midterm-presentation](https://www.apartsin.com/teaching/guides/midterm-presentation.html)): six parts, a "show it, don't just claim it" section, and a 10-item checklist.
- **Two other course projects**, used for ideas only, not as a benchmark: [compliRAG](https://github.com/NetaGoolzad/compliRAG) (last commit Dec 10) and [Bugroup](https://github.com/TalLeb12/Bugroup---A-Bug-Grouping-Model) (last commit Dec 6).

Our material: [MIDTERM_REPORT_DRAFT.md](MIDTERM_REPORT_DRAFT.md) (v2), the notebooks, and [results/run1/](../results/run1/).

## 1. Sasha's checklist

| # | Requirement | Status | Where / what is missing |
|---|---|---|---|
| 1 | Refined definition; changes since the proposal explained | ✅ | Report §1–2 (77 → 12 topics, pilots closed, new generation loop) |
| 2 | At least 3 papers in a comparison table (title/year, task, methods, data, metrics, results, limitations, relation) | ✅ | Report §2: 7 papers, all 8 columns |
| 3 | Dataset with sizes, labels, splits | ✅ | Report §3.1, §3.3 |
| 4 | EDA **done and interpreted, not just plotted** | ✅ (Dec 10) | Report §3.5: 8 figures in `results/run1/eda/`, each with what it shows and what it changed. Before Dec 10 the report had tables only. |
| 5 | At least one credible baseline | ✅ | Single-intent DistilBERT, majority state, cue rules (§4) |
| 6 | Results in clean **tables and graphs**; per-class or per-group | ✅ (Dec 10) | Score chart (fig9), per-topic table and chart (fig8), per-state F1 and results by k |
| 7 | Errors grouped by cause, with frequency, effect and fix | ✅ partly | Report §5: 4 categories. Inspected successes and failures from dev: report §5.3 (3 + 3), plus two new categories found by reading them. |
| 8 | A trained or fine-tuned model | ✅ | Model A and Model B are fine-tuned DistilBERT |
| 9 | Concrete examples of data, model input/output and errors | ✅ | Data examples ✅ (train family, k = 3, k = 0, DECLINED, rejections). Model input → output ✅: a logged run in notebook `07_demo` (report §4) with a real miss. Successes and failures on adjudicated dev_eval: report §5.3, printed by notebook 06. |
| 10 | Completion plan with owners and dates; the last item is the final submission | ✅ | Report §6: 12 rows with owner, due date, output, risk and fallback |

**"Show it, don't just claim it"** asks for three figures and a diagram:

| Item | Status |
|---|---|
| Dataset sample with labels | ✅ text; needs a slide visual |
| Before/after figure. For us: assignment → generated message → blind read, or base → S → CF | ✅ `visuals/pipeline_generation.png` + report §3.2 family table |
| Baseline-vs-current score chart | ✅ `results/run1/eda/fig9_scores.png` |
| Pipeline diagram: input → preprocess → model → post-process → output | ✅ `visuals/pipeline_inference.png` |
| RQ2 figure and exact-set-by-k figure (second bot review) | ✅ `results/run1/eda/fig11_rq2.png`, `fig10_exact_by_k.png` |

## 2. What the other projects do that we could use

### compliRAG (retrieval for compliance rules; synthetic conversations)

| Their practice | Use for us |
|---|---|
| A dedicated **EDA notebook** that exports its figures and tables to `results/pilot_eda_final/{figures,tables}` (label distribution, distribution by company and sector, violation rate, review coverage) | An EDA notebook writing to `results/run1/eda/`: topic × state frequency, k distribution, message-length histogram by split and style, topic co-occurrence heatmap, CF transition matrix, rejection reasons. **All from training data and aggregates; no dev text.** |
| **AI review vs human review**, with a paired agreement table: original label vs AI suggestion vs human reference | Our blind reader (Gemini) is a label checker, but **on accepted messages reader-vs-human is circular**: a message was kept only when the reader agreed with its assignment, so reader = assignment there, and the comparison only measures assignment vs human. That comparison is still worth reporting, as "how often the human gold differs from the generator's intended labels". To measure a reader itself, use a reader that did not filter the data (the cheaper run-2 reader, §6 task 4), or include rejected messages. |
| Results **broken down by subgroup** (company, sector) | Break down by topic, by topic type (action / problem / info), by style (chat / email / phone) and by k |
| Each experiment explicitly motivated by the previous error analysis ("mandatory rules account for 93% of misses → mandatory augmentation") | Our A-12 finding motivates the oversampling run, which tests whether the proportion of generated data explains the missed intents. Tell it as a chain: finding → hypothesis → next experiment. |
| A README per results folder: dataset, configuration, main table, error analysis | A short `results/run1/README.md` |
| A limitations section inside the EDA | We have one in §5; repeat it on the slides |

**Weaker than ours:** the root README is a single line; duplicated and "copy" notebooks; no stated splits or statistics; human review covers 47 of 265 records.

### Bugroup (bug-report triage and grouping)

| Their practice | Use for us |
|---|---|
| Versioned **JSON schemas and fixtures** for every pipeline boundary | We already validate records in `scripts/qs/schema.py`. A 5-line fixture of one input → output record in the README would close the validator's "inference example" item. |
| A clear vocabulary: **unknown ≠ negative; review and abstain are outcomes, not labels**; abstentions are reported separately | Our `unclear` in the annotation plays this role. State in the report how `unclear` is scored: it is excluded from κ and counted separately. |
| "Confidence" means a calibrated probability; an uncalibrated score must not be presented as a probability | On the slides, call Model A's sigmoid output a **score**, not a confidence. τ is a tuned threshold, not a calibrated one. |
| Separate baseline vs proposed model at every stage (TF-IDF+LR vs RoBERTa; TF-IDF vs embeddings) | Same structure as ours |

**Weaker than ours:** no results, EDA or evaluation numbers as of Dec 6; only the proposal deck; committed `__pycache__` files.

## 3. Gaps to close before Dec 13, by priority

| # | Gap | Source | Needs the freeze? | Effort |
|---|---|---|---|---|
| 1 | ~~Human annotation → agreement → adjudication → re-score~~ done 10 Dec (report §5.1) | report bot M1 | — | done |
| 2 | ~~EDA figures~~ done (report §3.5) | guide Part 3, checklist 4 | no | done |
| 3 | ~~Per-topic table and score chart~~ done; notebook 06 rebuilds them after adjudication | guide Part 5, checklist 6 | — | done |
| 4 | ~~Assignment (= reader on accepted data) vs human agreement~~ done: "each annotator against the key" in report §5.1; not a measure of the reader itself, see §2 | compliRAG | — | done |
| 5 | ~~Model input → output examples; 2–3 successes and failures with likely causes~~ done (report §5.3) | guide "concrete examples", checklist 9 | — | done |
| 6 | ~~Pipeline diagram and a before/after visual~~ done (`visuals/`); a logged inference run (notebook `07_demo`) is in report §4 | guide "show it" | no | done |
| 7 | Slides, Hebrew script, Q&A sheet | guide | after 1–5 | Dec 12 |
