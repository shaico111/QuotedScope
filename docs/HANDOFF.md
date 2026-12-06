# QuotedScope handoff

**Status on 6 December 2026:** The current annotation pilot is closed. No tested generator qualified for production. The 12-topic minimum viable experiment is a proposal awaiting team and instructor approval. Work can resume from the existing clean BANKING77 baseline and the audited source partitions. [Full MVE assessment](../reports/task3/minimum_viable_experiment.md)

## What the project tests

QuotedScope detects zero to three banking intents per message and assigns each intent one of four states: NOW, LATER, DONE, or DECLINED. The causal comparison holds Model A’s detector fixed. It tests whether the Model B state tagger trained on matched counterfactual examples outperforms the standard-training tagger on held-out contrasts, probes, and end-to-end intent/state tuples. The clean single-intent baseline is a separate reference point. [Research plan](../MIDTERM_PLAN.md) · [Baseline measurements](../results/interim/single_intent.json)

## Decision for Shai and Liza

| Topic | Recommended decision |
| --- | --- |
| Scope | 12 BANKING77 topics, all four states, six reciprocal transitions and three paired training seeds |
| Training | 180 matched skeletons, 360 texts and 720 intent instances per S/CF arm. Train the common detector on 384 eligible single-intent sources, the 360 S texts, and 40 zero-intent controls. |
| Development and test | 36 dev-tuning texts and 72 dev-reporting texts. Final generated test of 72 standards, 60 contrast pairs and 24 probes. Keep a separate, independently student-authored 24-message test. |
| Construction | One versioned, source-anchored deterministic recipe, with one eligible source anchor per intent and separate wording families for training and evaluation |
| Qualification | Apply the existing 26-slot eligibility thresholds to the approved recipe before scaling. Retain independent human validation, per-arm group audits, and zero-control checks. |
| Planning allowance | About $9.19 of API credit remains. Indicative verifier spend for the proposed corpus is $0.09–$0.19, with qualification and extra checks budgeted separately. Review and writing are estimated at 33–36 person-hours at the planned pace, or 72–75 at the partial timing rates, before qualification and extra audits. |

**Ask Sasha after the team agrees:** Can the project deliver this narrower three-seed S/CF experiment, including the 24-message independent human test, using a fixed one-anchor construction pipeline qualified under the original thresholds? Ask for agreement on the restricted conclusions and shared-base audit handling. The public course guides support controlled synthetic data and independent validation. The earlier bot review addressed a prior pilot method. This revised scope needs an explicit instructor decision. [Approval rationale and exact wording](../reports/task3/minimum_viable_experiment.md#5-exact-decision-to-take-to-sasha)

## Evidence and boundaries

- **Reusable now:** BANKING77 source partitions and leakage audit, the clean 77-way baseline, the cue reserve, and the existing validation and scoring code. There are zero formally approved synthetic training or evaluation records and zero accepted matched groups ready to use. [Partition report](../reports/task2_partition.md) · [Inventory and coverage](../reports/task3/minimum_viable_experiment.md#2-inventory-and-coverage-audit)
- **Why production is paused:** The single stronger candidate reached at most 3/6 valid probes and 14/18 valid groups after preflight. The frozen minimums are 5/6 and 16/18. Keep that negative eligibility outcome and the earlier curated outcomes separate. Both reviewer packages in `outputs/` are historical. [Closeout](../reports/task3/stronger_candidate_closeout.md) · [Stopped pilot notice](../outputs/quoted_scope_pilot_final/STOPPED.md)
- **Hardware:** CUDA was available on the RTX 4080. Hugging Face access to the pinned local checkpoint returned HTTP 401. The local fallback’s throughput, memory under model load and acceptance are unmeasured. [Local fallback status](../reports/task3/local_fallback.md) · [Budget and size estimates](sizes.md)
- **Private provenance:** The full API ledger, raw attempts, QA notes, annotation keys and draft specs remain in the project checkout. The checked-in reports carry the aggregate evidence. Before any approved paid work from another checkout, reconcile its budget ledger with the current local ledger. Share only the approved message-only packages and keep the student-authored test isolated from the generator. [Frozen eligibility rules](../reports/task3/pilot/FROZEN.md)

## Sequence after approval

1. Record the approved scope, protocol and reporting claim. Confirm who can perform the independent reviews and when they fit the schedule.
2. Allocate eligible source clusters and verify the per-topic, state, cardinality, transition and cue quotas. Freeze the private specification before drafting any text.
3. Implement one fixed construction recipe and run its prospective qualification. Stop and document any shortfall if it fails the original thresholds.
4. Construct and validate whole matched groups and independent evaluation sets. Freeze corpus hashes, reviewer decisions, seeds, baselines and budgets before fitting or scoring.
5. Train S and CF with matching conditions. Score the held-out results once. Report paired intervals, failure counts, seed variability and the limits of the narrower topic coverage.
