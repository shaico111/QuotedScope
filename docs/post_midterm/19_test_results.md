# 19 · Held-out test results

The [locked protocol](../../results/run2/LOCK.md) specifies two primary comparisons. [Notebook 20](../../notebooks/20_test_once.ipynb) records the original evaluation on 29 December 2026. This report uses the [frozen results](../../results/run2/test_results.json) and [saved predictions](../../data/processed/test1/). No parameters, labels or predictions changed during the additional checks.

## The two research questions

**RQ1 · Does Joint outperform Pipeline?** The joint model scored 0.949 with edits (CF) and 0.925 with rewordings (S). Pipeline scored about 0.939 in each condition. The primary comparison pools the per-message counts over seeds and averages the two conditions. The difference in tuple micro-F1 over 101 standard messages was **−0.0017 [−0.0285, +0.0226]**. The interval includes zero. The experiment establishes neither a winner nor equivalence.

**RQ2 · Do state edits help more than rewordings?** Both members of a pair must have exactly the right intents and states. On 47 generated pairs, mean accuracy across Joint and Pipeline rose from **59.79% to 68.30%**, a gain of **8.51 percentage points [2.34, 14.68]**. The metric gives no partial credit for getting the edited intent alone right. The difference was +13.2 points [5.5, 21.7] for Joint and +3.8 points [−3.8, 11.5] for Pipeline. Those two comparisons are secondary.

Both primary intervals use 10,000 paired bootstrap draws with seed 13 over messages or intact pairs. The five training runs stay fixed. Displayed scores are rounded once from the recomputation. Subtraction of rounded cells can change the last decimal.

## All systems

The first two metric columns use the 101 standard generated messages. Pair accuracy uses 47 generated pairs. The last two columns use 24 author messages. A tuple requires the intent and all three values. A whole message allows no extras or omissions.

| End-to-end system | Arm | Standard F1 (101) | Whole (101) | Both (47 pairs) | Authors F1 (24) | Authors whole (24) |
| --- | --- | --- | --- | --- | --- | --- |
| Haiku 5.5 · zero-shot | - | 0.986 | 0.970 | 0.915 | 0.947 | 0.917 |
| Haiku 5.5 · 8 examples | - | 0.983 | 0.960 | 0.957 | 0.947 | 0.917 |
| Joint (`att`) | CF | 0.949 ± 0.007 | 0.897 | 0.711 | 0.527 | 0.317 |
| Pipeline | S | 0.939 ± 0.011 | 0.859 | 0.617 | 0.435 | 0.283 |
| Pipeline | CF | 0.939 ± 0.013 | 0.869 | 0.655 | 0.521 | 0.375 |
| Joint regression (`reg`) | CF | 0.935 ± 0.009 | 0.850 | 0.715 | 0.474 | 0.233 |
| Joint (`att`) | S | 0.925 ± 0.016 | 0.853 | 0.579 | 0.440 | 0.233 |
| Joint regression (`reg`) | S | 0.919 ± 0.018 | 0.808 | 0.613 | 0.452 | 0.208 |
| TF-IDF × intent | CF | 0.696 | 0.515 | 0.170 | 0.438 | 0.333 |
| TF-IDF + intent | CF | 0.651 | 0.485 | 0.191 | 0.317 | 0.333 |
| TF-IDF + intent | S | 0.635 | 0.455 | 0.106 | 0.286 | 0.292 |
| TF-IDF × intent | S | 0.619 | 0.446 | 0.128 | 0.295 | 0.292 |
| Qwen2.5-1.5B · 8 examples | - | 0.439 | 0.238 | 0.043 | 0.269 | 0.208 |
| Qwen2.5-1.5B · zero-shot | - | 0.262 | 0.099 | 0.043 | 0.177 | 0.125 |

Fine-tuned rows show means across five seeds. The ± value gives the sample standard deviation of standard tuple F1. Each linear configuration and prompt ran once. The additive TF-IDF model uses words, bigrams and a topic indicator. The interaction model also permits a different weight per feature for each topic. Haiku zero-shot led on standard tuple F1. Eight examples led on full pairs (45/47 versus 43/47). Both got 22 of 24 author messages entirely right.

