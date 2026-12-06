# Generator decision: revised minimal experiment (proposal v2, not yet approved)

Date: 2026-12-06. Responds to the team's 11-point review of `generator_comparison_reanalysis.md`. **No paid API calls
were made.** Nothing here changes the locked research methodology, dataset sizes or the budget. The only new numbers
come from offline analysis of existing logs and specs.

Objective: choose a generator for a valid, controlled counterfactual training experiment with the least extra work,
**not** to study generators or LLM judges.

---

## A. Decisions this proposal makes (each answers one review point)

### A1. The verifier becomes a diagnostic flag, not a filter (points 1, 2, 3)

**Evidence.** The round-3 logs show that the verifier's misses depend on the state and on the generator. It missed
79% of the DONE requests in GPT-4.1-mini's messages and 69% of the DECLINED requests in 70B's. As a hard filter it
would select training data by the very variable we study. Two verifiers do not remove this: each has its own biases,
and agreeing does not make them right.

**Policy:**
- **Experiment and all pools:** no model rejects a record. Verifier output is stored as flags (topic mismatch, family
  match, state disagreement).
- **Dev and test:** every record is human-validated anyway (plan §3.4), so flags only direct reviewer attention.
- **Training pools:** topic drift is controlled by choosing a generator whose human-validated topic error rate is low
  (§C) and by the existing sampled audits (§3.4).
- **Revisiting the policy:** a hard filter would be reconsidered only if a future evaluation on held-out human
  annotations showed false rejections below 5% and no state dependence. That is not part of this experiment.

**Point 1, what a substantive verifier change would be.** The instruction to count resolved and refused requests is
already in `verify_v1`, so repeating it changes nothing. The likely causes are what the verifier is *not* given:
- **Label definitions:** it sees 77 bare label names (`pending_top_up` vs `top_up_reverted`) and no definitions, so it
  confuses near-identical labels.
- **Worked examples:** none of the prompt's examples show a resolved or refused mention being labelled. The word
  "request" plausibly leads the model to drop "that's already sorted".
- **Structure:** it gives one-shot output with no step that separates a request from background, so it invents
  requests from detail.

The substantive changes would therefore be:
1. a one-line definition plus two BANKING77 training examples per label;
2. three worked examples: a resolved topic, a refused topic, and a background detail that is not a topic;
3. a two-step output: list each customer statement, decide whether it is a topic, then label it.

Under A1 this tuning is **not needed now**. If the team later wants a filter, the prompt is tuned only on the
**calibration set** and judged only on the **evaluation set**:
- **Calibration set:** round-1 messages annotated by both reviewers, plus the 8 round-2 messages once annotated.
- **Evaluation set:** the experiment's blind annotations (§B).

The two sets never overlap.

**Point 3, measured during the experiment at almost no cost.** Both verifiers (Llama 3.3 70B and GPT-4.1-mini) label
every experiment message as a diagnostic, never as a filter. Against the team's blind annotations we then report:
- each verifier's false rejections (it flags a topic mismatch the humans did not find);
- its false acceptances (it passes a topic error the humans found);
- both broken down **by state and by generator**, with the self-verification cells (70B on 70B, GPT on GPT) shown
  separately.

### A2. Llama 3.1 8B leaves the main comparison and stays only as the local-fallback candidate (point 4)

The deciding evidence is **deterministic**, so it does not depend on the verifier or on Claude's judgment:

| Round 3, all attempts | 8B | 70B | GPT-4.1-mini |
| --- | --- | --- | --- |
| Generator mislabels its own text (`spec_match` failures) | **44 / 154** | 0 / 87 | 2 / 103 |
| Evidence span not in its own message | **12** | 0 | 0 |
| Passed every deterministic check | 44% | 61% | 80% |
| First attempt on the 20 original specs passed every deterministic check | 10 / 20 | 13 / 20 | 16 / 20 |

