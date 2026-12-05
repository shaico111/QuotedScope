# QuotedScope — Midterm Report Plan (v3)

**Active Intent Classification in Single-Message Banking Support**
HIT LLM course · Authors: Liza and Shai · Plan date: 2026-12-05 · Evidence freeze: 2026-12-12 · Interim presentation: 2026-12-13

This plan maps each section of the course [midterm presentation guide](https://www.apartsin.com/teaching/guides/midterm-presentation.html) to the evidence QuotedScope will show, the artifact that produces it, its owner and its date. It separates **what exists** from **what must be produced before the evidence freeze**. Every number in the deck must come from a committed script and a logged run; empty cells in this plan are placeholders, not estimates.

> **Status legend:** ✅ done · 🔄 in progress · ⏳ planned before the interim · 🔜 after the interim
> **v2/v3 changes:** v2 addressed the ten first-round reviewer-bot must-fix items; v3 addresses the four second-round items R1–R4 (see §10).

---

## 0. Evidence status at a glance

| Guide requirement | QuotedScope evidence | Status | Owner | Due |
| --- | --- | --- | --- | --- |
| Refined definition, explicit RQ, changes explained | §1 | ✅ drafted | Shai | 12-07 |
| ≥3 papers in comparison table | §2: 6 core papers (4 on the slide, 6 in backup) + 15 supporting | ✅ review written; references to verify | Liza | 12-07 |
| Dataset with sizes, labels, splits | BANKING77 split manifest + frozen dev pairs + pilot training arms | 🔄 | Shai | 12-08 / 12-09 |
| EDA interpreted | §3.5 — four decision-driving analyses + data-quality checks | ⏳ | Liza | 12-10 |
| ≥1 credible baseline | D0 DistilBERT (fine-tuned) + Qwen zero-shot + extract-then-classify | ⏳ | Shai | 12-10 |
| Initial alternative | Matched pilot D2 vs D3 (200 messages each, 1 seed) | ⏳ | Shai | 12-11 |
| Measurable results | §5.1 tables on the frozen dev evaluation set | ⏳ | Shai | 12-11 |
| Errors grouped by cause | Two-level taxonomy §5.3 | ⏳ | Liza | 12-11 |
| Fine-tuned model under way | D0 now; pilot D2/D3; full D0–D3 × 3 seeds after the interim | 🔄 | Shai | 12-10 → 12-27 |
| Concrete examples | Real accepted, rejected, success and failure examples | ⏳ | Liza | 12-11 |
| Completion plan | §6 | ✅ drafted | Both | 12-07 |

---

## 1. Project review and refinement

### 1.1 Problem, research question, hypothesis, contribution, success criteria

- **Use case (plausible, not a measured prevalence).** A support router reads one customer message. Customers may mention a past, already-handled request next to the one that needs action now: *"My card is active now. Can you help me change my PIN?"* Routing on the past request sends the customer to the wrong queue. Indirect support: Zamula & Loskutov (2026) found quoted earlier text in 96% of 300 corporate email replies, where keyword routing degraded. We do **not** claim a frequency for banking chat; that would need real customer data, which we do not have.
- **Formal task.** Input: one English message containing two distinct BANKING77 intents, exactly one *active* (still needs action) and one *historical* (already resolved or past). Output: the active intent, one of 77 BANKING77 labels.
- **Research question.** *Does role-aware counterfactual augmentation (D3) improve a fine-tuned DistilBERT classifier's ability to select the active rather than the historical banking request, compared with equally sized composite augmentation built from the same source utterances (D2), while preserving single-intent accuracy on BANKING77?*
- **Hypothesis (not a result).** D3 raises pairwise Role-Swap accuracy over D2 by ≥5 pp (mean of 3 seeds) with a paired-bootstrap 95% CI lower bound > 0, and D3's clean BANKING77 accuracy is at least D0's minus 2 pp (an improvement is also acceptable).
- **Contribution.** (1) A controlled Role-Swap benchmark: pairs of messages that mention the same two requests in the same order but swap which one is active, so the gold label flips. (2) A matched D0–D3 augmentation comparison with fixed model and training configuration.
- **Not in scope.** Multi-turn dialogue, deployment, RAG/agents, an application UI, larger architectures.

### 1.2 Feedback received on the proposal

| Proposal feedback | Response | Evidence |
| --- | --- | --- |
| *To be filled from QS-01.* If no lecturer feedback was received in writing, the slide says so explicitly. No feedback will be invented. | — | `docs/feedback_log.md` |

### 1.3 Changes since the proposal

| # | Change | Motivation | Status |
| --- | --- | --- | --- |
| C1 | Scope narrowed to exactly one active + one historical request; "no active", "two active" and "unsupported intent" generations are rejected and logged | Clean metric; Zhang et al. (2022) on out-of-scope | Designed; applied in pilot |
| C2 | Matched D2 control (same sources, count, generator, filters) | Kaushik et al. (2020), Joshi & He (2022): volume and narrow edits confound gains | Designed (§4.1) |
| C3 | Clause-reorder control (roles fixed → label must not change) | CheckList (Ribeiro et al., 2020) | Designed; built in pilot |
| C4 | Blind review: reviewers write the requested action before seeing any label; category vs role disagreement recorded separately | Ying & Thomas (2022) BANKING77 label-noise flags | Designed (§3.4) |
| C5 | Prediction outcomes split: active / historical / third label / invalid | AGIF (Qin et al., 2020) multi-intent framing | Designed (§5.3) |
| C6 | Two attribution styles held out for test only; 40-pair human-written challenge set | HINT3 (Arora et al., 2020) | Designed |
| C7 | Paired bootstrap over pairs, seeds aggregated inside each resample | Dror et al. (2018) | Designed (§4.4) |
| C8 | RoBERTa repeat, D2b ablation, Qwen LoRA moved to optional | Two-person time and compute budget | Decided |
| C9 | Clean BANKING77 test is **not** used before the final runs; interim uses dev only | Test-access policy (§3.2) | Decided |

---

## 2. Previous work

### 2.1 Core comparison (slide shows Gardner, Kaushik, Joshi & He, Qin; full table in backup)

| Title (year, venue) | Task | Methods | Data | Metrics | Main results (as reported) | Limitations | Relation to QuotedScope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Casanueva et al., *Efficient Intent Detection with Dual Sentence Encoders* (2020, NLP4ConvAI @ ACL; arXiv:2003.04807) | Single-intent detection | USE / ConveRT encoders + classifier vs BERT fine-tuning | **BANKING77** (introduced), CLINC150, HWU64 | Accuracy | Encoder-based classifiers competitive with BERT fine-tuning, especially in few-shot settings | One intent per utterance | Label space, sources, D0 setting |
| Lampert, Dale & Paris, *Detecting Emails Containing Requests for Action* (2010, NAACL-HLT) | Request detection in email | Zone email (incl. quoted text) before classifying | Annotated email | Binary accuracy | 72.28% → 83.76% with zoning | Binary; no intent labels | Extract-then-classify baseline; span vs whole message |
| Gardner et al., *Evaluating Models' Local Decision Boundaries via Contrast Sets* (2020, Findings of EMNLP; arXiv:2004.02709) | Minimal label-changing evaluation | Expert-written contrast sets | 10 NLP datasets | Accuracy, contrast consistency | Accuracy drops of up to 25% on contrast sets | Evaluation only; manual cost | Role-Swap pair, pairwise accuracy |
| Kaushik, Hovy & Lipton, *Learning the Difference that Makes a Difference with Counterfactually-Augmented Data* (2020, ICLR; arXiv:1909.12434) | Training on label-flipping edits | Models trained on original + human-revised data | IMDb, SNLI | Accuracy, transfer | Combined original + revised data improved transfer in their experiments | Human editing cost; volume confound | D3 is an LLM-generated banking analogue; D2 controls volume |
| Joshi & He, *An Investigation of the (In)effectiveness of Counterfactually Augmented Data* (2022, ACL; arXiv:2107.00753) | When counterfactual augmentation generalizes | Theory + controlled experiments | Two crowdsourced CAD datasets | OOD accuracy | Narrow edits can suppress other robust features and reinforce spurious ones | Not intent classification | Matched D2, held-out styles, human-written pairs |
| Qin et al., *AGIF: An Adaptive Graph-Interactive Framework for Joint Multiple Intent Detection and Slot Filling* (2020, Findings of EMNLP; arXiv:2004.10087) | Multi-intent detection + slots | Graph-interactive network | MixATIS, MixSNIPS | Intent acc., slot F1, overall acc. | Improved over prior multi-intent baselines | Predicts all intents; no active/historical notion | Defines our gap and the "historical selection" outcome |

All bibliographic details and numbers are re-checked against the PDFs before the deck is locked (task 1 in §6). Supporting works (Ying & Thomas 2022; Ribeiro et al. 2020; Elazar et al. 2024; Chung, Kamar & Amershi 2023; Qiu et al. 2024; Casanueva et al. 2022; Arora et al. 2020; Chen et al. 2021; Zhang et al. 2022; Zamula & Loskutov 2026; Mannekote et al. 2025; Goel et al. 2023; Kim et al. 2020; Tack, Laban & Neville 2026 preprint; Dror et al. 2018) are listed with full references in `docs/references.md`, each with the specific design decision it informs.

### 2.2 How the review shapes decisions

- **Reused:** contrast pairs (Gardner) → Role-Swap; counterfactual augmentation (Kaushik) → D3; zoning (Lampert) → extract-then-classify; behavioral controls (CheckList) → reorder control.
- **Baselines chosen:** fine-tuned encoder (Casanueva), zero-shot LLM, extract-then-classify, plus oracle position diagnostics.
- **Standard metrics:** accuracy, macro-F1, contrast/pairwise accuracy, paired bootstrap.
- **Gap (qualified):** *Among the studies we reviewed (search on Google Scholar, ACL Anthology and Semantic Scholar for "multi-intent", "contrast set", "counterfactual augmentation" + "intent"/"banking"; log in `docs/references.md`), we did not find a benchmark that tests active-versus-historical intent selection within a single banking message using controlled role-reversal pairs.*

---

## 3. Data, generation, annotation and EDA

### 3.1 Pools

| Pool | Source | Size | Use |
| --- | --- | --- | --- |
| Train | BANKING77 official train (HF `PolyAI/banking77`, version/commit recorded), stratified 90% | ≈9,003 utterances | D0 training; **only** source pool for any training augmentation (pilot and full) |
| Dev | BANKING77 official train, stratified 10% | ≈1,000 utterances | Clean dev accuracy; sources for the frozen dev evaluation pairs |
| Dev eval pairs | Generated from dev sources only | target 100 Role-Swap pairs (200 msgs) + 50 reorder controls | All interim results; frozen 12-09 and never edited afterwards |
| Dev stress subset | Dev sources, created after baselines if errors are rare | ≤50 pairs | Reported separately, never merged into the frozen set |
| Clean test | BANKING77 official test | 3,080 | Final only |
| Role-Swap test | 600 distinct official-test sources | target 300 pairs | Final only; frozen + SHA-256 before D1–D3 training |
| Challenge | 80 other official-test sources, human-written | target 40 pairs | Final only |

Source IDs are disjoint across pools; `data/manifests/overlap_report.csv` records exact duplicates and near duplicates (character 5-gram Jaccard ≥ 0.8, threshold checked on 50 sampled pairs).

### 3.2 Test-access policy

The official test, the Role-Swap test and the challenge set are not scored by any method (DistilBERT or baseline) until the experiment-lock milestone (task L, §6) is tagged in git. Interim model selection uses dev data only. Any accidental test access is logged in `docs/test_access_log.md`.

### 3.3 Generation specification

| Parameter | Specification |
| --- | --- |
| Source labels | Two different BANKING77 labels; both sources from the same pool |
| Active label | Chosen before generation; taken from the source utterance's label |
| Historical request | Must be described as completed, resolved or past; must not ask for action |
| Mention order | Active first / second, balanced 50/50 per arm |
| Training attribution styles | (1) explicit past ("I already …"), (2) status update ("X is working now"), (3) contrast connector ("X went fine, but …"), (4) time reference ("last week I …") |
| Held-out test styles | (5) quoted earlier message, (6) third-party report ("the branch already …") — never used in training or dev |
| Tone | neutral / polite / frustrated, uniform sampling |
| Length | short 15–35 / long 36–70 words, 50/50 |
| Intent similarity | Cosine similarity of label centroids (`all-MiniLM-L6-v2` embeddings of train utterances); terciles low/mid/high, sampled uniformly |
| Generator | `meta-llama/Llama-3.1-8B-Instruct`, HF revision hash recorded in each record |
| Decoding | temperature 0.8, top-p 0.95, max_new_tokens 120, seed = first 8 bytes of SHA-256(record_id) as an integer (stable across runs) |
| Prompt | `prompts/generate_v1.txt` (versioned; prompt ID stored per record) |
| Automatic checks (mandatory, model-free) | (a) JSON schema and required metadata; (b) 8–90 words; (c) historical clause contains no request form ("can you", "please", "I need", "?") — **except** in the quoted-earlier-message style, where a quoted past request may contain them; (d) duplicate checks with the scope below |
| Duplicate scope | Exact and near-duplicate checks (char 5-gram Jaccard ≥ 0.8) prevent unintended redundancy and cross-pool leakage. Intentional similarity **within** a matched group — the two messages of a Role-Swap pair, a message and its reorder control, the identical first version shared by D2 and D3, and the D2/D3 second versions of the same source pair — is permitted by design and logged. No exemption applies **across** train, dev and test pools or across different matched groups. |
| Semantic validity | Decided by human review only (§3.4). D0 clause-level top-5 predictions are recorded **after** acceptance as diagnostic metadata; they never accept or reject a record, so the evaluation sets are not conditioned on D0. |
| Retry / replacement | Up to 3 attempts per message spec. If a message still fails generation or QA, the **whole matched group** is regenerated or replaced (for training: the source pair with its shared first version, D2 second version and D3 second version, plus the D1 paraphrases of both sources; for eval: the pair and its reorder control). Distributions (order, style, active label) are re-checked after replacement. |
| Logging | Every attempt: record_id, group_id, source_ids, pair_id, spec, prompt ID, model revision, output, check results, decision, rejection reason |

The specification does not prove correctness; human review (§3.4) does. Dataset and model licences (BANKING77 CC-BY-4.0 as listed on HF, Llama 3.1 Community Licence, Qwen licences, DistilBERT Apache-2.0) and generator hardware/runtime are recorded in `docs/data_card.md`.

### 3.4 Human review protocol

- **Dev eval pairs (100):** each message reviewed independently by Liza and Shai. Reviewers see only the message, not the source labels or intended role.
- **Step 1 — blind message-level judgments (fields):** number of active requests (0/1/2/unclear); free-text active request; active position (first/second/unclear); active category (1 of 77/unclear); historical request present (yes/no/unclear); **historical category (1 of 77/unclear)**; naturalness (ok/not ok).
- **Message acceptance:** both reviewers mark exactly 1 active and 1 historical request, the active request at the intended position, active category = intended active label, historical category = intended historical label, and natural. Otherwise → adjudication (joint discussion with labels revealed) → accept or reject, reason logged.
- **Step 2 — pair-level validation** (after blind judgments, labels visible), all must hold:
  1. Both messages contain exactly one active and one historical request.
  2. Active and historical categories are verified in both messages.
  3. The same two intent categories appear in both messages.
  4. Mention order is preserved within the Role-Swap pair.
  5. Active and historical roles switch correctly between the two messages.
  6. The reorder control preserves both roles and the gold label.
  7. No extra request or material semantic change is introduced.
  8. Both messages are natural and understandable on their own.
  A pair failing any item is rejected as a whole (with its reorder control) and the reason logged.
- **Agreement:** Cohen's κ on active position, active category and historical category, computed **before** adjudication, reported with N.
- **Training arms (pilot and full):** stratified random audit by one reviewer (pilot: 60 per arm; full: 120 per arm), applying the message-level rule plus checks 3–5 for D3 pairs and the role-preservation equivalent for D2. The threshold applies **per arm** (per-style samples are too small for a reliable interval; per-style rates are reported descriptively). Report observed validity with a Wilson 95% interval. If observed validity < 95% or the lower bound < 88%, the failing style is fixed, its matched groups regenerated, and the arm re-audited.
- **Workload:** time a 20-message batch on 12-07. Planning assumption: 1 min per message per reviewer. Dev eval: (200 Role-Swap msgs + 50 reorder controls + ~20 cue probes) × 2 reviewers ≈ 9 h, plus pair-level validation ≈ 1.5 h; pilot audits 120 msgs ≈ 2 h; total ≈ 12.5 person-hours over 12-07–12-09. If the timed rate is >1.5 min/message, the dev set is cut to 70 pairs and the change reported.

### 3.5 EDA: four decisions, plus data-quality checks

| Observed evidence | Decision it supports |
| --- | --- |
| Token-length percentiles of sources vs composites; % > 128 tokens | DistilBERT `max_length` and truncation strategy |
| Active-position and mention-order distribution in accepted pairs; first/last oracle scores | Balanced sampling and position controls |
| Attempts / acceptances / rejection reasons per style, tone, similarity bucket | Prompt revisions; keep or drop a style |
| Reviewer disagreement and source-label noise (sampled sources vs Ying & Thomas flags) | Annotation rules; exclude noisy sources from eval pairs |

Data-quality checks reported as a table: null/empty/malformed text, missing metadata fields, exact duplicates (before/after filtering), near duplicates, cross-pool overlap, label distribution per split (77-class bar chart), active vs historical label distributions and label co-occurrence for composites, and the *"jacket"* shortcut (11 training utterances, all `card_linking`) with a probe that changes that cue while keeping the role fixed. Hypothetical consequences are never presented as actions taken.

---

## 4. Experimental design and baselines

### 4.1 Training conditions (D0–D3)

| Condition | Training data | Extra messages | Purpose |
| --- | --- | --- | --- |
| D0 | Clean train split | 0 | Standard intent classifier |
| D1 | D0 + single-intent paraphrases of the same 2,000 source utterances | 2,000 | Controls for generic augmentation |
| D2 | D0 + composites from 1,000 source pairs; **both versions of a pair keep the same request active** (reworded second version) | 2,000 | Controls for multi-intent exposure |
| D3 | D0 + composites from the same 1,000 source pairs; **the active request switches between the two versions** | 2,000 | Tests role-aware augmentation |

**Matched between D2 and D3:** source pairs and utterances; first version of each pair (shared, identical text); mention order (balanced, identical per pair); style, tone, length and similarity specs; generator, decoding and filters; training configuration, seeds and checkpoint selection.
**Not identical by construction:** the active-label distribution (D3 sees each source label as active once; D2 sees one label active twice) and the wording diversity of active requests. To keep D2's aggregate active-label distribution close to D3's, the request kept active in D2 is chosen per source pair so that each label's total active count is balanced across pairs. Remaining differences are measured and reported; D3 − D2 is therefore interpreted as the effect of the **complete role-aware procedure**, as stated in the proposal. Pilot: 100 train-source pairs → 200 messages per arm, same rules.

### 4.2 D0 training configuration

`distilbert-base-uncased` + linear head (77). AdamW, lr 5e-5, weight decay 0.01, batch 32 messages, linear schedule with 10% warmup, up to 5 epochs, early stopping on clean dev accuracy (patience 1), max_length set from the length EDA (task 8a) **before** D0 is trained and then locked for D0, pilot D2/D3 and the final runs (default 128), seed 13 for the interim (13/21/42 for final). Saved per run: config YAML, checkpoint ID, `transformers`/`torch` versions, hardware, runtime, git commit.

### 4.3 Baselines and diagnostics

| Method | Input | Type | Specification |
| --- | --- | --- | --- |
| D0 DistilBERT | Raw message | End-to-end | §4.2 |
| Qwen2.5-1.5B-Instruct zero-shot | Raw message + 77 label names with one-line definitions | End-to-end | Prompt chosen on 20 dev messages outside the frozen set; greedy; output parsed by exact match then case/space-normalized match; anything else = **invalid, counted wrong** and reported |
| Extract-then-classify | Raw message | End-to-end | Qwen extracts the clause with the open request → D0 classifies that clause; extraction failure = invalid |
| Cue-word + D0 | Raw message | End-to-end | Split into clauses; pick the clause with an active cue (now, still, can you, please, need, ?) and no past cue (already, last week, was, fixed); several qualify → last qualifying clause; none qualifies → whole message; D0 classifies the chosen text |
| First / last mention | Gold topic labels in mention order | **Oracle diagnostic** | Separate table; never compared head-to-head with end-to-end methods |

All methods are evaluated on the same frozen dev evaluation set.

### 4.4 Metrics

- **Message accuracy:** correct messages / all messages.
- **Pairwise accuracy:** fraction of pairs with both messages correct (primary).
- **Prediction-change rate:** fraction of pairs whose two predictions differ (diagnostic only; can be high while both are wrong). A pair with any invalid output counts as **not changed correctly** and is reported in a separate "invalid" column.
- **Reorder consistency / correctness:** same valid prediction for the original and reordered message / both correct. Any invalid output counts as inconsistent and incorrect.
- **Outcome shares:** active / historical / third label / invalid.
- **Macro-F1:** over labels present in the gold set (absent labels excluded; stated on slide).
- **Clean dev accuracy** (interim) and clean test accuracy (final).
- Every table shows N per cell and subgroup.
- **Final statistics:** for each seed s, Δ_s = pairacc(D3_s) − pairacc(D2_s) on the same pairs; report mean Δ and seed SD. Paired bootstrap (10,000 resamples of pairs): in each resample, recompute mean over seeds of Δ_s on the resampled pairs; 2.5/97.5 percentiles give the 95% CI. Pairs, not messages or seeds, are the resampling unit; the interval is therefore **conditional on the three selected training seeds** and seed variability is reported separately.

---

## 5. Initial results and error analysis (to be populated by measured values only)

### 5.1 Main table (frozen dev evaluation set)

| Method | Clean dev acc. | Composite message acc. | Pairwise acc. | Macro-F1 | Invalid % |
| --- | --- | --- | --- | --- | --- |
| D0 | — | — | — | — | n/a |
| Qwen2.5-1.5B zero-shot | — | — | — | — | — |
| Extract-then-classify | — | — | — | — | — |
| Cue-word + D0 | — | — | — | — | n/a |
| Pilot D2 (200, seed 13) | — | — | — | — | n/a |
| Pilot D3 (200, seed 13) | — | — | — | — | n/a |

Separate tables: oracle diagnostics; breakdown by mention order, style and similarity bucket; reorder control. Pilot D2/D3 is labeled "pilot, one seed, not a test of the hypothesis".

### 5.2 Examples on slides

Real records only: 2 accepted pairs, 2 rejected generations with reasons, 2 successes and 4 failures. Failures are sampled at random within each outcome category with a recorded seed.

### 5.3 Two-level error analysis

**Level 1 — observed outcome** (mutually exclusive): historical label · third label · invalid output.
**Level 2 — suspected contributing causes** (multi-label, hypotheses until a diagnostic supports them):

| Cause | Diagnostic evidence | Impact | Candidate fix |
| --- | --- | --- | --- |
| Position bias | Accuracy gap by order; reorder failures | Phrasing-dependent routing | Order balancing |
| Confusable intents | Confusion matrix, similarity bucket | Nearby wrong queue | Similarity-aware sampling |
| Indirect request | Review tag | Missed request | Indirect-request styles |
| Lexical shortcut | Cue-swap probes | Brittle routing | Diversified generation |
| Truncation | Active span beyond max_length | Missed request | Longer max_length |
| Generator artefact | Gap between generated and human-written | Overstated gains | Held-out styles, challenge set |
| Source label noise | Reviewer vs source label | Unfair penalty | Exclude source |
| Role ambiguity | Reviewer disagreement | Unclear gold | Reject / tighten rules |

The table reports counts with two denominators, labeled on the slide: Level-1 outcome shares over **all** predictions on the frozen dev set; Level-2 cause frequencies over **erroneous** predictions only (causes may overlap, so they do not sum to 100%). We do not claim a model "detected both topics" from a top-1 prediction.

---

## 6. Completion plan

| # | Task | Scope | Owner | Due | Output | Depends on | Risk | Fallback |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Design lock | Prompts v1, annotation guide, generation config, references verified, feedback log | Both | 12-07 | `prompts/`, `docs/annotation_guide.md`, `docs/references.md`, `docs/feedback_log.md` | — | Late decisions | Freeze v1, log later changes |
| 2 | Split + leakage audit | Stratified split, manifests, data-quality checks | Shai | 12-08 | `data/manifests/*`, overlap report | — | Near-dups | Drop sources |
| 3 | Review timing | Time a 20-message batch | Both | 12-07 | Workload estimate | 1 | Slow review | Cut dev set to 70 pairs |
| 4 | Dev eval set + controls | 100 Role-Swap pairs + 50 reorder controls + cue probes from dev sources; double blind review; κ; freeze + hash | Both | 12-09 | `data/dev_eval/` frozen | 1, 2, 3 | Low acceptance | Simplify styles; report actual N |
| 5 | Pilot D2/D3 training arms | 100 train-source pairs → 200 msgs per arm; 60-msg audit per arm | Liza | 12-09 | `data/pilot/D2,D3` + audit | 1, 2 | Generator quality | Fewer styles |
| 8a | Length + quality EDA | Token-length percentiles (sources, dev pairs, pilot arms), % > 128, missing/malformed/duplicate checks → **lock max_length** | Liza | 12-09 | `notebooks/eda_length.ipynb`, locked `configs/distilbert.yaml` | 2, 4, 5 | Time | Default 128 if > 99% fit, else 256 |
| 6 | D0 + end-to-end baselines | D0 training with locked config, Qwen, extract-then-classify, cue-word + D0; oracle diagnostics (all on frozen dev set) | Shai | 12-10 | `results/interim/*.json` | 2, 4, 8a | GPU time | Colab/Kaggle; extract-then-classify moved to final |
| 7 | Pilot D2 vs D3 training | Same locked config as D0, seed 13 | Shai | 12-11 | `results/interim/pilot_*.json` | 5, 6 | Compute/time | Drop the pilot and say so; cue-word + D0 and Qwen zero-shot remain the measured initial alternatives to D0 |
| 8b | Decision EDA | Position, rejection-by-style, reviewer disagreement/label noise, label distributions/co-occurrence, "jacket" probe | Liza | 12-10 | `notebooks/eda.ipynb`, figures | 4, 5 | Time | Priority: position, rejections |
| 9 | Error analysis | Two-level taxonomy, frequencies, successes and failures; preliminary analysis as each run completes | Liza | 12-11 | Error tables + examples | 6 (7 if done) | Few errors | Separate stress subset |
| 10 | Evidence freeze + deck | Slides §7, rehearsal | Both | 12-12 / 12-13 | `slides/midterm/` | 6, 8a, 8b, 9 | Late results | Show what is measured; no placeholders on slides |
| 11 | Role-Swap test | 300 target pairs from test sources, blind double review + pair validation, freeze + SHA-256 | Both | 12-17 | Frozen test | 1, 4 (rules) | Review time (≈20 h) | Freeze smaller N, report |
| 12 | Full D1–D3 generation + QA | 2,000 each; 120-msg audit per arm; matching report | Shai | 12-20 | `data/aug/` | 5, 11 | Quality | Template-assisted rewrite |
| 13 | Challenge set | 40 human-written pairs, cross-review | Liza | 12-20 | `data/challenge/` | 2 | Time | Smaller N |
| 14a | Matched training runs | D0–D3 × 3 seeds; dev-only checks after each seed | Shai | 12-24 | Checkpoints, configs | 12 | Compute | Fewer epochs, keep 3 seeds |
| L | **Experiment lock** | Freeze all model configs, prompts, seeds, checkpoints and baseline configs; commit + tag `exp-lock`; after this no development decision may change | Both | 12-24 | Git tag, `docs/test_access_log.md` entry | 11, 13, 14a | Late changes | Changes after lock are reported as post-hoc |
| 14b | Final test scoring of D0–D3 | Clean test, Role-Swap test, challenge set; preliminary statistics as each completes | Shai | 12-27 | Predictions | L | Compute | — |
| 15 | Final baselines on tests | Qwen2.5-1.5B, Qwen3-4B, extract-then-classify, cue-word + D0, oracle diagnostics | Liza | 12-27 | Predictions | L | Compute | Drop larger Qwen |
| 16 | Statistics + error analysis | Bootstrap, seed SD, success rule, errors | Both | 01-03 | Results + CI | 14b, 15 | Inconclusive | Report as negative/inconclusive |
| 17 | **Final presentation and repository submission** | Deck, README, code, configs, manifests, licences, clean-environment run | Both | 01-07 deck / 01-17 repo | Final deck, reproducible repo | 16 | Env issues | Pinned requirements, single run script |

Execution order for the interim: 1 → 3 → 2 → {4, 5} → 8a → 6 → {7, 8b} → 9 → 10.
Cut order if the schedule slips: Qwen3-4B → RoBERTa repeat → D2b ablation → Qwen LoRA. Never cut: frozen tests, experiment lock, matched D3–D2 comparison, reproducibility. **Protected interim minimum (dependency-complete):** tasks 1, 2, 3, 4, 8a, 6 (D0 + cue-word + D0 at least), 8b, 9, 10.

---

## 7. Interim deck outline (13 slides + backup)

1. Title + research objective
2. Use case, formal task, one example
3. Research question, hypothesis, success criteria
4. Feedback and changes since the proposal (implemented vs designed)
5. Related work: 4 papers (full table in backup)
6. How the literature shaped the design
7. Controlled experimental design: D0–D3
8. Data, splits, generation and review pipeline with real counts
9. EDA: four findings → four decisions
10. Role-Swap example (real reviewed pair) + metrics
11. Baselines and initial results (end-to-end table; oracle in backup)
12. Error analysis: frequencies, successes and failures
13. Completion plan, risks and fallbacks
Backup: full literature table, generation spec, annotation guide, oracle diagnostics, breakdowns.

## 8. Midterm checklist mapping

| Guide checklist item | Section |
| --- | --- |
| Project refined, changes explained | §1 |
| ≥3 papers in comparison table | §2.1 |
| Dataset with sizes, labels, splits | §3.1 |
| EDA interpreted | §3.5 |
| Credible baseline evaluated | §4.3, §5.1 |
| Clean tables and graphs | §5.1 |
| Errors grouped by cause | §5.3 |
| Fine-tuned model planned/under way | §4.1–4.2 |
| Concrete examples | §5.2 |
| Completion plan with owners and dates | §6 |

## 9. Likely questions (short answers)

| Question | Answer |
| --- | --- |
| What is novel? | The active-vs-historical task, the controlled Role-Swap benchmark and the matched augmentation test — not DistilBERT. |
| Why not ordinary multi-intent? | Detecting all intents does not tell which one needs action now. |
| Could the model learn "already"/"now"? | Held-out styles, cue probes, reorder controls and human-written pairs test that. |
| How are synthetic labels verified? | Blind double review with κ, rejection log and audits with intervals. |
| What exactly differs between D2 and D3? | §4.1 table; the remaining active-label difference is measured and reported. |
| What if D3 ≤ D2 or Qwen beats DistilBERT? | We report it; the benchmark remains a contribution. |

## 10. Response to reviewer bot (v1 → v2)

| Must-fix item | Where addressed |
| --- | --- |
| Explicit research question | §1.1 |
| Formal D0–D3 definition and controlled differences | §4.1 |
| Pilot D3 execution milestone | §6 tasks 5, 7 (matched pilot D2/D3) |
| Pilot training vs dev evaluation separation | §3.1, §3.2 |
| Generation prompts, parameters, filtering | §3.3 |
| Annotation and disagreement resolution | §3.4 |
| Oracle diagnostics vs end-to-end baselines | §4.3 |
| Consistency metrics and three-seed aggregation | §4.4 |
| Missing-value analysis and feedback tracking | §3.5, §1.2 |
| Revised schedule and dependencies | §6 |
| Also: core-paper count, qualified novelty, full references, use-case evidence | §0, §2.1–2.2, §1.1 |

### Second round (v2 → v3)

| Item | Where addressed |
| --- | --- |
| R1 — remove circular D0 filter and evaluation selection bias; quoted-request exception | §3.3 (semantic validity = human only; D0 top-5 diagnostic after acceptance; check (c) exception) |
| R2 — group-aware duplicate scope; matched-group replacement | §3.3 (duplicate scope, retry/replacement) |
| R3 — historical-category annotation and pair-level validation; workload incl. controls | §3.4 |
| R4 — length EDA before D0 config lock; experiment-lock milestone before any test scoring; dependency-complete protected minimum; task-7 fallback keeps a measured alternative | §3.2, §4.2, §6 (tasks 8a, L, 14b, 15) |
| Non-blocking: stable SHA-256 seeds, per-arm QA threshold, D2 active-label balancing, cue-word no-clause rule, invalid outputs in change/reorder metrics, conditional bootstrap wording, "≥ D0 − 2 pp", error-frequency denominators, licences | §3.3, §3.4, §4.1, §4.3, §4.4, §1.1, §5.3 |
