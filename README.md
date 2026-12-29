# QuotedScope

**One bank customer message can raise several matters. Which ones, and what does the customer want for each?**

HIT B.Sc. course project, *Large Language Models for NLP*. Liza and Shai.

![Visual abstract: message, joint model, matters with states, data and results](visuals/visual_abstract.png)

*A message goes in; every matter comes out with its state, which tells the bank what to do. Below: how the data was made, and the result on a test that was scored once.*

| Presentation | PowerPoint | PDF |
| --- | --- | --- |
| Final (January 2027): 17 slides and 5 for questions | [final.pptx](slides/final.pptx) | [final.pdf](slides/final.pdf) |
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

Seven combinations are used. Each one means a different action:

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
| New | a state for each of several intents in one message; a dataset with these labels; a controlled test of whether edited pairs teach the states |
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

**Test labels:** we labelled all 221 messages by the written guide, 60 of them both of us, separately and without discussing them, with full agreement (κ = 1.0). Those messages had been filtered for clarity first. Shai recorded the answers through an AI tool; the decisions were Shai's ([details](docs/post_midterm/17_test_set.md)). This differs from our plan. An AI assistant checked our 24 messages against their assigned states; the wording is ours.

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
| Word counts | TF-IDF and logistic regression, with and without word × intent features | shows how far single words get |
| Claude Haiku 5.5, Qwen2.5-1.5B | prompted, with no examples or 8 examples; Haiku with medium reasoning effort | models that we did not train |

DistilBERT is small enough to train every design five times on one GPU. The output is limited to the state combinations that an intent allows, and to three intents.
Code: [joint.py](scripts/qs/joint.py), [staged.py](scripts/qs/staged.py), [words.py](scripts/qs/words.py), [llm.py](scripts/qs/llm.py). Designs that we tried and dropped: [file 04](docs/post_midterm/04_models_and_experiments.md).

## Training

| Setting | Value |
| --- | --- |
| Encoder | `distilbert-base-uncased`, at most 128 tokens |
| Data | base + S or base + CF (459 messages each), plus 9,005 single BANKING77 questions |
| Steps, batch | 800 steps, 32 examples; the last checkpoint is used |
| Share of generated messages in a batch | 60% (joint model), 30% (detector); the rest are BANKING77 questions. The tagger sees only generated messages |
| Optimizer | AdamW; 1e-3 for new layers; encoder 5e-5 (joint model, tagger) or 3e-5 (detector); weight decay 0.01; 10% warm-up, then linear decay |
| Loss | cross-entropy for polarity, plus 0.5 × time and completion where an intent is raised (joint model); binary cross-entropy for each intent (detector); cross-entropy for the three values (tagger) |
| Threshold | chosen on the 40 tuning messages |
| Seeds | 13, 21, 42, 87, 100 |
| Hardware | one RTX 4080, 16 GB |

Every design had the same data and the same tuning budget: up to eight settings, chosen on the tuning messages ([file 15](docs/post_midterm/15_first_training.md)). Selected settings: [LOCK.md](results/run2/LOCK.md). Training: [notebook 19](notebooks/19_final_models.ipynb).

## Evaluation

- **Tuple F1:** a matter is right only if the intent and all three values are right.
- **Whole message:** every matter is right and none is added.
- **Both messages of a pair:** two messages that differ in one state are both completely right.

The answers, models and rules were [locked](results/run2/LOCK.md) before the test was scored, once, in [notebook 20](notebooks/20_test_once.ipynb). Differences have 95% intervals from a paired bootstrap; an interval
that contains 0 counts as inconclusive. One of the 48 pairs is not scored, because its changed matter has the same state in both messages.

## Results

![Tuple F1 by system on generated messages and on messages written by us](visuals/test_results.png)

| System | Trained with | Tuple F1 | Whole message | Both of a pair | Our 24 messages, tuple F1 |
| --- | --- | --- | --- | --- | --- |
| Haiku 5.5, no examples | – | 0.986 | 0.970 | 0.915 | 0.947 |
| **Joint model** | CF | 0.949 | 0.897 | 0.711 | 0.527 |
| Joint model | S | 0.925 | 0.853 | 0.579 | 0.440 |
| Pipeline | CF | 0.939 | 0.869 | 0.655 | 0.521 |
| Pipeline | S | 0.939 | 0.859 | 0.617 | 0.435 |
| Joint, −1…+1 | CF | 0.935 | 0.850 | 0.715 | 0.474 |
| Word counts × intent | CF | 0.696 | 0.515 | 0.170 | 0.438 |
| Qwen2.5-1.5B, 8 examples | – | 0.439 | 0.238 | 0.043 | 0.269 |

Trained neural models: mean of five seeds. All 14 rows, deviations and intervals: [test_results.json](results/run2/test_results.json), [discussion](docs/post_midterm/19_test_results.md).

1. **One model or two: no clear winner.** Difference −0.002 [−0.028, +0.023].
2. **Edited pairs help on generated messages:** +0.085 pairs right [+0.023, +0.147]. This is clear for the joint model and inconclusive for the pipeline alone. For the six action intents alone the interval touches 0 (+0.071 [−0.000, +0.147]).
3. **Haiku is better than our models, without training.** Ours run locally, so no message leaves the bank.
4. **Our models drop on messages written by us,** from 0.95 to 0.53. Haiku drops from 0.99 to 0.95. These are only 24 messages, so the direction is clearer than the size.

## Errors

