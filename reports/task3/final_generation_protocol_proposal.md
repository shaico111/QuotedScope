# Consolidated generation protocol and eligibility pilot: final proposal

Date: 2026-12-06. Consolidates Claude's findings, the team's ChatGPT review and Liza's ChatGPT feedback. **No paid
API calls were made.** Nothing here changes the locked research methodology, dataset sizes or the $10 budget until the
team approves. It supersedes `generator_experiment_proposal_v2.md`.

The generator is infrastructure. The research objective, unchanged, is whether counterfactual (CF) training improves
intent-state classification and robustness to surface cues in mixed-intent banking messages.

## 1. Established findings vs remaining hypotheses

All findings come from offline analysis of existing specs and logs (rounds 2–3). Scripts:
`reports/task3/analysis/` (`src_conflict.py`, `nowcheck.py`, `flagimpact.py`; run from the repo root; they read the
local `data/generated/` logs).

### Established (deterministic, from logs)

| # | Finding | Evidence |
| --- | --- | --- |
| E1 | The verifier's misses depend on the **state** and on the **generator**, so as a hard filter it selects data by the studied variable. | It missed DONE requests in 79% of GPT-4.1-mini's messages and 42–44% of the others; it missed DECLINED requests in 69% of 70B's messages. |
| E2 | The message-wide **implicit-NOW check rejects legitimate messages**. | Of the 144 words that triggered it: 105 were outside any request's evidence span (mostly the discourse word "now"), 7 inside another request's DONE or DECLINED span, and only 32 inside the NOW request's own span. |
| E3 | **Two-thirds of the source utterances are questions** (136 of 204 intents in the round-2/3 specs), yet they are routinely assigned DONE (33), DECLINED (41) or LATER (37). | Heuristic speech-act tagging of the source text. |
| E4 | Llama 3.1 8B fails deterministic self-consistency far more often than the other two. | `spec_match` failures 44 / 154, against 0 / 87 (70B) and 2 / 103 (GPT); evidence span missing from its own message 12, against 0 and 0. Round 2: 118 / 467. |
| E5 | **Excluding** flagged specs would create label-state shortcuts. | Dropping info-label DONE specs makes info labels never DONE, raises the largest within-label state share from 37% to 64% (75% if every rule is applied) and cuts k = 3 specs by 15–30%. |
| E6 | Most of the cost was **rejected attempts** (56–77% per run), inflated by verifier false rejections. | Attempt logs. |
| E7 | The plan's own training-audit rule (§3.4: ≥ 95% observed, Wilson lower bound ≥ 88%) allows **0 invalid groups of 30, or at most 2 of 60**. | Wilson computation. |

### Strongly indicated (single reviewer, Claude; qualitative, but consistent across generators)

The 34 rejected messages with requests, classified by primary cause:

| Cause | Instances | Examples |
| --- | --- | --- |
| A **source question turned into DONE or DECLINED** with no plausible reason | 13 | "What is a disposable virtual card?" → "I've decided against getting one" |
| **LATER without a natural reason**, so odd conditions are invented | 11 | "until my tax return is processed", "once you've helped me with my current account" |
| The forced cue **"hold off on that for good" misused** | 5 (overlapping) | "I don't want to hold off on that for good" |
| A **poor source exemplar** for its label | 5 (2 specs) | "maximum how many days get the courier?" as `card_arrival`, failed in all three generators |
| **Verbatim source copying**, then contradiction | 2 | the source question copied, then "the store confirmed it went through" |
| A semantically **incompatible spec** | 2 (1 spec) | account closed, then refusing transfers into it |
| Plain generator error | ≈ 1–3 | mostly 8B |

**Interpretation.** Most failures are **specification and prompt problems**: the source speech act conflicts with the
assigned state, there is no reason for DONE, DECLINED or LATER, and stock cues are forced in. They are not generator
incapacity. This supports Liza's feedback. Rejected DONE and NOW messages also copied more source wording than kept
ones (59% vs 41% of content words, and 55% vs 44%; small n).

