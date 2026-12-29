# Data card

What exists, what is published, and what the data can and cannot be used for.

| Part | Messages | Published |
| --- | --- | --- |
| Training, run2 | 632 = 286 base + 173 rewordings (S) + 173 edits (CF) | all: [processed/run2/](processed/run2/); 50 to read first: [samples/](samples/train_samples.jsonl) |
| Development, run2 | 93 = 40 for tuning + 53 for evaluation (29 single, 12 pairs) | all: [processed/run2/](processed/run2/) |
| Test | 221 = 101 standard + 96 in 48 pairs + 24 written by us; 47 pairs are scored | [processed/test1/](processed/test1/): the 219 scored messages with answers, and all predictions |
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
`python -m scripts.run2_data restore` puts them where the notebooks read them.

## Files in `processed/test1/`

| File | Content |
| --- | --- |
| `messages_and_answers.json` | `standard` (101 messages), `pairs` (47 pairs, 94 messages) and `human` (24 messages written by us), with our answers |
| `predictions.json` | one list per training seed: `end_to_end` (all 14 systems), `topics_given` (the 10 trained systems, with the true intents given) and `topics` (intent scores, 6 entries) |

These are the exact files that were scored; their fingerprints were fixed in [results/run2](../results/run2/). `python -m scripts.run2_test` scores them again. The pair that is not scored (`r2-test-c0017`) is not in the file.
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
They labelled 60 messages both, separately and without discussing them, and agreed on everything (κ = 1.0). These messages had already been filtered for clarity.
Three messages were discussed and decided together. Each author's 12 own messages were labelled by the other.
Shai recorded the answers through an AI tool; the decisions were Shai's ([details](../docs/post_midterm/17_test_set.md)). This differs from our plan.
An AI assistant checked our 24 messages against their assigned states; the wording is ours.

**Leakage.** Training and development use the BANKING77 training split, the test uses its test split. A base message and its versions stay in one part.

## Limits

- English, single messages, 12 intents, at most three matters.
- The text is synthetic, except 24 test messages. It does not represent real customers of a bank. All personal names in the messages are invented, also in the 24 that we wrote.
- The number of matters gives a hint about the state: `FULFILLED` and `REFUSED_CLOSED` never stand alone (0 of the 89 training messages with one matter).
- Unclear messages were removed (15.8% of the standard test assignments), so scores are optimistic.
- Eight ways of wording each state were too narrow: models trained on this data drop from 0.95 to 0.53 on messages written by us.
- Do not use it to act on real requests without a person checking.