The same pattern held in round 2: 118 `spec_match` failures in 467 attempts. The 8B often writes a message that
does not contain the requests it reports. No result found so far favours it. Spending more on it is not justified.
Its remaining role is the plan's local fallback, which matters only if the API becomes unavailable.

### A3. Deterministic checks and semantic validation are kept separate (point 6)

| Deterministic (code, objective) | Semantic (humans only) |
| --- | --- |
| JSON schema; not truncated; pinned provider | the text supports each intended label |
| generator's own labels = spec (`spec_match`) | the text supports each intended state |
| evidence spans occur verbatim and do not overlap | no extra or missing request |
| word count; reserved cue absent; near-duplicate | non-target intents and states unchanged in an edit |
| implicit NOW: no timing word (regex) | a reword keeps all states |
| label not named as one phrase (regex) | a probe keeps all labels and states despite the cue |
| edit: text changed; probe: cue added verbatim | naturalness |
| edit diff size (token edit distance), diff consists only of cue-lexicon phrases ("cue-only" rate) | |

"Non-target evidence spans unchanged" is only a textual proxy. It cannot show that non-target intents and states are
unchanged; the human pair validation decides that.

### A4. Spec feasibility is audited before generation (point 11)

Deterministic rules flag a spec for a short human feasibility check before it is generated:
- two labels of one family (`configs/label_families.yaml`);
- two labels sharing a topic word (e.g. three top-up labels);
- an info label as DONE ("I already found out …");
- two or more refusals in one message;
- *(to add)* a terminal action as DONE alongside other requests on the same object, e.g. `terminate_account`
  DONE + another request about that account.

Flagged specs are not discarded automatically. A team member decides whether the spec can be written as a natural
message; about 1 minute per flagged spec.

**Results (offline).**
- **Round-3 specs:** the rules flag all three specs that failed for every generator (002, 004, 006) and 2 that some
  generators passed (017, 020).
- **Label-first sampler on 1,000 pilot specs:** it flags 17% of the specs with requests. The largest group is info
  labels as DONE (107); the others are shared-topic pairs (38), same-family pairs (15) and multiple refusals (9).

A flag is a reason for a human look, not evidence that a spec is invalid.

---

## B. The experiment

**Generators:** Llama 3.3 70B (DeepInfra fp8) and GPT-4.1-mini (OpenAI). Same prompt, same decoding, deterministic
checks only, no verifier filter.

**Specs:** 6 specs with k ≥ 1, the same for both generators.
- They are taken from the round-3 original specs that pass the feasibility audit (or survive the human feasibility
  check).
- k = 1 / 2 / 3 = 2 / 2 / 2.
- Each of the four states appears in at least one contrast transition (see below).

**Reusing existing data:** each spec's **first version** is the generator's **first round-3 attempt** on that
original spec if it passed every deterministic check. This costs nothing and is unfiltered by any model. Otherwise a
new attempt is made under the same rule (up to 3 attempts).

**Candidate specs (checked offline).** Seven original specs have deterministically valid first attempts from **both**
generators and no audit flag:

| k | Candidates | Selection |
| --- | --- | --- |
| 1 | 013 (`card_linking` LATER), 015 (`country_support` NOW) | both |
| 2 | 001, 003, 005, 012 | two |
| 3 | 018 only | 018, plus **one new k = 3 first version** per generator from an audit-clean round-3 spec (016) |

**DECLINED coverage.** None of the candidates contains DECLINED, so DECLINED is covered by CONTRAST_EDIT targets
moving **into** DECLINED on action labels, e.g. `card_linking` LATER→DECLINED and `get_physical_card` LATER→DECLINED.
The contrast transitions are chosen so that each state appears as an old or a new state at least once.

