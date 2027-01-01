# 25 · How wording affects intent detection

1 January 2027 · Exploratory analysis of the published [run2 training data](../../data/processed/run2/), [test1](../../data/processed/test1/) and [outside1](../../data/processed/outside1/). The original test labels, model predictions and reported scores are unchanged.

**The seller delayed delivery twice.** In `own-liza-09`, the customer asks for a refund if the order still has not arrived by the deadline. In four of five runs, Joint CF also predicted a double charge. Of the 60 synthetic training messages containing the word *twice*, 59 describe a double charge.

This is one example of the risk raised in the [proposal feedback](../../docs/changes_since_proposal.md) and [midterm discussion](../../docs/post_midterm/01_feedback_analysis.md). A customer may report an event, describe what the bank did and give a new instruction in the same message. The system needs to identify which request each phrase modifies.

## Two kinds of errors

The following scores use saved Joint CF predictions, averaged over five seeds. State accuracy supplies the reference intents. Tuple F1 requires the system to find the intent and get its polarity, time and completion right.

| Messages | Count | Intent F1 | State accuracy given intents | Tuple F1 | Entire message correct |
| --- | ---: | ---: | ---: | ---: | ---: |
| Standard synthetic test | 101 | 0.987 | 96.1% | 0.949 | 89.7% |
| Written by the two project authors | 24 | 0.922 | 57.4% | 0.527 | 31.7% |
| Written by outside participants | 127 | 0.720 | 55.2% | 0.379 | 23.8% |

The authors labelled the synthetic and author-written test messages. Outside participants wrote about fictional situations. Claude agents labelled the first 142 responses from 18 writers. The analysis uses the 127 messages with clear in-scope labels, including six with no in-scope intent. The model read 38 English originals, 49 translations from Hebrew and 40 translations from Russian. Label quality, translation, instructions and label frequencies differ across groups. The 18 responses received [after the handoff](../../data/collection/outside/after_handoff/README.md) were left out.

For the six **actions**, Joint CF found 123/125 author mentions across runs (98.4%). Even with the right intents supplied, it assigned the correct state only 60/125 times (48.0%). On the outside responses these figures were 414/525 (78.9%) and 255/525 (48.6%).

For the three **information requests**, the first difficulty was finding the topic. Recall was 149/150 (99.3%) on standard synthetic messages, 19/40 (47.5%) on the authors' messages and 34/220 (15.5%) on outside responses. These three topics accounted for 186 of the 377 missed outside intents. Each mention contributes five predictions, one per seed.

## Three expressions identify three topics in the synthetic data

For each topic, we searched the entire English input for one case-insensitive expression. Each cell counts messages with the expression among messages labelled with that topic. The 459 synthetic training texts are 286 bases plus 173 CF edits. The separate BANKING77 questions used in neural training are excluded.

| Topic and expression | CF training | Standard test | Authors | Outside writers |
| --- | ---: | ---: | ---: | ---: |
| Exchange rate, *exchange rate* or *exchange rates* | 44/44 | 11/11 | 2/3 | 2/16 |
| Top-up limits, *top up*, *topped up* or *topping up*, with a space or hyphen | 48/48 | 10/10 | 2/2 | 4/15 |
| Country support, *countries* | 44/44 | 9/9 | 2/3 | 4/13 |
| **Total** | **136/136** | **30/30** | **6/8** | **10/44** |

These expressions also produced **zero false positives** in both synthetic columns. A three-rule lookup therefore identifies these three topics perfectly on the 101 standard synthetic messages. It says nothing about their states. We selected the expressions after seeing the data. Their association with predictions does not establish which features the neural model used.

In the original English responses, 13 of the 14 information requests lacked the expression and Joint CF missed all 13 in all five runs. For all 14, the English version of the questionnaire and the answer agreed on whether the expression appeared. The questionnaire itself may have influenced wording.

### What changed when the training data changed?

We regrouped the saved predictions from the [outside training experiment](../../docs/post_midterm/24_outside_training.md). B and C added the same number of messages per fold, 102–111. B held out the writer being scored. The samples in B and C differed in scenarios, topic counts and state frequencies.

