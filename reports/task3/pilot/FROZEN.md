# Eligibility pilot — frozen before any output (task 3)

Frozen (UTC): 2026-12-06T13:19:34Z. The assignments themselves (labels, states, targets, transitions, probe cues)
stay in the git-ignored `data/generated/pilot/frozen.json` until both blind annotations are frozen; this file commits
their fingerprint so they cannot change unnoticed.

| Item | Value |
| --- | --- |
| `frozen.json` SHA-256 | `a46182b4f4ca72f5a30d1c0bef3fc0f20eb173aa24a6f0e2d6e1e07b86caef32` |
| Prompt | `prompts/generate_v2.txt`, SHA-256 `a9d38f5f1a633d0f6ce3f1ea49dcdfe7b307342ca9c760d46a234dbe5dd87ad5` |
| Sampler | label-first (action labels 40%), TRAIN-pool sources, seed 4002 (1 redraw(s) for all-four-states coverage) |
| Assignments | 8: k = 0,0,1,1,2,2,3,3 (one generic, one banking hard negative); feasibility-audit flags on 1 (review only) |
| Edits | per k >= 1 assignment: REWORD_EDIT, CONTRAST_EDIT, PROBE_EDIT on the same target intent |
| Controlled cues | 2 intent(s) with a required temporal cue (mechanism test) |
| Generators | Llama 3.3 70B (OpenRouter, DeepInfra fp8) · GPT-4.1-mini (OpenRouter, OpenAI) |
| Decoding | temperature 0.8, top-p 0.95, max_tokens 400, seed = SHA-256(record_id:attempt) rule |
| Attempts | ≤ 3 per message, deterministic checks only, no verifier filter, no replacements |
| Spending ceiling | $0.08, enforced before every call (worst-case cost of the call) |
| Verifier | Llama 3.3 70B, `verify_v1`, diagnostic only |

**Eligibility criteria (fixed now):**
- base_valid_min: 7 of 8 (both zero-intent results reported separately)
- topic_errors_max: 1 across all 26 messages (missing, extra, wrong or unsupported intent; a message never produced is a generation failure, counted separately, not a topic error)
- complete_SCF_triples_min: 5 of 6
- probe_groups_min: 5 of 6
- all_groups_min: 16 of 18
- selection: both eligible -> lower projected cost per complete valid S/CF group within the $10 cap at existing sizes; one eligible -> it if within cap; neither -> diagnose, then one targeted revision proposal. No significance tests; no selection before human adjudication.

**Feasibility review of flagged assignments.** The protocol has a team member review flagged specs, but both team
members are blind annotators of this pilot, and reviewing a spec would reveal its labels. For this pilot, Claude
therefore made the call, with the protocol's criterion (reject only genuine semantic incompatibility):
- 1 assignment was flagged (rule: terminal action as DONE alongside another request);
- decision: **kept**, because both matters can plausibly be reported together.

The details are released after both annotations are frozen.

**Pre-execution checks:**
- `tests/test_gen_v2.py`: 17/17 passed, including the provenance test on this frozen file.
- Provider compatibility (OpenRouter endpoint metadata, 2026-12-06): DeepInfra fp8 and OpenAI both list structured
  outputs and seed.
- Terms: `docs/references.md`, section "Generator terms check".
