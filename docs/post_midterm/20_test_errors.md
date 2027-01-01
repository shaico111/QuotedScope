# 20 · Error analysis of the test

29 December 2026. Analysis in [notebook 21](../../notebooks/21_test_errors.ipynb). See the [additional checks](../../results/supplementary/analysis.md) and [results](19_test_results.md).

**Everything here was looked at after the results (post-hoc).** It describes the errors; it does not prove their cause. No label, model or setting changed.
This file names ids; the messages are in [data/processed/test1](../../data/processed/test1/).

## Result

**Joint CF often found the intent but proposed immediate action on messages where the authors wanted something else.** The following diagnostic supplies the reference intents.

| `att` CF, true topics given | Generated, 101 standard | Written by us, 24 |
| --- | --- | --- |
| States right | 0.96 | **0.57** |
| Other states read as `ACTIVE` | 1% | **41%** |
| Share of the wrong states that say `ACTIVE` | 26% | **79%** |

- The 79% figure is **64 of 81 incorrect state decisions** over five runs on the 24 author messages, with correct intents supplied. In the ordinary end-to-end outputs, restricting the comparison to matched intents gives 54 of 71. Neither percentage measures the fraction of messages that failed.
- The pipeline does the same, less strongly: 30% of the other states are read as `ACTIVE` (2% on generated messages).
- `att` CF gets 17 of our 24 messages wrong in most runs. Telling it the true topics repairs only 2 of them.

## What could explain it

| Explanation | What we see | Reading |
| --- | --- | --- |
| Our messages hold more hard states | With the same mix of states, the generated messages would still give 0.96 | Insufficient on its own |
| Truncation or length | Median 53 tokens against 59, with no reported truncation | Little support for truncation. Length effects remain possible |
| Our messages are unclear | Haiku gets 22 of the 24 fully right | Unlikely as the main reason |
| **Our messages are worded differently** | in the median message 24% of the three-word phrases occur in the training data, against 53% for the generated standard messages | Fits |

### Accepted refusals

Notebook 21 counts messages containing at least one `REFUSED_CLOSED` intent. Its original broad search includes the word “accept”, which can also occur in “I don’t accept”. A second check looks for a complete hint after normalization of case, spacing and punctuation. Both searches cover the whole message.

| Group | Messages with this state | Broad hit | Full hint | Broad hit without the state | Full hint without the state |
| --- | --- | --- | --- | --- | --- |
| Training, CF | 115 | 112 | 93 | 39/344 | 0/344 |
| Standard | 24 | 23 | 21 | 10/77 | 0/77 |
| Authors | 4 | 0 | 0 | 1/20 | 0/20 |

On standard messages, those 24 positives contain 26 refusal mentions. With true topics, Joint CF got about 98% of those states right, compared with 5% on the authors’ four examples over five runs. Repeated wording is a plausible clue. These counts cannot show which words the model relied on. The generator has eight hints apiece for five states. `ACTIVE` and `UNWANTED` have no such list.

## Three successes and three failures

Six cases selected after scoring. The first case spans two messages. Counts show fully correct runs out of five for trained systems. Haiku zero-shot ran once.

| | Id | What it shows | `att` CF | `att` S | Pipeline CF | Haiku |
| --- | --- | --- | --- | --- | --- | --- |
| Success | `r2-test-c0001` (pair) | The same question, now and later. Trained on rewordings, `att` reads both as now; trained on edited pairs, it separates them | 5/5 | 0/5 | 4/5 | 1/1 |
| Success | `own-liza-07` | "Cancel" refers to an earlier request, not to a transfer | 5/5 | 0/5 | 5/5 | 1/1 |
| Success | `own-liza-12` | Two matters, each with its own state | 5/5 | 4/5 | 5/5 | 1/1 |
| Failure | `own-shai-03` | A short "don't do it" is read as "do it" | 0/5 | 0/5 | 4/5 | 1/1 |
| Failure | `own-liza-04` | A request for later without "once" or "as soon as" is read as now, in all 30 runs of our neural models | 0/5 | 0/5 | 0/5 | 1/1 |
| Failure | `own-liza-05` | Two refusals, one accepted and one contested: all 30 runs contest the accepted one too | 0/5 | 0/5 | 0/5 | 1/1 |

The two successes written by us are not typical: `att` CF gets only 7 of the 24 right in most runs.

## Borderline readings

`r2-test-s0112` is labelled `ACTIVE`; `att` CF, pipeline CF and Haiku all say `CONTESTED` ("not ready yet" can be read as a refusal). The answer stays as locked. It is one of 101 messages.

`own-liza-02` requests a return to an earlier surname after a waiting period. The locked state is `DEFERRED`. The seven states cannot encode both a reversal and a future condition. A candidate rule for a future annotation round would give an explicit future trigger priority and record the undo request separately. Test the rule on new examples before adoption. The original guide and scored labels remain fixed.

## Summary

1. A high score on generated text did not carry over to our 24 author messages. We found this only because we wrote 24 messages ourselves.
2. The error is dangerous in practice: "wait" or "don't" becomes "do it now". Such a model should not act without a check.
3. What we would do next: training messages written by people, or many more wordings per state, and then a **new** test set. This one is used up.