| Condition | Tuple F1, all 12 topics | Extra intents, five runs | Questions found with expression | Questions found without expression | Without expression, found in at least 3 runs |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · Original Joint CF | 0.379 | 64 | 28/50 | 6/170 | 1/34 |
| B · Add other writers' messages | 0.558 | 82 | 41/50 | 104/170 | 20/34 |
| C · Add existing synthetic rewordings | 0.375 | 62 | 30/50 | 6/170 | 1/34 |

B found more questions but also returned more extra topics. Its gains may partly reflect common labelling and translation conventions. Restricting the comparison to cases where the two AI readers agreed and removing the two replies to a shared prompt across folds leaves 28 questions without the expression. The majority counts are 1, 16 and 1 for A, B and C respectively.

## Examples that guide the next generation run

| Published ID | What matters in the message | Joint CF result |
| --- | --- | --- |
| `outside-079` | The writer wants to load money and asks about a weekly limit. The usual term *top up* is absent. | No topic in 5/5 runs. Given the topic, the model correctly predicted ACTIVE in 5/5. |
| `own-liza-10` | The message contains *top-up limit*, but the customer already has an answer. Two other actions are present. | All five runs missed the limits topic while correctly identifying both other actions. The expression alone is insufficient. |
| `own-shai-03` | The customer reports an SMS about cancelling a transfer and then explicitly prohibits cancellation. | ACTIVE instead of UNWANTED in 5/5 runs. |
| `own-liza-05` | The bank refused two requests. The customer accepts the activation refusal and contests the account closure refusal. | Both marked CONTESTED in 5/5 runs. The 286 bases already include 23 messages combining these two states. Vary where the reactions appear. |
| `outside-057` | The questionnaire delays the answer until a job offer. In the written reply the trip depends on the job, but the customer asks for a prompt answer about card use. | The topic was missed in 5/5 runs. The reference state is ACTIVE. Read the actual message before consulting the scenario. |

Three further differences matter for generation.

- The phrase *made my peace* occurs in 19/78 training bases and 4/24 standard test messages containing an accepted refusal, compared with 0/4 author and 0/9 outside examples. A customer can also signal acceptance by explaining how they will handle the matter themselves.
- In 9/62 outside messages with one in-scope topic, the matter was fulfilled or the refusal accepted. Even excluding requests outside the taxonomy, the count is 5/48. The CF training set has 0/142 because the generator requires a reason to write beyond a closed matter.
- Of 127 outside messages, 26 contain at least one additional or sole request outside the twelve. A broken top-up screen can be a technical support request without any question about limits.

## A small experiment with matched situations

We wrote [36 pairs](wording.jsonl) after seeing the errors. Each pair has one version with the expression and one alternative formulation. Each version set contains 12 examples per topic, with six ACTIVE, three DEFERRED and three FULFILLED. The two training additions use opposite sides of the same pairs.

> I plan to top up my account by 850. Is that over the daily limit?

> Can I put 850 into this account in one day or is that too much?

We fitted the project's [TF-IDF and logistic regression baseline](../../scripts/qs/words.py) to the three information topics only. Each row below is a separate fit. Metrics pool 127 × 3 binary decisions, with 44 positives. The threshold is 0.50. AP is average precision across thresholds.

| Synthetic training | Found | False positives | English | Hebrew to English | Russian to English | Micro F1 | AP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original 459 | 2/44 | 0 | 1/14 | 0/16 | 1/14 | 0.087 | 0.759 |
| Original + 36 with expression | 7/44 | 0 | 2/14 | 0/16 | 5/14 | 0.275 | 0.797 |
| Original + 36 alternative versions | 14/44 | 0 | 6/14 | 0/16 | 8/14 | 0.483 | 0.806 |

**Threshold sensitivity matters.** At 0.20 the two additions found 23 and 30 questions but produced 1 and 10 false positives respectively. Both models got all 11 positive instances and all negatives right on the synthetic tuning set at both 0.20 and 0.50. On the standard synthetic test at 0.50 they found 28/30 and 27/30. The small AP difference and poor transfer to Hebrew translations limit the conclusion.

The pilot tests whole rewrites. The examples were edited for clarity after a draft run. The outside messages informed their design, so these are exploratory results on previously examined data. We did not retrain Joint CF or test state prediction in this pilot.

## Follow-up review artifacts (1 January 2027)

