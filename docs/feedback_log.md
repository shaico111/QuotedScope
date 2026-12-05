# QuotedScope — Feedback Log

## 1. Lecturer feedback on the proposal presentation

- **Source:** spoken feedback from the lecturer at the proposal presentation, class recording, approx. 00:13:00–00:17:52. The original was in Hebrew; below is an English paraphrase.
- **Recorded by:** Shai and Liza.
- **Plan response:** MIDTERM_PLAN.md v4.x, §1.2.

| # | Feedback (paraphrase) | Action taken | Where |
| --- | --- | --- | --- |
| F1 | "Already done vs. now" alone risks a model that only finds where "last week" appears in the first or second sentence | Several attribute dimensions; held-out cue phrases, misleading-cue probes and contrast pairs; RQ2 tests cue reliance directly | Plan §1.1, §3.3, §4.4 |
| F2 | Treat it as mixed / multiple-intent detection; BANKING77 assumes one intent per text | The task detects a **set** of 0–3 intents | Plan §1.1 |
| F3 | Each detected intent gets labels on a few dimensions: already done, want / don't want, now / later, open / closed | Status (done/open), polarity (want/not_want), timing (now/later) | Plan §1.1 |
| F4 | Keep it to about three or four label dimensions; no hundreds of variations or exotic edge cases | Three dimensions, four leaf states; relations between intents left out of scope | Plan §1.1 |
| F5 | Not every message has two intents: none, one or three in different states | k ∈ {0, 1, 2, 3} | Plan §3.3 |
| F6 | Generate longer, natural texts from BANKING77, like a turn in a phone call | 20–120-word turns in phone, chat and email styles | Plan §3.3 |
| F7 | One model detects which intents are present; a separate model tags each aspect | Model A (detector) + Model B (tagger) | Plan §4.2 |
| F8 | Report how well the intents were found, where the status was wrong, and which statuses were easy or hard; show 2–3 examples, not 20 and not only one | Metrics, two-level error analysis, three worked examples | Plan §4.4, §5 |

## 2. Course reviewer bot (pre-submission reviews of the plan)

| Version | Verdict | Main points |
| --- | --- | --- |
| v1 | Not approved | 10 must-fix items (explicit RQ, formal training conditions, pilot task, data separation, generation spec, annotation protocol, baselines, metrics, feedback tracking, schedule) |
| v2 | Not approved | R1–R4 (circular D0 filter, duplicate scope, pair validation, dependencies) |
| v3 | Approved | Single-intent design, superseded by v4 after the lecturer's feedback |
| v4 | Not approved | R1–R6 for the reframed design |
| v4.1–v4.8 | Approved with minor items | Fixed in each following version (see plan §10) |
| v4.9 | Fully approved | No remaining issues |

The bot's approval is a pre-submission check, not an official instructor decision.

## 3. Open items to raise with the lecturer

- Confirm the interim and final presentation slots and the submission cutoff.
- Confirm that two fine-tuned DistilBERT models (detector + tagger) meet the course's trained-model requirement.
