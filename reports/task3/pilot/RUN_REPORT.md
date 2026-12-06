# Eligibility pilot — run report (deterministic stage; human validation pending)

> **Recovery applied (2026-12-06).** The two defects described below were corrected, every stored attempt was replayed
> offline, and only the genuinely missing units were generated. See **Corrected results** at the end. The sections up
> to there are the ORIGINAL run, kept unchanged except for the arithmetic correction (70B attempted 23 distinct units,
> not 24).

Run 2026-12-06 with `scripts/pilot_eligibility.py run` (frozen config: [FROZEN.md](FROZEN.md)). No labels appear here;
the assignments stay local until both blind annotations are frozen.

## Spend (enforced ceiling $0.08)

| | Llama 3.3 70B | GPT-4.1-mini | Total |
| --- | --- | --- | --- |
| Generation (all attempts, incl. rejected) | $0.00311 | $0.01847 | $0.02158 |
| Verifier diagnostics | $0.00212 | $0.00228 | $0.00440 |
| **Pilot total** | | | **$0.02598** (ceiling never approached) |

## Units, calls and deterministic results

| Mode | Planned units (each) | 70B: attempted / produced / calls | GPT: attempted / produced / calls |
| --- | --- | --- | --- |
| GENERATE (k ≥ 1) | 6 | 6 / 5 / 10 | 6 / 6 / 9 |
| GENERATE_ZERO_GENERIC | 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| GENERATE_ZERO_HARD | 1 | 1 / 1 / 1 | 1 / 1 / 1 |
| REWORD_EDIT | 6 | 5 / 5 / 5 | 6 / 6 / 6 |
| CONTRAST_EDIT | 6 | 5 / 5 / 7 | 6 / 6 / 6 |
| PROBE_EDIT | 6 | 5 / 5 / 5 | 6 / 5 / 8 |
| **Total** | **26** | **23 / 22 / 29** (corrected; first version said 24) | **26 / 25 / 31** |
| Share of calls passing every deterministic check | | 76% | 81% |

Rejection reasons per call:
- **70B:** controlled cue not inside the intent's evidence span 4, implicit-NOW timing 1, near-duplicate 2.
- **GPT-4.1-mini:** implicit-NOW timing 2, softened refusal 1, near-duplicate 3.

**Failures, recorded under their assignment IDs:**
- **70B pa-01, base (GENERATE):** 3 attempts, all rejected by `controlled_cue_present`. Its REWORD, CONTRAST and
  PROBE units were not attempted, per the protocol.
- **GPT-4.1-mini pa-05, PROBE_EDIT:** 3 attempts, all rejected by `not_duplicate`.

## Two pipeline defects (Claude's errors), found in the run logs

1. **Duplicate scope.** The duplicate check exempted a matched group's *base* message but not its *sibling edits*.
   An edit was therefore compared with the REWORD/CONTRAST/PROBE versions of the same base, which are similar by
   design. Plan §3.3 exempts intended similarity inside a matched group.
   - **Effect:** GPT-4.1-mini pa-05 PROBE failed three times (Jaccard 0.89 with its own contrast edit), and two 70B
     pa-05 CONTRAST attempts were rejected (0.85 and 0.83 with its own reword). 70B passed on the third attempt.
   - The regression test `test_duplicates_are_per_generator` checked the generator scope but not the group scope.
2. **Controlled-cue check vs prompt.** The prompt asks for "the shortest exact part" as the evidence span, while the
   check requires the controlled cue to lie *inside* that span.
   - **Effect:** in all three attempts 70B used the required cue naturally in the sentence about the matter
     ("…I noticed it last week and I'd like to know…"), but gave a short span without it. Its pa-01 base therefore
     failed, and three edit units were never attempted.

**Effect on eligibility if left uncorrected:** 70B would lose 3 of 18 groups and 1 of 6 S/CF triples to defect 2
alone. GPT-4.1-mini would lose 1 probe group to defect 1. Neither loss says anything about generator capability.

