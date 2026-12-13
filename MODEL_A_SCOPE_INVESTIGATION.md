# Model A scope investigation: 77 outputs or 12?

Run `scope1-20261213` · branch `model-a-scope` · 13 December 2026 · local training only

All numbers are on development data. The official BANKING77 test split was not opened or scored, and the project's
own sealed test sets have not been created yet. No paid API was called.

## 1. Summary and decision

**Decision: the pipeline now uses a 12-output detector trained with out-of-scope singles as all-zero negatives**
(configuration `h12-all-high`, seed 13, threshold 0.15, `configs/detector.json`). Model B is unchanged.

| Detector (dev_eval, 56 messages, 96 mentions) | micro-F1 | exact topic set | refusals found | fires on out-of-scope |
|---|---:|---:|---:|---:|
| Historical Model A, 77 outputs (run1, seed 13, as published) | 0.830 | 33/56 | 5/10 | 5/384 |
| Historical Model A-12, in-scope data only (run1, seed 13, as published) | 0.945 | 47/56 | 8/10 | **324/384** |
| **New detector, seed 13** | **0.989** | **54/56** | **10/10** | 1/384 |
| New detector, mean ± sd over 5 seeds | 0.979 ± 0.013 | | 98% | 0.5% |

Three findings, in order of importance:

1. **The published A-12 score (0.945) overstated a 12-output model.** Trained only on in-scope singles, it activates
   on 88% of out-of-scope messages (mean over seeds). dev_eval has no such messages, so this was invisible.
2. **The low score of the historical 77-output model is mostly exposure, not the output size.** It saw each
   multi-intent message only once per epoch. Repeating them six times raises its mean micro-F1 from 0.830 to 0.958.
3. **With the same data and budget, 12 outputs still beat 77**: +0.027 on dev_eval (95% CI 0.009 to 0.047) and a
   much larger gap on constructed mixed messages (recall 0.90 against 0.60).

End to end (seed 13, `(topic, state)` micro-F1) main / S / CF moves from 0.670 / 0.739 / 0.750 to
**0.842 / 0.884 / 0.905**. RQ2 (gold intents) is bit-for-bit unchanged: S 0/6, CF 4/6 contrast pairs.

The dev gain is optimistic: dev_eval had been inspected before and was used to choose the configuration.

## 2. The original scope problem and the literature

The task has 12 topics; historical Model A scored all 77 BANKING77 labels, and a label outside the 12 counted as a
false positive. The 12-output variant was reported as a secondary result, "optimistic by construction".

Scope narrowing and the detector change are two separate decisions:

- **77 → 12 topics for the task** (made before run 1): label noise and confusable label families made reliable state
  generation impractical. Ying & Thomas (2022) estimate, with automated methods and without human verification, that
  about 14% of BANKING77 training utterances may be mislabelled.
- **77 → 12 outputs for the detector** (this study): an engineering decision about Model A only.

Sources used for the design, with how far each was checked, are in
[results/model_a_scope/LITERATURE.md](results/model_a_scope/LITERATURE.md). Briefly: Zhang et al. (2022,
arXiv:2106.04564) show in-domain out-of-scope requests in BANKING77 are hard when they are not trained on; Larson et al.
(2019, D19-1131) compare an out-of-scope training class with thresholding; Buda et al. (arXiv:1710.05381, abstract only)
support oversampling; Lipton et al. (arXiv:1402.1892, abstract only) motivate tuning the threshold to the F1 criterion.

## 3. Audit and protocol

- Dataset SHA-256 of all six files match `results/run1/run_manifest.json`.
- Splits: source-disjoint pools from `data/manifests/sources.csv`; the loader refuses the test split.
- Protocol written before any new training run: [results/model_a_scope/PROTOCOL.md](results/model_a_scope/PROTOCOL.md)
  (factorial design, decodes, threshold rule, selection criteria, challenge design, deviations).
- Factorial: output head {77, 12} × original singles {all 9,005; 1,514 in-scope} × generated share of each batch
  {0, 2%, 11%} = 12 configurations; fixed 1,440 steps, batch 32. Plus the historical procedure for A77 (weight 1),
  A77 (weight 6) and A12, and single-intent baselines on 77 and 12 labels. Five seeds each: 85 runs.
- Threshold: one per detector, chosen on the same tuning set for all (519 dev_tune singles, 431 of them out of scope
  with an empty target, plus 35 generated messages). The decode used to compare 77 and 12 outputs restricts to the 12
  topics first ("task").

## 4. Reproducing the historical results

