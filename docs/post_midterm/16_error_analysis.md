# 16 · Error analysis before the test set

25 December 2026. Code and all 39 messages: [notebook 15](../../notebooks/15_error_analysis.ipynb). Train messages only, scored by models that never saw
their family. Models and settings are frozen; nothing was changed because of this file.

## Result

**No systematic label problem was found, so the test set can be generated. One rule in the guide needs a sentence first.**

- 468 messages, 12 runs each (`att` and pipeline, both arms, 3 seeds): 173 are never wrong, 111 are wrong in at least half of the runs, 39 in at least ten.
- The assistant read all 111 and gave each of the 39 hardest a main cause. It found no wrong label. This is not independent: the assistant also wrote the
  generation prompts and read the data before. The human labels of the test are the independent check.

| Main cause of the 39 hardest | Messages | Whose problem |
| --- | --- | --- |
| A request for later is read as now | 8 | model |
| "Not wanted" is said indirectly ("thanks for offering, but...") | 6 | model |
| The topic is not named directly ("claimed back the £86") | 5 | model |
| The state of a neighbouring matter is used | 4 | model |
| "Before I book, I need to know" (= now) is read as later | 2 | model |
| Other | 8 | model |
| Refund of a double charge: one matter or two? | 3 | **guide** |
| The message itself is unclear or odd | 3 | data |

## The gap in the guide (needs approval)

*"You refused to refund the duplicate charge"*: is that only `transaction_charged_twice`, or also `request_refund`? The guide does not say. In our data it is always
one matter (10 train messages), but the models add a second one in about a third of the cases, and two people could disagree here as well.

**Proposed addition to rule 2 (G-h):** *Getting the money back for a double charge or a wrong cash payout is part of that problem, not a separate
`request_refund`. `request_refund` is a second matter only when it is about another purchase or payment.*

It changes no existing label. The guide is frozen, so it is not applied until Shai and Liza approve.

## Patterns worth telling in the talk

| Group | Matters | `att` CF | Pipeline CF |
| --- | --- | --- | --- |
| `DEFERRED` with once / as soon as / later / come back | 82 | 0.90 | 0.94 |
| `DEFERRED` without these words | 30 | 0.62 | 0.62 |
| Declined payment, "declined" is written | 50 | 0.92 | 0.81 |
| Declined payment, other words | 15 | 0.44 | 0.42 |
| `UNWANTED`, the customer changed their mind | 13 | 0.92 | 0.92 |
| `UNWANTED`, otherwise | 52 | 0.74 | 0.88 |

1. **The models still lean on familiar words.** They beat the words-only baseline by far, and yet the usual wording helps them a lot. This fits the phrase "once",
   which notebook 13 flagged.
2. **Scope errors remain, more in the pipeline.** In messages with several matters, 49% of the pipeline's wrong states are the state of another matter in the message
   (23% by chance). For `att` it is 33% (21% by chance). This fits its design, attention per topic, but does not prove that it is the reason.

The groups were chosen after reading the errors and some are small. They are descriptions, not tests.

## What this means for the test set

- The mix of the test follows the plan and the coverage of states. It is **not** tuned to these errors.
- The three odd messages stay in train. No new generation.
- Test messages of the refund type are labelled by the new sentence, if it is approved before the labelling starts.