**Proposed correction (not applied; needs the team's approval because outputs have been seen):**
1. **Duplicate check:** exempt every member of the same matched group (base and all its edits).
2. **Controlled cue:** require it **in the sentence that contains the intent's evidence span**, instead of inside the
   span itself. The prompt is unchanged, so the frozen prompt hash still holds.
3. **Re-run only the affected units, under the same frozen assignments, seeds rule and ceiling:**
   - 70B pa-01 base plus its 3 edits;
   - GPT-4.1-mini pa-05 PROBE.

   That is 5 units, estimated at ≤ $0.006, with both attempt histories kept and reported.
4. Add regression tests for both defects.

The alternative is to keep the failures as they are and report them as pipeline-caused. Under the eligibility rule
that would penalise 70B for a check defect.

## Not yet established

Semantic validity, topic errors, and S/CF/probe group validity are decided by the blind human annotation and
adjudication (plan §3.4). Verifier diagnostics are stored locally and are analysed only after adjudication.


---

## Corrected results (after the approved recovery)

**What changed in the pipeline.** Both defect fixes are in `scripts/qs/gen_v2.py`, with 5 new regression tests in
`tests/test_gen_v2.py` (22/22 pass):
1. **Duplicate check:** every member of a matched group (the base and all its edits) is exempt from its siblings.
   Unrelated groups are still checked.
2. **Controlled cue:** it must be in the **sentence** that contains its intent's evidence span.
3. **Probe cue (reviewed as the team asked):** the same minimal-span problem applied, so it is now also checked at
   sentence level, and it must still be absent from the original. This is a textual proxy only. When intents share a
   sentence, attachment is decided by human pair validation; a regression test documents this limit.

The prompt and its fingerprint, the frozen assignments, targets, transitions, cue options, seed policy, generator
configurations and eligibility thresholds are unchanged.

**Offline replay (no API calls).** `scripts/pilot_recovery.py replay` re-applied the corrected checks to all
60 stored attempts of both generators:
- original attempt order was kept, the first valid attempt per unit was selected, and the duplicate history was
  rebuilt per generator;
- an edit was usable only if it was generated from the exact base message selected by the replay;
- original files are untouched: the replay log is `replay.json` and the records are `records_replay.jsonl`, both
  local.

| Unit | Original | After replay | Cause |
| --- | --- | --- | --- |
| 70B pa-01 base | failed (3 × controlled cue) | accepted, attempt 1 | defect 2 |
| 70B pa-03 base | accepted, attempt 2 (attempt 1 rejected: controlled cue) | **accepted, attempt 1** | defect 2 (affected a unit that eventually succeeded) |
| 70B pa-03 reword / contrast / probe | accepted (generated from the attempt-2 base) | **unusable**: generated from a different base version | consequence of the line above |
| 70B pa-05 contrast | accepted, attempt 3 (attempts 1–2: duplicate of its own reword) | accepted, attempt 1 | defect 1 |
| GPT-4.1-mini pa-05 probe | failed (3 × duplicate of its own contrast) | accepted, attempt 1 | defect 1 |
| All other units | — | unchanged | — |

After replay: 70B 20 of 26 units available, GPT-4.1-mini 26 of 26.

**Recovery generation (paid).** The only units that could not be recovered from stored outputs were the 6 edits of
the two 70B bases recovered by the replay: pa-01 ×3 (never attempted) and pa-03 ×3 (to be regenerated from the
selected base). They ran under the frozen assignment, the same seed policy, the normal budget of 3 attempts and no
extra attempts. Result: **6 of 6 produced in 7 calls** (one contrast attempt was rejected for a genuine label
mismatch), costing $0.00058. GPT-4.1-mini needed no recovery calls.

**Corrected deterministic results.**

| | Llama 3.3 70B | GPT-4.1-mini |
| --- | --- | --- |
| Final messages / planned units | **26 / 26** | **26 / 26** |
| From original attempts / from recovery generation | 20 / 6 | 26 / 0 |
| Calls up to and including each selected attempt | 28 | 29 |
| Units still missing or deterministically invalid | 0 | 0 |
| Matched-group integrity (each edit built from its selected base) | verified | verified |

**Cumulative actual cost (ledger, all pilot-related calls).**

| Component | Cost |
| --- | --- |
| Original run (generation + verifier) | $0.02598 |
| Recovery generation, 7 calls | $0.00058 |
| Verifier diagnostics for the 10 new or changed records | $0.00093 |
| **Cumulative pilot total, against the single $0.08 ceiling** | **$0.02749** (124 calls) |

**How the spending protection works, and what it does not guarantee.**
- **Pre-call check:** before every call, the script adds the cumulative pilot spend (starting from the original
  run's $0.02598) to an *estimated* worst case for that call:
  - prompt characters ÷ 3 as the token count (usually above the true count for English, but not guaranteed);
  - plus `max_tokens` × the completion price.
- **Stop rule:** if the sum would exceed $0.08, the script stops. The actual costs are taken from each response.
- **Internal retries:** the HTTP client retries the same request after temporary errors (408, 429, 5xx). OpenRouter
  bills completed generations, so failed tries are normally free, but the script cannot verify this itself.
- **Hard backstop:** the credit limit on the dedicated OpenRouter key.

**Status.**
- Deterministic acceptance does not establish semantic validity.
- Both blind annotation sheets (52 messages each, different orders, no generator, mode, assignment or pair
  information) are in this folder.
- No generator is selected before both annotations are frozen and adjudicated.
