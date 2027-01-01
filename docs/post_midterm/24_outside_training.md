# Training on messages by other people

Follow-up of 31 December 2026, after the test was scored. The test, its answers and the final models did not change, and the test was not used here.

> **The labels of these messages were written by AI agents, not by people.** The models are trained and scored with labels from the same agents. Part of the gain can come from learning how those agents label.

## Question

The final Joint CF model missed 40% of the intents in [messages by 18 other people](23_outside_writers.md). Does it help to train on such messages, when the model is tested on writers it has not seen?

## Design

We wrote the rules before training, in a local file that is not published. We had already seen the errors on these messages.

| Condition | Training data |
| --- | --- |
| A | the final Joint CF models: 459 generated messages and single-intent BANKING77 questions. No new training |
| B | A plus 102–111 messages by other writers, in English or in AI translation |
| C | A plus the same number of generated messages: rewordings (S) of messages that are already in A |

- The 127 scored messages are split into six groups of two to four writers, balanced by language as far as possible (one group has no English writer). Each message is scored only by models that saw none of its writer's messages.
- Five seeds, so 30 models each for B and C. The model, the settings and the 800 training steps are those of A, so each original message is seen a little less often in B and C.
- The threshold is chosen on the 40 generated tuning messages, as before. Nothing was tuned on the outside messages.
- Main measure: tuple F1 on all 127 messages, B minus A. All other comparisons are secondary. Intervals resample whole writers, 10,000 times.

## Result

Mean of five seeds:

| Condition | Tuple F1 | Intent only F1 | Whole message | State, intents given | Missed intents, of 945 |
| --- | --- | --- | --- | --- | --- |
| A, final model | 0.379 | 0.720 | 23.8% | 55.2% | 377 |
| **B, plus messages by other people** | **0.558** | 0.836 | 36.4% | 66.8% | 207 |
| C, plus generated rewordings | 0.375 | 0.719 | 22.8% | 56.3% | 379 |

| Comparison | Tuple F1 [95% interval] |
| --- | --- |
| B − A | +0.179 [+0.147, +0.224] |
| B − C | +0.184 [+0.146, +0.227] |
| C − A | −0.004 [−0.028, +0.018] |

- **About 100 messages by other people helped on new writers.** B was better than A for all 18 writers and in every language: English 0.381 to 0.543, Hebrew 0.393 to 0.592, Russian 0.357 to 0.530.
- **The same number of generated rewordings did not help.**
- **Both steps improved.** B missed fewer intents. With the intents given, it read `REVERSAL` as `ACTIVE` in 22 of 135 cases instead of 56, and `UNWANTED` in 25 of 135 instead of 47. `DEFERRED` (38 of 110) and `FULFILLED` (41 of 95) are still often read as `ACTIVE`.
- **B also added more wrong intents:** 82 instead of 64. On the six messages with no intent among our 12, it correctly found nothing in 20 of 30 cases, A in 23.
- **No loss seen on generated messages.** On the 29 single development messages tuple F1 was 0.931 for A, 0.933 for B and 0.938 for C. In the 12 pairs, both messages were right in 63%, 64% and 70% of cases. These sets are small.
- **The task is not solved.** B still gets almost two of three messages wrong somewhere.

## Is the gain only similarity?

These checks were chosen after we saw the scores. Four situation descriptions were given to two writers each; all others were different. In one of the four cases the two messages were in different groups, so B trained on a message about the same situation. Without these two messages B − A is +0.176 [+0.142, +0.221].

We also compared each message with the messages that B trained on, by shared character sequences:

| Messages | A | B | B − A |
| --- | --- | --- | --- |
| Least similar third, 42 | 0.323 | 0.449 | +0.125 [+0.044, +0.226] |
| Middle third, 42 | 0.413 | 0.627 | +0.213 [+0.134, +0.304] |
| Most similar third, 43 | 0.390 | 0.578 | +0.189 [+0.099, +0.287] |

The gain looks smaller for the least similar messages, but it is still there. On the 90 messages whose exact set of intents and states was not in B's outside training messages, tuple F1 rose from 0.384 to 0.578; on the other 37 from 0.355 to 0.465. On the 109 messages where both labelling agents agreed it was +0.185 [+0.142, +0.236].

## Limits

- **AI labels**, in training and in scoring. A human-labelled sample would be needed to confirm the gain.
- **New writers, same kind of task.** All messages were written for our descriptions of situations. This does not show a gain on real bank customers.
- **B and C differ in more than who wrote the text.** The rewordings have 2.0 intents per message, the outside messages 1.5, and the mix of states is different. C also repeats situations that are already in A. So the experiment does not separate wording from new situations or from a label mix that is closer to the scored messages.
- **The same translator.** 89 of the 127 messages are translations by one AI agent, so B also learns its style. The English messages improved too, but they come from five writers.
- The intervals do not include the dependence between the six groups, which share most of their training messages.
- These messages have now been read, trained on and scored. A next version needs new messages for its test.
- This is not a new final score. The result of the project is the [locked test](19_test_results.md).

## What it suggests

For a next version we would first collect messages by many people, with human labels. We did not test whether generated messages about new situations would also help.

## Files

| File | Contents |
| --- | --- |
| [training_predictions.json](../../data/processed/outside1/training_predictions.json) | groups of writers, thresholds and predictions of the 60 new models. Model weights were not kept |
| [outside_training.py](../../scripts/outside_training.py) | recomputes all numbers above: `python -m scripts.outside_training`, CPU only, with the packages of `requirements.txt`. With `--train 0 1` it trains the 60 models again on a GPU and saves their predictions locally; it does not score them. We trained two of the 60 again and got identical predictions |