| Check | Result |
|---|---|
| Re-scoring the saved run1 predictions (single-intent, A, A masked, A-12) | 0.4868, 0.8295, 0.8588, 0.9451: all match |
| Re-inference from the saved checkpoints | 0 of 68 predictions differ for all four |
| Retraining A77 (seed 13) with the notebook code | same tuning curve, threshold 0.20, micro-F1 0.830 |
| Retraining A-12 and single-intent (seed 13) | 0.945 and 0.487 |
| End-to-end main / S / CF from the historical detector | match `results/run1/evaluation.json` |

No discrepancy was found. Seed 13 is above the five-seed mean for historical A77 (0.762 ± 0.045 with its own
threshold rule), so the published 0.830 was a favourable seed.

Source: `results/model_a_scope/scope1-20261213/historical_verification.json`.

## 5. Controlled comparisons

Mean ± sd over seeds 13, 21, 42, 87, 100; task decode; common tuning. Full tables for every configuration, decode and
metric: `tables.md` and `results.json` (per seed) in the run directory. Figure: `figures/fig_scope_ablation.png`.

| Configuration | micro-F1 | mixed recall | refusals | OOS false activation |
|---|---:|---:|---:|---:|
| hist-A77-w1 (historical recipe) | 0.830 ± 0.041 | 0.42 | 0.54 | 0.007 |
| hist-A77-w6 (reference 77 for selection) | 0.958 ± 0.006 | 0.67 | 0.90 | 0.004 |
| h77-all-high | 0.952 ± 0.007 | 0.60 | 0.88 | 0.003 |
| h12-in-high (no negatives) | 0.513 ± 0.047 | 0.56 | 0.30 | 0.370 |
| h12-all-none (negatives, no generated) | 0.615 ± 0.023 | 0.51 | 0.30 | 0.015 |
| h12-all-low | 0.962 ± 0.016 | 0.80 | 0.98 | 0.007 |
| **h12-all-high** | **0.979 ± 0.013** | **0.90** | **0.98** | **0.005** |
| single-intent-12 | 0.632 ± 0.009 | 0.70 | 0.28 | 1.000 (by design) |
| single-intent-77 | 0.500 ± 0.016 | 0.44 | 0.22 | 0.003 |

Note: the 0.830 in this table is a five-seed mean under the common scoring. It happens to equal the published run1
value, which is seed 13 under the historical 77-way scoring (five-seed mean of that: 0.762).

Paired bootstrap over the 56 dev messages (seed-averaged micro-F1 difference, 95% CI):

| Contrast | difference | 95% CI | reads as |
|---|---:|---|---|
| hist-A77-w6 − hist-A77-w1 | +0.128 | +0.092 to +0.169 | exposure to generated messages |
| h77-all-high − h77-all-low | +0.124 | +0.091 to +0.159 | same, matched budget |
| h12-all-none − h77-all-none | +0.143 | +0.080 to +0.212 | head, without generated data |
| h12-all-high − h77-all-high | +0.027 | +0.009 to +0.047 | head, with enough generated data |
| h12-all-high − h12-in-high | +0.466 | +0.379 to +0.550 | out-of-scope negatives (with common tuning) |
| h12-all-high − hist-A77-w6 | +0.020 | +0.005 to +0.038 | selected against the best 77 |

Selection (protocol criteria, reference hist-A77-w6): `h12-all-high` and `h12-all-low` were eligible; `h12-all-high`
had the higher mean. Seed 13 is deployed by rule, not chosen as the best seed (seed 87 scored higher).

"Single-intent" always returns the one highest-scoring topic of its own label set; it does not return a fixed topic.

## 6. Confounds and limits

- dev_eval: 56 messages, 10 refusals, inspected before, and used for selection. No confirmatory claim is possible.
- The generated dev and training messages share one writer and one reader; a detector can learn their style.
- The low in-scope-only 12-head scores under common tuning are partly a threshold effect: that model fires on
  out-of-scope tuning items, so the threshold rises (0.89). With in-scope-only tuning it reaches 0.970 on dev and
  activates on 89% of out-of-scope messages. Both rows are reported.
- "Head size" and "what an outside-scope single teaches" cannot be separated completely: a 77-output head learns
  outside singles as their own classes, a 12-output head as empty targets.
- Matched runs share one step budget, so the generated share changes the number of passes over the singles too.
- Bootstrap intervals cover sampling of messages, not of training data or writers.
- Thresholds vary across seeds (0.200 ± 0.094 for the selected configuration). Sigmoid scores are not calibrated.

## 7. Out-of-scope challenge

Built before scoring from `configs/model_a_scope_challenge.json`; no item is used for training or thresholds.