### Remaining hypotheses (the pilot tests them)

- **H-a:** the revised prompt (§2) removes most of these failures for 70B and GPT-4.1-mini.
- **H-b:** at least one of them reaches the near-perfect matched-group validity that E7 requires, **without** a
  semantic filter. This is a **material feasibility risk**: before the verifier filter, Claude's (non-blind)
  message-level keep rates were 75–85%. If H-b fails, the paired arms will fail their §3.4 audits. §4 therefore
  measures validity both with and without the verifier, so the team can decide the verifier's role on evidence.
- 70B's short messages, and the exact cost per valid matched group, are still open.

## 2. Exact proposed changes

### 2.1 Prompt: `prompts/generate_v2_DRAFT.txt`, used by no code yet

| Change | Reason |
| --- | --- |
| States defined **semantically**, with what each needs: DONE a reason to mention it; DECLINED the refused action (from `configs/refusable_actions.yaml`) and why it was on the table; LATER what is postponed and a reason from the customer's situation; NOW may be implicit | Causes A and B; Liza's points |
| **No cue suggestions** in GENERATE, CONTRAST_EDIT or REWORD_EDIT; "choose your own wording; vary explicit and implicit expression" | Cause C; the forced cues also *create* cue-state associations, which are the shortcut under study |
| Source utterances shown as **two topic references**, explicitly "do not reuse their facts, question form or timing" | Causes A, D, E: two references dilute a single odd exemplar; the framing prevents copying the speech act and facts |
| "Imagine one plausible situation that explains these matters; do not invent causal links between unrelated ones" | Liza; the incoherent multi-intent messages |
| Kept: reserved test cues forbidden; PROBE_EDIT inserts its cue verbatim; one consistent situation; no filler; length as a guide | Held-out cue design; realism |
| **REWORD_EDIT rewrites only the target matter's part** (state kept), instead of the whole message | See §2.4 (S/CF parity) |
| CONTRAST_EDIT receives the new state's **semantic meaning** (refused action / what is postponed / reason to mention) instead of cue suggestions | Causes A and B |

**Where Claude disagrees, or adds a caveat.** Removing cue suggestions means the generator's *own* preferences
decide the cue distribution, e.g. "already" for nearly every DONE. That is a natural shortcut, not an artificial one,
and it is exactly what the CF experiment must face. The plan's EDA already measures cue-state association (Cramér's V)
and the label-only baseline (§3.6). Those checks stay mandatory, and the reserved test cues remain the held-out
control. We should not re-introduce suggestions to "balance" cues, because that would bring back the forced-phrase
problem.

### 2.2 Deterministic checks

| Check | Change |
| --- | --- |
| Implicit NOW | **Scope it to the sentence(s) that contain the NOW request's evidence span**, and ignore a sentence-initial discourse "Now,". Other requests may use any timing words (E2). |
| Label paraphrase | Unchanged: phrase-level, 50% of intents. |
| Firm DECLINED | Unchanged: span-level. |
| No clichés (salary, "I hope you're…") | **Drop it as a rejection rule.** Report the frequency in the data card instead. It was a patch for forced cues, which are now removed, and a lexical ban is itself an arbitrary marker rule. |
| Everything else (schema, `spec_match`, spans, word count, reserved cues, near-duplicate, text changed, cue introduced) | Unchanged. |

**None of these checks establishes semantic correctness.** Semantic correctness is decided by humans only (§3.4).

### 2.3 Specs and sampler

