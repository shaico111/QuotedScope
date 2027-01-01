# Sensitivity check: one added sentence about time

1 January 2027. Saved final models only: no training, no generated messages, no locked test. This shows how the current models react to wording. It does **not** show that new synthetic data would help.

**Setup.** 57 outside messages by 17 writers in which every matter is wanted now (74 matters, 47 of them `ACTIVE`). One sentence is added at the end, and five final Joint CF models predict again. The labels are AI labels. Code: [probe.py](probe.py). Totals: [results.json](results.json).

## ACTIVE → DEFERRED

The base is every `ACTIVE` matter that a model had right before the sentence was added: 101 cases over the five models. These are not independent cases: the 13 for "as soon as possible" come from 6 messages by 4 writers, the 17 for the salary sentence from 9 by 7, and the 38 of the deadline group from 10 by 8.

| Added sentence | Now `DEFERRED` | Right answer |
| --- | --- | --- |
| Three neutral sentences | 2 of 303 | `ACTIVE` |
| This is urgent. / I need this today. | 0 of 202 | `ACTIVE` |
| Please do this immediately. / right away. | 0 of 202 | `ACTIVE` |
| Please do this **as soon as possible**. | 13 of 101 | `ACTIVE` |
| Please do this **as soon as my salary arrives**. | 17 of 101 | `DEFERRED` |
| Please do this once my salary arrives. | 6 of 101 | `DEFERRED` |
| Please wait until Friday before you do this. | 5 of 101 | `DEFERRED` |
| I need this by Friday. | 8 of 101 | `ACTIVE`, if the proposed rule is accepted |
| This has to be sorted before the end of the week. | 4 of 101 | the same |
| Please answer me no later than Tuesday. | 26 of 101 | the same |

- **Urgency itself causes no such error.** The whole effect of the urgent group comes from "as soon as possible".
- **No clear difference between the two meanings of "as soon as"**: 17 against 13 of 101, a difference of +4 points [-6, +10].
- **They also miss most real conditions.** A sentence that should change the state does so in 5 to 17 of 101 cases.
- **A likely reason.** "As soon as" appears in 12 of the 286 main training messages, each time with a deferred matter. "As soon as possible" never appears.

## Tuple F1

| Group | F1 | Difference from neutral | Range over the five models |
| --- | --- | --- | --- |
| Unchanged message | 0.410 | | |
| Neutral | 0.401 | | |
| No rush | 0.407 | +0.006 [-0.007, +0.019] | -0.011 to +0.020 |
| Urgent | 0.382 | -0.018 [-0.037, -0.001] | -0.030 to -0.004 |
| Urgent, other words | 0.383 | -0.018 [-0.050, +0.007] | -0.038 to +0.005 |
| Deadline | 0.354 | -0.047 [-0.084, -0.014] | -0.095 to -0.008 |

F1 is not given for the condition sentences, because they change the right answer.

## Intervals

- Writers are drawn with replacement, 5,000 times. A drawn writer brings all of their messages, all sentences and all five models. F1 is pooled over these, and the same draws are used for both sides of a difference.
- The models are not drawn again, so the interval does not cover the variation between training runs. The last column shows that range.
- The intervals are not corrected for the number of comparisons.

## Limits

- The sentences are attached mechanically and do not fit every message. A sentence may also be read as belonging to only one of two matters.
- The v2 guide does not say whether "by Friday" is now or later. If it is later, part of the deadline errors are not errors.
- The sentences for "other words" and conditions were added after the first result was known.
- 17 of the 57 messages are also among the [40 that were labelled again](../../human_labels_40/). Only totals are given here, with the earlier AI labels.