| Stratum | n | Label provenance |
|---|---:|---|
| out-of-scope singles (dev_eval pool, never used for generation) | 384 | BANKING77 label, screened by Claude reading each |
| ambiguous (could ask for one of the 12) | 15 | moved out before any scoring; reported separately |
| in-scope singles | 12 | BANKING77 label |
| mixed: one in-scope + one out-of-scope single, joined by script | 96 | constructed, **not human-validated** |
| no banking request | 30 | written by Claude, **not human-validated** |
| authored mixed / authored hard in-scope | 14 / 16 | written by Claude, **not human-validated** |
| refusal probes (matched positive / negated) | 48 | written by Claude, **not human-validated** |

Seed 13, new detector: out-of-scope 1/384, confusable neighbours 1/182, no-request 2/30, mixed recall 88/96, authored
mixed 11/14, authored hard in-scope 14/21.

## 8. Before and after, end to end

Seed 13, dev_eval standard messages. Model B checkpoints are identical in both columns.

| Measure | main: old → new | S: old → new | CF: old → new |
|---|---|---|---|
| (topic, state) micro-F1 | 0.670 → 0.842 | 0.739 → 0.884 | 0.750 → 0.905 |
| whole output correct (of 56) | 28 → 41 | 30 → 46 | 29 → 47 |

Five-seed detector means (same Model B): 0.831 ± 0.014, 0.873 ± 0.013, 0.894 ± 0.013.

- **RQ1** (detection and tagging quality): detection 0.830 → 0.989; tagging with gold intents is unchanged
  (main 0.854, S 0.896, CF 0.906); end to end as above.
- **RQ2** (S against CF on contrast pairs, gold intents): unchanged by construction and verified — the re-predicted
  oracle tags are identical to run1 for all three arms. S 0/6, CF 4/6, p = 0.125 (not significant).

## 9. The refusal failure and the examples

**What failed.** `dev_eval-s0004` ("… please don't cancel the transfer I sent this morning …"). Historical A77, seed
13: `cancel_transfer` scored 0.075 (rank 2, threshold 0.20), `activate_my_card` 0.804. Model B with the gold intent
tags it DECLINED, so the failure was in detection. It failed in all five seeds of the historical recipe.

**Now.** New detector: 0.912, detected, tagged DECLINED. Detected in 5/5 seeds. Also detected by A77 with weight 6
(0.535), by the matched 77 configuration and by the historical A-12, so the 12-output change is not required to fix it.

**Possible causes (not proven).** The 9,005 BANKING77 singles of the six action topics contain no refused-action
phrasing that a pattern search finds; `train_main` has 28 DECLINED mentions in 315. More exposure to them fixed the
case. That supports, but does not prove, an exposure explanation.

**Current verified failures of the new detector** (2 misses of 96 mentions):

| Message | Missed topic | score | after one edit (post-hoc, constructed) |
|---|---|---:|---|
| `dev_eval-s0056` "… what I have to do to get it working …" | activate_my_card | 0.035 | "activate it": 0.90 · other request removed: 0.47 |
| `dev_eval-s0042` "… does my card work in Spain and Japan? …" | country_support | 0.080 | "which countries do you support": 0.13 · ATM sentence removed: 0.26 |

Hypothesis: indirect wording next to another request lowers the score. Two cases; not tested further.

**State errors that remain** (Model B, unchanged): `s0054` (conditional "once my new card arrives" read as NOW) and
`s0042` ("later" spills onto other topics). The success example `s0026` still succeeds; `s0034` and the contrast pair
`c0000` are detected correctly.