- **Sampling:** label-first sampling stays (action labels 40%, states balanced within each label).
- **Feasibility audit:** it runs before generation. Rules: same family; shared topic word; info label as DONE; two or
  more refusals; terminal action (e.g. `terminate_account`) as DONE together with another request on the same object.
  - **Flags only lead to review**, never automatic exclusion (E5).
  - **A team member rejects a spec only for genuine semantic incompatibility:** two assignments that cannot both be
    true of one customer at one time. A merely unusual combination is kept, because a realistic situation can
    explain it.
  - **Rejected specs** are redrawn with the same states and k, and the effect on the label, state, k and mention-order
    distributions is reported.
- **No replacements in the pilot.** A failure is recorded under the original assignment ID.

### 2.4 S/CF parity (Claude's addition, point 9)

With v1, REWORD_EDIT rewrote the **whole** message while CONTRAST_EDIT changed **one** matter. The S second versions
would then differ from the shared first version far more than the CF ones: a systematic edit-size difference between
the arms, beyond the intended treatment.

The draft therefore makes both edits act on the **same target matter**, with matched scope:
- S keeps that matter's state;
- CF changes it.

The pilot and the later EDA report token edit distance, length and cue frequency per arm. This **clarifies** the S
definition ("rewords it with all states unchanged", §4.1); it does not change the design. It needs approval.

### 2.5 Verifier

Single verifier (Llama 3.3 70B, unchanged prompt `verify_v1`), **diagnostic only**: no rejection authority and no
multi-verifier system.

Without the filter, topic drift is controlled by:
1. deterministic checks;
2. a generator chosen partly on its human-validated topic error rate (§4);
3. human validation of every dev and test record (§3.4, unchanged);
4. the §3.4 training audits (unchanged thresholds), with the existing consequence "fix and regenerate" if an arm
   fails.

**Whether this is enough is H-b.** The pilot reports both unfiltered validity and the validity the verifier filter
*would* have produced, with its false rejections broken down by state. If unfiltered validity cannot reach the audit
bar, the team decides between a state-neutral filter (only if the data show its false rejections are not state
dependent) and a methodological change. That is a separate decision, made on evidence.

### 2.6 BANKING77 source utterances (point 2)

- **No removal, and no change to provenance or splits.** Sources still come only from the pool being generated
  (train sources for training pools, dev sources for dev pools).
- **The smallest correction is in the prompt (§2.1):** two topic references with the "not facts, form or timing"
  framing, plus semantic state guidance.
- **Topic definitions for all 77 labels are *not* proposed now.** Most failures are explained by the speech-act and
  state conflict, not by topic confusion, and writing and reviewing 77 definitions is costly. If the pilot shows topic
  errors on specific labels, definitions are added for **those labels only**, derived from train and tuning
  utterances only.
- The refusable actions are already derived from train and tuning utterances (`configs/refusable_actions.yaml`).

## 3. Final fixed comparison protocol (eligibility pilot)

**Generators:** Llama 3.3 70B (DeepInfra fp8) and GPT-4.1-mini (OpenAI). Identical prompt (v2), decoding
(temperature 0.8, top-p 0.95, max_tokens 400, per-attempt seed rule), checks and attempt budget. Llama 3.1 8B is not
compared; it stays the local-fallback candidate, subject to its benchmark and the same quality requirements, if it is
ever used.

**Assignments.** Eight fixed specs, drawn **fresh** with the label-first sampler from train and tuning sources, with
a fixed seed recorded before generation, and not conditioned on any earlier generator result:

| | Specs |
| --- | --- |
| k = 0 | 2 (one generic, one hard negative) |
| k = 1 | 2 |
| k = 2 | 2 |
| k = 3 | 2 |

- **States:** across the 12 intents of the base messages, every state appears at least once, including DECLINED.
- **Draw rule:** if a draw does not meet this, the next seed is used, and the number of redraws is reported.
- **Audit:** the feasibility audit (§2.3) runs on the 8 specs; any redraw is reported.
- **Edits:** for each of the 6 specs with requests, one target intent is fixed in advance, with:
  - one CONTRAST target state, chosen so that every state occurs at least once as an old or a new state;
  - one PROBE cue (from the probe cue options; never reserved).

  The same targets, transitions and cues are used for both generators.

