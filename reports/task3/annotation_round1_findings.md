# Task 3 — annotation round 1 (partial) and the round-2 batch

Date: 2026-12-05. Round 1 was stopped partway: Shai annotated 8 of 19 messages, Liza 10 of 19; 6 messages were
annotated by both. The per-item comparison below covers **only messages that both annotators have finished**, so the
remaining items stay blind.

## What the annotators reported

1. **The labels are too obvious.** Messages often name the BANKING77 label almost word for word ("my cash withdrawal
   was declined", "exchange charges"). Measured on all 19 messages: in 12 of 34 intents, every content word of the
   label appears in the message, and in 29 of 34, at least half do.
2. **NOW is nearly always marked explicitly.** "Could you look into that for me now?", "as soon as possible", "right
   away": 10 of 19 messages contain an urgency phrase, i.e. almost every message with a NOW request. A request with no
   timing at all (the most common real case, and NOW by our convention) almost never appears.
3. **Unnatural or contradictory content** (naturalness "not ok" on 3 of Shai's 8): disconnected small talk ("just got
   back from my morning coffee"), uncertain recollections ("I think I recall we had an issue with SWIFT transfers"),
   behaviour no customer would show ("give me the exchange rate, but not until next month").
4. **Annotation time:** Shai ≈ 2–15 min per message (mean ≈ 8.6), Liza ≈ 1 min per message. This gap needs discussion
   before the size decision: full blind annotation at 8 min per message is far beyond the review budget.

## What the comparison with the intended labels showed (6 messages done by both)

| Issue | Example | Effect |
| --- | --- | --- |
| Text supports a **different label** than the one generated | Generator: `top_up_by_bank_transfer_charge`; text is about SWIFT transfers (annotators: `unclear` / `failed_transfer`). Generator: `wrong_amount_of_cash_received` / `card_acceptance`; both annotators: `pending_cash_withdrawal` / `card_not_working`. | The generator labels its own text, so `spec_match` cannot catch this. Only humans (or a separate checker) can. |
| DECLINED that reads as a postponement | "Please don't freeze it **yet**" for `compromised_card` → both annotators: want (now / later). | DECLINED must be a firm refusal; `compromised_card` may not be an action label at all. |
| DONE that still asks for something | "I would like to **confirm** that the issue … is no longer an issue" → Shai: open/now, Liza: done. | DONE must not ask the bank to do anything. |
| Ambiguous LATER cue | "not urgent, but whenever you've got a moment" → Shai: now, Liza: later. | Removed from the LATER cue pool. |
| Confusable labels | `card_delivery_estimate` (generated) vs `card_arrival` (both annotators). | Annotation-guide rule needed. |
| Agreement where the text was clear | `card_acceptance` NOW + `verify_my_identity` DONE: full agreement. | — |

## Changes made (generator, round 2)

- **Implicit NOW** (60 % of specs with a NOW request): NOW requests are plain requests with no timing or urgency
  words anywhere in the message. Checked by `now_implicit` (regex on now / today / right away / as soon as possible /
  urgent / quickly / …).
- **Label paraphrase** (70 % of intents): the message must not contain all content words of the label. Checked by
  `label_paraphrased`.
- **Firm DECLINED:** a DECLINED evidence span may not contain "for now / yet / at this time / at the moment"
  (`declined_final`).
- **Clichés:** no salary / payday (it appeared in 6 of 16 messages in an intermediate run); no "I hope you're…"; no
  "a few things" in single-request messages (`no_filler`). The cues "once my salary comes in" and "not urgent,
  whenever" were removed from the pools.
- **Prompt rules:** stay on the labelled topic; a DONE request asks for nothing; describe requests in the customer's
  own words.

Code: `scripts/qs/generation.py` (shared helpers, also used by `generate_pool.py`), `scripts/task3_timing_batch.py
--round 2`, `prompts/generate_v1.txt`, `configs/cue_pools.yaml`.

## Round-2 batch (t3b-*)

5 runs (logs `attempts_run1..4.jsonl` and the final `attempts.jsonl`, in `data/generated/task3_timing_batch_r2/`),
total ≈ $0.10. Final run: 15 of 20 accepted, 101 attempts (≈ 15 % accepted per attempt; round 1 run 5: 54 %).
Package: `reports/task3/annotation_r2/`.

- **Fixed:** no message with a NOW request contains an urgency phrase (round 1: almost all did), and labels are
  paraphrased ("a temporary card that I can use online", "the code to access the app").
- **Not fixed, and partly made worse by the paraphrase pressure:** by Claude's own reading, about 5 of the 13 messages
  that contain requests have a label the text does not really support (e.g. "my payment for a bill wasn't processed"
  labelled `transfer_not_received_by_recipient`; "top up with contactless" labelled `apple_pay_or_google_pay`), or a
  state that reads differently ("I don't need to verify anymore, it's already been taken care of" labelled DECLINED).

## Recommendation

Do **not** annotate round 2 by hand yet. Model-free checks cannot tell whether the text supports the label, and with
Llama 3.1 8B that is now the main failure. Add one automatic **label-support check** before humans see a message: a
stronger model via OpenRouter receives only the message and the 77 labels, annotates it blind, and the message is
accepted only if its (label, state) pairs match the spec. Expected cost is under $1 for all pools. This changes the
generation specification (plan §3.3), so it goes into the task-1b design lock and its reviewer-bot round, together
with the round-1 changes above.

## Update — label-support verifier added (approved by the team, 2026-12-05)

Implemented in `scripts/qs/verifier.py` with `prompts/verify_v1.txt`:
- **Model:** Llama 3.3 70B via OpenRouter, pinned to DeepInfra fp8, temperature 0.
- **Input:** the message and the 77 label names only, never the spec.
- **Hard filter:** the verifier's set of labels must equal the spec's. States are only flagged, never filtered.

It runs last, after every model-free check, in both `generate_pool.py` and `task3_timing_batch.py --round 2`.

**Validation on the 34 existing timing-batch messages ($0.003):**
- It rejected every message whose topic Claude or both annotators had disputed: the SWIFT transfer, the off-topic virtual card, the unpaid bill, "top up with contactless".
- On the messages both annotators finished, it chose the same labels both of them chose, including the three cases where both disagreed with the generator (`card_arrival`, `pending_cash_withdrawal`, `card_not_working`).
- Results: `data/generated/verifier_validation.json` (local).

**Generation with the verifier (same 20 round-2 specs):**

| Generator | Attempts | Accepted | Main rejections | Notes |
| --- | --- | --- | --- | --- |
| Llama 3.1 8B (plan), run 6 | 176 | 11 / 20 | spec match 53, implicit NOW 30, paraphrase 27, verifier 20 | skewed: 9 of 26 intents DECLINED, 2 LATER |
| Llama 3.1 8B, run 7 (+ "be specific", minimum-length rule) | 192 | 9 / 20 | spec match 48, word count 39, implicit NOW 26, paraphrase 21, verifier 16 | |
| Llama 3.3 70B (experiment), run 1 | 217 | 4 / 20 | word count 126 (all too short), verifier 75 | never mislabels its own text (0 spec-match failures); over-paraphrases until the topic is gone ("my digital payment method") |
| Llama 3.3 70B, run 2 (+ the two rules) | 56 (cut off) | 0 | verifier 42 | |

**What this shows:**
- The verifier finds real topic drift.
- An exact match on BANKING77's 77 fine-grained labels is stricter than our own annotators. Most rejections fall inside near-duplicate label families: `virtual_card_not_working` / `card_not_working` / `getting_virtual_card`, and `declined_transfer` / `transfer_not_received_by_recipient` / `pending_transfer`. The same families appear in `docs/annotation_guide.md` §8, where we agreed to expect disagreement.
- A few obscure labels (`verify_top_up`) fail on almost every attempt.

Decision pending with the team: how the verifier treats confusable families, and which generator to use.

**The round-2 sheets in `annotation_r2/` (committed earlier) were generated without the verifier and are superseded. Do not annotate them.**

## Round-2 batch, final (2026-12-06): ready for annotation

Generator Llama 3.1 8B, with every check including the verifier and its label families; replacements redraw labels;
two spec sets (40 specs). Results:
- 467 attempts, $0.12;
- 28 specs accepted (70%);
- the first 20 accepted messages form the blind package in `annotation_r2/`.

Composition: k = 0/1/2/3: 2/7/8/3; states DONE 8, DECLINED 9, NOW 9, LATER 6. This batch was generated before the
label-first sampler, so DECLINED is over-represented; that is acceptable for measuring time and agreement.

Claude's read of the 20, before annotation:
- About 15 are clean, including several implicit-NOW requests and refusals that name their action.
- About 5 are weak: a DONE request that still asks for a check; a contradictory virtual-card message; two
  refusals softened by "right now" / "today", which the firm-DECLINED check missed because the words were outside
  the evidence span; and one vague transfer message.
- Three of the five carry automatic flags (family match or verifier state disagreement). The flags are kept in
  `data/generated/` and are not shown to annotators.

After annotation: compare the flags with the annotators' disagreements, to see whether flags predict human
rejections.

## Claude's pre-annotation review of round 2 (2026-12-06, at the team's request)

The team found incoherent messages in the 20-message package ("my card was declined" + "the store confirmed the
transaction went through"; thanking the bank for helping a neighbor). From now on Claude reads every message itself
before it reaches the annotators.

Result for all 28 accepted messages: **8 kept, 20 rejected**. The package in `annotation_r2/` now holds the 8.

| Rejection reason | Count |
| --- | --- |
| Self-contradiction | 5 |
| Not something a real customer would send (all 5 zero-request messages, plus padding) | 5 |
| Incoherent story or nonsense request | 6 |
| Implausible content | 1 |
| Refusal softened ("at this time", "just yet", "right now"), so it reads as LATER | 3 |

Per-message reasons: `data/generated/task3_timing_batch_r2/claude_review.json` (local, blind until annotation ends).

**Conclusion.** The automatic pipeline (model-free checks + label verifier) let through mostly unusable text: only
29% of the accepted messages survive a careful read, and no zero-request message does. A coherence judge (Llama 3.3
70B, `prompts/judge_v1.txt`) caught only the grossest 4 and disagreed with the annotators' naturalness ratings on
round 1. Likely causes:
- Llama 3.1 8B under many simultaneous constraints pads and contorts; the minimum-length rule made padding worse.
- The zero-request prompt asks for content no customer sends.

Next step proposed to the team: a small blind generator comparison, rated by the annotators.

## Round 3 — generator comparison with the fixed prompt (2026-12-06)

The prompt fixes are shared by all three generators: one consistent situation, no filler, length as a guide, two
rotating hand-written examples, realistic zero-request situations, a softer phrase-level paraphrase check, and lowered
length minimums. All three generators ran on the same 20 specs. Every automatically accepted message was read by
Claude under the same standard as the round-2 review.

| Generator | Accepted automatically | Kept by Claude | Median words (k = 1 / 2 / 3) | Run cost | Cost per accepted spec |
| --- | --- | --- | --- | --- | --- |
| Llama 3.1 8B (plan), CoreWeave bf16 | 17 / 20 | 7 (35%) | 36 / 63 / 70 | $0.049 | $0.0029 |
| Llama 3.3 70B, DeepInfra fp8 | 20 / 20 | 15 (75%) | 15 / 36 / 47 | $0.018 | $0.0009 |
| GPT-4.1-mini, OpenAI | 20 / 20 | 17 (85%) | 27 / 46 / 76 | $0.065 | $0.0033 |

Typical failures:
- **8B:** self-contradiction and nonsense requests ("received a new card last week but it still hasn't arrived").
- **70B:** coherent but short (k = 1 median 15 words, against the lecturer's call for longer natural turns), sometimes
  broken phrases, or a reference to "the first thing" when there is none.
- **GPT-4.1-mini:** natural and detailed; its rejects are subtler (an account "closed last week", then a refusal of
  transfers into it).

The verifier is Llama 3.3 70B in all three runs, so the 70B run is self-verified.

**Budget.** Projected at the run's cost per accepted spec, including verifier and retries, for the plan's ≈ 7,050
messages: 8B ≈ $20, 70B ≈ $6, GPT-4.1-mini ≈ $23. Only 70B fits the $10 cap as it stands. The 8B now costs far more
than the task-3 estimate ($2.1), because the stricter checks and the verifier multiply attempts.

**Open for the team:**
- Blind naturalness rating of 30 messages (`compare/`), which also checks Claude's review against human judgment.
- Then the choice of generator and verifier, the budget or sizes, and the local-fallback consequence. All of this goes
  into the design-lock reviewer round.

Claude's verdicts: `data/generated/task3_compare*/claude_review.json` (local).

> **Reanalysis (2026-12-06):** the acceptance and keep rates above are not an unbiased comparison (self-verified 70B, state-dependent verifier errors, replacement specs, non-blind single reviewer). See [generator_comparison_reanalysis.md](generator_comparison_reanalysis.md).
