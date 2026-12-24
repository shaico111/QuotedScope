# 08 · Labelling pilot: results

**Status, 24 December 2026: both AI sheets are in and compared. Gate G1 waits for one thing: Shai and Liza approve the four rule
changes below.**

The messages, sheets and key stay in `data/pipeline/label_pilot/` (git-ignored). Where a message matters, it is described and not
quoted.

## What this pilot is

Shai filled one sheet with Gemini and Liza one with GPT. **It is an AI check of the label rules, not human annotation**, and it
must never be reported as agreement between annotators. It can show that a rule is ambiguous. It cannot show that people agree.

The models are not independent of our data either: GPT-5.4 Mini writes the messages and Gemini 3 Flash is the blind reader that
accepts them. The team's one manual pass is saved for the test set ([file 03](03_data_plan.md), "One manual pass").

## Results

| Measure | Result |
| --- | --- |
| Gemini and GPT find the same intents | 39/40 messages |
| They give the same state | 66/67 shared intents |
| Gemini matches the key | 38/40 messages |
| GPT matches the key | 38/40 messages |
| Outside the seven states | one intent, the same one in both sheets |
| Marked not natural | Gemini 5, GPT 4; the same 4 messages in both, all from run1 |

**How to read this.** The match is high because half the messages were written with the rules in mind and the guide was tuned on
all 40. The useful output is the two messages that did not match the key, and the notes. All three new states were read as intended in
every message (15 of 15 intents, both models).

**Quality of the sheets.** GPT's notes name the rule and the reason, and state that its minutes are model time. Gemini's times
were invented and its naturalness marks were inconsistent. Neither gives information about human annotation time.

## Rule changes to approve

| # | Question | Change | Why |
| --- | --- | --- | --- |
| R1 | The action became impossible, but nobody refused | If the bank **told** the customer it can't be done → refused. If the message does not say so → stays outside the seven states | the customer is in the same position after "can't" and "won't". The remaining case is 1 of 67 intents, below our 5% line, so no eighth state |
| R2 | "At the moment" / "not yet" | "I don't need X at the moment" → `UNWANTED`. "Don't do X yet" → `unclear` | the first states no wish; the second hints at one. This is where the two models differed |
| R3 | The bank finished investigating but rejected the claim | refused: judge the result, not the process | the customer wanted the problem solved. "Done" would tell the router that nothing is left |
| R4 | The customer settled the matter alone, for example looked up a country | counts as `FULFILLED` if they say it is settled; otherwise background | GPT saw no intent and Gemini saw `FULFILLED`; the guide did not cover it. Keeps run1 labels valid |

R1 and R3 already match how both models labelled the pilot, so they only write the practice down. In all four cases the borderline
wording is also kept out of generation (D8, D17 in file 03).

## Comments on the messages

| Comment | Decision |
| --- | --- |
| Customers refuse something nobody offered | **Adopted** (D13). Both models marked the same four messages |
| Side remarks and unrelated matters stacked in one message | **Adopted** (D15, D16). Several matters in one message are the point of the project, so the fix is a shared situation and fewer side remarks, not fewer intents |
| Pure small talk (Gemini only) | **Softened** (D14): limited, not banned |
| "I'm on a call" (inconsistent) | **Not a rule.** The EDA counts it |

## To close G1

1. Shai and Liza approve or change R1–R4.
2. The guide is frozen, and the schema, prompts and reader are implemented from it (T2.1).
