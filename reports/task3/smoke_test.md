# Task 3 — OpenRouter Smoke Test

Run on 2026-12-05 with `scripts/task3_smoke_test.py` (raw results: [smoke_test_raw.json](smoke_test_raw.json); endpoint metadata: [openrouter_endpoints_2026-12-05.json](openrouter_endpoints_2026-12-05.json); every call is also in `data/api_ledger.jsonl`).

## Checks (plan §3.3)

| # | Check | Result |
| --- | --- | --- |
| 1 | Endpoint metadata: `meta-llama/llama-3.1-8b-instruct` on `coreweave/bf16`, quantization `bf16`, `seed`, `response_format` and `structured_outputs` supported | ✅ (CoreWeave is the only listed endpoint with bf16 + seed) |
| 2 | 20 requests, different seeds: served by the pinned provider | ✅ 20/20 CoreWeave |
| 2 | Valid JSON matching the strict schema | ✅ 20/20 |
| 2 | Not truncated (`finish_reason` ≠ `length`) | ✅ 20/20 |
| 2 | Returned (label, state) pairs match the request | ✅ 20/20 |
| 2 | Evidence spans are exact substrings of the message | ⚠️ 18/20 — a generator error caught by the automatic check (such records are rejected) |
| 3 | Repeatability: same request, same seed, 3 times | ✅ 3/3 identical (measured, not assumed; OpenRouter does not guarantee it) |
| 4 | Cost per call (121 input / 121 output tokens on average) | $0.000053 |
| + | `provider.data_collection = "deny"` | ✅ served by CoreWeave → now set on every request |

Smoke-test spend: **$0.0013** (24 calls).

## Cost forecast (whole project, base sizes incl. the optional pilot: 7,050 accepted messages)

Assumes ≈ 900 input and 300 output tokens per call for the real prompt (larger than this smoke prompt) at $0.22 per million tokens.

| Acceptance rate | Forecast |
| --- | --- |
| 90% | $2.07 |
| 70% | $2.66 |
| 50% | $3.72 |
| 30% | $6.20 |

All scenarios fit the $10 cap. The measured acceptance rate from the timing batch replaces these assumptions in the final backend and size decision (`docs/sizes.md`).

## Status of the backend decision

- API checks (1)–(2) pass and the forecast fits the cap → OpenRouter is **eligible**.
- Still needed before the joint decision: the timing batch (acceptance rate, annotation time) and the local-fallback benchmark (plan §3.3 check 5).
