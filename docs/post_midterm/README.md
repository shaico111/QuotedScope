# From the midterm to the final system

These files record how the final system was built: the plan, each check, what it changed, and the results. They were written during the work (22 to 30 December 2026),
so an early file can describe a plan that a later one changed. The final numbers are in [file 19](19_test_results.md); the summary is the [main README](../../README.md).

| File | Contents |
| --- | --- |
| [01](01_feedback_analysis.md) | Feedback after the midterm and what we did with it |
| [02](02_task_and_labels.md) | Task, three values, seven states, edge cases, research questions |
| [03](03_data_plan.md) | Data plan: generation, splits, test sets |
| [04](04_models_and_experiments.md) | Models, alternatives, experiments, statistics |
| [08](08_label_pilot.md) | Pilot of the label rules on 40 messages, labelled by two language models |
| [09](09_generation_trial.md) | First trials of the generation and what they changed |
| [11](11_label_clarifications.md) | Clarified rules and stricter acceptance checks |
| [13](13_first_ten_percent.md) | The first ten percent of the data: repeated phrases found and fixed |
| [14](14_full_run.md) | The full data, and how far single words get |
| [15](15_first_training.md) | Tuning and comparison on training folds and development data |
| [16](16_error_analysis.md) | Errors before the test; one rule clarified |
| [17](17_test_set.md) | The test set and how it was labelled |
| [18](18_llm_baselines.md) | Language-model baselines: prompts and development results |
| [19](19_test_results.md) | **Test results** |
| [20](20_test_errors.md) | **Error analysis of the test** |
| [21](21_reproducibility.md) | Scope of verification, experiment limits and new runs |
| [22](22_matched_states.md) | Follow-up after the test: S and CF with equal label counts |
| [23](23_outside_writers.md) | Follow-up after the test: messages by 18 outside writers, with AI labels |
| [24](24_outside_training.md) | Follow-up after the test: training on messages by other people, with AI labels |
| [25](../../experiments/intent_wording/README.md) | Follow-up on wording cues, 48 diagnostic pairs and a three-topic pilot |
| [25 follow-up: V2](../../experiments/intent_wording/boundary_labels_liza.jsonl) | 24 author-reviewed V2 diagnostic members, separate from revised V3 inputs |
| [25 follow-up: V3](../../experiments/intent_wording/boundary_review_v3/) | 18 triplet examples and 58 diagnostic variants; independent AI-reader analysis, not trained-model test results |
| [40-message review](../../experiments/human_labels_40/review_handoff_20270101/) | 70 assignments; 11 user-reviewed decisions, H04 unresolved; no formal lock |
| [GP situation review](../../experiments/generation_pilot/situation_review_20270101.md) | 12 cards reviewed; the seven approved edits are applied; the [pilot](../../experiments/generation_pilot/README.md) has run and was stopped |
| [Urgency pilot concept](../../experiments/urgency_pilot/) | Prospective train-side matched design, not a run |
| [Collection archive](../../data/collection/outside/) | 200 received original replies: 142 at first handoff and 58 later, including [8 QS-24](../../data/collection/outside/after_handoff_qs24/) and [8 QS-26 originals](../../data/collection/outside/after_handoff_qs26/); collection count, not scoring |
| [Supplement](../../results/supplementary/analysis.md) | Recomputed secondary measures and exploratory analyses |

## Status of the follow-up work

As of 2 January 2027:

- **40-message review:** 11 disputed messages are decided and H04 is open. The reviewers agree with the AI labels on [34 of 39](../../experiments/human_labels_40/README.md). No model was scored with these labels.
- **Generation pilot:** run once for $0.084 and [stopped](../../experiments/generation_pilot/README.md#result). At most 9 of 12 new messages were valid; 10 were needed.
- **Wording about time:** a [check of the saved models](../../experiments/urgency_pilot/sensitivity/) on 57 outside messages is published. The urgency pilot itself is only a concept: nothing was generated.
- **Still open:** four boundary cases, including "by Friday". The [label guide](../annotation_guide_v2.md) is unchanged.

None of this changes the test, its labels or the final models.

## Decisions that shaped the method

| Date | Decision | Reason |
| --- | --- | --- |
| 24 December | Three values and seven states replace the four midterm states | the old states could not say that the bank refused |
| 24 December | Compare the same data sources under a common tuning cap | feedback after the midterm; no reason to assume that one wins |
| 24 December | Classes are the main output, numbers from −1 to +1 a full comparison | a number between "wants" and "does not want" would mean "not raised" |
| 24 December | People label one file, the test. Pilot, training and development data are checked by language models and an AI assistant | time goes where it matters most |
| 24–25 December | Eight hints each for five states | one of two phrases appeared in 20 of 29 contested refusals |
| 25 December | A word-count baseline with word × intent features | the fair opponent for "the model only learned words" |
| 25 December | 24 messages written by us are a fixed part of the test | the only text that no language model wrote |
| 25 December | Settings of the systems we train frozen before the test was generated; prompts of the language models chosen on development data | no tuning on the test |
| 29 December | Rules, models and answers locked, then the test was scored once | [LOCK.md](../../results/run2/LOCK.md) |

An AI assistant wrote much of the code and drafts of these notes, and read the generated messages. Files say where this matters for a result.
