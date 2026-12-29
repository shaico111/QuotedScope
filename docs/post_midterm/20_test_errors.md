# 20 · Error analysis of the test

29 December 2026. Code and all numbers: [notebook 21](../../notebooks/21_test_errors.ipynb). Results: [file 19](19_test_results.md).

**Everything here was looked at after the results (post-hoc).** It describes the errors; it does not prove their cause. No label, model or setting changed.
This file names ids; the messages are in [data/processed/test1](../../data/processed/test1/).

## Result

**On the messages we wrote ourselves, the models find the topic but fall back to "active, please do it now" when the state is worded in a way they have not seen.**

| `att` CF, true topics given | Generated, 101 standard | Written by us, 24 |
| --- | --- | --- |
| States right | 0.96 | **0.57** |
| Other states read as `ACTIVE` | 1% | **41%** |
| Share of the wrong states that say `ACTIVE` | 26% | **79%** |

- The pipeline does the same, less strongly: 30% of the other states are read as `ACTIVE` (2% on generated messages).
- `att` CF gets 17 of our 24 messages wrong in most runs. Telling it the true topics repairs only 2 of them.

## What could explain it

| Explanation | What we see | Reading |
| --- | --- | --- |
| Our messages hold more hard states | With the same mix of states, the generated messages would still give 0.96 | Not the reason |
| Our messages are longer | Median 53 tokens against 59 (file 19) | Not the reason |
| Our messages are unclear | Haiku gets 22 of the 24 fully right | Unlikely as the main reason |
| **Our messages are worded differently** | in the median message 24% of the three-word phrases occur in the training data, against 53% for the generated standard messages | Fits |

The clearest case is a refusal the customer accepts (`REFUSED_CLOSED`). The writer model was given eight ways to say it, such as "it isn't worth arguing about".

| Messages with an accepted refusal | Use one of these wordings | `att` CF: states right |
| --- | --- | --- |
| Train | 112 of 115 | – |
| Generated test, standard | 23 of 24 | 0.98 |
| Written by us | **0 of 4** | **0.05** |

So eight wordings were meant to prevent one fixed phrase, and the models probably learned the eight. Four messages are few, but none of our neural models escapes it.

## Three successes and three failures

Picked by hand to explain, not to measure. Right runs out of five (Haiku: one run).

| | Id | What it shows | `att` CF | `att` S | Pipeline CF | Haiku |
| --- | --- | --- | --- | --- | --- | --- |
| Success | `r2-test-c0001` (pair) | The same question, now and later. Trained on rewordings, `att` reads both as now; trained on edited pairs, it separates them | 5/5 | 0/5 | 4/5 | 1/1 |
| Success | `own-liza-07` | "Cancel" refers to an earlier request, not to a transfer | 5/5 | 0/5 | 5/5 | 1/1 |
| Success | `own-liza-12` | Two matters, each with its own state | 5/5 | 4/5 | 5/5 | 1/1 |
| Failure | `own-shai-03` | A short "don't do it" is read as "do it" | 0/5 | 0/5 | 4/5 | 1/1 |
| Failure | `own-liza-04` | A request for later without "once" or "as soon as" is read as now, in all 30 runs of our neural models | 0/5 | 0/5 | 0/5 | 1/1 |
| Failure | `own-liza-05` | Two refusals, one accepted and one contested: all 30 runs contest the accepted one too | 0/5 | 0/5 | 0/5 | 1/1 |

The two successes written by us are not typical: `att` CF gets only 7 of the 24 right in most runs.

## One answer that can be questioned

`r2-test-s0112` is labelled `ACTIVE`; `att` CF, pipeline CF and Haiku all say `CONTESTED` ("not ready yet" can be read as a refusal). The answer stays as locked. It is one of 101 messages.

## Summary

1. A high score on generated text did not carry over to real writing. We found this only because we wrote 24 messages ourselves.
2. The error is dangerous in practice: "wait" or "don't" becomes "do it now". Such a model should not act without a check.
3. What we would do next: training messages written by people, or many more wordings per state, and then a **new** test set. This one is used up.
