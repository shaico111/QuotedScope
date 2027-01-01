# Experiment lock: IN FORCE since 29 December 2026

Written on 25 December 2026 by the assistant from the approved plan ([file 04](../../docs/post_midterm/04_models_and_experiments.md)).
The test answers were fixed on 29 December. Shai confirmed the same day that he and Liza both approve the whole text. It was committed before any system was run on the test; nothing below changes after that commit.

## Data

| Part | Content | Fingerprint |
| --- | --- | --- |
| Training, run2 | 286 base messages; arm S adds 173 rewordings, arm CF 173 edits of the same families; 9,005 BANKING77 questions in both | data id `b8a2b6adef` (notebook 14) |
| `dev_tune` | 40 messages: settings and thresholds, nothing else | in the same id |
| Test messages | 101 standard, 48 pairs | [test_manifest.json](test_manifest.json) |
| Test answers | 101 standard, 47 valid pairs, 24 written by people; labelled by hand, 3 messages decided together | [test_answers_manifest.json](test_answers_manifest.json), answers `1c61d2b7de3e` |

## Systems on the test

| System | Settings (chosen on `dev_tune`) | Arms | Seeds |
| --- | --- | --- | --- |
| `pipeline` | detector: share 0.3, lr 3e-5 · tagger: 800 steps, lr 5e-5 | S, CF | 13, 21, 42, 87, 100 |
| `att` (main joint model) | λ 0.5, share 0.6, lr 5e-5 | S, CF | the same five |
| `reg` (numbers from −1 to +1) | λ 0.5, share 0.6, lr 5e-5 | S, CF | the same five |
| `att` with λ = 0 (E3) | otherwise as `att`; topics only | S, CF | the same five |
| `words`, `words x topic` | C 10 / 10; C 3 / 10 | S, CF | no random part |
| LLM baselines, zero-shot and few-shot | Claude Haiku 5.5 (effort medium) and Qwen2.5-1.5B (greedy); prompt `states`, 8 training examples; prompts and examples `91f58138ec60` ([llm_dev.json](llm_dev.json)) | none | one run |

All trained systems: `distilbert-base-uncased`, 800 steps, batch 32, last checkpoint, 1e-3 for new layers. The threshold comes from `dev_tune`.
`cls` stays on development data (E4).

## Primary comparisons

1. **RQ1:** `att` minus `pipeline`, mean of both arms, tuple micro-F1 on the **standard messages**, end to end.
2. **RQ2:** CF minus S, mean of `att` and `pipeline`, share of **pairs with both messages completely right**, end to end.

95% intervals from a paired bootstrap over messages or pairs (10,000 resamples, seed 13); the seeds are averaged inside each message first. An interval with 0 is
reported as inconclusive. Everything else is secondary or descriptive: changed matter right, true topics given, the six action intents alone, by state, by k, `reg`, E3.

## Rules

- One notebook run scores everything once. Predictions are saved. Anything done afterwards is marked post-hoc.
- Labels do not change after a model result has been seen.
- A matter that people label `other` is not scored, and its message stays. If a system gives it one of the 12 names, that is a false positive.
- A pair counts only if, by the final answers, the changed matter has two different states and every other scored matter and state is the same. Notebook 17 counts the
  reason for every pair that is left out (`pairs_not_valid` in the manifest).
- Human-written messages are reported separately and enter neither primary comparison.
- Agreement is reported as it was before the discussion.

## Status of the open points

| Point | Status |
| --- | --- |
| 1. `other` is not scored | **settled**: proposed by Liza, approved by Shai on 25 December |
| 2. Which pairs count | **settled**: proposed by Liza, approved by Shai on 25 December |
| 3. The API model | **settled**: Shai chose Claude Haiku 5.5 on 25 December, next to the local Qwen |

Haiku on the test: 2 x 221 calls (197 test messages and 24 written by us), about $0.10 at the measured token counts. $10.38 is spent; the code stops at $14.25.
The LLM baselines are descriptive and enter neither primary comparison. On development data Haiku scored above all trained systems
([file 18](../../docs/post_midterm/18_llm_baselines.md)); that was known before the test.
