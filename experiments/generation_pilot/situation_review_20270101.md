# Completed situation-card review (GP01–GP12)

**Review date:** 2027-01-01. **Status:** all 12 cards reviewed; generation has not started. This file records the finalized card-review decisions, not an independent annotation of model outputs. Original inputs remain unchanged.

Source: [situations.json at 6de2bea](https://github.com/shaico111/QuotedScope/blob/6de2bea/experiments/generation_pilot/situations.json), blob `94fe02d58e0dae06f2a94e9bcb4781f451c8c966`. The same blob was verified on the publication branch.

## Final decisions

| ID | Decision | Exact approved change |
| --- | --- | --- |
| GP01 | Keep | None |
| GP02 | Keep | None |
| GP03 | Clarify | Delete `card.other_context`: "They are towing a trailer." |
| GP04 | Keep | None; slight confusion noted, no wording change requested |
| GP05 | Clarify | Delete `card.other_context`: "The daughter is twelve." |
| GP06 | Clarify | Replace `card.facts` (see exact replacement below) |
| GP07 | Clarify | Delete `card.other_context`: "The table was for a camping weekend." |
| GP08 | Clarify | Delete `card.other_context`: "Their bus leaves in ten minutes." |
| GP09 | Keep | None |
| GP10 | Keep | None |
| GP11 | Clarify | Delete `card.other_context`: "The buyer of the car paid quickly." |
| GP12 | Clarify | Delete `card.other_context`: "The cabin is for a walking holiday." |

The six deletions set the listed `card.other_context` fields to the empty string, leaving every other field unchanged.

### GP06 replacement

Previous facts:

> Last week they told the bank to shut their account, because a new employer wanted to pay them somewhere else. The job fell through. The account is still open and the bank has not done anything yet.

Approved replacement:

> Last week they asked the bank to close their account because the bank had introduced a monthly fee. The bank has since removed the fee. The account is still open, and the bank has not acted on the closure request yet.

All other GP06 fields stay unchanged.

## Checks and boundaries

- 12/12 decisions complete: five kept, seven clarified. Six context sentences removed; one facts field rewritten.
- The local review verified that the proposed edits preserve the prescribed per-card assignment pairs and multiplicities (21 assignments, all 12 topics and all 7 states), and leave `plain_matters` unchanged. This is structural verification, not independent agreement with assigned labels or a model evaluation.
- The reviewer evaluated individual scenario cards, not a blind gold message-annotation task. Assigned labels were not presented for agreement during this review. During a subsequent technical check, old source phrases inadvertently appeared after all decisions were recorded; no prior source texts or answer keys are reproduced here. Do not describe this as a fully blind post-generation annotation.
- No original scenario file, model, frozen test, GP generation script, or existing result has been modified. This log is a record only; applying the revisions and generating messages require separate authorization. Generation spend remains zero.
