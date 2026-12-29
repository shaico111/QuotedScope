# 01 · Midterm feedback and what we did with it

After the midterm presentation (14 December 2026) the lecturer commented on the task and the design. This is our summary, not a quote.

| Comment | What we did | Result |
| --- | --- | --- |
| An intent is something the customer wants the bank to do | All 12 intents are defined as actions, answers or problems to handle ([file 02](02_task_and_labels.md)) | adopted in part: 6 of the 12 are problem or information topics. We kept them, worded as actions. This is our decision; the lecturer has not confirmed it |
| Describe each intent by polarity, time and completion | Seven states built from the three values, with 11 written rules ([guide](../annotation_guide_v2.md)) | adopted |
| If an intent is not raised, its time and completion do not matter | They are masked in training and in scoring | adopted |
| A request to undo something that was done needs its own case | The state `REVERSAL` | adopted |
| Try one model for everything, not a pipeline | Both designs, trained and tested on equal terms (RQ1) | no clear difference ([file 19](19_test_results.md)) |
| The values could be numbers from −1 to +1 | A version with numbers, next to the version with classes | about as good; classes stay the main version |
| Check the definitions on real examples | A pilot of 40 messages before any data was generated ([file 08](08_label_pilot.md)) | rules clarified |

After the proposal we had been asked for two separate models, one for intents and one for their state
([changes since the proposal](../changes_since_proposal.md)). Comparing the two designs answers both comments.
[Schmitt et al. (2018)](https://arxiv.org/abs/1808.09238) report gains for joint models over pipelines on a close task, aspects and their polarity. That is a reason to test it here.

## Problems we found in the three values, and how the rules solve them

"The loan example" is from the feedback: a customer received a loan and now wants to cancel it, with the values −1, 0, +1.

| # | Problem | Consequence | Our answer |
| --- | --- | --- | --- |
| C1 | **Zero means three things**: "not raised" (polarity), "now" (time), "open" (completion) | A model that outputs 0 for "I don't know" gives a confident-looking wrong answer | Time and completion exist only when polarity ≠ 0; masked in training and scoring |
| C2 | **Polarity is not ordered through 0.** "Not raised" is not halfway between wanting and not wanting | Regression turns uncertainty between +1 and −1 into 0, which drops the intent. Most intent slots in a message are 0, which also pulls predictions to 0 | Classify; derive the score afterwards |
| C3 | **Time has two possible meanings**: when the customer wants it, or when it happened | "I asked last week and still have nothing" is past by one reading and now by the other. This is the "last week" shortcut that the feedback on the proposal warned about | Time = when the customer wants the bank to act. That example is *now* |
| C4 | **The loan example mixes two actions.** −1 and 0 describe the cancellation; +1 describes the loan | Without a rule, annotators will disagree | Polarity and time describe the customer's current wish about the named action; completion describes what has happened to that action |
| C5 | **Completion −1 was defined twice**: "the bank refused" and "I got nothing from you", while "still waiting" is 0 | The last two are often the same message | −1 only for an explicit refusal; no answer yet is 0 |
| C6 | **The dimensions overlap.** Something completed is almost always in the past | Three separate accuracies would count one fact twice | Report exact (intent, P, T, C) tuples first, per-dimension scores second |
| C7 | **Problem and information topics are not intents by the definition above**: 6 of our 12 | Dropping them would discard about half the data and the detector study | Keep them, reworded as actions: "investigate the declined payment", "answer a question about limits" |
| C8 | **"Time information helps detection" is hard to show on our data.** Detection is already 0.989 on the dev set | An improvement would be invisible | Add indirect phrasing to the new evaluation data, and run a dedicated ablation (file 04, E3) |
| C9 | **The naive 36-output model has fewer examples per output.** `change_pin` as `DONE` appears 5 times in all of run1's training data | A joint model may lose on states for lack of data, not because joint learning is wrong | Main joint model shares the state classifiers across intents, as Model B does |

## The midterm results

They stay valid for the midterm task, which had four states. They cannot stand in one table with results on the new labels. As a bridge, new states can be mapped
back: not wanted → `DECLINED`; otherwise by time, past → `DONE`, now → `NOW`, later → `LATER`.
