# 01 · Midterm feedback and our analysis

## Source and reliability

- A 17:34 minute recorded conversation on 14 December 2026 between the lecturer, Shai and Liza.
- We worked from a consolidated Hebrew transcript that cross-checks five machine transcripts. Nobody has verified it
  against the audio word for word, so times are approximate and nothing here is a verbatim quote.
- The recording and transcripts are **not in the repository**: it is public and they contain other people's speech.
  Shai has them. This file is a self-contained English paraphrase.

## What was said, sorted

**Instruction** = he told us to do it. **Suggestion** = his idea to examine; he left room to choose. **Open** = he did
not settle it, or said different things at different moments.

| # | Time | Content | Kind |
| --- | --- | --- | --- |
| M1 | 00:00–01:45 | An intent is something the customer wants the bank to do. "My card payment was declined" is an event or topic, not an intent. Define this precisely | **Instruction** |
| M2 | 01:45–03:29 | Each intent has a time (wanted before, now, in future) and a completion status (received, refused, still waiting) | Suggestion |
| M3 | 03:29–06:00 | Replace the pipeline with one model: text in, three values per intent out (12 × 3 = 36). The dimensions are related, and each separate model sees only part of the label | Suggestion |
| M4 | 04:30–06:00 | Purpose: the bank must pick what to act on. Time and completion separate an action item from background story | Suggestion that sharpens our use case |
| M5 | 02:40, 10:00 | Values can be numbers from −1 to +1 with thresholds afterwards, because time is ordered. He said this is not mandatory | Suggestion |
| M6 | 09:09–10:17 | Replace "present / absent" by polarity: +1 wants, −1 does not want, 0 not mentioned. Raised by "please don't change the PIN" | Suggestion |
| M7 | 10:17–13:06 | Completion: −1 the bank refused, 0 waiting, +1 received. It describes the bank's action, not the customer's mood | Suggestion |
| M8 | 13:06–14:09 | If polarity is 0, the other two values do not matter | Suggestion |
| M9 | 14:09–15:15 | Loan received, customer now wants to cancel it: (−1, 0, +1) | Example to test |
| M10 | 07:10, 14:50 | Go over real examples and check that the definitions contain no internal contradiction | **Instruction** |
| M11 | 16:32–17:34 | Call the first dimension *polarity* and the third *completion*; do not call both sentiment | **Instruction** (terminology) |
| M12 | 03:30 | He mentioned 13 heads once, then 12 × 3 = 36 | Open |

From the team, not the lecturer: add more conditional phrasing to reduce `NOW`/`LATER` confusion (Liza, about 15:30).

**Verified against the repository.**

- Liza's report that the model still misses two topics is correct: the current detector misses 2 of **96** mentions
  (`results/run1-a12/evaluation.json`). The numbers 93 and 97 in the transcripts are transcription errors. The editor's
  note that this could not be confirmed relied on a 10 December snapshot that predates the current detector.
- The "get it working" example is `dev_eval-s0056`, midterm slide 13.

## Relation to his earlier feedback

After the proposal he asked for **one model to detect intents and a separate model to tag them** (F7 in
[changes_since_proposal.md](../changes_since_proposal.md)). We built that, and M3 now suggests the opposite. This is not a
problem. We have one design built and a reason to build the other, so comparing them on equal terms answers both
comments and gives the final talk a clear story.

F1 (avoid a model that only spots "last week"), F4 (three or four dimensions, no exotic cases), F8 (show where the
state is wrong, with examples) and F9 (no preset effect size) still apply.

## Critical analysis

### Where he is right

- **Four states lose information.** `DONE` merges "you did it" with "it is over". There is no way to say that the bank
  refused. For routing, a contested refusal is one of the most important messages.
- **`DECLINED` was a bad name.** It collides with `declined_card_payment` and, in his scheme, with a bank refusal. We
  had to explain the difference on a midterm slide.
- **Joint models can beat pipelines on this kind of task.** Detecting aspects and classifying their polarity is the
  closest studied problem. [Schmitt et al. (2018)](https://arxiv.org/abs/1808.09238) report gains for joint modelling
  over pipelines in all their settings.

### Where the proposal needs work

| # | Problem | Consequence | Our answer |
| --- | --- | --- | --- |
| C1 | **Zero means three things**: "not raised" (polarity), "now" (time), "open" (completion) | A model that outputs 0 for "I don't know" gives a confident-looking wrong answer | Time and completion exist only when polarity ≠ 0; masked in training and scoring |
| C2 | **Polarity is not ordered through 0.** "Not raised" is not halfway between wanting and not wanting | Regression turns uncertainty between +1 and −1 into 0, which drops the intent. Most intent slots in a message are 0, which also pulls predictions to 0 | Classify; derive the score afterwards |
| C3 | **Time has two possible meanings**: when the customer wants it, or when it happened | "I asked last week and still have nothing" is past by one reading and now by the other. This is exactly the "last week" shortcut he warned about in F1 | Time = when the customer wants the bank to act. That example is *now* |
| C4 | **The loan example mixes two actions.** −1 and 0 describe the cancellation; +1 describes the loan | Without a rule, annotators will disagree | Polarity and time describe the customer's current wish about the named action; completion describes what has happened to that action |
| C5 | **Completion −1 was defined twice**: "the bank refused" and "I got nothing from you", while "still waiting" is 0 | The last two are often the same message | −1 only for an explicit refusal; no answer yet is 0 |
| C6 | **The dimensions overlap.** Something completed is almost always in the past | Three separate accuracies would count one fact twice | Report exact (intent, P, T, C) tuples first, per-dimension scores second |
| C7 | **Problem and information topics are not intents under M1**: 6 of our 12 | Dropping them would discard about half the data and the detector study | Keep them, reworded as actions: "investigate the declined payment", "answer a question about limits" |
| C8 | **"Time information helps detection" is hard to show on our data.** Detection is already 0.989 on the dev set | An improvement would be invisible | Add indirect phrasing to the new evaluation data, and run a dedicated ablation (file 04, E3) |
| C9 | **The naive 36-output model has fewer examples per output.** `change_pin` as `DONE` appears 5 times in all of run1's training data | A joint model may lose on states for lack of data, not because joint learning is wrong | Main joint model shares the state classifiers across intents, as Model B does |

### Adopt, test or leave

| Feedback | Decision |
| --- | --- |
| M1, M10, M11 | **Adopt.** M10 becomes the first task and a gate |
| M2, M6, M7, M8 | **Adopt with the rules in file 02** |
| M4 | **Adopt** as the use case; adds a simple derived output, "what should the bank do" |
| M3 | **Test** against the existing pipeline (RQ1) |
| M5 | **Test** as a committed comparison (`U-reg`, E5); classification is the default |
| M9 | **Adopt** as the state `REVERSAL`, with a precedence rule |
| M12 | **12 intents.** A 13th would need a definition nobody gave |

## What this does to the midterm results

They stay valid for the midterm task and the midterm deck. They cannot be placed in one table with results on the new
labels as if the task were the same. The bridge is a legacy view: on the 56 dev messages, map new predictions back to
the four old states and compare with the midterm's 0.905 end-to-end F1. The mapping: not wanted → `DECLINED`; otherwise by time,
past → `DONE`, now → `NOW`, later → `LATER`.