**Per generator:** 8 base messages + 6 × (REWORD + CONTRAST + PROBE) = **26 planned messages**; 52 in total.

**Attempts and failures:**
- **Budget:** up to 3 attempts per message, deterministic checks only, with no verifier filter and no replacement.
- **Base failure:** a base message that fails all 3 attempts is recorded under its assignment ID as a failure. Its
  3 edits are not attempted and count as 3 invalid groups.
- **Edit failure:** an edit that fails all 3 attempts makes its group invalid.

**Units of evaluation:**
- **Message validity**, all 26 messages per generator (§3.4 message-level rules).
- **Matched-group validity:**
  - 6 S groups (base + reword);
  - 6 CF groups (base + contrast);
  - 6 probe groups (base + probe);
  - and the **complete S/CF triple** per spec (base + reword + contrast all valid), which is the unit the paired
    training arms need.

**Human validation (plan §3.4 protocol, unchanged):**
1. Shai and Liza each annotate all 52 messages **blind**: intents, labels, status / polarity / timing, evidence spans
   and naturalness. They see no intended labels, no generator and no pairing. The order is shuffled and different for
   each of them.
2. The independent annotations are **frozen** and committed before step 3.
3. The intended labels and pair relations are revealed.
4. Pair validation:
   - **CF:** exactly the intended state change, and nothing else;
   - **S:** all semantics preserved;
   - **Probe:** the cue is present and no gold intent or state changed.
5. Disagreements are adjudicated under the annotation conventions.

Agreement (intent-set exact agreement, κ per attribute) is reported **before** adjudication. Message annotation time
is recorded separately from validation and adjudication time.

**Claude's review:** blind (shuffled, generator and labels hidden), in the same format, compared with the team's, and
never used for the decision.

**Verifier diagnostics:** 70B labels all 52 messages, for the analysis in §2.5 only. Its errors are reported against
the adjudicated human gold, by state and by generator: false rejection (it flags a valid message) separately from
false acceptance (it passes an invalid message). The self-verification cell (70B on 70B) is shown separately.
Calibration data (round-1 and round-2 human annotations) and evaluation data (this pilot) are kept separate. The
verifier prompt is **not** tuned now.

**Reuse:** the annotations also provide task 3's annotation-time and agreement measurements. They are reported as a
**targeted pilot sample, not a representative random sample**.

## 4. Eligibility and selection rule (engineering pilot; set before any results)

The 18 groups per generator come from only 6 base specs, so they are not independent. **No p-values.** Results are
reported by mode, k and state, with the very small subgroup sizes stated. A one-example difference is never treated
as superiority.

A generator is **eligible** if **all** of these hold, on adjudicated human judgments:

| Criterion | Threshold | Why |
| --- | --- | --- |
| Base messages valid (including both zero-request ones) | ≥ 7 of 8 | One failure tolerated in a pilot; a base failure also invalidates up to 3 groups |
| Topic errors (missing, extra or wrong intent) across all 26 messages | ≤ 1 | Topic drift is no longer filtered (§2.5) |
| Complete S/CF triples valid (base + reword + contrast) | ≥ 5 of 6 | The unit the training arms depend on |
| Probe groups valid | ≥ 5 of 6 | Probes are central to the cue-robustness question |
| All matched groups (S, CF, probe) | ≥ 16 of 18 | Overall floor |

**These pilot thresholds are not the dataset quality requirements.** Those stay unchanged in §3.4: per arm, ≥ 95%
observed and Wilson lower bound ≥ 88% (0 of 30 or ≤ 2 of 60 invalid groups), with human validation of all
evaluation data. Even a generator at the pilot floor (16 / 18) is **unlikely** to pass those audits unfiltered, which
is why H-b is reported explicitly and the verifier decision (§2.5) follows the pilot.

