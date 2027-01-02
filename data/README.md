# Data card

What exists, what is published, and what the data can and cannot be used for.

| Part | Messages | Published |
| --- | --- | --- |
| Training, run2 | 632 = 286 base + 173 rewordings (S) + 173 edits (CF) | all: [processed/run2/](processed/run2/); 50 to read first: [samples/](samples/train_samples.jsonl) |
| Development, run2 | 93 = 40 for tuning + 53 for evaluation (29 single, 12 pairs) | all: [processed/run2/](processed/run2/) |
| Test | 221 = 101 standard + 96 in 48 pairs + 24 written by us; 47 pairs are scored | [processed/test1/](processed/test1/): the 219 scored messages with answers, and all predictions |
| Outside writers | 142 by 18 people, in Hebrew, Russian and English; 127 are scored | [processed/outside1/](processed/outside1/): messages without personal details, English text, **AI labels** and predictions. The collection owner confirmed that the writers agreed to anonymous publication. See files [23](../docs/post_midterm/23_outside_writers.md) and [24](../docs/post_midterm/24_outside_training.md) |
| Outside writer collection | 200 received/published originals = 142 first handoff + 18 later round 1 + 8 QS-21 + 16 QS-22/QS-37 + 8 QS-24 + 8 QS-26; not 200 accepted/scorable | [Current status](collection/outside/STATUS.md), [collection log](collection/outside/), [18 later originals](collection/outside/after_handoff/), [reviewed 26](collection/outside/reviewed_26/), [16 QS-22/QS-37 originals](collection/outside/after_handoff_qs22_qs37/), [8 QS-24 originals](collection/outside/after_handoff_qs24/), [8 QS-26 originals](collection/outside/after_handoff_qs26/), [QS-21–30](collection/outside/round2/), [QS-31–37](collection/outside/qs31-37/), [QS-38–52](collection/outside/round3/) |
| BANKING77 source questions | 77 intents, [CC-BY-4.0](https://huggingface.co/datasets/PolyAI/banking77) | text downloaded by notebook 01, not copied here; labels, a few quoted questions and our split in [manifests/](manifests/) |
| run1 (midterm) | 454 training messages with the older four states | counts only, see the [midterm report](../docs/midterm_report.md) |

## Files in `processed/run2/`

| File | Messages | Use |
| --- | --- | --- |
| `train_main.jsonl` | 286 | base messages, in both training sets |
| `arm_S.jsonl` | 346 = 173 base + 173 rewordings | the S training set adds the rewordings |
| `arm_CF.jsonl` | 346 = the same 173 base + 173 edits | the CF training set adds the edits |
| `dev_tune.jsonl` | 40 | settings and thresholds |
| `dev_eval.jsonl` | 53 | checks before the test |
| `families.jsonl` | 752 accepted messages in 368 assignments | source of the files above; also has 26 training messages from incomplete families and one development message |

Each message has `record_id`, `message`, `intents`, `group_id` (its family), `role` (`standard`, or `contrast_a` and `contrast_b` for the two halves of a pair) and `changed_label`.
Each arm file repeats 173 bases already in `train_main`. Adding only the 173 children gives 459 training messages per condition. Across the two conditions, 286 + 173 + 173 = 632 distinct messages. The 26 unused training variants and one unused development message explain the gap between 752 accepted and 725 used before testing.

`python -m scripts.run2_data restore` creates a separate legacy layout with gold fold records only. The revised training notebooks read the published files directly.

## Files in `processed/test1/`

| File | Content |
| --- | --- |
| `messages_and_answers.json` | `standard` (101 messages), `pairs` (47 pairs, 94 messages) and `human` (24 messages written by us), with our answers |
| `predictions.json` | one list per training seed: `end_to_end` (all 14 systems), `topics_given` (the 10 trained systems, with the true intents given) and `topics` (intent scores, 6 entries) |

The answer digest was recorded before scoring. The saved prediction digest identifies the output afterwards. See [the manifests](../results/run2/), `python -m scripts.run2_test` and `python -m scripts.verify_release`. The pair that is not scored (`r2-test-c0017`) is not in the file.
Please do not train on them. The test is used up for us: a new model needs new test messages.

## Fields of a sample

| Field | Meaning |
| --- | --- |
| `id` | message id; `:S` and `:CF` mark the two versions made from a base message |
| `family` | id of the base message |
| `version` | `base`, `S` (new wording, same states) or `CF` (one state changed) |
| `message` | the English text |
| `intents` | 0 to 3 items: `label` (one of 12 intents) and `state` (one of 7) |

The states and the rules for borderline cases are in the [annotation guide](../docs/annotation_guide_v2.md).
The samples are ten complete families and 20 other base messages, taken at even steps through the training set.
They are a quick first look at the training set.

## How it was made

1. A script draws intents, states, style and one BANKING77 question per intent ([notebook 01](../notebooks/01_build_specs.ipynb)).
2. GPT-5.4 Mini writes the message. Local checks follow: format, exact quotes, length, no near copy of the source.
3. Gemini 3 Flash reads the message without seeing the assignment. If it disagrees, the writer gets one repair; if it still disagrees, the message is rejected.
4. An AI assistant read every accepted message. 18 training and development messages were written again, and three test pairs were removed.

| | Generated | Accepted |
| --- | --- | --- |
| Training | 707 | 658, of which 632 are used (complete families and all bases) |
| Development | 111 | 94, of which 93 are used |
| Test, standard | 120 | 101 |
| Test, pairs | 65 | 51, then 48 after reading |

Prompts: [pipeline_v2.py](../scripts/qs/pipeline_v2.py). Cost: $4.60 for training and development, $1.25 for the test.

**Test labels.** Liza and Shai labelled the 221 messages by the guide. The assigned states were not in the labelling sheets.
The two submissions matched on scored intents in 60 shared, prefiltered messages and on the labels for all 112 common mentions (reported κ = 1.0). Three cases went to discussion. Each author labelled the other author's 12 messages.
Shai recorded the answers through an AI tool; the decisions were Shai's ([details](../docs/post_midterm/17_test_set.md)). This differs from our plan, so we do not call the test human-labelled.
An AI assistant checked our 24 messages against their assigned states; the wording is ours.

219 of the 221 final labels matched their assignments. Separately, the equal-state pair `r2-test-c0017` failed the contrast rule. This left 219 messages for scoring. Only the training and development files should be used for model selection.

**Leakage.** Training and development use the BANKING77 training split, the test uses its test split. A base message and its versions stay in one part. [Split reconstruction](../docs/post_midterm/21_reproducibility.md#source-questions) found reused source questions across training folds and inside the test set.

## Limits

- Run2 and test1: English, single messages, 12 intents, at most three matters. The text is synthetic, except 24 test messages that we wrote. All personal names in it are invented.
- Outside1: written by 18 people from described situations. Personal details are replaced by placeholders. Its labels were written by AI agents. The 200-original collection archive has a separate review history: the 16 QS-22/QS-37 originals include 9 unlabelled ready for review, 5 requiring clarification and 2 diagnostic cases; the 8 recent QS-24 originals include 4 ready for independent review and 4 requiring clarification; the 8 QS-26 originals include 2 ready for independent review and 6 requiring clarification. No model score is implied by publication. The [40-message review handoff](../experiments/human_labels_40/review_handoff_20270101/) is mixed-method, pending team verification and formal label lock, not independent gold.
- None of the data represents real customers of a bank.
- The number of matters gives a hint about the state: `FULFILLED` and `REFUSED_CLOSED` never stand alone (0 of 89 one-matter bases, 0 of 195 one-matter texts across the training pool and 0 of 142 per arm). Longer messages with these states always contain a matter in another state too, so no generated training or development message and no test message consists only of closed matters.
- 19 of 120 standard assignments failed the combined checks. Filtering may favour easier messages.
- Five of seven states have eight writing hints each. `ACTIVE` and `UNWANTED` have no such eight-item list. The joint CF model scored 0.949 tuple F1 on generated standard messages and 0.527 on the 24 messages written by us. The comparison does not isolate the cause of the gap.
- Do not use it to act on real requests without a person checking.
