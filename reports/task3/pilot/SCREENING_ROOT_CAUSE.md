# Pilot — root-cause analysis of the preliminary naturalness screening (2026-12-06)

**Input.** Shai's exploratory, AI-assisted blind naturalness screening of the 52 pilot messages: 30 natural,
9 borderline, 13 unnatural. It is **not** formal annotation or pilot acceptance. The item numbers were matched to
**Shai's sheet order**: under that order 7 of the 13 unnatural items are probe edits, consistent with the reported
temporal-cue failures; under Liza's order the pattern does not fit.

**Blindness.** This report gives aggregates only: no item numbers, no intended labels, no generator per item, no pair
mappings, no quoted messages. Claude's per-message analysis is local (git-ignored).

**Constraints.** Nothing was regenerated. Hypotheses, evaluation protocol and acceptance criteria are unchanged.

## 1. Where the flags fall

| Mode (both generators) | Natural | Borderline | Unnatural |
| --- | --- | --- | --- |
| GENERATE, k ≥ 1 (12) | 8 | 3 | 1 |
| GENERATE, zero-request (4) | 4 | 0 | 0 |
| REWORD_EDIT (12) | 10 | 1 | 1 |
| CONTRAST_EDIT (12) | **4** | 4 | 4 |
| PROBE_EDIT (12) | **4** | 1 | 7 |

| Generator | Natural | Borderline | Unnatural |
| --- | --- | --- | --- |
| Llama 3.3 70B (26) | 14 | 5 | 7 |
| GPT-4.1-mini (26) | 16 | 4 | 6 |

**Inherited or introduced.** In 10 of the 14 flagged edits, the base message was screened as **natural**: the edit
operation itself introduced the defect. Only one matched group shows inheritance (an unnatural base whose reword and
probe were also flagged).

**Conclusion.** The problems originate mainly in **PROBE_EDIT and CONTRAST_EDIT**, that is, in how the edits are
specified and checked, not in GENERATE or REWORD_EDIT, and not in one generator. The two generators fail in the same
places at similar rates.

## 2. Root causes

**R1. Probe cues collide with existing time expressions** (pattern 1; most probe failures). The probe cue (e.g. a
past-time phrase) is chosen from a frozen list, checked only for *string* absence from the original, and must be
inserted verbatim into the target's part of the message. When that sentence already contains a time expression, the
generator stacks the two:
- double time anchors;
- a past cue on a future request;
- a cue inside a "when I get back" clause.

All of these are ungrammatical or chronologically impossible. No check tests for this. The DONE-probe cues
("today", "right away", "as soon as possible") collide in the same way with completed-event sentences.

**R2. The contrast edit cannot repair context that the new state contradicts** (pattern 2; contrast failures).
Claude's deterministic check `nontarget_spans_kept` requires every non-target evidence span to remain **verbatim**,
and the prompt says "change as little as needed". When the target's new state contradicts a neighbouring sentence
(e.g. the customer now refuses something that another unchanged sentence presupposes), the generator is not allowed
to adjust that sentence. The result is a contradiction, or an appended clause that adds an extra request. **The check
designed to protect non-target intents forces the contradiction.** It is also only a textual proxy: it cannot
establish that non-target *states* are unchanged.

**R3. A semantically incompatible spec was kept** (pattern 3). The one assignment flagged by the feasibility audit
(a terminal account action reported as DONE together with another request) was **kept by Claude's feasibility
call**. It produced flagged messages from **both** generators, in the base, the reword, the probe and the contrast.
Claude's decision was wrong: once the terminal action is done, the other request cannot be coherently raised, and a
contrast edit to NOW makes it worse. The audit rule was right; the override was not.

**R4. Propagation** (pattern 4) is limited to that same incompatible group (R3). There is no evidence of systematic
propagation from natural bases.

**R5. Insufficient semantic validation.** None of the deterministic checks can detect R1–R3. This was expected and is
why human validation (plan §3.4) remains the gate. The screening shows that the checks did not *create* validity, and
in R2 they actively worked against it.

## 3. Smallest targeted fix

Three changes, each tied to one cause. Methodology, hypotheses and acceptance criteria are unchanged; probe cues stay
deliberately misleading.

| # | Change | Fixes |
| --- | --- | --- |
| F1 | **Probe placement.** A probe target and cue are used only where the target's sentence in the original has **no other time expression** (a fixed temporal lexicon). A new deterministic check, `no_temporal_collision`, rejects an output whose cue sentence contains another time expression. If no intent of an original qualifies, that original is not used for a probe; another eligible original is taken. One prompt sentence is added: "the sentence must stay grammatical and chronologically consistent". | R1 |
| F2 | **Contrast context repair.** Drop the verbatim `nontarget_spans_kept` rejection for CONTRAST_EDIT. It stays as a logged diagnostic, and it stays a rejection for PROBE_EDIT, where wording must not change. One prompt sentence is added: "if another sentence would contradict the new state, adjust that sentence minimally so the message stays consistent, without changing any other matter's topic or state". Human pair validation already checks that non-target labels and states are unchanged. | R2 |
| F3 | **The feasibility audit becomes binding for one rule only:** a terminal action (`terminate_account`) as DONE together with other requests is redrawn, the same states kept. Every other audit rule stays review-only (as approved). Claude no longer overrides flags. | R3, R4 |

**Coverage, counted per item against the mechanisms.**
- **Unnatural:** all 13 trace to R1–R3: 7 probes (R1), 2 contrasts (R2), and 4 messages of the incompatible group
  (R3).
- **Borderline:** only 3 of 9 trace to them (2 from the R3 group, 1 from R2). The other 6 are ordinary awkwardness,
  such as an odd but not contradictory LATER reason or a stiff phrasing. They are not addressed by these fixes; they
  are left to human review under the existing rules.

These fixes remove the identified mechanisms. They do not guarantee that the new outputs are natural; that is what
the verification step below checks.

**What this costs.**
- **Prompt version:** v2 → v2.1, two added sentences (CONTRAST_EDIT and PROBE_EDIT only). The GENERATE text is
  unchanged.
- **Code and tests:** a check change and two regression tests.
- **Specs:** the production specs are re-frozen. Only probe targets and terminal-action specs change; label and state
  distributions are re-verified.

**Verification before production (minimal, no comparison).**
- Re-run only the **12 contrast and 12 probe edits** of the pilot from their existing bases, under v2.1, for both
  generators, at ≈ $0.01.
- One natural base, the incompatible pa-03 spec, is replaced by a redraw under F3.
- Then Shai's same quick screening of those 24 new messages.

If at least 10 of 12 contrast edits and at least 10 of 12 probe edits come out natural, proceed to the formal blind
annotation of the 52-message pilot set, with the 24 new edits replacing the old ones.

**Generator choice.** Nothing in the screening separates the two generators. Under the frozen rule the choice
remains the cheaper eligible one after formal annotation and adjudication.
