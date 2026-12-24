# 08 · Labelling pilot: results so far

**Status, 24 December 2026: Gemini's sheet is in, GPT's is expected. Gate G1 is open.** Do not give this file, the key or the
other sheet to the model that fills the second one.

The messages, sheets and key stay in `data/pipeline/label_pilot/` (git-ignored), so nothing is quoted here.

## What this pilot is

Shai filled the first sheet with Gemini and Liza is filling the second with GPT. **It is an AI check of the label rules, not human
annotation**, and it must never be reported as agreement between annotators. It can show that a rule is ambiguous. It cannot
show that people agree on it.

The two models are also not independent of our data: GPT-5.4 Mini writes the messages and Gemini 3 Flash is the blind reader that
accepts them (`scripts/qs/pipeline.py`). Agreement between them on run1 messages partly repeats the check those messages
already passed.

The team's one manual pass is saved for the test set ([file 03](03_data_plan.md), "One manual pass").

## Gemini's sheet

| Measure | Result |
| --- | --- |
| Same intents as the key | 40/40 messages |
| Same intents and states as the key | 38/40 messages |
| Combinations outside the seven states | 1 of 68 intents |
| Marked not natural | 5/40, all from run1 |

A high match is expected: 20 messages were written with the rules in mind, and the guide was tuned on all 40.

**Where it is unreliable**

- The `minutes` column adds up to 38.3, but the file was saved 7 minutes after the empty sheet was created. The times are
  invented and are ignored.
- Its naturalness marks are inconsistent. Two messages say the customer is on a call: it rejected one, partly for that
  reason, and passed the other. Of nine run1 messages with an unwanted intent, it called four synthetic and passed five,
  some of them just as unprompted.
- On one message it quoted rule 10 and then chose a different label.

So a comment from a model is a pointer to a message, not a vote. Each one below was checked against the text.

## Comments and decisions

| # | Comment | Our reading | Decision |
| --- | --- | --- | --- |
| P1 | Customers refuse something nobody offered | Correct in all four messages, and known from run1 | **Adopted:** D13 in file 03 |
| P2 | Pure small talk is not natural | Partly. Such messages are odd, but they are useful examples with no intent | **Softened:** D14 limits them and does not ban them |
| P3 | "I'm on a call" sounds artificial | Weak, given the inconsistent marks | **Not a rule.** The EDA counts how often it appears |
| P4 | "I don't need X at the moment" labelled `UNWANTED`; rule 10 says `unclear` | Good distinction, although the model broke the rule to make it | **Proposed**, decided after the second sheet |
| P5 | Wanted, never done, never refused, nothing wanted now: (+1, −1, 0) | Correct use of the guide | **Proposed:** no eighth state |

**P4.** "I don't need X at the moment" and "leave X as it is for now" state no wish for X → `UNWANTED`. "Don't do X yet" implies that
X may be wanted, without saying when → `unclear`. `DEFERRED` still needs a stated wish and a later time, step or condition.

**P5.** The customer tried, it was too late, they moved on, and the bank did not explicitly refuse. It is below the 5% line in
[file 02](02_task_and_labels.md). Do not generate it; reject it as unclear when it appears.

## To close G1

1. Put GPT's sheet next to the first one as `label_pilot_gpt.xlsx`.
2. Run `python -m scripts.qs.pilot score --a gemini --b gpt`.
3. An assistant reads every difference and sorts it: unclear message, unclear rule, or model error.
4. Shai and Liza decide only the rule questions, P4 and P5 included. Then the guide is frozen.

The guide stays unchanged until then, so that both models work from the same version.
