# Task 3 — Smoke Test, Cue Reservation and Timing Batch

Date: 2026-12-05. Plan: MIDTERM_PLAN.md §3.3, §3.4, §6 task 3.

**Current status, 2026-12-06.** The curated annotation round is stopped. A single stronger candidate was tested
on the frozen assignments and also failed. No new annotation is pending. Production is paused. See the
[generator eligibility closeout](stronger_candidate_closeout.md), [local fallback benchmark](local_fallback.md)
and [size and cost planning](../../docs/sizes.md). The sections below retain the original smoke-test history.

## Done

| Step | Result | Details |
| --- | --- | --- |
| API smoke test | ✅ all checks passed | [smoke_test.md](smoke_test.md) |
| Held-out cue reservation | ✅ 10 phrases reserved for test only | [cue_reservation.md](cue_reservation.md); `configs/cue_pools.yaml` |
| Timing batch generation | ✅ 19 messages accepted (run 5) | `scripts/task3_timing_batch.py`; see below |
| Blind annotation package | ✅ ready | [annotation/](annotation/) — one CSV per annotator, different orders |

Total API spend for task 3 (all runs, incl. the smoke test): **$0.043** for 276 calls (`data/api_ledger.jsonl`).

## Update — annotation round 1 stopped, round 2 generated (2026-12-05)

The team stopped round 1 partway: labels were too obvious and NOW was nearly always marked with an urgency phrase.
Findings, generator changes and the round-2 batch (`annotation_r2/`, 15 messages) are in
[annotation_round1_findings.md](annotation_round1_findings.md). The recommendation is to add a model-based
label-support check before any more human annotation. How to confirm the label types: `docs/label_types_review.md`.

## Historical handoff checklist (superseded)

1. **Shai and Liza annotate independently** (`annotation/annotation_shai.csv`, `annotation/annotation_liza.csv`; instructions in `annotation/README.md`). Do not open `data/generated/` before both are done: it contains the intended labels and is kept out of git until then.
2. **Confirm the draft label-type table** `configs/label_types.yaml` (see finding 3) — especially the lines marked `# check`.
3. **Local-fallback benchmark** (plan §3.3 check 5) needs a Hugging Face login with access to Llama 3.1 8B; not run yet.
4. Then: agreement (κ), annotation time per message, and the joint backend + size decision → `docs/sizes.md` → design lock (task 1b), including a reviewer-bot round for the changes below.

## What the timing batch taught us (5 runs)

| Run | Change from previous run | Attempts | Accepted (of 20) | 1st-attempt acceptance | Main rejection reasons |
| --- | --- | --- | --- | --- | --- |
| 1 | — (prompt v1 as drafted) | 33 | 0 | 0% | spec_match 33 — all on the first spec; replacements were used up on it |
| 2 | per-state cue suggestions instead of the full cue list; "ONLY the listed requests" rule; one replacement per spec | 76 | 13 | 17% | spec_match 39, word_count 21 |
| 3 | length depends on k; separate zero-intent template; **label-type compatibility** | 55 | 14 | 38% | spec_match 38 (all six k = 1 specs failed) |
| 4 | *invalid*: the request-count placeholder was not filled (script bug); kept for the record | 53 | 16 | 36% | — |
| 5 | explicit request count ("exactly ONE request — no more"; no "a few things") | 35 | **19** | **57%** | spec_match 10, word_count 3, spans 2, reserved cue 1 |

Logs of every run are kept (`attempts_run*.jsonl`, `summary_run*.json`). Each run used new specs or prompts, so runs are not directly comparable; the trend is what matters.

### Findings

1. **The generator invents extra requests.** Llama 3.1 8B padded messages with requests that were not asked for ("I'd like to discuss a few things…"), especially single-request messages and long messages. The model-free `spec_match` check caught all of these because the generator also labels what it wrote. Remedies that worked: suggest only 2–3 cues that fit each request's state instead of the full cue list, forbid any other topic, and state the exact number of requests.
2. **Length must depend on the number of requests.** Independent 20–60 / 61–120-word ranges forced padding (one request, long message) or cramming (three requests, short message). New ranges: k = 0: 15–50, 1: 20–60, 2: 35–90, 3: 50–120 words.
3. **Not every state fits every label.** Uniform state sampling produced incoherent specs such as `transaction_charged_twice` → DECLINED. Draft rule (`configs/label_types.yaml`): 25 *action* labels allow all four states; 38 *problem* and 14 *info* labels allow DONE, NOW and LATER only. DECLINED is therefore drawn only from action labels.
4. **Zero-intent messages need their own prompt.** The request-oriented template made the generator invent requests (it read "banking hard negative" as "I've been banking hard"). A separate plain template (`GENERATE_ZERO`) fixed this.
5. **Automatic checks are necessary but not sufficient.** Some accepted messages are contradictory or contain vague extra issues (e.g. a refund "still missing" and "already resolved" in the same message). These are exactly the cases the blind human review must reject — the timing batch will show how often.
6. **Cost is not a constraint.** ≈ $0.00016 per attempt; at the run-5 rate (≈ 54% of all attempts accepted), 7,050 messages would cost about $2.1, well under the $10 cap.

### Changes to carry into the design lock (task 1b) and the plan

- Prompt v1 (provisional): per-request state meaning and cue suggestions, exact request count, "no other requests / no 'a few things'" rule, `GENERATE_ZERO` template for k = 0.
- Plan §3.3: word ranges by k instead of two independent bins; state sampling restricted by label type (`configs/label_types.yaml`).
- Script: one replacement per spec, then move on; annotation package from ≥ 18 accepted messages.

These change the generation specification, so they go to the course reviewer bot together with the design lock.