**Selection:**
- **Both eligible:** choose the **lower projected cost per complete valid S/CF matched group** (§5), provided the
  projected full-dataset cost fits the existing $10 cap at existing sizes.
- **One eligible:** choose it if it fits the cap. Otherwise report the trade-off; no change to sizes or budget
  without approval.
- **Neither eligible:** diagnose the failure mechanism first (by mode, state and cause, from the adjudicated
  annotations), then propose **one** targeted revision for the team's approval. No automatic new comparison cycle.
- **Shortfall against §3.4:** if the chosen generator's unfiltered validity is clearly below the audit bar, this is
  reported with the verifier analysis, and the team decides (§2.5).

## 5. Annotation workload and API cost

### Workload

| Step | Volume | Plan rate (2 min per message per reviewer) | Measured round-1 rates (Liza ≈ 1, Shai ≈ 8.6 min per message) |
| --- | --- | --- | --- |
| Blind annotation | 52 messages × 2 reviewers | 3.5 person-h (1.7 each) | Liza ≈ 0.9 h, Shai ≈ 7.5 h |
| Pair validation (labels visible) | 36 groups (+ 4 zero-request messages) × ≈ 1.5 min | ≈ 1.0 h | same |
| Adjudication (joint) | ≈ 0.5 h | ≈ 1.0 person-h | same |
| **Total** | | **≈ 5.5 person-h (≈ 2.7 each)** | **≈ 10.4 person-h** (Shai ≈ 8.5 h, Liza ≈ 1.9 h) |

Round-1 times were measured on harder, incoherent messages, and Shai consulted external sources, so the round-1 rate
may overstate the real rate. The pilot measures it properly.

**Smaller design, if workload is the limit.** Each reviewer annotates 26 messages blind (a balanced half), and
13 messages are double-annotated for agreement. Pair validation is unchanged. That comes to ≈ 3.2 person-h at the plan
rate. The cost is that the §3.4 two-annotator acceptance rule does not apply in the pilot. It is acceptable for an
engineering pilot, provided this is disclosed.

### API cost

| Component | 70B | GPT-4.1-mini | Basis |
| --- | --- | --- | --- |
| Required units (messages) | 26 | 26 | §3 |
| Maximum API calls (3 attempts each) | 78 | 78 | §3 |
| Cost per GENERATE call | $0.00014 | $0.00055 | measured, round 3 |
| Cost per edit call | ≈ $0.00018 | ≈ $0.0007 | **projected** (+≈ 100 input tokens for the original message) |
| Upper bound for generation | ≈ $0.014 | ≈ $0.054 | |
| Expected (≈ 1.4 calls per accepted record) | ≈ $0.006 | ≈ $0.023 | **assumption** |
| Diagnostic verifier, 52 × $0.0001 | ≈ $0.005 | | measured cost per call |
| **Pilot total** | | | **≤ $0.08 (expected ≈ $0.035)** |

**Full-dataset projection** (base sizes unchanged; filled in from pilot measurements):

```text
units  : GENERATE 3,385 · REWORD_EDIT 1,500 · CONTRAST_EDIT 1,625 · PROBE_EDIT 70   (6,580; +450 optional)
calls  : units(mode) × a(mode)                                  a = API calls per deterministically accepted record
groups : S/CF triples needed / g                                g = complete-triple validity (an invalid triple is regenerated whole)
cost   = Σ_mode calls × price(mode)  +  triple-regeneration surplus  +  diagnostic verifier (≤ 2,000 dev/test records × $0.0001)
then   : cost per valid standalone message, cost per complete valid S/CF group, and the audit regeneration reserve
```

Measured so far, GENERATE only: a = 1.64 (70B) and 1.26 (GPT); $0.00024 and $0.00069 per accepted record. **Projected,
unverified:** 70B ≈ $2 and GPT ≈ $6 for all units at g = 0.8. Both fit the $10 cap; the pilot replaces the
assumptions.

