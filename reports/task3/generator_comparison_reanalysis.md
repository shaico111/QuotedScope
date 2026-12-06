# Generator comparison (task 3, round 3): reanalysis

Date: 2026-12-06. Prompted by the team's methodology review. **No paid API calls were made for this reanalysis.**
Everything below comes from the logs of round 3 (`data/generated/task3_compare*/attempts.jsonl`, `accepted.jsonl`,
local), Claude's review files and the API ledger. Nothing here changes dataset sizes, the budget or the generator
choice.

## 1. Results on the original 20 specs only

Round 3 replaced a spec that failed three attempts with a **redrawn** spec (new labels, same states). Each
generator's final set therefore contains different specs. Below, only the 20 original specs count, and a spec whose
original version failed counts as a failure, even if its replacement succeeded.

| | Llama 3.1 8B | Llama 3.3 70B | GPT-4.1-mini |
| --- | --- | --- | --- |
| Original spec passed all automatic checks | 11 / 20 | 15 / 20 | 15 / 20 |
| … of which Claude kept | **5 / 20** | **12 / 20** | **13 / 20** |
| First attempt passed (original specs) | 6 / 20 | 6 / 20 | 10 / 20 |
| Original failed, replacement accepted | 6 | 5 | 5 |
| Original failed, no replacement accepted | 3 | 0 | 0 |

**On the 10 specs whose original passed for all three** (001, 005, 007, 009, 010, 012, 015, 018, 019, 020), Claude
kept 4 / 10 (8B), 8 / 10 (70B) and 8 / 10 (GPT-4.1-mini).

Three specs failed for every generator (002, 004, 006). They look like **spec problems**:
- 002 puts three top-up labels into one message;
- 004 asks for `age_limit` as DONE;
- 006 asks for two refusals with no other content.

These specs came from the old state-first sampler of the timing-batch script.

Per-spec outcomes (K = kept by Claude, R = automatically accepted but rejected by Claude, F = original spec failed):

| Spec | 8B | 70B | GPT | | Spec | 8B | 70B | GPT |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 001 | R | K | K | | 011 | K | K | F |
| 002 | F | F | F | | 012 | K | K | K |
| 003 | F | K | K | | 013 | F | R | K |
| 004 | F | F | F | | 014 | F | K | F |
| 005 | K | K | K | | 015 | R | K | K |
| 006 | F | F | F | | 016 | F | K | K |
| 007 | K | K | K | | 017 | F | F | K |
| 008 | F | F | K | | 018 | R | K | K |
| 009 | R | R | R | | 019 | K | K | K |
| 010 | R | R | K | | 020 | R | K | R |

## 2. Verifier: self-verification and state-dependent errors

The label verifier is Llama 3.3 70B for all three runs, so the 70B run was **self-verified**.

| | 8B | 70B (self) | GPT-4.1-mini |
| --- | --- | --- | --- |
| Attempts that reached the verifier (passed every model-free check) | 68 / 154 | 53 / 87 | 82 / 103 |
| Verifier pass rate among those | 25% | **38%** | 24% |
| Verifier missed an intended DONE request | 13 / 31 (42%) | 7 / 16 (44%) | **30 / 38 (79%)** |
| Verifier missed an intended DECLINED request | 10 / 26 | **25 / 36** | 16 / 34 |
| Rejection only because the verifier added extra labels | 5 | 2 | **18** |
| Rejection only because the verifier dropped DONE request(s) | 4 | 2 | **13** |

Reading the rejected messages shows that **many rejections are verifier errors, not generator errors**. Examples:
- **A DONE request is dropped:** "I successfully exchanged euros to dollars using the mobile app, so that part is all
  set", with a declined card payment in the same message. The verifier lists only the declined payment, for both
  GPT's and 70B's version.
- **Clear text is mislabelled:** "a withdrawal that shows on my account but I never made" is labelled
  `declined_cash_withdrawal`.
- **Requests are invented** from background detail. This happens most often for GPT, whose messages are longer.

## 3. Established, preliminary, not established

**Established (from the logs, independent of judgment):**
- The automatic acceptance rates of round 3 are **not** an unbiased generator comparison:
  - the verifier is one of the candidates;
  - its error rates differ by generator and by state;
  - the evaluated spec sets differ because of replacements.
- The verifier's errors depend on the state: it drops many resolved (DONE) requests and, for 70B text, many refusals.
  As a hard filter it therefore **selects data by state**, which biases the training data for the very variable we
  study. This is a problem of the pipeline, whichever generator is chosen.
- Rejected attempts dominate cost: 56–77% of each run's cost (§4). Verifier false rejections inflate it.
- On the matched specs, Llama 3.1 8B passed the automatic checks least often (11 / 20 original specs) and needed the
  most attempts per accepted message (9.1).

**Preliminary (single reviewer, not blind to generator, small n):**
- **The "kept" counts rest on Claude's judgment.** Claude reviewed each generator's folder knowing which generator
  produced it, so the review was not blind, and there was one reviewer. On the matched subset the difference between
  70B and GPT-4.1-mini (8 vs 8 of 10) is nil. The 8B's lower keep rate (4 / 10) is consistent across measures, but
  not established at this n.
- **Lengths differ.** Median words, k = 1 / 2 / 3: 8B 36 / 63 / 70, 70B 15 / 36 / 47, GPT 27 / 46 / 76.
  These are measured, but whether 70B's short messages are a problem for the research is a judgment.

**Not established:**
- That the prompt fix improved the 8B. Round 2 (29% kept) and round 3 (35% kept) used different specs, different
  checks (paraphrase rule, length minimums) and different replacement behaviour. The claim made earlier is withdrawn.