**New generation, per generator and spec:** one REWORD_EDIT (all states unchanged), one CONTRAST_EDIT (one target
intent changes state; the transitions are balanced across the 6 specs) and one PROBE_EDIT (a misleading cue, labels
unchanged). Each mode has up to 3 attempts and deterministic checks only. All four modes are covered: GENERATE
(reused first versions), REWORD_EDIT, CONTRAST_EDIT and PROBE_EDIT.

**Result per generator:** 6 first versions + 18 second versions = 24 messages, forming **18 matched groups** (6 S,
6 CF, 6 probe). In total, 48 messages and 36 groups.

**Human evaluation, following the plan's protocol (point 7):**
1. **Step 1, blind.** Shai and Liza each annotate all 48 messages independently, seeing only the message. They
   record intents, labels, status / polarity / timing, evidence span and naturalness, in the existing CSV format.
   The generator, the intended labels and the pairing stay hidden, and the order is shuffled and different for each
   of them.
2. **Step 2, labels revealed.** Pair-level validation of the 36 groups, as in plan §3.4:
   - **CF:** exactly the intended intent changes, in the intended direction, and nothing else.
   - **S:** all states unchanged.
   - **Probe:** all labels and states unchanged, cue present.

   Adjudication is joint.
3. **Message validity:** both blind annotations match the intended intent set and states, and the message is natural
   (§3.4 acceptance rule). A **valid matched group** requires both messages to be valid and the relation to hold.

**Claude's review** of the same 48 messages is done blind: shuffled, generator and intended labels hidden, in the
same CSV. It is compared with the team's, and it is never used in the decision.

**Reuse after the experiment:** these annotations also give the timed rate and the agreement (κ) that task 3 needs.
The experiment therefore **replaces the remaining timing-batch annotation**; no extra round is needed for that.

---

## C. Operational selection rule, agreed before seeing results (point 9)

Unit: a **valid matched group** (S, CF or probe), validated by humans as in §B. Per generator, n = 18 groups.

1. **Eligibility (minimum quality):**
   - at least 15 of 18 groups valid (≥ 83%; Wilson 95% CI at 15/18 = 0.61–0.94);
   - at least 4 of 6 valid **in each mode**, so no mode, including probes, may fail outright;
   - topic error rate in first versions at most 1 of 6.
2. **Small-sample uncertainty:** with 18 groups, differences between eligible generators are statistically
   indistinguishable unless they are large. Even 18/18 against 14/18 gives Fisher's exact p = 0.10. A difference
   therefore counts only if it is **≥ 4 groups and Fisher's exact p < 0.10**; otherwise it is a **tie**. One extra
   valid example never decides.
3. **Both eligible, tie:** choose the lower **projected cost per valid matched group** (§D, with the measured edit
   acceptance and group validity), provided it fits the existing cap at the existing sizes.
4. **Both eligible, clear difference:** choose the better one if it fits the cap. If it does not, report the
   trade-off to the team; no automatic change to sizes or budget.
5. **Exactly one eligible:** choose it if it fits the cap; otherwise report to the team.
6. **Neither eligible:**
   - no generator is selected;
   - one targeted prompt revision is allowed for the failing mode(s), followed by a re-run of the same experiment on
     6 **new** specs;
   - if neither is eligible after that, the team decides between the options and escalates to the lecturer if needed.
     Options include human-written or human-edited second versions for a smaller CF/S experiment, or narrowing the
     state set.

Naturalness enters through message validity only; it is not ranked separately.

---

## D. Units, API calls and cost (point 10)

**Units vs calls.** A *unit* is an accepted record the plan needs. *Calls* are what the API is billed for:

```text
calls(mode)           = units(mode) × a(mode)                     a = calls per deterministically accepted record
matched-group penalty = groups needed / group-validity rate g     (an invalid group is regenerated in full: first + second version)
verifier calls        = 2 × records shown to reviewers            (dev + test only, diagnostic)
```

**Measured so far (GENERATE only, deterministic checks only, round 3):**

