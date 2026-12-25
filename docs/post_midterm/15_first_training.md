# 15 · First training on run2: development results

25 December 2026. Code, tables and rules: [notebook 14](../../notebooks/14_train_compare.ipynb). Numbers: `results/run2/dev_comparison.json`.
**These are development results on synthetic text, not test results.**

## Conditions

- Every system learns from the same messages (286 base + 173 rewordings `S` or 173 edits `CF`) and the same 9,005 BANKING77 questions.
- Up to eight settings per system, chosen on `dev_tune` only. One scorer, the same limits on topics and states.
- Main evaluation: five folds of train, split by family, 3 seeds: 286 base messages, 182 pairs. No model saw the family it is scored on.
- run1 is not used; its labels were never converted to the seven states.

## End to end: the system finds the topics itself

| System | Arm | Tuple F1 | Whole message | Changed matter right | Both messages right (official) |
| --- | --- | --- | --- | --- | --- |
| Words | CF | 0.543 | 0.395 | 0.330 | 0.192 |
| Words x topic | S | 0.539 | 0.381 | 0.291 | 0.198 |
| Words x topic | CF | 0.588 | 0.402 | 0.407 | 0.220 |
| Pipeline | S | 0.858 | 0.734 | 0.745 | 0.606 |
| Pipeline | CF | 0.872 | 0.759 | 0.789 | 0.630 |
| Joint, `cls` | CF | 0.412 | 0.302 | 0.198 | 0.134 |
| Joint, `att` | S | 0.871 | 0.760 | 0.703 | 0.579 |
| **Joint, `att`** | **CF** | **0.892** | **0.805** | **0.793** | **0.692** |
| Joint, `reg` | CF | 0.872 | 0.727 | 0.698 | 0.537 |

The notebook has all twelve rows, the standard deviations, and the table with the true topics given.

## What the differences say

95% intervals from a paired bootstrap; both arms averaged, or for CF - S the pipeline and `att` averaged.

| Question | Tuple F1 | Changed matter right | Both messages right |
| --- | --- | --- | --- |
| `att` - words x topic | +0.318 [+0.277, +0.358] | +0.399 [+0.331, +0.466] | +0.427 [+0.355, +0.495] |
| **RQ1:** `att` - pipeline | +0.016 [-0.004, +0.036] | -0.019 [-0.066, +0.028] | +0.017 [-0.036, +0.071] |
| **RQ2:** CF - S | +0.017 [+0.003, +0.033] | +0.067 [+0.035, +0.101] | +0.069 [+0.034, +0.104] |
| `att` - `reg` | +0.023 [+0.003, +0.043] | +0.099 [+0.055, +0.142] | +0.140 [+0.092, +0.189] |

1. **The models use more than words.** With the true topics given, `att` (CF) names 0.906 of the states from the whole message. Words x topic reaches
   0.625. The words-only classifier needs the right sentences handed to it to get 0.92.
2. **One model or two: undecided.** Every interval includes zero. `att` needs one pass, the pipeline one plus one per topic.
3. **Training on edits helps** more than training on rewordings, on both pair measures and a little on single messages. The held-out edits were written by
   the same generator with the same kinds of change, so this may be smaller on other text.
4. **Continuous numbers lose matters the customer does not want.** `reg` misses 21% (S) and 14% (CF) of `UNWANTED` and `REVERSAL` completely; `att` and the
   pipeline miss about 1%. This is the danger written down before training: a doubt between +1 and -1 lands on 0, "not raised".
5. **One message vector is not enough.** `cls` stays near 0.41, also with three times the steps on `dev_tune` (0.52). Attention per topic and shared classifiers differ
   together between `cls` and `att`, so we cannot say which of the two matters.
6. **The two pair measures tell different stories.** On the changed matter, `att` and the pipeline are equal with CF (0.793, 0.789). On both messages, `att` is ahead
   (0.692, 0.630); over both arms this lead is not conclusive.

**Weak spots of `att` (CF):** messages with three matters (0.65 whole message right) and `UNWANTED` (F1 0.73, the rarest state in training).

## `dev_eval` (29 messages, 12 pairs, 5 seeds)

It agrees on the large gap to the words, on CF above S for the three strong models, and on `cls` last. The order among the strong models changes: `reg` has the best tuple F1 (0.943, `att` 0.931,
pipeline 0.896), and the pipeline the best pairs (0.683, `att` 0.633). With 12 pairs this is no evidence for a ranking.

## Limits

- One language model wrote all texts and a second one filtered them. Real messages will be harder.
- The folds share the generator's habits. The human-written 24 messages and the hand-labelled test are the real check.
- The intervals do not include the variation from drawing other folds. They are descriptive; the planned RQ1 and RQ2 tests happen once, on the test set.
- Changes from file 04 after a pilot on `dev_tune`: share of generated messages 0.3 / 0.6 instead of 0.11 / 0.3, 800 steps, last checkpoint.

## Next

1. Freeze the settings above.
2. Generate the test set, then the team's single manual labelling pass. Shai and Liza write 12 messages each.
3. LLM baselines, prompts written on `dev_tune`.
4. Error analysis of `att` and the pipeline (30 errors) and the run2 EDA in notebook 04.

## Added later on 25 December: E3

**Does learning time and completion help to find the topics? No.** `att` was trained again with λ = 0, so it learned only polarity. Same folds, seeds and
settings; topic F1 on the 468 held-out messages (base and edits), mean of 3 seeds:

| System | Arm S | Arm CF |
| --- | --- | --- |
| `att` (λ = 0.5) | 0.979 | 0.981 |
| `att`, λ = 0 | **0.986** | **0.986** |
| Detector of the pipeline | 0.968 | 0.965 |

- `att` minus `att` with λ = 0, both arms: −0.006, interval [−0.010, −0.002]. Learning time and completion costs a very small amount of topic quality.
- So the higher topic F1 of the joint model over the pipeline's detector **cannot be explained by learning time and completion**. Other differences remain: attention per topic,
  polarity as a target, and the share of generated messages (0.6 against 0.3). This experiment does not tell them apart.
- We do not switch to λ = 0: that model gives no usable time or completion. The settings stay frozen. E3 is repeated on the test, as planned.

Code: notebook 14, section E3. Numbers: `results/run2/dev_e3.json`.