**A verified failure outside dev_eval.** The hand-written "three states" message of notebook 07 ("I already activated
the new card … today's exchange rate … Next month I'll probably want to close this account") has three topics. The old
detector returned only `exchange_rate`; the new one returns only `terminate_account`. Neither gets it right. Do not use
it as a success in a live demo.

Details per seed: `diagnosis.json`.

## 10. Implementation, tests, deck and script, remaining work

**Implementation.** `scripts/qs/detector.py` (labels, id order, decodes, `Detector`); the checkpoint stores `tau`,
`max_labels`, `max_length`, label names and decode in `threshold.json`; historical 77-output checkpoints load
unchanged. Notebook 06 has a new last section that trains the detector (reproduces the study checkpoint with a maximum
score difference of 0.0) and writes `results/run1-a12/`. Notebook 07 loads the active detector. Paid API calls are now
refused unless `QS_ALLOW_PAID_API=1`.

**Tests.** `pytest tests`: 30 passed (`test_results.txt`). Not run: notebooks 01–03 (generation) and a full
top-to-bottom run of notebook 06 (only the cells the new section needs were executed, so run1 files stay untouched).

**Slides and script.** Originals untouched. New deck `slides/midterm_a12.pptx` (18 → 19 slides) and Hebrew script
(`deliverables/`, local only). Main talk 9:40 by estimate (original 9:35), Shai 4:41, Liza 4:59. Not rehearsed aloud.

| Slide | Change |
|---|---|
| 7 | Model A box: 12 outputs, threshold 0.15; subtitle; single-intent wording |
| 8 | chart: single-intent-12 0.632, Model A-12 0.989; footers |
| 9 | end to end 0.884 / 0.905; whole output 46 and 47 of 56; title |
| 10 | refusal miss replaced by the verified `s0056` miss |
| 11 | exact topic sets 15/15, 20/21, 12/13; refusals 10/10 |
| 12, 17 | what is done against what is planned; tests sealed |
| 14 | footer notes the detector's miss in the second example |
| 19 | new backup: 77 against 12, negatives, scope-matched baseline |
| 13–18 | backup counter /6 → /7 |

Script: sections now follow the deck order (12 main + 7 backup; the old DOCX had 13 main sections in a different
order), its wording is kept where the content did not change, and every section is also the slide's speaker note.

**Traceability of the numbers on the slides**

| Claim | Run / source | Artifact |
|---|---|---|
| 0.989; 15/15, 20/21, 12/13; 10/10 | h12-all-high seed 13 | `results/run1-a12/evaluation.json` |
| 0.632 | si-12 seed 13 | `results.json` → per_seed.si-12 |
| 0.884, 0.905, 46/56, 47/56 | new detector + run1 Model B | `results/run1-a12/evaluation.json` |
| 0.552, 0.740, 0.854, 0.896, 0.906, 0/6, 4/6 | run1 (unchanged) | `results/run1/evaluation.json` |
| slide 10 scores (0.04 → 0.90) | post-hoc diagnostic | `diagnosis.json` → ablations |
| slide 19 table | 5-seed means | `results.json` → aggregate |
| 88% | hist-A12-w1, 5 seeds | `results.json` → aggregate |

**Remaining work.** Sealed test generation and scoring (needs paid API: skipped); three-seed Model B; a
human-written out-of-scope and multi-intent set; a rehearsal of the new script; merging the branch (not pushed).

## 11. Reproduction

From the repository root, with `.venv` and `HF_HUB_OFFLINE=1` (model already cached):

```
.venv\Scripts\python scripts/model_a_scope_verify.py
.venv\Scripts\python scripts/model_a_scope.py items
.venv\Scripts\python scripts/model_a_scope.py train
.venv\Scripts\python scripts/model_a_scope.py analyze
.venv\Scripts\python scripts/model_a_scope_e2e.py
.venv\Scripts\python scripts/model_a_scope_report.py
.venv\Scripts\python -m pytest tests
```

Then the last section of `notebooks/06_train_evaluate.ipynb` and all of `notebooks/07_demo.ipynb`.

| Item | Location |
|---|---|
| Aggregates, per-seed metrics, run metadata, figures | `results/model_a_scope/scope1-20261213/` |
| Versions and device (RTX 4080, torch 2.11.0+cu128, transformers 4.57.6) | `environment.txt` |
| Checkpoint hashes | `checkpoints.json` |
| Active detector results and manifest | `results/run1-a12/` |
| Messages and per-message scores (private, git-ignored) | `data/pipeline/model_a_scope/scope1-20261213/` |
| Checkpoints (git-ignored) | `models/model_a_scope/`, `models/model_a12_oos/` |

The training log is local only (`*.log` is git-ignored). Each run file records the commit at training time (the
study code was committed afterwards, in the first commit of this branch).

## 12. Files, blockers, unexecuted experiments

**Added:** `MODEL_A_SCOPE_INVESTIGATION.md`, `configs/detector.json`, `configs/model_a_scope_challenge.json`,
`scripts/qs/detector.py`, `scripts/model_a_scope{,_analyze,_e2e,_verify,_report}.py`, `tests/test_detector.py`,
`results/model_a_scope/`, `results/run1-a12/`, `visuals/pipeline_inference_a12.png`, `slides/midterm_a12.pptx`,
`slides/midterm_a12.pdf`.

**Modified:** `notebooks/06_train_evaluate.ipynb`, `notebooks/07_demo.ipynb`, `scripts/train_single_intent.py`
(optional labels, seed and output paths; defaults unchanged), `scripts/qs/openrouter.py` (paid-call guard),
`.env.example`, `.gitignore`, `README.md`, `docs/midterm_report.md`, `docs/changes_since_proposal.md`,
`docs/references.md`.

**Removed:** nothing. run1 results, predictions, models, slides and the original DOCX are unchanged.

**Skipped:** anything needing a paid API (new data, sealed test generation, blind reading). Not done: per-topic
thresholds (tuning support too small), probability calibration, a full-factorial repeat on a second backbone, a human
check of the constructed challenge items.
