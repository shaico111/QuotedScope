# Dataset sizes and budget decision

**Planning only. Production is paused and sizes are unfrozen.** The sole stronger candidate failed the original
eligibility gate. The local benchmark is blocked by gated checkpoint access, and a completed timing study is still
unavailable. This document compares the sizes already allowed in the plan before any evaluation scoring.

## Generation budget

The existing projection is candidate generation spend divided by 26 pilot slots, multiplied by production units,
and divided by `max(valid triple rate, 0.5)`. The matched arms count three generation calls per skeleton because both
arms reuse the same original. The 6,580-unit planning total includes dev tuning (60), dev evaluation (170), main
pilot (1,000), matched arms (4,500), Model A zero controls (300), and generated test (550). The optional Task 7 pilot
is excluded from this total. Costs include generation retries from the usable candidate run. Verification, future
QA and the optional pilot would add spend. The ledger had $9.19 remaining under the $10 cap after the candidate QA.

| Allowed scale option | Generation units | Optimistic 6/6 triples | Upper-bound 5/6 triples |
| --- | ---: | ---: | ---: |
| Base | 6,580 | $10.44 | $12.53 |
| Contingency dev and generated test | 6,320 | $10.03 | $12.04 |
| Base evaluation, 500-message main pilot | 6,080 | $9.65 | $11.58 |
| Contingency evaluation, 500-message main pilot | 5,820 | $9.24 | $11.08 |

At the candidate’s best conceivable triple rate, the remaining credit covers about 5,789 generation units before
verifier costs. At 5/6 it covers about 4,824. Even the last listed option would exceed the available credit on
this projection. The candidate’s independent probe and group-validity failures also make it ineligible at any size.

The allowed contingency dev evaluation is 70 standard messages, 15 contrast pairs and 10 probes, or 110 generated
messages. Its generated test is 200 standard messages, 60 contrast pairs and 30 probes, or 350 generated messages.
Both reuse probe originals from the standard sets and preserve partitions and planned subgroup proportions. Model A
and B, both matched training arms, and the 40-message student-authored test remain in scope. Exact quota counts
would be recorded only after a backend, size and workload decision.

## Annotation workload

The unfinished early timing batch recorded 8 completed timed ratings by Shai (mean 8.62 minutes) and 10 by Liza
(mean 1.00 minute). These are small, non-final samples. The sensitivity column uses those means for double review
and their midpoint for single review, assuming single-review work is split evenly. The plan’s interim 1.5 hours
for validation and the final 11 hours for pair adjudication and the student-authored test are included. The first
column uses the planned 2 minutes per reviewer per message.

| Phase and scope | Planned-rate hours | Partial-timing sensitivity | Budget |
| --- | ---: | ---: | ---: |
| Interim base with optional Task 7 | 22.2 | 51.2 | 24 |
| Interim base without optional Task 7 | 18.2 | 41.6 | 24 |
| Interim contingency without optional Task 7 | 14.2 | 32.0 | 24 |
| Final base | 56.7 | 120.9 | 60 |
| Final contingency | 43.3 | 88.8 | 60 |

The final contingency would require a balanced review mean of about 3.03 minutes to fit the 60-hour budget with
the fixed 11 hours. The corresponding interim contingency ceiling is about 3.55 minutes. This identifies what
must be measured before a size freeze and supports deferring the optional Task 7 comparison. No existing
acceptance threshold, source partition, or minimum review requirement has been changed.