- **Semantic and state correctness** of any generator's output. Only topic labels were checked automatically, and the
  blind rating sheet in `compare/` asks about naturalness only, on messages already filtered.
- **Counterfactual capability.** No generator in round 3 produced CONTRAST_EDIT or REWORD_EDIT output. The research
  question (CF vs standard training) depends on valid minimal pairs, state-preserving rewords and no surface-cue
  shortcuts, and none of these were measured.

## 4. Cost breakdown (measured components, projected units)

Measured in round 3 (GENERATE mode only):

| | 8B | 70B | GPT-4.1-mini |
| --- | --- | --- | --- |
| Generation calls / cost per call | 154 / $0.00027 | 87 / $0.00014 | 103 / $0.00055 |
| Verifier calls / cost per call | 68 / $0.00010 | 53 / $0.00010 | 82 / $0.00010 |
| Cost of accepted outputs | $0.0042 | $0.0027 | $0.0121 |
| Cost of rejected outputs (retries) | $0.0378 (77%) | $0.0099 (56%) | $0.0446 (69%) |
| Verifier cost | $0.0071 (14%) | $0.0051 (29%) | $0.0080 (12%) |
| Total / per accepted record | $0.049 / $0.0029 | $0.018 / $0.0009 | $0.065 / $0.0032 |
| Attempts per accepted record | 9.1 | 4.3 | 5.2 |

Planned generation units at base sizes (plan §3.1, §4.1):

| Mode | Units | Pools |
| --- | --- | --- |
| GENERATE, standard and zero-request | 3,260 | dev tuning 60, dev eval 100, pilot 1,000, S/CF shared first versions 1,500, test 300, Model A zero-request 300 |
| GENERATE, contrast-pair originals | 125 | dev eval 25, test 100 |
| REWORD_EDIT | 1,500 | S arm second versions |
| CONTRAST_EDIT | 1,625 | dev eval 25, CF arm 1,500, test 100 |
| PROBE_EDIT | 70 | dev eval 20, test 50 |
| **Base total** | **6,580** | optional matched pilot +450 (150 each of GENERATE / REWORD / CONTRAST) |

Naive projection at the measured cost per accepted record, if edit modes cost and pass like GENERATE:
8B ≈ $19, 70B ≈ $5.8, GPT-4.1-mini ≈ $21 (base). **This projection is not reliable.** Edit-mode cost and
acceptance were not measured: edit prompts carry the original message, and CONTRAST_EDIT passed 8 of 9 for the 8B in
an earlier test. The verifier's false rejections also inflate every rejected-output line. Spent so far on the project:
**$0.61** (ledger, 3,181 calls).

## 5. Smallest additional experiment for a defensible choice

Estimated cost below $0.40. Nothing is run until the team agrees.

**E1. Fix and calibrate the verifier before using it to compare anything.**
- **Prompt:** state explicitly that already-resolved and refused requests are requests, and that background detail is
  not.
- **Two verifiers, both run on every candidate output:** Llama 3.3 70B and GPT-4.1-mini. Report the full
  generator × verifier table. Self-verification bias then shows directly, as the diagonal against the off-diagonal.
- **Calibration** against human gold: the round-1 messages both annotators finished and the 8 round-2 messages, once
  annotated. Report each verifier's label accuracy and its miss rate by state.
- **Filter rule:** a model rejects only on a topic error that **both** verifiers agree on. Disagreements go to human
  review. The verifier never filters by state.

**E2. A matched standard-message test.**
- 30 new specs from the label-first sampler, the same for every generator.
- **No replacements**, and the same attempt budget per spec (5).
- Measure: spec success within budget, cost per success, length, and verifier agreement.

**E3. A counterfactual test, which the research question needs.**
- **Inputs:** 15 base messages that come from no candidate generator: Claude's hand-written examples plus the
  human-approved round-2 messages.
- **Task:** each generator produces, for each base message, one CONTRAST_EDIT (one target intent's state changes) and
  one REWORD_EDIT (all states unchanged).
- **Model-free measures:**
  - the edit is non-empty;
  - its size is under control (token edit distance against the original);
  - the evidence spans of the non-target intents are preserved;
  - the **cue-only rate**: the share of contrast edits whose entire diff consists of cue-lexicon phrases, as a
    surface-cue shortcut risk;
  - for rewords, no cue-lexicon phrase is added or removed.

**E4. Human evaluation, blind to generator, with intended labels shown.**
- **Sample:** 6 standard messages + 6 contrast pairs + 6 rewords per generator (54 items), drawn **before** any
  model filtering, so filter effects are visible.
- **Questions, yes/no each:**
  - "Does the text support each intended label and state?"
  - for pairs: "Is the only change the intended state change?"
  - for rewords: "Are all states unchanged?"
  - "Natural?"
- **Effort:** about 20 minutes each.
- **Claude's own review** of the same items is done **blind** (shuffled, generator hidden) and compared with the
  team's ratings.

**Decision rule, agreed before seeing results:**
- Rank generators by the human-rated **validity** of contrast pairs and rewords (E4) first, then by standard-message
  validity, then by cost per valid unit (E2/E3).
- Naturalness breaks ties only.
- A generator is eligible only if its projected cost per valid unit fits the existing cap at the existing sizes.

**The `compare/` rating sheet:** it measures naturalness only, on filtered messages (point 4 of the review). It can
still be filled in as a calibration of Claude's naturalness judgment, but it does not decide the generator. E4
replaces it for the decision.

> **Next (2026-12-06):** revised minimal experiment proposal, pending team approval: [generator_experiment_proposal_v2.md](generator_experiment_proposal_v2.md).