- [24 author-reviewed V2 boundary members](boundary_labels_liza.jsonl): original 24 IDs and text hashes. Do not apply these labels to rewritten V3 texts based on IDs alone.
- [V3 boundary handoff](boundary_review_v3/): 18 triplet examples and 58 boundary variants (24 main pair members and 34 controls), [shuffled reader input](boundary_review_v3/QuotedScope_Blind_Review_58_EN.jsonl), [reader report](boundary_review_v3/independent_review/README.md), and English design companion. The independent reader was an AI agent; this is descriptive review of artificial drafts, not an independent human evaluation or trained-model test. See the V3 handoff for explicit uncertainties and separate candidate readings.
- [40-message review handoff](../human_labels_40/review_handoff_20270101/): 70 mixed-method assignments, 11 user-reviewed decisions and H04 unresolved, pending team verification. No formal lock or model comparison.
- [12 GP card review](../generation_pilot/situation_review_20270101.md): seven approved edits are logged, not applied; the original situations and generation rules are unchanged. The GP launch (maximum $0.50) waits until both the 40-message handoff and the GP review and disputed items have been checked and agreed by the teammate and Claude.
- [Urgency-aware concept](../urgency_pilot/): proposal only. Four prospective boundary cases (including "by Friday") remain pending; no verified 57-message diagnostic artifact or urgency generation exists in this handoff.

The original 48-pair pilot discussed above and the follow-up V2/V3 reviews are distinct evidence. Do not treat review agreement as model test scores or use it to retroactively change v2 or the frozen test.

## Next experiment

The [generator plan and prompts](generator.md) separate the writer's situation from the intended label. Existing [generation code](../../scripts/qs/pipeline_v2.py) already varies directness, but it also supplies label names, repeated definitions and explicit hints. Compare two ways of describing the same new situations to the writer. Hold training size, topic and state counts, seeds, steps and threshold-selection procedure fixed.

Use the [12 meaning contrasts](scope.jsonl) to test background mentions, timing and the scope of a refusal. Two pairs have exactly the same word counts on each side but different answers. For example, the customer challenges either the refund refusal or the PIN refusal.

> You turned down my refund and my PIN change. Please reconsider the refund. I'll drop the PIN change.

> You turned down my refund and my PIN change. Please reconsider the PIN change. I'll drop the refund.

Score these separately from single-state CF edits. Report missing and extra topics, wrong ACTIVE decisions and both-halves-correct rates. Keep writers, repeated prompts, translations, revisions and all descendants in the same split. Reserve new situations and writers for independent human labelling, with separate data for threshold selection.

## Reproduction and review

All 96 new messages are synthetic drafts with provisional labels. They are development material. The 24 meaning contrasts were excluded from the training pilot. The maximum normalized character five-gram Jaccard similarity to 1,086 earlier English inputs was 0.213. This checks textual overlap only.

Run from the repository root with the [project dependencies](../../requirements.txt). The saved outputs used Python 3.12.13, NumPy 2.1.3, SciPy 1.14.1 and scikit-learn 1.5.2.

```bash
python3 experiments/intent_wording/validate.py --repo .
python3 experiments/intent_wording/audit.py
python3 experiments/intent_wording/pilot.py
```

- To browse the 48 pairs side by side, run `python3 experiments/intent_wording/browse.py > pairs.html` and open the resulting file locally. The viewer includes the answer key.
- [Audit output](audit.txt) reproduces the counts from saved predictions. Each group of four counts gives successes and opportunities across runs, then majority successes and unique mentions.
- [Pilot output](pilot.txt) includes threshold checks, language subsets and the subset on which both AI readers agreed.
- [Blind review file](blind.jsonl) contains shuffled messages and synthetic IDs only. Give readers this file and the [v2 guide](../../docs/annotation_guide_v2.md). Keep the [ID mapping](key.json) and answer files separate until independent decisions have been saved. The IDs refer only to the new drafts.
- To score predictions, run `python3 experiments/intent_wording/validate.py --predictions predictions.jsonl`. Supply one row per blind ID with an `intents` list of objects containing `label` and `state`. An empty list means no in-scope topic. Both messages must match their full reference sets for a pair to count. A model trained on either half cannot use its partner as an independent test.
