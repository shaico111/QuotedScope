# 19 · Test results

29 December 2026. Rules: [LOCK.md](../../results/run2/LOCK.md), committed before any system was run on the test. Models: [notebook 19](../../notebooks/19_final_models.ipynb).
Scoring, once: [notebook 20](../../notebooks/20_test_once.ipynb). All numbers: [test_results.json](../../results/run2/test_results.json).

## The two research questions

| Question | Difference, 95% interval | Answer |
| --- | --- | --- |
| **RQ1.** Is the joint model (`att`) better than the pipeline? Tuple F1, 101 standard messages | −0.002 [−0.028, +0.023] | **Inconclusive.** We found no difference; this does not prove that they are equal |
| **RQ2.** Do edited pairs (CF) help more than rewordings (S)? Both messages right, 47 pairs | **+0.085 [+0.023, +0.147]** | **Yes**, on generated messages |

The gain in RQ2 is clear for `att` alone (+0.132 [+0.055, +0.217]) and not for the pipeline alone (+0.038 [−0.038, +0.115]). These two are secondary. With only the
six action intents the RQ2 interval just touches 0 (+0.071 [−0.000, +0.147]).

## All systems

End to end; mean over five seeds for the trained neural models.

| System | Tuple F1 | Whole message | Both messages of a pair | Written by us (24): tuple F1 | Written by us: whole message |
| --- | --- | --- | --- | --- | --- |
| Haiku 5.5, zero-shot | 0.986 | 0.970 | 0.915 | **0.947** | **0.917** |
| Haiku 5.5, few-shot | 0.983 | 0.960 | 0.957 | 0.947 | 0.917 |
| `att`, CF | 0.949 | 0.897 | 0.711 | 0.527 | 0.317 |
| pipeline, CF | 0.939 | 0.869 | 0.655 | 0.521 | 0.375 |
| pipeline, S | 0.939 | 0.859 | 0.617 | 0.435 | 0.283 |
| `reg`, CF | 0.935 | 0.850 | 0.715 | 0.474 | 0.233 |
| `att`, S | 0.925 | 0.853 | 0.579 | 0.440 | 0.233 |
| `reg`, S | 0.919 | 0.808 | 0.613 | 0.452 | 0.208 |
| words x topic, CF | 0.696 | 0.515 | 0.170 | 0.438 | 0.333 |
| Qwen2.5-1.5B, few-shot | 0.439 | 0.238 | 0.043 | 0.269 | 0.208 |

## What it means

1. **Our models learned the generated messages, not yet the way people write.** On generated messages `att` CF reaches 0.949, on the 24 messages we wrote ourselves 0.527. The set
   is small, but the drop is large and appears in every fine-tuned model. Haiku drops only from 0.986 to 0.947. This is the main limit of the project.
2. **Edited pairs are worth making.** The same number of extra messages teaches more when one matter changes its state than when only the wording changes.
3. **One model or two makes no measurable difference here.** The joint model needs one encoder instead of two; we did not measure speed.
4. **Fine-tuning is far better than counting words** on generated messages: `att` against words x topic, +0.279 [+0.216, +0.341].
5. **Learning time and completion did not help to find the topics (E3).** With λ = 0 the topic F1 is slightly higher (0.991 against 0.984; difference −0.006 [−0.014, −0.000]).
6. **Numbers from −1 to +1 (`reg`) work about as well as classes:** `att` − `reg` is +0.010 [−0.018, +0.037] in tuple F1.

## Looked at afterwards (post-hoc)

- The drop is not caused by length: the human-written messages have a median of 53 tokens, the generated ones 59, and none is cut.
- It is mostly the **state**, not the topic. For `att` CF the topic F1 on our 24 messages is 0.92; with the true topics given, only 0.57 of the states are right.
- It appears in the messages of both authors.

## Limits

- 47 pairs and 24 human-written messages are few. The 24 have no interval, and each was labelled by one person (the other author).
- The writer and reader models are the same for training and test, and unclear messages were filtered out. So 0.949 describes this kind of text, not real customers.
- That Haiku did well may be partly due to LLM-written data, but its score on our own messages speaks against this as the full explanation.
- Edits also change the mix of states: 65 `UNWANTED` matters in the CF training set against 44 in S. The same generator made the training edits and the test pairs. Part of the gain from edited pairs may come from this. Looked at afterwards: +0.146 [+0.046, +0.269] on the 13 pairs with `UNWANTED`, +0.062 [−0.012, +0.138] on the other 34. Both groups are small.
- The secondary intervals are not adjusted for the number of comparisons. The intervals cover the choice of messages, not new training data.
- The labels do not change any more, and no model is tuned again on this test.
