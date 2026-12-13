# QuotedScope presentation handoff

> **Archived note.** Written on 13 December 2026 for the reviewer who revised the midterm deck. The revised deck is
> now [slides/midterm.pptx](../../../slides/midterm.pptx). Other paths in this note refer to the handoff package. In this
> repository the report is [docs/model_a_scope_investigation.md](../../../docs/model_a_scope_investigation.md), the
> tables are in [tables/](tables/), and `predictions/` is not published because it holds message text. The sections on which deck to revise and what to check in the 19-slide
> draft are kept as written.

Model A investigation, run `scope1-20261213`, 13 December 2026, branch `model-a-scope` (committed, not pushed).
All results are on **development data**. Labels below: **Observed** = measured; **Hypothesis** = untested or weakly
tested explanation; **Conclusion** = our reading of the observed results.

## Start here

| What | Where |
|---|---|
| Latest deck with the new results (19 slides: 12 main, 7 hidden backup), speaker notes included | `presentation/QuotedScope_Midterm_EN_A12.pptx` (+ `.pdf`) |
| Matching Hebrew script (section N = slide N, same text as the notes) | `presentation/QuotedScope_Midterm_Script_HE_A12.docx` |
| Slide-by-slide changes | `presentation/CHANGELOG_deck_script.md` |
| Other drafts (15 main + 7 backup) that **still carry the old results** | `presentation/other_drafts_old_results/` |
| Full report | `MODEL_A_SCOPE_INVESTIGATION.md` |
| Protocol and selection criteria (§6 of that file) | `results/model_a_scope/PROTOCOL.md` |
| Tables as CSV | `tables/` |
| Example messages with all predictions and scores | `predictions/` |
| Investigation changelog | `CHANGELOG_INVESTIGATION.md` |

**Which deck to revise is not settled.** The 19-slide deck is the one updated with the verified results. The other
drafts have a different main-slide structure and were not produced or checked in this investigation. Ask the authors
which structure to keep; in either case take the numbers from here.

## Which Model A was selected, and why?

`h12-all-high`: DistilBERT with 12 sigmoid outputs. Trained on all 9,005 BANKING77 singles (1,514 in the 12 topics;
the other 7,491 with an all-zero target) plus the 184 generated `train_main` messages at about 11% of each batch.
1,440 steps, batch 32, lr 5e-5, max length 128, at most 3 topics. Deployed: seed 13, threshold 0.15 (across the five
seeds the threshold is 0.200 ± 0.094).

**Why:** criteria written before the new runs, compared with the best 77-output detector (`hist-A77-w6`): micro-F1,
multi-intent recall, refusal recall, out-of-scope false activation, mixed-message recall and seed stability.
`h12-all-high` and `h12-all-low` passed all six; `h12-all-high` had the higher mean. Seed 13 was fixed by rule in
advance (seed 87 scored higher and was not picked). The tolerances are engineering choices, written by the AI assistant
that ran the study, after the historical dev results were known.

## Did A12 outperform A77 across matched seeds?

**Observed** (12 minus 77, same data, budget, seed and tuning rule; micro-F1 on dev_eval):

| Training data | seeds where 12 is higher | mean difference | note |
|---|---|---:|---|
| all singles, more generated (the chosen setup) | 5 of 5 | +0.027 (95% CI 0.009 to 0.047) | |
| all singles, little generated | 5 of 5 | +0.134 | |
| all singles, no generated | 5 of 5 | +0.143 | both models weak |
| in-scope singles only, more generated | 2 of 5 (1 tie) | +0.002 (CI −0.059 to 0.066) | 12 fires far more on out-of-scope |

- Chosen setup, other measures: mixed-message recall higher in 5 of 5 seeds (0.90 against 0.60); refusal recall higher
  in 3, tied in 2 (0.98 against 0.88); **out-of-scope false activation not better** (0.5% against 0.3%, higher in 3 of 5).

