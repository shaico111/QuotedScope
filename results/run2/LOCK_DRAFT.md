# Experiment lock: DRAFT, not in force

Written on 25 December 2026 by the assistant from the approved plan ([file 04](../../docs/post_midterm/04_models_and_experiments.md)).
It takes effect when Shai and Liza approve it, the open points are filled in and it is committed as `LOCK.md`. **No system may be scored on the test before that.**

## Data

| Part | Content | Fingerprint |
| --- | --- | --- |
| Training, run2 | 286 base messages; arm S adds 173 rewordings, arm CF 173 edits of the same families; 9,005 BANKING77 questions in both | data id `b8a2b6adef` (notebook 14) |
| `dev_tune` | 40 messages: settings and thresholds, nothing else | in the same id |
| Test messages | 101 standard, 48 pairs | [test_manifest.json](test_manifest.json) |
| Test answers | after the manual labelling | `test_answers_manifest.json`, **open** |

## Systems on the test

| System | Settings (chosen on `dev_tune`) | Arms | Seeds |
| --- | --- | --- | --- |
| `pipeline` | detector: share 0.3, lr 3e-5 · tagger: 800 steps, lr 5e-5 | S, CF | 13, 21, 42, 87, 100 |
| `att` (main joint model) | λ 0.5, share 0.6, lr 5e-5 | S, CF | the same five |
| `reg` (numbers from −1 to +1) | λ 0.5, share 0.6, lr 5e-5 | S, CF | the same five |
| `att` with λ = 0 (E3) | otherwise as `att`; topics only | S, CF | the same five |
| `words`, `words x topic` | C 10 / 10; C 3 / 10 | S, CF | no random part |
| LLM baselines | **open**: models, prompts, price; prompts are written on `dev_tune` only | none | one run |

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
- Human-written messages are reported separately and enter neither primary comparison.
- Agreement is reported as it was before the discussion.

## Open points for Shai and Liza

1. A matter that people label `other` is not scored, and its message stays. Agreed?
2. A pair counts only if, by the final answers, the changed matter has two different states and everything else is the same. Agreed?
3. Which LLM for the baseline? It must not be the writer or the reader of the data (GPT-5.4 Mini, Gemini 3 Flash).
