# Eligibility pilot v2.1

## F1 probe placement and selection bias

The temporal lexicon was applied to the target sentences in the 12 original probe bases before regeneration. Strict
same-sentence eligibility would have retained 2 of 4 NOW targets, 0 of 4 DONE targets and 0 of 4 LATER targets. The
frozen pilot had no DECLINED probe target. Filtering would have dropped two intended states and changed the mix of
target labels. An eligibility cutoff on the original sentence would therefore skew the challenge.

The revised placement rule keeps all 12 slots. It places the cue inline when that target sentence has no time anchor.
Otherwise it adds one sentence directly next to the target sentence, with background about the same matter. In those
pairs, the original wording is preserved. The cue must occur once, be absent from the base, and be the only time
expression in the added or edited cue sentence. The same cue families were used. Past-time cues still suggest
completion for open matters, and immediacy cues still suggest an active request for completed matters.

The revised set contains 2 inline probes and 10 adjacent-sentence probes. The intended target-state counts stay at
four each for NOW, DONE and LATER. The only label change comes from the F3 redraw. Placement and cue-family checks
establish coverage of the intended shortcut. The strength of the shortcut in the actual messages remains a human
pair-validation question, especially for adjacent cues.

## F2 contrast context repair

The v2.1 contrast prompt permits minimal repairs to neighbouring text that would otherwise contradict the target's
new state. Verbatim preservation of non-target evidence remains logged as a contrast diagnostic and is enforced for
reword and probe edits. Deterministic checks still enforce the expected label/state set and the finality of refusals.
Human validation still checks the meaning expressed in the text, including preservation of every non-target intent
and state and the absence of extra requests or material changes.

## F3 affected group and regeneration scope

The one assignment with a completed terminal action alongside other requests was redrawn from the existing training
source pool. The redraw changes the incompatible label slot and preserves intent counts, state slots, target state,
contrast transition, style and tone. Other feasibility rules remain review-only. Both generators produced a new
base and fresh reword, contrast and probe variants for the affected group. The old rewords remain in the prior pilot
only. Base hashes and group references were checked for every regenerated edit.

The earlier description of a “natural base” was a wording error. The screening report identified an unnatural base
in the incompatible group. The redraw is binding at the assignment level for both generators, regardless of how
fluent either original message sounded.

| Portion of the revised pilot | Rows |
| --- | ---: |
| Regenerated contrast edits | 12 |
| Regenerated probe edits | 12 |
| New bases and rewords from the replaced group | 4 |
| Retained records | 24 |
| Total | 52 |

There were 48 generation calls across the 28 regenerated slots, costing $0.01337. Cumulative pilot spend was
$0.04086 against the $0.08 ceiling. The attempt log preserves the early whole-message and sentence-insertion attempts
and the targeted retries for a temporal collision and a temporary refusal. One accepted probe reproduced its
previous wording in a fresh generation call. Original pilot files and annotation sheets were preserved. The new
generation did not repeat verifier diagnostics, which are ancillary to formal validation. Production generation
and production re-freezing are pending the pilot checks.

## Engineering screen and formal validation

Both reviewers independently annotate the same 52 messages in different shuffled orders. Shai supplies the
three-way naturalness screen and the binary formal naturalness call in the same sitting. The private scorer counts
only fully natural ratings on the 12 contrast and 12 probe rows. The threshold is 10 of 12 in each mode, with
borderline ratings excluded from that numerator. Aggregate scores are sufficient to decide the engineering gate.

The engineering gate is pending and cannot establish semantic validity, pair validity or generator eligibility.
The same completed sheets feed the existing blind agreement and later adjudication workflow. Contrast validation
checks the intended change and every non-target intent and state. Probe validation checks the cue's attachment and
misleading effect, and confirms that all intents and states are preserved. The frozen eligibility thresholds still
apply. A missed screen is reported without automatically starting a new generation or annotation round.

## Flagged-edit count

| Edit mode | Borderline | Unnatural | Combined |
| --- | ---: | ---: | ---: |
| Reword | 1 | 1 | 2 |
| Contrast | 4 | 4 | 8 |
| Probe | 1 | 7 | 8 |
| All edits | 6 | 12 | 18 |

Contrast and probe edits contribute 16 flags. The earlier denominator of 14 and the associated 10-of-14 inheritance
claim cannot be reproduced from the retained aggregates and are withdrawn.