## Planned secondary analyses

- **Six direct actions.** The team included six actions, three problems and three questions to model what a support agent must do about each. Keeping only the six actions in both predictions and references on all 101 messages gave an RQ1 difference of −0.0113 [−0.0442, +0.0202]. For the 28 pairs where an action changed, full accuracy on those labels rose from 63.57% to 70.71%. The gain of 7.14 points [0.00, 14.65] is inconclusive. No model was retrained.
- **Linear and regression baselines.** Across conditions, Joint exceeded TF-IDF × intent by 0.279 [0.216, 0.341] on standard tuple F1. Joint minus regression was +0.010 [−0.018, +0.037].
- **Topic detection (E3).** The joint loss showed no clear practical benefit for finding topics. Joint minus a model without time and completion loss was −0.00632. The locked upper bound was −0.00000147, just below zero. Topic-specific development thresholds differed from full-tuple thresholds in eight of ten `att0` runs. A retrospective sensitivity check with the full-tuple thresholds gave −0.00315 [−0.01334, +0.00612]. This is weak evidence for a general claim that auxiliary training hurts.

## Additional checks after scoring

The [reproducible appendix](../../results/supplementary/analysis.md) includes per-seed effects, subgroup intervals, dimension scores, topic omissions, next steps and the Qwen sensitivity check.

- **Standard messages.** Over both architectures, CF gained +0.012 [−0.004, +0.028] in tuple F1 and +0.027 [−0.001, +0.055] in whole-message accuracy, so a gain is not established. For Joint alone the gain was +0.024 [+0.004, +0.046], for Pipeline alone +0.000 [−0.020, +0.019].
- **Several topics.** On 38 multi-intent pairs, CF gained 5.53 points [−0.26, +11.32]. Nine single-intent pairs account for 19 of 40 additional correct model–pair decisions (47.5%). The pooled gain alone cannot establish a benefit on complex cases.
- **Mixed states.** The 28 pairs with multiple states in each message gained 6.07 points [−1.43, +13.21]. Only 18 of these are in the 28-pair action analysis.
- **Negative requests.** The gain was 14.62 points on the 13 pairs with `UNWANTED` and 6.18 on the remaining 34. These small groups cannot establish a difference between effects.
- **Author writing.** Joint CF fell from 0.949 to 0.527 tuple F1 and from 0.897 to 0.317 whole-message accuracy. Its author intent F1 was 0.922. Even with the correct intents, state accuracy was only about 57%. [Examples and error counts](20_test_errors.md) show why a human must review proposed actions.
- **Linear model on author writing.** On the same 24 messages, Joint CF minus TF-IDF × intent CF was +0.09 [−0.06, +0.23] in tuple F1 and −0.02 [−0.17, +0.12] in whole-message accuracy. The large lead on standard messages is not established here. These two intervals were calculated on 2 January 2027 from the saved predictions, with messages resampled 10,000 times.
- **Qwen.** The historical parser accepted overlong predictions. Treating those outputs as invalid changes standard zero-shot F1 from 0.262 to 0.245. Eight-example F1 stays at 0.439 because those two affected rows were in the pairs. Neither primary question uses Qwen.

## Limits

No generated training message and no test message consists only of closed matters (`FULFILLED` or `REFUSED_CLOSED`). How the systems handle such a message was not tested.

The training conditions had equal numbers of messages but different distributions. CF contained 65 `UNWANTED` mentions versus 44 in S. Median character 5-gram similarity to the base was 0.539 for CF and 0.382 for S. One changed label can accompany changes in the surrounding facts. The same generator wrote the training edits and the test pairs. This comparison estimates the effect of those two data preparation procedures together. A [follow-up on 12 development pairs](22_matched_states.md) with equal label counts gave a similar gain, but the sample is too small to settle this.

Selection for clarity can increase scores. In this test, the only alternative writing sample comes from the two project authors, each labelling the other's 12 messages. A later follow-up uses [messages by 18 other people](23_outside_writers.md), with AI labels. The exploratory intervals do not cover new authors, training corpora or bank traffic. There was no correction for multiple secondary comparisons. A separate future test is needed for any model changes.
