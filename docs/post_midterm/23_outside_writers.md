# Messages by 18 outside writers

Follow-up of 31 December 2026, after the test was scored. The test, its answers and the final models did not change.

> **The reference labels here were written by AI agents, not by people.** They are not comparable in quality to the human labels of the test. Read the scores as a rough picture.

## Question

The only human text in the test is 24 messages that the two of us wrote. Do the models read messages by other people?

## Messages

We gave each writer descriptions of situations and asked for a message to the bank in their own words. 18 people wrote 142 messages: 56 in Hebrew, 46 in Russian and 40 in English. We use the first version of each message, unedited except that personal details are replaced by placeholders such as `[NAME]`. The writers are not bank customers writing about their own accounts.

An AI agent translated the Hebrew and Russian messages. It saw only the messages and was told to keep unclear wording unclear.

## Labels

We had planned to label these messages ourselves and decided on 31 December to use AI labels only. Two Claude agents labelled every message separately in its original language, with the [annotation guide](../annotation_guide_v2.md) and without the situations the writers had received. Their labels were identical on 112 of 142 messages (79%). A third agent decided the other 30 after seeing both proposals. Some general project notes were loaded into the agents' context automatically; they reported no labels or situations in them. The labels and the scoring rules were fixed before the evaluated models read the messages.

We score the 127 messages in which every intent has a clear state. Intents outside our 12 are ignored. Six of the 127 have no intent among the 12, so an empty prediction is correct there.

## Result

Mean of five seeds, final models and thresholds, no tuning:

| Messages | Writers | Joint CF, tuple F1 | Pipeline CF, tuple F1 | Joint CF, intent only F1 | Joint CF, whole message |
| --- | --- | --- | --- | --- | --- |
| English, 38 | 5 | **0.381** | 0.356 | 0.770 | 18.4% |
| Hebrew, translated, 49 | 7 | 0.393 | 0.365 | 0.687 | 27.3% |
| Russian, translated, 40 | 6 | 0.357 | 0.421 | 0.706 | 24.5% |
| All, 127 | 18 | 0.379 | 0.379 | 0.720 | 23.8% |

With rewordings (S) instead of edits, tuple F1 on all 127 messages was 0.359 for Joint and 0.353 for Pipeline. Joint S found intents slightly better than Joint CF (intent F1 0.741 against 0.720). In the [test](19_test_results.md), Joint CF scored 0.949 on generated messages and 0.527 on our own 24.

- **Finding the intent is now a large part of the problem.** Joint CF missed 377 of 945 intents (40%; 189 intents, five runs). Its intent F1 was 0.922 on our own messages and 0.720 here. It found nothing in “I want to load money into my bank account. What is the weekly limit for me?”
- **The state is often wrong as well.** With the intents given, 55% of the states were right. Many other states were read as `ACTIVE`: `FULFILLED` in 61 of 95 cases, `DEFERRED` in 50 of 110, `REVERSAL` in 56 of 135 and `UNWANTED` in 47 of 135.
- **No clear difference between Joint and Pipeline:** +0.003 [−0.036, +0.040].
- **The gain from state edits is small and not stable:** the overall gain comes mostly from the Russian messages, and the interval reaches zero in all three checks on smaller sets.

| Messages | CF − S, tuple F1 [95% interval] |
| --- | --- |
| All, 127 | +0.023 [+0.004, +0.044] |
| English, 38 | +0.013 [−0.008, +0.042] |
| Hebrew, 49 | +0.002 [−0.016, +0.030] |
| Russian, 40 | +0.060 [+0.023, +0.086] |
| Check: both labelling agents agreed, 109 | +0.022 [−0.000, +0.047] |
| Check: no intent outside the 12, 101 | +0.021 [−0.002, +0.044] |
| Check: at most 128 tokens and 3 intents, 119 | +0.021 [−0.002, +0.044] |

Intervals resample whole writers, 10,000 times. With five to seven writers per language they are not reliable. These comparisons are exploratory.

## Limits

- **AI labels.** All three labelling agents are Claude models, so their agreement is not independent evidence. Haiku is from the same family, so we did not score it here.
- **Few writers.** The English result rests on five people.
- **Translation.** 89 of the 127 messages are translations. The labels come from the original text, but the models read the English. Literal wording, such as “secret code” for PIN, probably causes some of the missed intents.
- **Not a clean comparison with 0.527.** Those 24 messages have human labels and were written by us for the test.
- Eight of the 127 messages are longer than the 128 tokens the models read.
- The writers did not all get the same instructions: a few forms had extra explanations or a checklist.

## Files

| File | Contents |
| --- | --- |
| [messages_and_ai_labels.json](../../data/processed/outside1/messages_and_ai_labels.json) | 142 messages, English text, AI labels, anonymous writer codes |
| [predictions.json](../../data/processed/outside1/predictions.json) | predictions of the 20 models |
| [outside_writers.py](../../scripts/outside_writers.py) | recomputes the scores, intervals and error counts above from the saved labels and predictions: `python -m scripts.outside_writers`, CPU only |