On our own messages the joint model usually finds the intent and misses the state: 79% of its wrong states are `ACTIVE`. The wording fits as an explanation: in a typical (median) message of ours, 24% of
the three-word phrases occur in the training data, against 53% for the generated test. Details, looked at after the test: [error analysis](docs/post_midterm/20_test_errors.md).

| Message (written by us) | Right answer | Joint model | Likely cause |
| --- | --- | --- | --- |
| “I got an SMS about you trying to cancel my transfer to my landlord. Don't cancel it!” | cancel transfer = `UNWANTED` | `ACTIVE`, 5 of 5 runs | “cancel” outweighs “don't” |
| “I’ve already received my new card, but my old one is still valid. Could you please wait until my old card expires before activating the new one?” | activate card = `DEFERRED` | `ACTIVE`, 5 of 5 runs | in training, “later” often came with “once” |

## Run it

Tested with Python 3.12 on Windows 11 with an RTX 4080 (CUDA 12.8).

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install torch --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m ipykernel install --user --name quotedscope --display-name "QuotedScope (.venv)"
.venv\Scripts\python -m pytest tests
```

In a clean clone 8 tests are skipped, because they need private data or trained models.

On Linux or macOS use `.venv/bin/python` and the PyTorch build for your hardware.

**From a clean clone** you can run the tests, make the figures, and tune and train every model on the same data as we did. Notebook 19 stops if the data differs from the locked experiment.
The test can be scored again from the saved predictions of every system: `python -m scripts.run2_test` checks the fingerprints, computes the main results and compares them with ours.
**Not published:** the trained models.

| Step | Command | Needs |
| --- | --- | --- |
| Figures of this page | `.venv\Scripts\python -m nbconvert --to notebook --execute --inplace notebooks/22_figures.ipynb` | nothing |
| **Training data** | `.venv\Scripts\python -m scripts.task2_partition` (downloads BANKING77), then `.venv\Scripts\python -m scripts.run2_data restore` | internet |
| Tuning | the nbconvert command with `notebooks/14_train_compare.ipynb` | training data, GPU |
| Final models | the same with `notebooks/19_final_models.ipynb` | training data, GPU |
| One message | `.venv\Scripts\python -m scripts.predict "your message"` | a trained model |
| **Test scores** | `.venv\Scripts\python -m scripts.run2_test` | nothing |
| Test errors | the nbconvert command with `notebooks/21_test_errors.ipynb` | training data (`restore`), no GPU |
| Test, the original run | `notebooks/20_test_once.ipynb` | our trained models and local files |
| New data (optional) | notebooks 01 and 02 with a new `RUN` name | API key, about $5 |

For paid steps copy `.env.example` to `.env` and fill in `OPENROUTER_API_KEY` (never commit `.env`). Paid calls are refused unless you also set this in the terminal: `$env:QS_ALLOW_PAID_API = "1"`.
Notebooks 14 and 19 save over `results/run2/dev_comparison.json` and `results/run2/final_models.json`, which describe the models that we tested. To train the final models with our settings, run 19 without 14. Afterwards `git restore results/run2` brings our files back.
`scripts.task2_partition` and notebook 01 write the date into two tracked files in `data/manifests/`; the split itself stays the same.

**Inference example.** `python -m scripts.predict` with the message in the figure prints the three matters above, each with its values:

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

How the project changed after feedback: [since the proposal](docs/changes_since_proposal.md), [after the midterm](docs/post_midterm/README.md).

## Limits

- English, single messages, 12 intents and at most three matters.
- Almost all text is generated, and unclear messages were removed (15.8% of the standard test messages), so the scores are optimistic.
- 47 pairs and 24 messages written by us are small samples.
- Edits also change the mix of states: 65 `UNWANTED` matters in the CF training set against 44 in S. The same generator made the training edits and the test pairs. Part of the gain from edited pairs may come from this ([details](docs/post_midterm/19_test_results.md#limits)).
- The system is not ready for customers. A person should check every action.

**Next:** collect about 20 messages written by people for each state, train on them, and score 100 new ones.

## Team

Liza and Shai worked on every part together, in meetings and on Discord: the task and label rules, the data, the models, the experiments, the slides and the documents.
We worked on the code together, mostly on Shai's computer, so most commits carry Shai's name. They do not show who did what.

We chose the task, set the label rules, made the decisions, wrote and labelled test messages, and checked the work. We are responsible for all of it.

**AI assistance.** Under our direction, an AI assistant (Claude) wrote much of the code and first drafts of the documents.

| | Liza | Shai |
| --- | --- | --- |
| Generated test messages labelled | 128 | 129 |
| ... of which the same 60, to measure agreement | 60 | 60 |
| Test messages written | 12 | 12 |
| Messages of the other author labelled | 12 | 12 |

Parts that one of us led:

- **Liza:** the first README and work plan, the check of our label types for all 77 BANKING77 intents, separate experiments with generation and annotation in December, two scoring rules of the test lock, and a review of the answers notebook that led to three fixes.
- **Shai:** running the generation, the training and the final test, the rule for “not yet” messages, and making messages that we wrote ourselves a fixed part of the test.

Language models wrote and checked the generated messages, as described above.

## Licence

Our code, our documents and the data we made are under the [MIT licence](LICENSE). The BANKING77 material in `data/manifests` stays under CC-BY-4.0.

What we use: BANKING77 ([PolyAI](https://huggingface.co/datasets/PolyAI/banking77)) is [CC-BY-4.0](https://creativecommons.org/licenses/by/4.0/). DistilBERT and Qwen2.5-1.5B are Apache-2.0. [data/manifests](data/manifests/) contains its labels, our split and a few quoted questions; the full text is downloaded by notebook 01 and not copied here.
