# 21 · What a reader can verify

The [quick start](../../README.md#run-it) uses a CPU and the public files. The additions here were made after the recorded test. The answers, saved outputs, original scoring notebook, lock and published report retain their original bytes.

## Three different checks

| Stage | Input | What the number describes |
| --- | --- | --- |
| [Rule pilot](08_label_pilot.md) | 40 cases read with Gemini and GPT | 39/40 matching intent sets and 66/67 matching shared states. The exercise refined the rules. |
| [Development](15_first_training.md) | Five folds of training families, three seeds, 286 bases and 182 edited partners | In CF, `cls` scored 0.412 and `att` 0.892 on base tuple F1. Both attention and sharing of output classifiers changed. The difference cannot be attributed to attention alone. |
| [Final evaluation](19_test_results.md) | 101 generated standard messages, 47 generated pairs and 24 author messages | Five seeds for each fine-tuned configuration. One run per linear configuration and prompt. The 60 messages labelled by both authors provide a separate agreement summary in [file 17](17_test_set.md). |

The 182 held-out training partners include edits from incomplete families. Each final training condition uses only 173 children from families with both alternatives available. The 40 development messages for tuning and the 53 for evaluation are separate from those folds.

## Replaying the evidence

Run these from the project root with Python 3.12. Only the last command requires the full software environment.

| Command | What it establishes |
| --- | --- |
| `python -m scripts.show_example own-liza-12` | Replays actual predictions and reference labels with no model. Use `r2-test-c0001` to see both members of one pair. |
| `python -m scripts.run2_test` | Checks fingerprints and recomputes the main reported scores with the project scorer. |
| `python -m scripts.verify_release` | Rebuilds all 924 scalar fields independently, including descriptive and secondary tables, and checks the saved rows. The report stores rounded numbers. |
| `python -m scripts.verify_release --supplement` | Emits [the supplementary analysis](../../results/supplementary/analysis.md) using frozen predictions. It does not update the published report. |
| `python -m scripts.verify_splits` | Checks message and family separation, training counts, contrasts, similarity and paired subgroups. Run with normal assertions enabled. |
| `python -m scripts.verify_splits --sources` | Reconstructs source assignment from split metadata and the project sampler without downloading customer text or calling a model. |

The independent check validates 219 record IDs in each keyed run, 30 topic probability arrays, and the selected intent sets for 4,380 Joint and Pipeline outputs. It uses fixed fingerprints of the PR files. The topic arrays have no individual row IDs. A digest of their order pins this copy, and matching the corresponding end-to-end topics checks the identifiable systems. The topic-only `att0` ablation has no keyed full-state output. The files cannot authenticate its original ordering independently, establish how many private runs took place or prove which private weights produced every prediction.

The independent verifier also checks the archived `final_models.json` against a fingerprint taken from PR 5 after the experiment. It normalizes Windows line endings for this file. The check detects edits to the recorded thresholds and weight identifiers. Verifying the actual weights requires the checkpoints.

For future reruns, notebook 19 records the topic F1 threshold in `topic_tau` for Joint, Pipeline and the topic-only ablation. It keeps the original tuple threshold in `thresholds.tau`. Both use the development tuning split. The historical manifest stays unchanged.

The [lock](../../results/run2/LOCK.md) records the decisions before scoring. The answer manifest identifies the reference file. The prediction hash identifies the outputs after scoring. Neither a replay nor an independent recalculation is a new test.

## Source questions

All 944 normalized messages across training, tuning, development evaluation and scored test are distinct. No family crosses those partitions. Reconstruction from the released sampler and split tables reproduces all 368 accepted base assignments. We found no shared source ID between train, tune, development evaluation and test. This is a reconstruction. The private generation records are unavailable.

Within the five training folds, 56 source IDs recur across folds, affecting 100 of 286 families. Family separation alone does not guarantee unfamiliar source wording. Inside the final test, `r2-test-c0055` and `r2-test-c0064` share `te-02152`. A future split could group connected families by source ID and reserve independent writers for testing.

Each scored contrast changes one labelled state. Other facts may change too. In `r2-test-c0026` a surname after a wedding becomes an address after moving. The lexical and class-distribution differences in [file 19](19_test_results.md#limits) help interpret the gain.

## Training exposure

The main designs share source pools and a search cap of eight settings. The 9,005 BANKING77 single questions lack three-dimensional annotations. The 1,514 in-scope items are treated as wanted in Joint. Their time and completion losses are masked. Other items supply negative topic examples.

| Component | Draws over 800 steps of 32 | Target |
| --- | --- | --- |
| Joint | 15,200 generated messages and 10,400 BANKING77 items | Polarity or absence, time and completion |
| Pipeline detector | 8,000 generated messages and 17,600 BANKING77 items | Topic presence |
| Pipeline tagger | 25,600 generated intent mentions | State conditional on the supplied topic |

These are draws with repetition. The two designs do different amounts of computation. We did not benchmark latency, throughput or deployment cost. The [generation costs](../../data/README.md) refer to creating the dataset.

## True intents and end-to-end prediction

The original pipeline prepares state estimates for every candidate that could pass any threshold. Supplying the correct topics also requests estimates for missed topics so that state accuracy can be measured separately. The detector still chooses the end-to-end topics from its own probabilities, threshold and three-topic cap.

The [regression test](../../tests/test_response_guards.py) varies the diagnostic input on the 53 development evaluation messages with simulated model scores at all 19 thresholds. It checks selection and decoding logic. With local weights, run `python -m scripts.check_pipeline models/repeats/trial-01/final` to compare decoded intents and states with and without diagnostic inputs. It checks all ten pipeline checkpoints on development data. Supply a single subdirectory to check just that checkpoint. The default is CPU. A difference triggers an error for review. Batching and numerical effects can also alter decisions near a threshold. This check requires the private models and never opens the scored test.

## What changed for future work

- `python -m scripts.run2_data publish` now exports the legacy local run into a fresh `exports/run2` directory and refuses to replace an existing export. It cannot overwrite the released data.
- Notebook 14 reads published data and writes development results under `models/repeats/<QS_TRAIN_ID>/development/`. Notebook 15 looks there when that ID is explicit. Otherwise it uses restored data or the public families. A different hard-example set triggers a fresh review of causes. The saved explanation of the 39 original cases stays historical.
- Notebook 19 checks the published settings and data identity independently of a development rerun. Its weights and manifest go to `models/repeats/<QS_TRAIN_ID>/final/`. Both notebooks default to `trial-01` and refuse an existing output directory. Use a new ID for a new attempt. Clear `QS_ARM` before starting. The saved notebook outputs describe the original execution.
- The prediction command checks model purpose before loading. A topic-only `att0` checkpoint cannot answer time and completion questions. For older attention checkpoints without purpose metadata, the command checks the archived weight fingerprint.
- The historical LLM parser remains available for reading notebooks 18 and 20. New evaluations should use `row_v2`, `Qwen.ask_rows` or `ask_haiku_rows` from [llm.py](../../scripts/qs/llm.py) with an explicit prompt schema. The new parser checks completion, JSON keys, field types, duplicate labels, valid states and at most three entries before dropping `other`. Raw Qwen output can be saved to a new private JSONL file with `log=`. A failed or truncated Haiku response blocks automatic reuse and retries. Inspect the private call log before deciding whether to pay again.
- The original Qwen raw replies are unavailable. The sensitivity analysis can detect the 9 zero-shot and 2 eight-example over-limit decoded replies across 219 inputs per prompt. It cannot reconstruct every parse failure. Invalid replies and over-limit replies are counted separately in the [appendix](../../results/supplementary/analysis.md#qwen-and-the-three-topic-limit).

For example, the following offline check accepts only a completed response in the short prompt schema.

```python
from scripts.qs.llm import row_v2

result = row_v2("example", '{"matters":[{"label":"change_pin","state":"ACTIVE"}]}',
                finish_reason="stop", prompt="states")
assert not result["invalid"]
```

## New synthetic data

This optional route spends money and is separate from replay and training. A new generation cannot recreate the original scored test.

1. In a separate working copy, choose a fresh `QS_GENERATION_ID`, for example `practice-01`. In notebook 01, the size preset controls the assignment count. The run ID names the output under `data/pipeline/generation-practice-01/`. The source cell downloads and verifies only the pinned BANKING77 training parquet if missing.
2. For an authorized paid experiment, keep `OPENROUTER_API_KEY` in a local environment or a private `.env` file. Enable `QS_ALLOW_PAID_API=1` only in the shell for the paid kernel. Keep the key, ledger and call caches private. A fresh working copy may not include prior spend. Check the account balance independently.
3. In notebook 02, keep `PART = "tenth"` and `APPROVED_BY = ""` for the first pass. Review the results. It selects every tenth training assignment. A stopped or entirely unsuccessful sample cannot authorize a full run.
4. Only after both authors approve the same sample, set `PART = "all"` and record `APPROVED_BY = "Shai and Liza"` locally. This is a manual record of consent. The code checks the matching plan, generation code and completed sample. Successful cached calls can be reused. Failed generation attempts may incur further costs. Remove the paid flag when finished.

## Outstanding evidence

The appendix reports observable omissions, false activations, next steps and dimension scores. It cannot restore directness metadata missing from the public records, raw regression outputs, complete private API traces or per-message latency. The original author sheets are required to recompute pre-discussion agreement. A new study should preserve private versions of those records and document the precedence of deferred reversals, test standalone closed states, balance language and labels, and evaluate on fresh unseen writing.