**Spent to date:** $0.61.

## 6. Reproducibility and terms

Recorded per call (already in the attempt logs and ledger):
- model slug, provider actually used, provider pin and quantization;
- prompt ID and version, mode, the rendered messages;
- temperature, top-p, max_tokens, seed sent, attempt number;
- generation ID, tokens, cost, timestamp;
- spec, assignment ID and sampler seed.

Before the generator is locked, Claude will read the **official current terms** (no paid calls) and summarise them
in `docs/references.md`:
- **Llama 3.3 70B:** the Llama 3.3 Community Licence and Acceptable Use Policy; synthetic data and outputs, the
  "Llama" naming for distributed models trained on outputs, attribution.
- **GPT-4.1-mini:** the OpenAI terms and usage policies, covering output ownership, the restriction on developing
  competing models, and publishing datasets.
- **Hosting:** the OpenRouter terms and the provider's data policy.

## 7. Required changes to MIDTERM_PLAN.md (applied only after approval, then sent to the reviewer bot with the design lock)

- **§3.3 States:** keep label-first sampling. Add the feasibility audit as *review-only* and the redraw-impact report
  (E5).
- **§3.3 Cue lexicon:** cues are no longer suggested to the generator. Pools stay for reserved test cues, held-out
  enforcement, probe cues and EDA.
- **§3.3 Prompt:** v2. Semantic state definitions, topic references, a situation framing, no cue suggestions, and
  matched-scope REWORD_EDIT.
- **§3.3 Cue explicitness:** implicit NOW scoped to the NOW request's own sentence. The no-cliché rule is removed.
- **§3.3 Label-support verifier and Semantic validity:** the verifier becomes **diagnostic only**. The topic-drift
  controls of §2.5 are written out, together with the H-b contingency. This replaces the current draft text, which
  still describes a hard filter.
- **§3.3 Retry and replacement:** no replacement in the pilot. In pools, a replacement keeps the original assignment
  ID in the record (`replaces`), and failures are logged.
- **§3.3 Generator and compute:**
  - the generator is chosen by the pilot rule (§4);
  - Llama 3.1 8B becomes the local-fallback candidate only;
  - the licence summary is completed for the selected generator.
- **§3.4:** pilot annotation protocol, with frozen blind annotations, the reveal, pair validation, and separate timing
  of annotation and validation. Task 3's timing and agreement measurement is taken from the pilot, disclosed as a
  targeted sample. The audit thresholds are unchanged.
- **§3.6 / §4.1:** S/CF parity checks (edit distance, length, cue frequency per arm). The label-only baseline is
  already added.
- **§6:** task 3 and task 1b rows updated (pilot → generator lock → design lock).
- **§10:** revision entry.

Not changed: the research questions, H2 (directional, no minimum effect), the Model A / Model B architecture, the
BANKING77 taxonomy and source isolation, the matched S/CF design, the held-out evaluation policy, reserved test cues,
the probes, and the final data-quality requirements.

## 8. Decisions needed from the team

1. Approve prompt v2 (§2.1), including **no cue suggestions** and Claude's caveat about measuring natural cue-state
   association.
2. Approve the check changes (§2.2): sentence-scoped implicit NOW, and dropping the no-cliché rule.
3. Approve the **matched-scope REWORD_EDIT** (§2.4), as a clarification of the S arm.
4. Approve the **verifier as diagnostic only** for the pilot, with its final role decided after the pilot on the H-b
   evidence (§2.5).
5. Approve the **source-utterance correction** (§2.6): two topic references, no 77 definitions now.
6. Approve the **pilot protocol** (§3) and the **eligibility and selection rule** (§4).
7. Choose the **workload design**: full double-blind (≈ 5.5 person-h at the plan rate) or the smaller split design
   (≈ 3.2 person-h, disclosed).
8. Approve the **pilot API spend** (≤ $0.08).
