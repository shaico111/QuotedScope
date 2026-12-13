# Model A scope study: development protocol

Written 2026-12-13, before any new training run. Deviations are recorded at the bottom; nothing above the
"Deviations" heading is edited after results exist.

## 1. Task, predictions, scoring

- Label space of the task: the 12 topics of `scripts/qs/pipeline.py` (`TOPICS`). Output: 0 to 3 topics per message.
- Detector score: one sigmoid per output. Sigmoid scores are not calibrated probabilities.
- Three decodes are reported for 77-output detectors:
  - `raw`: threshold and top-3 over all 77 outputs; a label outside the 12 is a false positive (historical scoring).
  - `post`: the raw top-3, then labels outside the 12 removed (the historical "masked" row).
  - `task`: outputs restricted to the 12 topics first, then threshold and top-3. **This is the common task-level decode**
    used to compare 77- and 12-output detectors.
  For 12-output detectors the three decodes are identical.

## 2. Data and splits

- Training data: the BANKING77 train pool (9,005; 1,514 of the 12 topics) and the frozen `train_main` (184 messages).
  No new data is generated. The official test split and the project's sealed test are not read.
- Tuning split (threshold and checkpoint): BANKING77 `dev_tune` pool (519, of which 87 are in the 12 topics; the
  rest have an empty task-level target) plus the frozen `dev_tune` (35). The same set for every detector.
- Comparison split: frozen adjudicated `dev_eval` (56 standard messages) and the scope challenge comparison set
  (BANKING77 `dev_eval` pool sources never used to anchor generation, plus authored/constructed messages).
  `dev_eval` has been inspected before (historical results, error analysis), so it is a development comparison
  set, not a confirmatory test.

## 3. Configurations

Factorial, all with the same backbone (`distilbert-base-uncased`), max length 128, batch 32, AdamW lr 5e-5,
weight decay 0.01, 10% linear warm-up, **fixed budget of 1,440 optimiser steps** (5 x 288), tuning evaluated
every 288 steps, best checkpoint kept, no early stopping.

| Factor | Levels |
| --- | --- |
| Output head | 77, 12 |
| Original singles | `all` = 9,005 (outside-scope singles are positives of their own label for the 77 head and all-zero targets for the 12 head); `in` = the 1,514 in-scope singles |
| Generated share of each batch | `none` = 0, `low` = 0.02, `high` = 0.11 |

12 configurations, named `h{77,12}-{all,in}-{none,low,high}`. Sampling: each stream (originals, generated) is
consumed in shuffled order and reshuffled when exhausted, so no unique example is dropped to reach a ratio.
Batches draw the generated share exactly on average. The loss is unchanged BCE; only the sampling distribution changes.

Additionally, the historical training procedure (notebook 06, early stopping, repeat factor) is re-run for
`A77 w=1`, `A77 w=6` and `A12 w=1`.

Single-intent baselines: `SI-77` and `SI-12` with the existing procedure of `scripts/train_single_intent.py`
(softmax, exactly one label, early stopping on `dev_tune` accuracy; `SI-12` uses the 1,514 in-scope singles).

Seeds: 13, 21, 42, 87, 100 for every configuration. Seed 13 is the deployed checkpoint of whichever configuration
is selected; the best seed is never picked.

## 4. Threshold

One global threshold per detector, grid 0.05 to 0.95 (step 0.05), chosen on the tuning split by task-level micro-F1
(ties: smaller threshold). Per-topic thresholds are not fitted: tuning support per topic is too small.
Secondary (reported, not used for selection): the threshold chosen on in-scope tuning items only.

## 5. Metrics

On `dev_eval` standard messages: micro P/R/F1, macro-F1 over the 12 topics, TP/FP/FN, exact set (all and by
k = 0..3), per-topic P/R/F1/support, recall by gold state, multi-intent recall (gold mentions in k >= 2 messages).
On the challenge: false activation rate on out-of-scope-only messages, empty-output accuracy on no-intent messages,
in-scope recall, out-of-scope additions and exact set on mixed messages. Each with its denominator.

Uncertainty: per-seed values, mean, standard deviation; paired bootstrap over messages of the seed-averaged
difference (10,000 resamples). Seeds x messages are never treated as independent observations. Constructed mixed
messages are resampled by their in-scope source.

## 6. Selection criteria (engineering acceptance tolerances, not research hypotheses)

Reference = the 77-output detector with the `task` decode that has the highest mean `dev_eval` micro-F1.
A 12-output configuration is eligible to become the main detector only if, on seed means:

1. `dev_eval` micro-F1 >= reference - 0.02.
2. Multi-intent recall >= reference - 0.02.
3. DECLINED recall >= reference - 0.10 (one instance out of ten).
4. Out-of-scope false activation (challenge, OOS-only, screened items) <= 0.15 and <= reference + 0.10.
5. In-scope recall on mixed challenge messages >= reference - 0.05.
6. Standard deviation of `dev_eval` micro-F1 over seeds <= 0.03.

Among eligible configurations: highest mean `dev_eval` micro-F1; within 0.01, the lower false activation rate.
If none is eligible, the 77-output detector stays and the 12-output option is reported as provisional.

## 7. What each contrast isolates

| Contrast (same seed) | Isolates | Still confounded with |
| --- | --- | --- |
| h77-x-y vs h12-x-y | head size and the target encoding of outside-scope singles | tuning is shared; initialisation of the head differs |
| h77-in-y vs h12-in-y | head size alone (identical examples; 65 outputs never positive) | loss averaging over 77 vs 12 outputs |
| h*-all-y vs h*-in-y | presence of outside-scope singles (as negatives for 12, as other classes for 77) | at fixed steps, in-scope singles are seen more often in `in` |
| high vs low | generated exposure | originals exposure drops correspondingly |
| low vs none | having any multi-intent training data | — |
| Multi-intent vs single-intent models | not a clean architecture contrast: training data differs, except `h*-*-none` which shares the originals | |

## 8. Scope challenge

Strata: (a) OOS-only BANKING77 `dev_eval` singles, with a preregistered list of confusable neighbour labels
reported separately; (b) unused in-scope `dev_eval` singles; (c) authored messages without banking intent;
(d) constructed mixed messages (one in-scope single + one OOS single, concatenated by script); (e) authored mixed
and hard in-scope messages. (c)–(e) are written or assembled by Claude: constructed, **not human-validated**.
Every OOS-only item is screened by reading it; items that plausibly ask for one of the 12 topics are moved to an
`ambiguous` stratum, decided before any model scores them. Near-duplicates (char 5-gram Jaccard >= 0.8) of
training or generated data are dropped. No challenge item is used for training or threshold choice.

## 9. Order and budget

Pilot: one configuration, seed 13, to check the implementation and time a run. No results from the pilot are used
to change this protocol's criteria.

## Deviations

Recorded after the results existed. The selection criteria and thresholds rule were not changed.

1. The selected recipe was re-implemented as a visible cell in notebook 06 (project convention). Its checkpoint gives
   identical scores (maximum difference 0.0) to the study's seed-13 checkpoint on every evaluation text.
2. Post-hoc diagnostics (`diagnosis.json`): single-edit variants of `dev_eval-s0056` and `dev_eval-s0042`, and the
   notebook-07 "three states" message. Constructed, written after seeing the errors, used for explanation only.
3. Extra figure and the backup-slide table were designed after the results, from the preregistered metrics.
4. For the historical A12 row, "raw" scoring uses its own historical threshold rule; its outputs need no restriction.
