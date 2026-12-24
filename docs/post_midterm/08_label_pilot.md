# 08 · Labelling pilot: results so far

**Status, 24 December 2026: one of two sheets received (Shai's). Gate G1 is still open.**
Liza: please finish your own sheet before reading this file.

The messages, sheets and key stay in `data/pipeline/label_pilot/` (git-ignored), so nothing is quoted here.

## What came in

| Measure | Result |
| --- | --- |
| Messages filled | 40/40, no format problems |
| Intents entered | 68 |
| Same intents as the key | 40/40 messages |
| Same intents and states as the key | 38/40 messages |
| Combinations outside the seven states | 1 of 68 intents (1.5%) |
| Marked not natural | 5/40 |

**What this does not show.** It is agreement with the intended labels, not between two people. The 20 new messages were
written with the rules in mind, and the guide had already been tuned on all 40, so a high match is expected.

**Source to confirm.** The file was saved 7 minutes after the empty sheet was created, while the `minutes` column adds up to
38.3, and it was not written by Excel. If a tool helped to fill it, the notes remain useful, but the sheet cannot count as a
person's blind annotation and its times cannot be used for planning. Until this is confirmed, no human agreement figure is
reported and the 2-minutes-per-message estimate stays.

## Feedback and what we do with it

| # | Feedback | Decision | Where |
| --- | --- | --- | --- |
| P1 | Four messages sound synthetic because the customer refuses something nobody offered | **Adopted.** All four are from run1, and they hold 4 of its 9 `UNWANTED` intents in the pilot. In run2 an unwanted action needs a trigger in the message | D7, D13 in [file 03](03_data_plan.md) |
| P2 | A message of pure small talk to a bank is not natural | **Adopted.** Messages with no intent should have a reason to exist: thanks, a greeting, a channel check, or a banking remark with no request | D14 in file 03 |
| P3 | "I'm on a call" and similar remarks add to the artificial tone | **Adopted.** The writer must not describe the channel | D14 in file 03 |
| P4 | "I don't need X at the moment" was labelled `UNWANTED`; rule 10 says `unclear` | **Proposed change, waits for Liza's sheet** | below |
| P5 | Wanted, never done, never refused, nothing wanted now: (+1, −1, 0) | **Proposed: keep it outside the seven states** | below |

All 20 new messages were marked natural; 5 of the 20 from run1 were not. The sample is small and was not random, but it points
to run1's unwanted intents as the first thing to check in the training audit (T2.5).

### P4 · Rule 10

The rule treats two different things as one:

| Wording | Meaning | Proposed label |
| --- | --- | --- |
| "I don't need X at the moment", "leave X as it is for now" | no wish for X is stated | `UNWANTED` |
| "Don't do X yet" | implies X may be wanted, without saying when | `unclear` |

The proposal keeps `DEFERRED` for a stated wish plus a later time, step or condition.

### P5 · The extra combination

Example: the customer tried to cancel something, but it was too late, and they moved on. The bank did not explicitly refuse.
At 1 of 68 intents this is below the 5% line set in [file 02](02_task_and_labels.md), so it does not justify an eighth state. We
propose not to generate it, and to reject it as unclear when it appears.

## Why the guide has not changed yet

Both sheets must follow the same version of the rules, or the comparison measures the change instead of the agreement. P4 and P5
go into the guide after Liza's sheet is scored, together with whatever that shows.

## To close G1

1. Confirm how the first sheet was filled. If needed, Shai labels the 20 core messages by hand; the other 20 are optional.
2. Liza fills her sheet without seeing this file or the first sheet.
3. Run `python -m scripts.qs.pilot score`, discuss each disagreement, decide P4 and P5, and freeze the guide.
