# QuotedScope — Annotation Guide (PROVISIONAL draft, task 1)

> **Status:** provisional. It is finalized in task 1b (12-08) after the double-reviewed 20-message timing batch (task 3). Do not annotate evaluation data with this draft.

## 1. What you annotate

For each customer message you record:

1. **How many intents** it contains: 0, 1, 2, 3 or *unclear*.
2. For **each intent**:
   - a short free-text description of what the customer refers to;
   - the **BANKING77 label** (one of 77; see the [label list](https://huggingface.co/datasets/PolyAI/banking77)) or *unclear*;
   - **status**, **polarity** and **timing** (§2);
   - the **evidence span**: the shortest part of the message that supports the label and state.
3. **Naturalness:** would a real customer plausibly write this? (ok / not ok)

Annotate **blind**: during step 1 you see only the message, never the intended labels.

## 2. Label schema

| Dimension | Values | Applies when |
| --- | --- | --- |
| Status | `done` · `open` | always |
| Polarity | `want` · `not_want` | status = open |
| Timing | `now` · `later` | status = open and polarity = want |

Mark non-applicable attributes as **N/A** (not empty). The four valid combinations are the **states**:

| State | Status | Polarity | Timing |
| --- | --- | --- | --- |
| DONE | done | N/A | N/A |
| DECLINED | open | not_want | N/A |
| NOW | open | want | now |
| LATER | open | want | later |

## 3. Decision rules (apply in this order)

1. **Is it an intent at all?** An intent is a BANKING77 service that the customer presents as done, wanted now, wanted later or explicitly declined. A banking word mentioned only in passing is **not** an intent.
   - "I've had my debit card with you for years and I'm happy with it." → no intent.
2. **Is it supported?** If the service is outside BANKING77 (e.g. mortgages, investments), the message is **rejected** as unsupported.
3. **Completed?** If the customer says it is finished or resolved → **DONE**. Completion takes precedence over negation.
   - "My replacement card arrived last week." → DONE
   - "I don't need help activating it anymore, I activated it." → DONE
4. **A past time reference alone is not completion.**
   - "I asked for a replacement last week and still haven't received it." → NOW
5. **Explicitly not wanted?** → **DECLINED**. "Open" here means "not completed"; a declined action is open because it was never done.
   - "I'm not looking to close my account." → DECLINED (`terminate_account`)
6. **Deferred?** Explicit ("next week"), sequential ("first X, then Y": Y is LATER) or conditional ("once my salary comes in") → **LATER**.
7. **Otherwise → NOW** (timing defaults to now).
8. **Still two plausible states or two plausible labels after applying the rules?** Mark *unclear*. The message is rejected as **ambiguous** and logged.

One mention per label per message. If the same label appears twice in different states, reject the message.

## 4. Worked examples (abbreviated illustrations)

| Message | Annotation |
| --- | --- |
| "Hi, I already activated my new card last week, but I'd like to change my PIN today." | `activate_my_card` DONE · `change_pin` NOW |
| "Please sort out the declined card payment first, and after that I'd like to order a physical card. I'm not looking to close my account, though." | `declined_card_payment` NOW · `order_physical_card` LATER · `terminate_account` DECLINED |
| "Thanks, that's all for today, have a nice evening." | 0 intents |

## 5. Pair and probe validation (step 2, labels visible)

- **Contrast pair:** same intent set in both versions; exactly one intent changes state, in the intended direction; all other states unchanged; no extra request; both natural.
- **Cue-swap probe:** wording changed to add a misleading cue; intent set and **all** states unchanged.

A failing pair or probe is rejected as a whole.

## 6. Adjudication

If the two annotators disagree, both look at the intended labels together, decide accept or reject, and log the reason. Compute agreement (intent-set match, Cohen's κ per dimension) **before** adjudication.

## 7. Open questions for task 1b (to resolve from the timing batch)

- Is "I'd like to look into X" a want-now request or an incidental mention?
- How should "I might need X later" (hedged) be handled: LATER, or ambiguous and rejected?
- Where do the boundaries lie between close BANKING77 labels (e.g. `card_arrival` vs `card_delivery_estimate`)?
