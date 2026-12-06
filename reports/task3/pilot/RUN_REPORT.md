# Eligibility pilot — run report (deterministic stage; human validation pending)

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
| **Total** | **26** | **24 / 22 / 29** | **26 / 25 / 31** |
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
