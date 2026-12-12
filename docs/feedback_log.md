# QuotedScope — Feedback Log

## 1. Lecturer feedback on the proposal presentation

- **Source:** spoken feedback from the lecturer at the proposal presentation, class recording, approx. 00:13:00–00:17:52. The original was in Hebrew; below is an English paraphrase.
- **Recorded by:** Shai and Liza.
- **Plan response:** MIDTERM_PLAN.md v4.x, §1.2. "Plan §" in the tables below refers to that file, now kept in the history: [MIDTERM_PLAN.md at 388eac9](https://github.com/shaico111/QuotedScope/blob/388eac9/MIDTERM_PLAN.md).

| # | Feedback (paraphrase) | Action taken | Where |
| --- | --- | --- | --- |
| F1 | "Already done vs. now" alone risks a model that only finds where "last week" appears in the first or second sentence | Several attribute dimensions; held-out cue phrases, misleading-cue probes and contrast pairs; RQ2 tests cue reliance directly | Plan §1.1, §3.3, §4.4 |
| F2 | Treat it as mixed / multiple-intent detection; BANKING77 assumes one intent per text | The task detects a **set** of 0–3 intents | Plan §1.1 |
| F3 | Each detected intent gets labels on a few dimensions: already done, want / don't want, now / later, open / closed | Status (done/open), polarity (want/not_want), timing (now/later) | Plan §1.1 |
| F4 | Keep it to about three or four label dimensions; no hundreds of variations or exotic edge cases | Three dimensions, four leaf states; relations between intents left out of scope | Plan §1.1 |
| F5 | Not every message has two intents: none, one or three in different states | k ∈ {0, 1, 2, 3} | Plan §3.3 |
| F6 | Generate longer, natural texts from BANKING77, like a turn in a phone call | 20–120-word turns in phone, chat and email styles | Plan §3.3 |
| F7 | One model detects which intents are present; a separate model tags each aspect | Model A (detector) + Model B (tagger) | Plan §4.2 |
| F9 | (on the success-criterion slide) A pre-set "≥ 5 pp" gain is not relevant: we expect a change but do not know its size | H2 made directional; effect sizes reported as estimates with 95% CIs; the 2 pp tolerance also removed | Plan §1.1, §4.4 (v4.17) |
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
| v4.10–v4.12 | Approved with minor items | OpenRouter compute change: W1–W8, X1–X4, Y1 |
| v4.13 | Fully approved | No remaining issues |
| v4.14–v4.15 | Approved with minor items | Second peer review applied: Z1–Z6, AA1–AA2 |
| v4.16 | Fully approved | No remaining issues |
| v4.17 | Fully approved | Directional H2 after lecturer feedback F9; no remaining issues |

The bot's approval is a pre-submission check, not an official instructor decision.

## 2b. Course bots on the Dec 10 pipeline (2026-12-10)

**Midterm Report Reviewer** on `docs/MIDTERM_REPORT_DRAFT.md` (v1).

- **Verdict:** "not ready yet, ready after targeted revisions".
- **Accepted:** 77 → 12 topics, closing the failed pilots, the writer + blind-reader generation, one seed for now, probes postponed, an inconclusive RQ2, and withholding dev examples until the annotation is frozen.

| Item | Request | Response |
| --- | --- | --- |
| M1 | Human validation; agreement before adjudication; re-score all systems | 11 Dec, notebook 05 (`scripts/qs/review.py`) |
| M2 | Real examples (train) now; dev successes and failures after the freeze | Report v2 §3.2: real k = 3, k = 0, base→S→CF and rejected examples |
| M3 | Make the 12-topic scope explicit; Model A outputs; zero / out-of-scope rules; the cap of 3 | Report v2 §1, README |
| M4 | Generated-data quality and leakage audit | `corpus_audit` (notebook 03): 0 invalid records, 0 duplicates or near-duplicates between families, 0 source overlap |
| M5 | Actual training configurations; arms alone or with train_main | Report v2 §4 table: S and CF trained on their arm alone; B main not volume-matched |
| M6 | Verify the S/CF controls | 135/135 families pass every control; remaining differences reported |
| M7 | Exact tuple set, supports, bootstrap details, 2×2 pair counts, standard-set change | Report v2 §5; `rq2_summary`; `results/run1/` |
| M8 | Six unsupported wordings | Corrected: 32/45 LATER→NOW; messages vs pairs; global τ; measured tokens (max 95, 0 truncated); "BANKING77 source dev_eval partition"; qualified claims |
| M9 | Final evaluation plan safeguards | Report v2 §6: dev stays development; human test frozen 12-20; RQ2 procedure defined; joint base/S/CF audit |

**Repo Submission Validator** on a snapshot of the working tree.

- **Verdict:** "significant revision required". The design is good, but a clean clone could not run the notebooks.

| Item | Request | Response |
| --- | --- | --- |
| Critical | Undocumented BANKING77 preparation, manual curation and baseline checkpoint | README "Run it from a clean clone"; `preflight()` in notebooks 01, 02 and 04; documented `curation.json` format |
| Major | Incomplete requirements; README mixes plan and state; Windows-only interpreter | Pinned notebook and test packages; README rewritten; `sys.executable` |
| Moderate | Root search can loop; test needs data; no `.env.example`; key read only from `.env`; stale API docstring; cache keyed by item id | Guarded; the test skips without data; `.env.example` added; environment variable supported; docstring updated; README rule "new prompt = new RUN name" |
| Moderate | No public aggregate results | `results/run1/` via `publish_results` (aggregates only) |
| Before final | Visual abstract, team contributions, data card, licence file, inference example | Listed in the README; open |

## 2c. Midterm Report Reviewer, second review: report v2 with 9 figures (2026-12-10, evening)

We ran a new chat, uploaded the report and the EDA and result figures, and asked for a strict item-by-item check against the midterm guide.

**Verdict:** "significant revision required" for presentation readiness. The bot rated the technical work strong and the EDA "sufficient … and meaningfully interpreted". The checklist came out at 7 of 10 met and 3 partly met, with none missing. The open items are **actual model outputs and evaluated-model failures**, a **pipeline diagram**, an **RQ2 figure**, and **numerical reconciliation**.

We checked each numerical claim against the data:

| Bot claim | Check | Action |
|---|---|---|
| B main has 315 instances, but §4 says 305 | **True**: training used 315; 305 is a typo in the report | fix §4 |
| Base acceptance 92% vs about 93.5% in Fig 7 | Both correct, different populations: 92% is train only (184/200), 93.5% is all pools (316/338) | label the population |
| The single-intent baseline scores 0 on 5 topics, not 6 | **True** | fix §5 |
| k ≥ 2 share: train_main is 58.2%, not 59% | **True** (107/184) | fix §3.5 |
| Source median 10 vs 9 words | Different populations: all 9,005 train-pool utterances vs the 594 used as generation sources | label the population |
| "No state shift" is too strong | **True**: dev_tune DECLINED is 17% vs about 9% in train | reword |
| Accepted 636 vs 574 audited vs 454 unique training messages | Reconciles: 636 − 24 S and 1 CF without a complete family − 5 dev pair halves without a partner − 32 removed in curation = 574 | add a reconciliation table |
| "Always NOW" scores 57/99 = 57.6%, above the intent majority (55.6%) | **True** | add as a baseline |
| "Trained and tested with human-validated evaluation data" | Premature until Dec 11 | reword |
| Fig 4b missing | Not attached (upload limit of 10 files); it is in the repo | — |

**Still open:**
- Pipeline and generation diagrams.
- RQ2 figure and an exact-set-by-k figure.
- A real DECLINED example.
- A logged inference example (message → Model A scores → Model B attributes → tuples).
- 2–3 successes and failures after the freeze.
- Clarify macro-F1 label population, state reconstruction at inference and the zero-intent definition.
- Report CF's lower exact tuple-set accuracy next to its higher tuple F1.

## 3. Peer review of task 1 (Liza, via ChatGPT, 2026-12-05)

Each point was checked before acting on it.

| Point | Checked | Action |
| --- | --- | --- |
| Zamula & Loskutov (2026) exists; 96% / 0.676 / 0.78 are correct | ✅ verified from the publisher PDF; also found that the LLM and encoder were insensitive to quotes | Restored in the plan with that nuance |
| Mannekote et al.: COLING 2025, five authors | ✅ confirmed later from the published PDF | Cite COLING 2025 |
| Gardner et al.: Findings of EMNLP 2020 | ✅ ACL Anthology | Updated |
| PRESTO: EMNLP 2023 | ✅ confirmed later from the published PDF | Cite EMNLP 2023 |
| Qwen2.5-1.5B-Instruct is Apache-2.0 | ✅ HF model card | Updated |
| Retries reuse the same seed | ✅ real issue | Seed now derived from record_id + attempt; attempt logged |
| Returned labels not checked against the spec | ✅ real issue | Added a spec-match check |
| README tense; WORK_PLAN review wording | ✅ | Fixed |
| Literature .docx on main but not on midterm | ✅ | main merged into midterm |

## 3b. Second peer review (Liza, via ChatGPT, 2026-12-05)

| Point | Assessment | Action |
| --- | --- | --- |
| Prompt builds messages only from scratch; contrast pairs and probes need edit instructions | ✅ valid: without edit modes, a "pair" could differ in more than one state | GENERATE / CONTRAST_EDIT / PROBE_EDIT modes in the prompt and plan §3.3 |
| "DECLINED" is ambiguous with BANKING77's `declined_*` labels; "open = still relevant" conflicts with "not completed" | ✅ valid and important | Rule and example added to the guide and plan §1.1; timing batch must include such a case |
| Tasks 9–10 depend on Model A even though a clause-split fallback exists | ✅ valid | Tasks 9–10 accept either pipeline; slides name the pipeline used |
| Report metric support (≈ 175 instances, labels present, zero-intent counts) | ✅ valid | Plan §4.4 "Evidence size" |
| Novelty wording should match the (not yet logged) search | ✅ valid | Conservative wording until the search log exists (task 1b) |
| Show one measured example on slide 2 | ✅ reasonable | Plan §7, slide 2 |
| Mannekote COLING 2025, PRESTO EMNLP 2023, Zamula pp. 140–148 | ✅ confirmed from the published PDFs | References updated to published versions |

## 4. Compute decision (2026-12-05)

The 48 GB workstation is not available. Generation runs through OpenRouter (Llama 3.1 8B, pinned bf16 provider, budget ≤ $10); all training and local inference run on the team's RTX 4080 (16 GB). Provider availability, precision and parameter support were checked on OpenRouter's endpoint list on 2026-12-05; a smoke test in task 3 confirms them before any dataset is generated.

## 5. Open items to raise with the lecturer

- Confirm the interim and final presentation slots and the submission cutoff.
- Confirm that two fine-tuned DistilBERT models (detector + tagger) meet the course's trained-model requirement.