**Conclusion:** yes on dev_eval and on the constructed mixed messages, **when out-of-scope singles are used as
negatives**. Not without them. The dev_eval advantage with enough generated data is small.

## How much comes from output space, generated-data weighting, or other factors?

A step-by-step path over five-seed means. **The split depends on the order of the steps**; do not quote it as a
causal decomposition.

| Step | micro-F1 | change |
|---|---:|---:|
| historical recipe, 77 outputs, scored as published | 0.762 | |
| same models, restricted to 12 topics before top-3, common threshold rule | 0.830 | +0.068 |
| 77 outputs, matched budget with far more generated exposure | 0.952 | +0.122 |
| 12 outputs, same setup | 0.979 | +0.027 |

- Cleanest single-factor test of weighting: the historical recipe with generated messages ×6 instead of ×1:
  0.830 → 0.958, **+0.128** (CI 0.092 to 0.169).
- The effect of the output space **depends on exposure**: +0.14 with no generated data, +0.027 with more of it.
- Out-of-scope negatives for a 12-output head: under the common threshold rule, +0.47 micro-F1; with a threshold tuned
  on in-scope items only, just +0.013 (0.983 against 0.970), **but** out-of-scope activation is 0.8% against 89%.
  So negatives matter mainly for staying silent, and the large micro-F1 gap is largely a threshold effect.
