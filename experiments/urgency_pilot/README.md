# Urgency-aware synthesis: proposed train-side pilot

**Status:** Concept only (2027-01-01). No pilot scenarios, generated messages, annotations, hidden key, training, or new scores are included here. The 12 matched pairs will be added separately after review. This is an extension of the [generation pilot](../generation_pilot/README.md), not a replacement for it.

## Question and scope

Can contextual urgency make synthetic banking messages sound more like genuine customer turns without making intent/state prediction less correct? Urgency is a **controlled generation variable**, not a new target label. In particular, an urgent tone is not evidence that the customer authorizes an operation, changes their request, or asks the bank to act now.

Keep these four concepts separate:

| Concept | Meaning |
| --- | --- |
| Customer-expressed urgency | The customer indicates pressure, anxiety, high stakes, or a need for prompt attention. This may change wording without changing intent or state. |
| Latest acceptable deadline | A stated boundary by which an answer or action would still be useful; it is not necessarily when the customer wants the bank to act. |
| Requested timing | When the customer actually requests the named action or answer; use the existing v2 annotation rules. |
| Operational priority | A bank's triage or service-level decision, outside the project's predicted labels. Do not infer it or equate it with the customer's wording. |

Do not add an urgency label, priority class, timing dimension, or other output to the v2 schema (12 topics × 3 fields = 36 outputs). Preserve all existing intent, timing, completion and polarity definitions as implemented. In ambiguous cases, preserve uncertainty for adjudication rather than assigning a state from an urgency indicator. No claim is made that this idea is new in the literature or that it will improve results.

## Stage 1: matched A/B feasibility review

Prepare 12 **new train-side situation skeletons** before generation. For each skeleton:

- A is the current generation control; B adds an urgency-related contextual instruction. Keep the core facts and intended tuple(s) identical. Match topic/state distribution, keyword opportunities and approximate message length across conditions. Do not change the underlying permission, amount, action, completion, requested timing or deadline in a way that forces a label change.
- Match model, generation budget, instructions unrelated to the manipulation, author/style mix, and repair policy; predefine any length tolerance and keyword matching check. Record deviations. Avoid systematic urgency phrases or artificial repetitions that turn the manipulation into a shortcut.
- Keep the scenario-to-tuple key private until the blind review is complete. Hide condition, expected tuple and counterpart order during semantic annotation; randomize presentation and order for the paired naturalness judgment. Score each message by its actual wording, not the skeleton.
- Independent human reviewers assess (i) semantic validity and exact intended tuple(s) without added or missing intents, and (ii) which of the matched messages sounds more natural. Record ties, uncertain cases, all mismatches, stereotyped cues, and whether the control was valid.

Predeclare these pilot gates on the 12 pairs:

1. At least **10/12** B messages semantically valid; B may have **at most one** fewer valid message than A.
2. B preferred for naturalness in **at least 8/12** pairs (ties are not B preferences).
3. Stop if a repeated urgency template or lexical shortcut dominates, or if urgency induces additional or lost intents or unsupported state changes. Inspect all cases; report invalid or contested examples rather than silently fixing them against the answer key.

All gates must pass before the larger stage. With 12 pairs, these are decision criteria, not a hypothesis test or evidence of generalization. If they fail, stop and document the failure mechanism; do not train or tune against those results.

## Stage 2: matched training, only after a successful feasibility review

If authorized separately after Stage 1, compare equal-size training sets that differ only in the controlled urgency manipulation. Use the same generator budget, model architecture, splits, frozen settings, evaluation thresholds and declared seeds. Retain the associations of variants with authors and scenario families, preserve original data, and prevent cross-arm leakage. Evaluate both conditions on a **fresh author- and scenario-disjoint human holdout** not used to design, review, select, tune or repair the synthetic examples. No existing frozen test, generation pilot, human_labels_40 task or main results are changed.

A practical success criterion is an increase of **at least +0.03 absolute tuple F1** relative to the matched control without harm to existing intent/state behavior (predeclare no-harm metrics and tolerances, including false positives, key states and subgroup coverage, before training; report seed variation and uncertainties). Report all outcomes, including non-improvement or regressions. Passing Stage 1 does not establish a training benefit.

## Reading and rationale pointers

These are starting points for thinking about contextual cues, timing, and data realism; their relationship to the proposed method should be checked before making literature claims.

- Course materials: [Sasha, presentation 1042, slide 12](https://drive.google.com/file/d/1kUw8QG0giF91DLwK9QJowgOkhgxRuRqN/view).
- [NLU++](https://aclanthology.org/2022.findings-naacl.154.pdf).
- [TimeDial](https://aclanthology.org/2021.acl-long.549/).
- [Benamara et al. (DOI)](https://doi.org/10.5210/dad.2024.101).
- [BlendX](https://aclanthology.org/2024.lrec-main.218/).

No generation, annotation, or training is authorized by this README; the experiment will remain conceptual until the separate pair materials and protocol are reviewed.
