# Step 1–3 verification and decisions

This record complements the [run history](METHOD_AND_RUNS.md), [source audit](SOURCE_AUDIT.md), [version comparison](VERSION_COMPARISON.md), and [manual trial record](PRE_SCREEN_MANUAL_TRIALS.md). It separates work on the independent implementations, evidence taken from the midterm snapshot, and uncompleted integration.

## Step 1 — define the task and fix the contract

- Define the task as one English customer turn with zero to three distinct BANKING77 topics and one of four states per present topic. The proposed downstream design keeps Model A for topic detection and Model B for state tagging given a topic. Report topic detection, state tagging with supplied gold topics, and end-to-end topic–state tuples separately. Report cardinality and zero-topic cases, state support, missing or invalid predictions, and the number of evaluable edit relations. Standard-set originals retain standard membership even when linked to robustness examples.
- Keep two distinct research questions. RQ1 concerns the two-stage system's performance and its error patterns. RQ2 asks whether state-changing counterfactual augmentation helps on contrast pairs and misleading-cue probes relative to matched state-preserving augmentation. Match family, generator, edit freedom, quality selection and data size or report the differences. Step 1 did not train either model or test these hypotheses.
- Resolve boundary cases in the shared annotation and generation rules. Current information about a future event is NOW. An explicit deferral of assistance can override the unresolved-problem default. A bank-declined payment is not a customer refusal. A real out-of-taxonomy matter is excluded rather than counted as a zero-topic control. See [the annotation protocol](protocol/ANNOTATION.md).
- Review all 77 topics for generation eligibility. The original local draft enabled 15 refusals without explaining omissions from Shai's 22 action candidates. Revision 0.2 enabled 20 conditionally and deferred `card_about_to_expire` and `get_physical_card` because expiry/renewal and PIN/ordering boundaries remain ambiguous. An allowed case still requires a specific action and a plausible offer, plan or request that the customer rejects. [Pinned refusal configuration](../../../configs/refusable_actions.yaml)
- Revision 0.2 added an explicit infeasible-response path, communicated the hard word cap, guarded reserved test cues, bound the taxonomy and cue pool in request hashes, and gave CONTRAST an explicit new-state meaning. Local evidence can overlap when the supporting text is shared. The pinned upstream span check requires non-overlap. The unapproved twelve-case draft was withdrawn and never sent to a generator.

The earlier low-urgency cue, 220-token completion cap, and verifier treatment of state predictions were historical issues. At the pinned midterm head, the low-urgency example was commented out, the upstream cap had already risen to 400 tokens with truncation rejection, and predicted states were review flags. These were upstream changes. The local 120-word message maximum is separate from a provider completion budget. The local design removed the hard minimum and generic phrase bans. [Upstream generation settings](../../../configs/generation.yaml) · [Verifier](../../../prompts/verify_v1.txt)

The isolated command `python3 -B -m unittest discover -s tests` passed **37 tests** on the latest verification. These exercise fixture contracts such as state hierarchy, source and family declarations, missing or stale relation metadata, blind-form separation, request hashes, and empty metric denominators. They do not measure semantic validity or human agreement.

## Step 2 — audit the data and harden the handoff

Keep the inherited source partition because the independent replay reproduced the reported duplicate pairs, train/development assignment, and test-family assignment on the pinned BANKING77 revision. Keep the documented limits of the inherited test-label-aware filter and separate the optional, eligible evaluation-source holds from the official benchmark. See the [pool counts and source policy](SOURCE_AUDIT.md).

The revision 0.2 review reproduced and fixed four local robustness defects:

1. A failed or stale verification could still yield a success report. Report writing now requires a passing result with matching input, implementation and output hashes.
2. A source label could change while its text hash still matched. Reference retrieval now binds the label, label ID, pool, official split and index, dataset revision, and the exact content.
3. An eligible test row could lack a family assignment. The validator now requires one allowed family and independently recomputes family totals and per-label counts.
4. The string `False` could be interpreted as truthy after reading a CSV. Selection now requires actual boolean eligibility, using a typed registry loader.

These failures were demonstrated on fixtures. The previous pinned run's partition and sampled source results reproduced. Historical verification reran the audit twice from the same snapshot with matching stable hashes. A fresh run of `python3.13 -B -m unittest discover -s tests` passed **21 tests**. No official-test utterance was used as a generation demonstration or anchor.

## Step 3 — verify the bridge and preserve open integration work

The offline bridge bound 24 files, checked all 77 topic labels and the state hierarchy, authenticated 154 train plus 154 dev-tuning handoff packets, and carried forward ten upstream reserved cues. It did not establish new lexical-absence evidence for those cues. Its export and review fixtures checked exact base lineage, invalid or stale relation rejection, and adjudication bound to the original independent judgment hashes. A fresh run of `python3 -B -m unittest discover -s . -p test_compatibility.py` passed **19 fixture tests**. This is a software verification result.

Two separate integration checks were replayed on the pinned midterm implementation:

| Check | Observed result | Required before production |
| --- | --- | --- |
| One real structured response from GPT-5.4 Mini (Q08) | The raw four-field local response was rejected by the pinned parser. Projecting the same response to `message` and `intents` passed the parser and the upstream non-overlapping span check on that item. | Use an explicit conversion step and test the full production runner. One response does not establish endpoint or runner equivalence. [Pinned parser](../../../scripts/qs/gen_v2.py) |
| Contrast and probe relations in the default export path | A minimal offline fixture through the pinned converter mapped the original endpoints to `standard`, the edits to `contrast_b` and `probe_edit`, and omitted the probe's original-record reference from the exported row. The robustness selection emitted no metrics on this fixture. | Preserve each original in standard evaluation and provide the required typed relation metadata for contrast/probe scoring. Test the intended export-to-evaluation path on the same fixture before relying on its metrics. [Exporter](../../../scripts/export_v2.py) · [Evaluator](../../../scripts/evaluate.py) |

The [pinned eligibility presets](../../../scripts/pilot_eligibility.py#L45-L59) are Llama 3.3 70B and GPT-4.1 Mini. GPT-5.4 Mini is the generator used in the independent work. It has no preset in the pinned GitHub runner. Before using it for the shared pipeline, agree on model routing, pricing, decoding and data-policy settings, then test the adapter through the full runner.

Production corpus sizes and the final Task 1b design are open. Use observed human review time, the yield of valid individual turns and complete matched families, and agreed budget and schedule before locking those choices. The pinned snapshot has no `docs/sizes.md` decision record. Proposal and planning counts are planning inputs only.

The offline software checks, the manual trials, the paid diagnostic sets, and the blind reviews answer different questions. The current handoff contains the relevant implementation decisions, test results, prompts, and candidate evidence. The runnable isolated historical packages, source datasets and private run state are maintained separately. The handoff does not establish two-human agreement, gold labels for the final 20, acceptance of Shai's separate 52-item eligibility pilot, or a downstream performance gain.