- The published single-seed jump 0.830 → 0.989 overstates the typical one (five-seed 0.762 → 0.979 under each
  model's own scoring).

Do not confuse the two 0.830 values: published run1 = seed 13, historical 77-way scoring; table above = five-seed
mean after restriction to 12 topics.

## Remaining confounds (why no causal claim)

- dev_eval is small (56 messages, 96 mentions, 10 refusals), had been inspected before, and was used for selection.
- Training and dev messages come from the same writer and reader models; style can be learned.
- A 77-output head learns other singles as their own classes, a 12-output head as empty targets: head size and target
  design are entangled.
- With a fixed step budget, raising the generated share also lowers the passes over the singles.
- Matched runs differ from the historical recipe in budget and stopping rule, not only in weighting.
- The tuning set is mostly out-of-scope singles (431 of 554), unlike dev_eval.
- Bootstrap intervals cover message sampling only, not training data, writers or annotators.
- Sigmoid scores are not calibrated probabilities.

## New 12-label single-intent baseline

Softmax, always exactly one of the 12 topics (its highest-scoring one, not a fixed topic). Trained on the 1,514
in-scope singles only, with the existing procedure.

| Baseline (five-seed mean) | micro-F1 | exact set | refusals | mixed recall | out-of-scope activation |
|---|---:|---:|---:|---:|---:|
| Single-intent-12 | 0.632 | 0.25 | 0.28 | 0.70 | 100% (cannot abstain) |
| Single-intent-77 (12-topic restriction) | 0.500 | 0.23 | 0.22 | 0.44 | 0.3% |
| Single-intent-77, historical scoring, seed 13 (published) | 0.487 | | | | |

Seed-13 Single-intent-12 is also 0.632. It is matched to Model A in **label scope, not training data** (no negatives,
no generated messages), so the gap to Model A is not the effect of multi-label output alone.

## Out-of-scope handling of the selected model

**Observed**, seed 13: activates on 1 of 384 screened out-of-scope singles, 1 of 182 confusable neighbours,
2 of 30 messages with no banking request. Five-seed means: 0.5% out-of-scope, 6% on the no-request messages.
In constructed mixed messages it finds 88 of 96 gold mentions (seed 13).

For contrast, the historical 12-output model (in-scope data only) activated on 324 of 384 (88% over seeds), which
dev_eval could not show.

The challenge set is BANKING77 `dev_eval`-pool utterances (screened by the AI assistant) plus constructed and authored
messages that are **not human-validated**. Method: protocol §8, `configs/model_a_scope_challenge.json`.

## Did refusal detection improve?

**Observed:** yes on dev_eval: 5 of 10 → 10 of 10 (seed 13); five-seed mean 0.98. There are only 10 refusals.
It is not unique to 12 outputs: the 77-output model with ×6 weighting reaches 0.90.
**Hypothesis:** the earlier misses came from too little exposure; BANKING77 action-topic singles contain essentially
no refusal phrasing (pattern search, not a manual audit).

## Every success and failure example of the previous presentation

Predictions for all of these: `predictions/presentation_examples.json`. State outputs are main / S / CF.

| Example (old slide / script) | Then | Now |
|---|---|---|
| `s0004` refused transfer (slide 10, the headline failure) | cancel_transfer missed (0.075 < 0.20) | **fixed**: 0.912, detected, DECLINED by all three; 5/5 seeds |
| `s0026` three topics (slide 13, mentioned on slide 10) | success | still succeeds with S and CF; B-main tags declined_card_payment LATER (gold NOW), as before |
| `s0054` "once my new card arrives" (slides 11, 14) | all taggers NOW, gold LATER | **unchanged** (Model B) |
| `s0042` "later" spills over (slide 14) | B-main/S all NOW, CF all LATER; detector missed country_support and added an outside label | state errors unchanged; extra label gone; **country_support still missed** (0.080) |
| `s0034` hedged deferral (old script, extra success) | success | unchanged success |
| `c0000` / `c0000:CF` contrast pair (old script, extra success) | only CF right on both halves | unchanged |
| Counts 13/15, 10/21, 3/13 exact topic sets | | 15/15, 20/21, 12/13 |

**Current detector failures on dev_eval, complete list (2 of 96 mentions):**

- `s0056` "… what I have to do to get it working …": activate_my_card 0.035. Replaces `s0004` on the new slide 10.
- `s0042` "… does my card work in Spain and Japan? …": country_support 0.080.

**Hypothesis** about both: indirect wording next to other requests. Post-hoc single edits (constructed): for `s0056`,
"activate it" → 0.90 and removing the other request → 0.47; for `s0042`, rewording → 0.13 (still missed) and removing
the ATM sentence → 0.26 (detected). The `s0042` result does **not** support wording as the main cause.

Representative successes of the new detector: `s0004`, `s0026`, `s0034`, `c0000`, `c0000:CF`.
A demo message in notebook 07 ("I already activated the new card … exchange rate … close this account") gets only one
of three topics with either the old or the new detector. Do not present it as a success.

## Updated end-to-end results

Seed 13, 56 standard messages. Model B checkpoints unchanged.

| Measure | main: old → new | S: old → new | CF: old → new |
|---|---|---|---|
| (topic, state) micro-F1 | 0.670 → 0.842 | 0.739 → 0.884 | 0.750 → 0.905 |
| whole output correct, of 56 | 28 → 41 | 30 → 46 | 29 → 47 |

Five-seed detector mean ± sd: 0.831 ± 0.014 / 0.873 ± 0.013 / 0.894 ± 0.013 (Model B has one seed).

## Did gold-intent RQ2 change?

**No.** Model B was not retrained; its re-predicted gold-intent tags are identical to run1 for main, S and CF
(`results/model_a_scope/scope1-20261213/e2e.json`). State accuracy 0.854 / 0.896 / 0.906; contrast pairs S 0/6,
CF 4/6; two-sided sign test p = 0.125, **not significant**. Standard messages with intents (n = 49): 0.816 against
0.837, CI −0.06 to 0.10.

## Completed, blocked, planned

**Completed:** audit and reproduction of run1 numbers; literature notes; preregistered protocol; 85 local training
runs (12 matched configurations, 3 historical-recipe, 2 single-intent, 5 seeds each); out-of-scope challenge;
selection; end to end and RQ2 check; notebooks 06 (new section) and 07; 30 tests; report, docs, deck, script.

**Blocked (needs a paid API, not allowed):** new generated training data; the generated sealed test set; blind-reader
labelling.

**Planned, not done:** human annotation and freezing of the test sets; three-seed Model B; the local prompt-based
baseline named in the midterm report; scoring the sealed tests once; a human-written out-of-scope set; rehearsal;
clean-clone reproduction; merging the branch.

## Remaining limitations

Small dev set; one Model B seed; synthetic English single-turn messages; no human-written test data; constructed
challenge items unvalidated; no per-topic thresholds or calibration; 2 known detector misses and the Model B timing
errors; notebook 06 not re-run top to bottom; notebooks 01–03 not run.

## Claims that are now outdated

**In the previous 12+6 deck and script, and in the other drafts:**

| Old claim | Now |
|---|---|
| Model A scores 77 topics, threshold 0.20; outside labels count as errors | 12 outputs, 0.15 |
| Detection 0.487 → 0.830 | 0.632 (single-intent-12) → 0.989 (seed 13) |
| End to end S/CF 0.739 / 0.750; 30 and 29 of 56 | 0.884 / 0.905; 46 and 47 |
| "Mixed on ordinary messages" (CF lower on whole output) | CF slightly higher on all three rows; differences small |
| Refusal miss on `s0004` | detected |
| Exact sets 13/15, 10/21, 3/13; 5 of 10 refusals missed | 15/15, 20/21, 12/13; none missed |
| "We will add refusals to training" as the fix | not needed for this case |
| A-12 (0.945) as an optimistic secondary result | it fires on 88% of out-of-scope messages; say so |

**Still valid:** dataset counts and EDA; agreement 96% / 86%; gold-intent state table; 0/6 against 4/6 and p = 0.125;
`s0054` and the `s0042` state table; literature.

**In the new 19-slide deck, check these while revising:**

- Slide 11 and script: "both misses were indirect wording" describes the wording; it is not an established cause.
- Slide 9 footer says "Run 1", but its end-to-end rows now use the new detector with run1 taggers.
- Slide 8: the baseline is matched in label scope only, and 0.989 is one seed chosen on the same data.
- Slide 19: its 0.830 is a five-seed mean (see above); 0.956 in its script is the five-seed mean of the old A-12
  (published: 0.945). The Hebrew phrase "באותו סדר אימון" reads better as "באותו הליך אימון".
- The figures in `results/run1-a12/eda/` label the historical **77-way** single-intent model "single-intent"; the
  deck's slide 8 uses single-intent-12.
- Old slide 17 notes had a short explanation of why Model B was given up to 15 epochs; the new notes omit it.
- Script order follows the deck; the authors' earlier Word file had 13 main sections in another order.
- Main talk 9:40 is an estimate from word count, not rehearsed.

## Paid API calls, tests, sealed data

- **Paid API calls:** none. Training and scoring ran locally. The project's API ledger was last written on 10 December.
  Paid calls are now refused unless `QS_ALLOW_PAID_API=1`. (Public web pages and Hugging Face model files were read.)
- **Tests:** 30 of 30 passed (`results/model_a_scope/scope1-20261213/test_results.txt`).
- **Sealed test data:** the official BANKING77 test split was not opened or scored, and is not in this archive. The
  project's own sealed test sets have **not been created yet**.
- **One thing to know:** the repository file `data/manifests/partition_report.md`, written by the earlier leakage
  audit, quotes some official-test utterances next to their near-duplicates. It is left out of this archive. While
  this package was being checked, a search displayed a few of those lines. That was after all training, selection and
  writing of results, and nothing was changed because of their content.

## Not in this archive

Model weights and checkpoints (hashes in `checkpoints.json`), virtual environment, caches, `.env` and keys, the raw
BANKING77 files, the source manifest and partition report (they list or quote test rows), and the private run folders. Scripts and notebooks therefore
do not run from the archive alone. BANKING77 utterances in `predictions/` are CC-BY-4.0.
