# QuotedScope

**One bank customer message can raise several matters. Which ones, and what does the customer want for each?**

HIT B.Sc. course project, *Large Language Models for NLP*. Liza and Shai.

**Start here** · [Final presentation](slides/final.pdf) · [Offline demo and verification](#run-it) · [All 14 systems](docs/post_midterm/19_test_results.md) · [Supplementary checks](results/supplementary/analysis.md)

On 47 generated pairs, training with state edits raised the fraction of fully correct pairs from 59.8% to 68.3%. On 24 messages we wrote ourselves, the joint model trained on edits got only 31.7% of whole messages right on average. A person must check each proposed action.

![Visual abstract: message, joint model, matters with states, data and results](visuals/visual_abstract.png)

*A message goes in; every matter comes out with its state, which tells the bank what to do. Below: how the data was made, and the result on a test that was scored once.*

| Presentation | PowerPoint | PDF |
| --- | --- | --- |
| Final (January 2027): 17 slides and 6 for questions | [final.pptx](slides/final.pptx) | [final.pdf](slides/final.pdf) |
| Midterm (December 2026): the earlier task with four states | [midterm.pptx](slides/midterm.pptx) | [midterm.pdf](slides/midterm.pdf) |
| Proposal (November 2026): the original single-intent design | [proposal.pptx](slides/proposal.pptx) | [proposal.pdf](slides/proposal.pdf) |

**Contents:** [Motivation](#motivation) · [Problem](#problem) · [Data](#data) · [Models](#models) · [Training](#training) · [Evaluation](#evaluation) · [Results](#results) · [Errors](#errors) · [Run it](#run-it) · [Repository](#repository) · [Limits](#limits) · [Team](#team)

## Motivation

A support team has to know what the customer wants done, not only what the message is about. A customer may ask for one thing now, mention another that is
already solved, and accept a refusal on a third. A topic detector finds all three, and staff would work on two closed matters.

Common intent datasets do not help here. [BANKING77](https://arxiv.org/abs/2003.04807) gives each message one intent. [NLU++](https://aclanthology.org/2022.findings-naacl.154) gives several, but without
a state for each. We found no public dataset with a state for every intent, so we built one. More related work: [references](docs/references.md).

## Problem

**Input:** one English customer message. **Output:** zero to three of 12 intents, each with three values:

| Dimension | Question | Values |
| --- | --- | --- |
| Polarity | Does the customer want it? | wanted, not wanted |
| Time | When? | past, now, later |
| Completion | What has the bank done? | refused, open, done |

Seven combinations describe the state of each intent. Both closed states require no further action.

| State | Polarity, time, completion | Meaning |
| --- | --- | --- |
| `ACTIVE` | wanted, now, open | handle it now |
| `DEFERRED` | wanted, later, open | wanted, but later or after a condition |
| `FULFILLED` | wanted, past, done | already done |
| `CONTESTED` | wanted, now, refused | the bank refused and the customer disagrees |
| `REFUSED_CLOSED` | wanted, past, refused | the bank refused and the customer accepts it |
| `UNWANTED` | not wanted, now, open | the customer does not want it done |
| `REVERSAL` | not wanted, now, done | it was done and the customer wants it undone |

The 12 intents are six actions (activate card, change PIN, cancel transfer, refund, close account, edit details), three problems (declined payment, double charge, wrong cash amount) and
three questions (exchange rate, top-up limits, country support). The rules for borderline cases are in the [annotation guide](docs/annotation_guide_v2.md).

**Example**, the message in the figure above:

```json
[{"intent": "exchange_rate",                "state": "FULFILLED"},
 {"intent": "wrong_amount_of_cash_received", "state": "ACTIVE"},
 {"intent": "edit_personal_details",         "state": "REFUSED_CLOSED"}]
```

**What is new, and what we reuse**

| | |
| --- | --- |
| New | a state for each of several intents in one message; a dataset with these labels; a comparison of edited pairs and rewordings with matching family counts |
| Adapted | [contrast sets](https://aclanthology.org/2020.findings-emnlp.117/), scored as pairs; [counterfactual training data](https://arxiv.org/abs/1909.12434), written here by a language model and not by people |
| Reused | BANKING77 questions, DistilBERT, commercial language models for writing and checking |

**Research questions**

1. Is one joint model better than a pipeline of two models?
2. Do edited pairs, where one state changes, teach more than the same number of rewordings?

## Data

| Part | Messages | Source |
| --- | --- | --- |
| Training | 632 = 286 base + 173 rewordings (S) + 173 edits (CF) | generated |
| Development | 93 = 40 for tuning + 53 for evaluation | generated |
| Test | 221 = 101 standard + 96 in 48 pairs + 24 written by us | labelled by us |

**Why generated:** no public data has these labels, and we have no access to real bank messages.

**How:** a script draws the intents, states and style. GPT-5.4 Mini writes the message. Local checks test format, quotes and length. Gemini 3 Flash then reads it without seeing the assignment.
A disagreement gets one repair; after that the message is rejected. Of 938 training, development and standard test messages, 853 were accepted; of 65 test pairs, 51.

**Two kinds of extra training data**, made from the same base messages. Example `r2-train-s0229`:

| Version | Message | State |
| --- | --- | --- |
| base | Please change my surname from Patel to Shah on my account. I uploaded my marriage certificate and updated ID last week, but the profile still shows the old name on statements and online banking. | `ACTIVE` |
| S: new wording | Please change the name on my account from Patel to Shah. I sent my marriage certificate and new ID last week, but my statements and online banking are still under Patel. | `ACTIVE` |
| CF: one state changed | Thanks for offering to update my surname after my marriage, but I’d like it to stay as Patel on my account and statements. Please ignore the marriage certificate and updated ID I sent last week, as I don’t want it changed to Shah. | `UNWANTED` |

![Training matters per intent and state, and the state changes in the edited messages](visuals/data_overview.png)

*Every allowed combination of intent and state occurs (a dash is excluded by the rules), and the edits are spread evenly over eight kinds of change. 66% of the training messages have two or three matters, and in 94% of these the states differ. More: [notebook 23](notebooks/23_eda_run2.ipynb).*

**Test labels.** We labelled 221 messages. One pair no longer changed state after labelling, leaving 101 standard messages, 47 intact pairs and 24 author messages for scoring (219 total). Separately, 219 of 221 final answers matched their original assignments. These counts measure different things.

On 60 shared, prefiltered messages, the authors agreed on the intents and the labels of all 112 common mentions before discussion (reported κ = 1.0). The public archive contains the final answers and the agreement summary.

Shai recorded the answers through an AI tool; the decisions were Shai's ([details](docs/post_midterm/17_test_set.md)). This differs from our plan, so we do not call the test human-labelled. An AI assistant checked our 24 messages against their assigned states; the wording is ours.

All training and development messages are in [data/processed/run2](data/processed/run2/); 50 of them to read first are in [data/samples](data/samples/train_samples.jsonl). The 219 scored test messages, our answers and all predictions are in [data/processed/test1](data/processed/test1/). Fields, counts, filters and limits: [data card](data/README.md).
Prompts: [pipeline_v2.py](scripts/qs/pipeline_v2.py).

## Models

![How the data is made, the joint model, and the pipeline](visuals/system.png)

*Top: a message is kept only if a second model reads it as intended. Bottom: the two designs that we compare.*

| System | What it does | Why it is here |
| --- | --- | --- |
| **Joint model** (`att`) | One DistilBERT. Each intent has its own attention over the message; shared layers give the three values | main proposal: one pass, and states learned for one intent help the others |
| Pipeline | DistilBERT finds the intents; a second DistilBERT reads one intent and the message and gives its state | the midterm design, for question 1 |
| Joint, −1…+1 (`reg`) | as `att`, with one number for each dimension | tests numbers against classes |
| Linear model | TF-IDF and logistic regression, with and without word × intent features | shows what words and bigrams can predict |
| Claude Haiku 5.5, Qwen2.5-1.5B | prompted, with no examples or 8 examples; Haiku with medium reasoning effort | models that we did not train |

DistilBERT is small enough to train every design five times on one GPU. The task allows only valid states for each intent and up to three intents. The original LLM parser accepted four in-scope intents in 9 of 219 Qwen zero-shot outputs and 2 of 219 Qwen eight-example outputs. The published scores retain those rows. Qwen had 25 invalid zero-shot replies and 14 invalid eight-example replies. [Counting over-limit replies as invalid](results/supplementary/analysis.md#qwen-and-the-three-topic-limit) raises those counts to 34 and 16. Neither primary comparison uses Qwen.
Code: [joint.py](scripts/qs/joint.py), [staged.py](scripts/qs/staged.py), [words.py](scripts/qs/words.py), [llm.py](scripts/qs/llm.py). Designs that we tried and dropped: [file 04](docs/post_midterm/04_models_and_experiments.md).

## Training

| Setting | Value |
| --- | --- |
| Encoder | `distilbert-base-uncased`, at most 128 tokens |
| Data | base + S or base + CF (459 messages each), plus 9,005 single BANKING77 questions |
| Steps, batch | 800 steps, 32 examples; the last checkpoint is used |
| Share of generated messages in a batch | 19 of 32 for Joint and 10 of 32 for the detector (target shares 60% and 30%). The rest are BANKING77 questions. The tagger sees only generated messages |
| Optimizer | AdamW; 1e-3 for new layers; encoder 5e-5 (joint model, tagger) or 3e-5 (detector); weight decay 0.01; 10% warm-up, then linear decay |
| Loss | cross-entropy for polarity, plus 0.5 × time and completion where an intent is raised (joint model); binary cross-entropy for each intent (detector); cross-entropy for the three values (tagger) |
| Threshold | chosen on the 40 tuning messages |
| Seeds | 13, 21, 42, 87, 100 |
| Hardware | one RTX 4080, 16 GB |

The main designs used the same source pools and a cap of eight tuning settings per design. Their exposure to examples and computation differed. We chose settings on tuning messages ([file 15](docs/post_midterm/15_first_training.md)). Selected settings: [LOCK.md](results/run2/LOCK.md). Training: [notebook 19](notebooks/19_final_models.ipynb).

## Evaluation

- **Tuple F1:** a matter is right only if the intent and all three values are right.
- **Whole message:** every matter is right and none is added.
- **Both messages of a pair:** two messages that differ in one state are both completely right.

The team [locked](results/run2/LOCK.md) the answers, system choices and scoring rules before the recorded evaluation in [notebook 20](notebooks/20_test_once.ipynb). The public files let readers check saved predictions and scores. Model weights and the complete history of private runs are unavailable. Differences have 95% intervals from a paired bootstrap; an interval
that contains 0 counts as inconclusive. One of the 48 pairs is not scored, because its changed matter has the same state in both messages.

## Results

![Tuple F1 by system on generated messages and on messages written by us](visuals/test_results.png)

[Scoring protocol](results/run2/LOCK.md) · [Reference answers](data/processed/test1/messages_and_answers.json) · [Saved predictions](data/processed/test1/predictions.json)

| System | Trained with | Tuple F1 (101) | Whole message (101) | Both of a pair (47 pairs) | Our 24 messages, tuple F1 |
| --- | --- | --- | --- | --- | --- |
| Haiku 5.5, no examples | – | 0.986 | 0.970 | 0.915 | 0.947 |
| Haiku 5.5, 8 examples | – | 0.983 | 0.960 | 0.957 | 0.947 |
| **Joint model** | CF | 0.949 | 0.897 | 0.711 | 0.527 |
| Joint model | S | 0.925 | 0.853 | 0.579 | 0.440 |
| Pipeline | CF | 0.939 | 0.869 | 0.655 | 0.521 |
| Pipeline | S | 0.939 | 0.859 | 0.617 | 0.435 |
| Joint, −1…+1 | CF | 0.935 | 0.850 | 0.715 | 0.474 |
| TF-IDF × intent | CF | 0.696 | 0.515 | 0.170 | 0.438 |
| Qwen2.5-1.5B, 8 examples | – | 0.439 | 0.238 | 0.043 | 0.269 |

Trained neural models: mean of five seeds. All 14 rows, deviations and intervals: [test_results.json](results/run2/test_results.json), [discussion](docs/post_midterm/19_test_results.md).

1. **No clear winner between Joint and Pipeline.** Over both training conditions the difference in tuple micro-F1 on 101 standard messages was −0.002 [−0.028, +0.023]. The higher Joint CF score alone does not settle this comparison.
2. **Fully correct pairs rose by 8.5 percentage points** [2.3, 14.7] across two architectures and five seeds on 47 generated pairs. On the 28 pairs whose edited intent was a direct action, the planned six-action analysis gained 7.1 points [0.0, 14.7]. Its interval includes zero. The exploratory analysis of the 38 multi-intent pairs also includes zero.
   - The gain is clear for Joint alone (+13.2 [5.5, 21.7]), but not for Pipeline alone (+3.8 [−3.8, 11.5]).
   - On the 101 standard messages, the gain in tuple F1 over both architectures is not established: +0.012 [−0.004, +0.028].
3. **Haiku led on these data.** Zero-shot gave the highest standard tuple F1 (0.986). Eight examples gave the highest full-pair accuracy (45/47 vs 43/47). Both scored 0.947 tuple F1 on the 24 author messages. Our trained models can run on a local computer. We did not measure their speed or test them in a bank.
4. **Joint CF fell from 0.949 to 0.527 tuple F1** between generated standard and author messages. The 24 messages come from two authors working to assignments. They cannot establish performance on bank customers.
   - On these 24 messages the lead of Joint CF over the simple TF-IDF × intent model is not established either: 0.527 against 0.438, a difference of +0.09 [−0.06, +0.23]. We calculated this interval after the test.
   - No generated training message and no test message consists only of closed matters (`FULFILLED` or `REFUSED_CLOSED`). The scores therefore say nothing about such messages.
5. **On messages by 18 other people Joint CF scored 0.381 tuple F1 in English** (38 messages, five writers) and 0.379 on all 127 scored messages, most of them translated. This follow-up was run after the test and uses labels written by AI agents, not by people. [Details and limits](docs/post_midterm/23_outside_writers.md).
6. **Adding about 100 messages by other people to the training data, most of them translated by an AI agent, raised tuple F1 on writers the model had not seen from 0.379 to 0.558** (+0.179 [0.147, 0.224], the same 127 messages). The same number of generated rewordings did not help (0.375). The two additions also differ in situations and in the mix of states, so this does not show that human wording alone is the reason. The labels are AI labels in training and in scoring, so this is a direction for the next version and not a final score. [Details and limits](docs/post_midterm/24_outside_training.md).

## Errors

With the correct intents supplied, the joint CF model predicted `ACTIVE` for 64 of its 81 incorrect state predictions (79%) across five runs on the 24 messages written by the authors. One possible explanation is wording. In a typical (median) message of ours, 24% of
the three-word phrases occur in the CF training set, against 53% for standard messages and 49% for messages in pairs. Details, looked at after the test: [error analysis](docs/post_midterm/20_test_errors.md).

| Message (written by us) | Right answer | Joint model | Likely cause |
| --- | --- | --- | --- |
| “I got an SMS about you trying to cancel my transfer to my landlord. Don't cancel it!” | cancel transfer = `UNWANTED` | `ACTIVE`, 5 of 5 runs | “cancel” outweighs “don't” |
| “I’ve already received my new card, but my old one is still valid. Could you please wait until my old card expires before activating the new one?” | activate card = `DEFERRED` | `ACTIVE`, 5 of 5 runs | in training, “later” often came with “once” |

## Run it

### Replay a saved example

From the project root, run `python -m scripts.show_example` with Python 3.12. It needs only the standard library. The default pair shows a request that moves from now to later. Add `own-liza-12` for two correctly separated topics or `own-shai-03` and `own-liza-04` for mistakes. Each output gives the original message, reference, predictions and number of correct runs. This replays recorded results. To process **new text**, use the trained checkpoint described below.

### Check published results on CPU

Use a fresh virtual environment. The first installation needs the package or a local wheel. After that all three checks run offline. No key, training data download or GPU is required.

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-replay.txt
.venv\Scripts\python -m pip check
.venv\Scripts\python -m scripts.run2_test
.venv\Scripts\python -m scripts.verify_release
.venv\Scripts\python -m scripts.verify_splits
```

**Linux or macOS**

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements-replay.txt
.venv/bin/python -m pip check
.venv/bin/python -m scripts.run2_test
.venv/bin/python -m scripts.verify_release
.venv/bin/python -m scripts.verify_splits
```

The original scorer checks the primary results. Look for `same as results/run2/test_results.json`. The separate verifier checks 924 report fields at published precision and validates the saved rows. `verify_splits` checks all 944 messages and the family assignments. See [what these tests establish](docs/post_midterm/21_reproducibility.md).

### Full setup for notebooks, training and tests

The original training used Python 3.12 on Windows 11 and an RTX 4080 (CUDA 12.8). From the project root in PowerShell use the environment above. Choose a PyTorch build for your own hardware on other systems.

```powershell
.venv\Scripts\python -m pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pip check
.venv\Scripts\python -m ipykernel install --user --name quotedscope --display-name "QuotedScope (.venv)"
.venv\Scripts\python -m pytest tests -q -rs
.venv\Scripts\python -m scripts.verify_splits --sources
```

Some tests require private checkpoints or local source data and report skips when they are unavailable. Use the `quotedscope` kernel. To run a notebook without changing the saved outputs, substitute its actual filename in this example.

```powershell
New-Item -ItemType Directory -Force exports | Out-Null
.venv\Scripts\python -m nbconvert --to notebook --execute --ExecutePreprocessor.kernel_name=quotedscope --ExecutePreprocessor.timeout=-1 --output-dir=exports notebooks/15_error_analysis.ipynb
```

| Goal | Workflow |
| --- | --- |
| Public analysis | Run 15, 21, 22 and 23 directly. Notebook 15 shows 16 refund cases and skips two blocks that need private fold predictions. Notebook 21 writes an ignored local review. The last two regenerate figures, so use a working copy. |
| Optional legacy layout | `python -m scripts.run2_data restore` needs the full setup. It creates 468 gold fold records with no predictions under `data/pipeline/run2`. It refuses an existing directory. |
| Repeat training | Run notebook 01 through its BANKING77 download cell. Set `$env:QS_TRAIN_ID = "trial-01"` before starting the training kernel. Notebook 14 trains for development, 15 can read those predictions under the same ID, and 19 trains final models with the **published** settings independently of 14. Model downloads and suitable hardware are required. |
| New message | After 19, run `python -m scripts.predict --model models/repeats/trial-01/final/att_CF_13 "Please cancel my transfer."`. Weights are private. Topic-only `att0` checkpoints cannot supply full states. |
| Historical evaluation | Notebooks 16–20 document the original workflow. Keep test construction, prompt selection and notebook 20 closed for the archived test. Use the CPU checks above for its results. |
| New synthetic data | Optional and paid. Follow [the separate workflow](docs/post_midterm/21_reproducibility.md#new-synthetic-data) for notebooks 01 and 02. The default is a training sample with no approval recorded. |

**Inference example.** With a trained checkpoint, the command in the row “New message” on the message in the figure prints its three matters. The one that needs action:

```json
{"intent": "wrong_amount_of_cash_received", "state": "ACTIVE", "polarity": "want", "time": "now", "completion": "open"}
```

## Repository

```
slides/         proposal, midterm and final presentation, each as .pptx and .pdf
notebooks/      every step, numbered (table below)
scripts/        code shared by the notebooks; scripts/qs/ holds generation, models and scoring
data/           data card, all messages, test answers and predictions, samples, BANKING77 split
results/        run2/ is the final test; run1*/, interim/ and model_a_scope/ belong to the midterm
visuals/        figures
docs/           annotation guides, references, midterm report; post_midterm/ shows how the final system was built
configs/        settings of the midterm detector and cue rules
experiments/    follow-up work after the test: label boundaries, generation pilot, wording checks
tests/          offline tests
```

| Notebooks | Stage |
| --- | --- |
| 01–02 | assignments and generation |
| [midterm/](notebooks/midterm/) 03–07 | midterm system: export, analysis, review, models, demo |
| [checks/](notebooks/checks/) 09–13 | small checks before the full run: reader, models, scorer, acceptance rules, telling words |
| 14–15 | training, tuning and errors on development data |
| 16–17 | building the test and its answers |
| 18–20 | language-model baselines, final models, the one-time test |
| 21 | error analysis of the test |
| 22–23 | figures; exploratory analysis of the final data |
| 24 | follow-up on development data: S and CF with equal label counts |

How the project changed after feedback: [since the proposal](docs/changes_since_proposal.md), [after the midterm](docs/post_midterm/README.md).

## Limits

- English, single messages, 12 intents and at most three matters.
- Almost all text is generated. Of 120 standard assignments, 19 did not pass the combined generation and review process. Selection for clear, recognisable language may raise the measured scores.
- 47 pairs and 24 messages written by us are small samples.
- Edits also change the mix of states: 65 `UNWANTED` matters in the CF training set against 44 in S. The same generator made the training edits and the test pairs. Part of the gain from edited pairs may come from this ([details](docs/post_midterm/19_test_results.md#limits)). In a check made after the test, on 12 development pairs with equal label counts, the gain stayed similar: 10.0 points, against 11.7 before matching ([file 22](docs/post_midterm/22_matched_states.md)). This sample is small, and one pair gives most of the gain.
- The system is not ready for customers. A person should check every action.

**Next:** collect about 20 messages written by people for each state, train on them, and score 100 new ones.

## Team

Liza and Shai worked on every part together, in meetings and on Discord: the task and label rules, the data, the models, the experiments, the slides and the documents.
We worked on the code together, mostly on one computer, so the names on the commits do not show who did what.

We chose the task, set the label rules, made the decisions, wrote and labelled test messages, and checked the work. We are responsible for all of it.

**AI assistance.** Under our direction, an AI assistant (Claude) wrote much of the code and first drafts of the documents.

**Liza and Shai, both:** task and label rules, data generation and review, writing and labelling the test, model experiments, evaluation, documentation and slides.

We shared the work on the test equally. Each of us wrote 12 test messages and labelled the 12 of the other. We labelled 128 and 129 of the 197 generated test messages, of which the same 60 to measure agreement.

Language models wrote and checked the generated messages, as described above.

## Licence

Our code, our documents and the data we made are under the [MIT licence](LICENSE). The BANKING77 material in `data/manifests` stays under CC-BY-4.0.

What we use: BANKING77 ([PolyAI](https://huggingface.co/datasets/PolyAI/banking77)) is [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). DistilBERT and Qwen2.5-1.5B are Apache-2.0. [data/manifests](data/manifests/) contains its labels, our split and a few quoted questions; the full text is downloaded by notebook 01 and not copied here.
