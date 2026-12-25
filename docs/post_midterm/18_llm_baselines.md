# 18 · LLM baselines on development data

25 December 2026. Code: [notebook 18](../../notebooks/18_llm_baselines.ipynb), [scripts/qs/llm.py](../../scripts/qs/llm.py). Numbers: [llm_dev.json](../../results/run2/llm_dev.json).
Development data only; **the test was not opened**. Cost: $0.10 (project: $10.38 of $15).

**Claude Haiku 5.5 without any training scores higher than every system we trained.** Qwen2.5-1.5B is far below them.

| `dev_eval`, 29 standard messages and 12 pairs | Tuple F1 | Whole message | Changed matter right | Both messages of a pair right |
| --- | --- | --- | --- | --- |
| Haiku 5.5, zero-shot | 0.981 | 0.966 | 1.000 | 0.917 |
| Haiku 5.5, few-shot | 0.981 | 0.966 | 1.000 | 0.917 |
| `att`, CF | 0.931 | 0.862 | 0.817 | 0.633 |
| pipeline, CF | 0.896 | 0.793 | 0.900 | 0.683 |
| words x topic, CF | 0.752 | 0.586 | 0.417 | 0.333 |
| Qwen2.5-1.5B, few-shot | 0.400 | 0.310 | 0.167 | 0.083 |
| Qwen2.5-1.5B, zero-shot | 0.345 | 0.172 | 0.083 | 0.000 |

The set is small and no intervals were calculated, so this is a direction, not a result.

## Settings, chosen on `dev_tune` and now frozen

All four baselines use the short prompt with one line per state; Haiku reasons before it answers (effort medium). On `dev_tune` Haiku reaches 0.987 zero-shot and 0.993
few-shot. The long prompt with the rules of our guide was worse in all six comparisons. The grid had eight settings for Haiku and four for Qwen, fixed before the first run.

## How to read this

- **The data may favour an LLM.** Other LLMs wrote the messages, and another LLM rejected those it did not read as intended. So hard or ambiguous messages are missing. The human
  labels and the 24 human-written messages of the test are the first check of this.
- **The research questions do not change.** RQ1 compares two ways to build a small model on the same data, RQ2 two kinds of training data. Neither claims to beat a large LLM.
- **What we can no longer say** is that a trained model is needed to solve this task. A small model still runs locally: no message leaves the bank and there is no price per
  message. We have not measured speed.
- **Haiku is not independent of everything.** It neither wrote nor filtered the data, but a Claude assistant wrote our prompts and helped with the rules.
- This model takes no seed or temperature, so a second paid run can differ. The recorded answers are the result.