| | Calls per accepted record (a) | Cost per accepted GENERATE record |
| --- | --- | --- |
| Llama 3.3 70B | 1.64 | $0.00024 |
| GPT-4.1-mini | 1.26 | $0.00069 |

The earlier projections (≈ $6 / $21) included verifier false rejections. Without the verifier as a filter, the
GENERATE part is far cheaper. a(REWORD), a(CONTRAST), a(PROBE) and g are **unmeasured**; measuring them is half the
experiment's purpose.

**Required generation units (base sizes, unchanged):**

| Mode | Units |
| --- | --- |
| GENERATE | 3,385 (incl. 125 pair originals) |
| REWORD_EDIT | 1,500 |
| CONTRAST_EDIT | 1,625 |
| PROBE_EDIT | 70 |
| **Total** | **6,580** (+450 optional matched pilot) |

**Full-dataset projection, to be filled in by the experiment:**

```text
cost = Σ_mode units × a × price_per_call(mode) / g(mode)  +  verifier diagnostics (≈ 2 × 1,000 dev/test records × $0.0001–0.0004)
```

Illustration only, assuming edits behave like GENERATE (a = 1.3–1.7, g = 0.8): 70B ≈ $2, GPT-4.1-mini ≈ $6. Both are
within the existing $10 cap, and both are **unverified** until the experiment measures a and g for the edit modes.

**Cost of the experiment (upper bounds):**

| Component | 70B | GPT-4.1-mini |
| --- | --- | --- |
| First versions | 5 reused ($0) + 1 new k = 3 (≤ 3 attempts ≈ $0.001) | 5 reused ($0) + 1 new (≈ $0.002) |
| 18 edits × up to 3 attempts | ≤ 54 calls ≈ $0.015 | ≤ 54 calls ≈ $0.05 |
| Diagnostic verifiers, 2 × 48 messages | ≈ $0.02 in total | |
| **Total** | **≤ $0.09** | |

**Human workload** (plan rate 2 min per message per reviewer; measured round-1 rates 1–8.6 min shown as a range):

| Step | Volume | At 2 min | At the measured range |
| --- | --- | --- | --- |
| Blind annotation, both reviewers | 48 messages × 2 | 3.2 person-h (1.6 each) | 1.6–13.8 person-h |
| Spec feasibility check | ≤ 6 specs | 0.1 h | — |
| Pair/probe validation (labels revealed) | 36 groups × ≈ 1.5 min | 0.9 h | — |
| Adjudication | ≈ 0.5 h jointly | 1 person-h | — |
| **Total** | | **≈ 5.2 person-h (≈ 2.6 each)** | up to ≈ 16 person-h if Shai's 8.6 min/message holds |

The earlier proposal (54 items in 20 minutes) was wrong. It assumed yes/no ratings, not the plan's blind annotation.
This workload also serves task 3's timing and agreement measurement, which is still outstanding, so it is not
additional to the plan's interim budget of ≤ 24 person-hours.

---

## E. Status of claims

**Established:**
- the round-3 acceptance rates are biased (§A1);
- the 8B fails deterministic self-consistency far more often than the other two (§A2);
- verifier misses depend on the state and the generator;
- the audit rules flag every universally failed spec;
- rejected attempts dominated the earlier cost.

**Preliminary:**
- Claude's keep rates (non-blind, single reviewer);
- 70B's short messages being a problem;
- the illustrative cost projections.

**Not established:**
- any generator's semantic, state or counterfactual validity — the experiment's purpose;
- whether a spec flagged by the audit is truly infeasible.

**Approval needed for:** running §B (≤ $0.09); the verifier-as-flag policy (A1); dropping 8B from the comparison (A2);
the feasibility audit (A4); the selection rule (C). Each touches plan §3.3 / §3.4 and goes to the reviewer bot with
the design lock after the team's approval.

> **Superseded (2026-12-06)** by [final_generation_protocol_proposal.md](final_generation_protocol_proposal.md).
