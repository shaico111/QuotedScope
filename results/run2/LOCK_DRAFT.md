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
| LLM baselines, zero-shot and few-shot | Qwen2.5-1.5B on our computer, and one Claude Haiku model (**open**, below); prompts are written on `dev_tune` only, few-shot examples come from training | none | one run |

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
| 1. `other` is not scored | proposed by Liza on 25 December, written above; **waits for Shai** |
| 2. Which pairs count | proposed by Liza on 25 December, written above; **waits for Shai** |
| 3. The API model | Liza proposes Claude Haiku 4.5 next to the local Qwen; **version and spending are open** |

### Cost of the API model

Prices per million tokens, checked on OpenRouter on 25 December 2026: Haiku 4.5 $1 in / $5 out, Haiku 5.5 $0.10 in / $0.50 out.

| Part | Calls | Tokens per call, in / out | Haiku 4.5 | Haiku 5.5 |
| --- | --- | --- | --- | --- |
| Test, zero-shot | 221 | 2,000 / 200 | $0.66 | $0.07 |
| Test, few-shot (8 examples) | 221 | 3,500 / 200 | $0.99 | $0.10 |
| Prompt writing on `dev_tune`, 5 versions x 40, all counted as few-shot | 200 | 3,500 / 200 | $0.90 | $0.09 |
| **Total, without reasoning** | 642 | | **$2.56** | **$0.26** |
| Extra if the model reasons first (about 1,000 more tokens out) | | | $3.21 | $0.32 |

- 221 = 197 test messages + 24 written by us. The token numbers are assumptions with a margin: the reader's prompt, which holds the same rules, took 1,485 tokens on
  Gemini, and Claude counts tokens differently. The first `dev_tune` calls will show the real number.
- $10.28 is spent and the code stops at $14.25, so $3.97 is left. Haiku 4.5 fits without reasoning, not with it. Haiku 5.5 fits either way. The plan's $0.30 was too low for 4.5.
- **Recommendation: Haiku 5.5.** It is the newer generation, costs a tenth, and leaves money for a repeat. Neither version has been tried on our task.
- Haiku neither wrote nor filtered the data. It is not independent of everything: a Claude assistant wrote our prompts and helped with the rules, and read the test messages
  (it removed three pairs, without seeing labels). The report should say so.
