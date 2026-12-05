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
