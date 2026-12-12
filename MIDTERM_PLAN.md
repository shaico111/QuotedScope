# QuotedScope — Midterm Report Plan (v4.17)

**Mixed-Intent Detection with Per-Intent Status Tagging for Banking Support Messages**
HIT LLM course · Authors: Liza and Shai · Plan date: 2026-12-05 · Evidence freeze: 2026-12-12 · Interim presentation: 2026-12-13

This plan maps each section of the course [midterm presentation guide](https://www.apartsin.com/teaching/guides/midterm-presentation.html) to the evidence QuotedScope will show, the artifact that produces it, its owner and its date. Every number in the deck must come from a committed script and a logged run; empty cells are placeholders, not estimates.

**Task 3 update (2026-12-06).** No tested generator qualifies under the frozen pilot criteria. Production and pilot annotation are paused, and no dataset size has been locked. The hypotheses, partitions and final design below remain the research plan. The proposed interim scope change is awaiting team and instructor approval. [Eligibility closeout](https://github.com/shaico111/QuotedScope/blob/388eac9/reports/task3/stronger_candidate_closeout.md) · [Size planning](docs/sizes.md)

> **Status legend:** ✅ done · 🔄 in progress · ⏳ planned before the interim · 🔜 after the interim
> **v4 change:** the project is reframed according to the lecturer's feedback on the proposal presentation (§1.2). v1–v3 (single active-vs-historical intent) were reviewed by the course reviewer bot; v4 keeps their methodological safeguards and applies them to the broader task.

---

## 0. Evidence status at a glance

| Guide requirement | QuotedScope evidence | Status | Owner | Due |
| --- | --- | --- | --- | --- |
| Refined definition, explicit RQ, changes explained | §1, incl. lecturer feedback → action table | ✅ drafted | Shai | 12-07 |
| ≥3 papers in comparison table | §2: 6 core papers (4 on the slide, 6 in backup) + supporting works | ✅ review written; references to verify | Liza | 12-07 |
| Dataset with sizes, labels, splits | BANKING77 split manifest; frozen dev evaluation set; pilot training set | 🔄 | Shai | 12-08 / 12-09 |
| EDA interpreted | §3.6 — four decision-driving analyses + data-quality table | ⏳ | Liza | 12-10 |
| ≥1 credible baseline | Single-intent DistilBERT (BANKING77 only), cue-word rules, Qwen zero-shot | ⏳ | Shai | 12-10 |
| Trained models | Model A (multi-label intent detector) + Model B (per-intent attribute tagger), both fine-tuned DistilBERT | ⏳ | Shai | 12-10 / 12-11 |
| Initial alternative | Pilot matched comparison: standard vs counterfactual training data for Model B (optional, §6 task 7) | ⏳ | Shai | 12-11 |
| Errors grouped by cause | Two-level taxonomy §5.3; which attributes/states are easy vs hard | ⏳ | Liza | 12-11 |
| Concrete examples | 3 worked examples (§1.1) + real accepted/rejected/success/failure records | ⏳ | Liza | 12-11 |
| Completion plan | §6 | ✅ drafted | Both | 12-07 |

---

## 1. Project review and refinement

### 1.1 Problem, task, research questions, hypothesis

- **Use case.** Intent classifiers are usually trained on datasets that assume one intent per message (BANKING77 included). A real customer turn, e.g. in a phone call, often mentions several banking topics, and each one has a different status: something already done, something the customer wants now, something for later, something they explicitly do not want. A router must know *which* intents are present **and** what state each is in to decide what to do. We frame this as a plausible use case; we have no real customer data to measure how often it occurs. Related evidence from email: Zamula & Loskutov (2026) found quoted earlier text in 96% of 300 customer email replies, which made a keyword classifier no better than answering everyone; learned models were robust to the quotes there, so we test robustness to surface cues rather than assume failure.
- **Formal task.** Input: one English customer message (a longer, natural turn, 20–120 words). Output: a set of 0–3 BANKING77 intents present in the message, and for each detected intent its attributes:

| Dimension | Values | Applies when |
| --- | --- | --- |
| **Status** | `done` (already completed/resolved) · `open` (not completed) | always |
| **Polarity** | `want` · `not_want` (**the customer** explicitly declines the action) | status = open |
| **Timing** | `now` · `later` (explicitly deferred, or "first X, then Y" → Y later) | status = open and polarity = want |

  The three dimensions are **hierarchically dependent**, not independent binary labels: polarity exists only for open intents and timing only for open + wanted intents. They form four leaf **states**:

| State | Status | Polarity | Timing |
| --- | --- | --- | --- |
| `DONE` | done | N/A | N/A |
| `DECLINED` | open | not_want | N/A |
| `NOW` | open | want | now |
| `LATER` | open | want | later |

  N/A attributes are stored explicitly and masked in training and evaluation. Three dimensions keep within the lecturer's "up to three or four labels" guidance.

- **Annotation conventions** (deterministic rules in `docs/annotation_guide.md`; examples are authored for illustration):

| Rule | Example | Label |
| --- | --- | --- |
| *Open* = any intent mention that is **not completed**, including an explicitly declined action | "I don't want to close my account." | `terminate_account` → DECLINED |
| Timing defaults to **now** unless the customer defers it | "I'd like to change my PIN." | NOW |
| Deferral may be explicit, sequential or conditional | "Once my salary comes in, I'd like to make a transfer." | LATER |
| A past time reference does not make an unresolved request done | "I asked for a replacement last week and still haven't received it." | NOW |
| Completed and resolved → done | "My replacement card arrived last week." | DONE |
| **Completion takes precedence** over refusing further help | "I don't need help activating it anymore, I activated it." | DONE |
| Incidental mention without any of the four states → **no intent** | "I have a debit card with you." | — |
| Intent outside BANKING77 → **unsupported**: message rejected | "Can you give me a mortgage quote?" | rejected |
| Two plausible states or labels after review → **ambiguous**: rejected and logged | — | rejected |
| DECLINED is always **the customer's** refusal. A bank decision inside a BANKING77 label (`declined_card_payment`, `declined_transfer`, `declined_cash_withdrawal`) is part of the intent, not a state | "My card payment was declined. Can you help?" | `declined_card_payment` → NOW |

- **Three worked examples** (authored, abbreviated illustrations that do not necessarily satisfy the generated-message length requirement; not model outputs).

| Message | Intents and states |
| --- | --- |
| "Hi, I already activated my new card last week, but I'd like to change my PIN today." | `activate_my_card` → DONE · `change_pin` → NOW |
| "Please sort out the declined card payment first, and after that I'd like to order a physical card. I'm not looking to close my account, though." | `declined_card_payment` → NOW · `order_physical_card` → LATER · `terminate_account` → DECLINED |
| "Thanks, that's all for today, have a nice evening." | no intent (empty set) |

- **Pipeline.** Model A (intent detector): DistilBERT with 77 sigmoid outputs → set of present intents. Model B (attribute tagger): DistilBERT cross-encoder on `[intent name] [SEP] message` with three heads (status, polarity, timing), masked by the hierarchy above. End-to-end: Model B runs on every intent predicted by Model A.
- **RQ1 (descriptive, main evaluation).** How accurately can a two-stage fine-tuned pipeline detect 0–3 BANKING77 intents in a longer message and tag each one's status, polarity and timing; which attributes and states are easy and which are hard; and how do errors depend on the number of intents?
- **RQ2 (controlled experiment).** Does training Model B on **counterfactual** examples (the same message skeleton with one intent's state changed) improve state tagging on contrast pairs and cue-swap probes, compared with an equally sized **standard** training set built from the same skeletons, and how does it change state macro-F1 on the standard test? This tests whether the model learns the attribute and not surface cues such as "last week" — the lecturer's main concern.
- **Hypothesis H2 (directional, not a result).** CF training **increases** contrast-pair accuracy compared with S (CF − S > 0, mean over 3 seeds). We set **no minimum effect size**: there is no prior evidence for one, so the size of the effect is something we measure, not something we predict. The result is reported as the estimated difference with its paired-bootstrap 95% CI: an interval entirely above 0 supports H2, one entirely below 0 contradicts it, and one that includes 0 is inconclusive. The change in standard-test state macro-F1 (CF − S) is reported the same way, as an estimate with its 95% CI and **no pre-set tolerance**, and interpreted alongside the contrast-pair result (e.g. a gain on contrast pairs bought with a clear loss on the standard test is reported as a trade-off).
- **Contribution.** (1) A controlled, human-validated mixed-intent banking dataset derived from BANKING77 with per-intent state labels, contrast pairs and cue-swap probes. (2) A two-stage fine-tuned pipeline with a per-attribute difficulty analysis. (3) A matched test of counterfactual training for attribute tagging.
- **Not in scope.** Multi-turn dialogue, slot filling, relations between intents ("either X or Y", "do X and Y together"), deployment, RAG/agents, UI, larger architectures.

### 1.2 Lecturer feedback on the proposal → actions

Source: lecturer's spoken feedback at the proposal presentation (class recording, approx. 00:13:00–00:17:52). Paraphrased in English.

| # | Feedback | Action in v4 | Evidence |
| --- | --- | --- | --- |
| F1 | "Already done vs. now" alone risks a model that only finds where "last week" appears in the first or second sentence | Broaden to several attributes; add held-out cue phrases, misleading-cue probes and contrast pairs (§3.3–3.4); RQ2 tests cue reliance directly | §1.1, §3.3, §4.4 |
| F2 | Look at it as mixed / multiple intent detection; BANKING77 assumes one intent per text | Task = detect a **set** of 0–3 intents | §1.1 |
| F3 | Each detected intent should carry labels on a few dimensions: already done, want / don't want, now / later; open / closed status | Status (done/open), polarity (want/not_want), timing (now/later) | §1.1 |
| F4 | Keep it to about three or four label dimensions, not a hundred variations or exotic edge cases | Three dimensions, four leaf states; relations between intents out of scope | §1.1 |
| F5 | Not every message has two intents: some have none, one, or three in different states | k ∈ {0, 1, 2, 3} with a fixed target distribution | §3.3 |
| F6 | Generate longer, natural texts from BANKING77, like a phone-call turn | 20–120-word turns in phone, chat and email styles generated from BANKING77 sources | §3.3 |
| F7 | One model detects which intents are present; a separate model tags each aspect | Model A + Model B | §4.2 |
| F8 | Report how well intents were found, where the status was wrong, and which statuses were easy or hard; show 2–3 examples, not 20 and not only one | Metrics §4.4, error analysis §5.3, three examples §1.1 | §4.4, §5 |

### 1.3 Changes since the proposal

| # | Change | Motivation | Status |
| --- | --- | --- | --- |
| C1 | Task broadened from "choose the active one of two intents" to "detect 0–3 intents + tag each with status/polarity/timing" | F1–F5 | Designed |
| C2 | Two fine-tuned models (A and B) instead of one 77-way classifier | F7 | Designed |
| C3 | Longer, natural messages; three generation styles plus held-out styles and cue phrases | F6, F1; HINT3 (Arora et al., 2020) | Designed |
| C4 | Role-Swap pairs generalized to **contrast pairs**: one intent's state changed, everything else fixed | Gardner et al. (2020) | Designed |
| C5 | Role-aware vs composite augmentation (D3 vs D2) generalized to counterfactual vs standard training data for Model B (RQ2) | Kaushik et al. (2020), Joshi & He (2022) | Designed |
| C6 | Kept from v1–v3: source-disjoint splits, blind double review, human-only semantic validity, group-aware duplicate checks, test-access policy, experiment lock, 3 seeds, paired bootstrap | Reviewer-approved safeguards | Carried over |
| C7 | Dropped: 77-way single-label D0–D3 comparison, D1 paraphrase arm, RoBERTa repeat, Qwen LoRA | Superseded by C1–C5; time budget | Decided |
| C8 | README, WORK_PLAN and TASKS are updated to the current plan version (v4.17) | Consistency | Task 1 in §6 |

---

## 2. Previous work

### 2.1 Core comparison (slide shows Qin, NLU++, Gardner, Kaushik; full table in backup)

| Title (year, venue) | Task | Methods | Data | Metrics | Main results (as reported) | Limitations | Relation to QuotedScope |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Casanueva et al., *Efficient Intent Detection with Dual Sentence Encoders* (2020, NLP4ConvAI @ ACL; arXiv:2003.04807) | Single-intent detection | USE / ConveRT encoders + classifier vs BERT fine-tuning | **BANKING77** (introduced), CLINC150, HWU64 | Accuracy | Dual-encoder classifiers outperform BERT-Large fine-tuning, especially in few-shot settings | One intent per utterance | Source utterances, label space, single-intent baseline |
| Qin et al., *AGIF: An Adaptive Graph-Interactive Framework for Joint Multiple Intent Detection and Slot Filling* (2020, Findings of EMNLP; arXiv:2004.10087) | Multi-intent detection + slots | Graph-interactive network, multi-label intent head | MixATIS, MixSNIPS (built by concatenating single-intent utterances) | Intent accuracy, slot F1, overall accuracy | Improved over prior multi-intent baselines | Intents have no status; data built by concatenation | Model A's multi-label formulation; we generate free-form turns and add per-intent states (we make no claim that they are more natural without human judgments) |
| Casanueva et al., *NLU++: A Multi-Label, Slot-Rich, Generalisable Dataset for NLU in Task-Oriented Dialogue* (2022, Findings of NAACL; arXiv:2204.13021) | Multi-label intent modules + slots | Encoders and QA-style models | Banking and hotels, expert-annotated | F1 | Multi-label, fine-grained intents remain hard, especially in low-data settings | Intent modules describe one request; no done/declined/later status | Supports the multi-label framing in banking; we add the state dimension |
| Gardner et al., *Evaluating Models' Local Decision Boundaries via Contrast Sets* (2020, Findings of EMNLP; arXiv:2004.02709) | Minimal label-changing evaluation | Expert-written contrast sets | 10 NLP datasets | Accuracy, contrast consistency | Performance up to 25% lower on contrast sets in some cases | Evaluation only | Contrast pairs and contrast-pair accuracy |
| Kaushik, Hovy & Lipton, *Learning the Difference that Makes a Difference with Counterfactually-Augmented Data* (2020, ICLR; arXiv:1909.12434) | Training on label-flipping edits | Models trained on original + revised data | IMDb, SNLI | Accuracy, transfer | Combined data improved transfer in their experiments | Human editing cost; volume confound | CF training arm; matched S arm controls volume |
| Joshi & He, *An Investigation of the (In)effectiveness of Counterfactually Augmented Data* (2022, ACL; arXiv:2107.00753) | When CAD generalizes | Theory + controlled experiments | Two crowdsourced CAD datasets | OOD accuracy | Narrow edits can suppress other robust features | Not intent tagging | Diverse cues, held-out styles and cue phrases, human-written test |

Supporting works, each tied to one design decision (full references in `docs/references.md`): Lampert, Dale & Paris 2010 (zone-then-classify → clause-split baseline) · Ribeiro et al. 2020 CheckList (cue-swap and reorder probes) · Ying & Thomas 2022 (BANKING77 label noise → reviewer protocol) · Arora et al. 2020 HINT3 (human-written test) · Chung, Kamar & Amershi 2023 (diversity vs label fit → rejection log per style) · Zhang et al. 2022 (out-of-scope → zero-intent messages) · Mannekote et al. 2025 (indirect requests) · Goel et al. 2023 PRESTO (revisions within a turn) · Kim et al. 2020 SOM-DST (carried-over vs changed state) · Chen et al. 2021 ABCD (routing vs resolution) · Tack, Laban & Neville 2026 preprint (evolving intent) · Dror et al. 2018 (significance testing) · Zamula & Loskutov 2026 (quoted text in 96% of 300 corporate email replies; it made a keyword classifier no better than "respond to all", F1 0.676 vs 0.667, while an LLM (0.73) and a fine-tuned encoder (0.78) were not sensitive to the quotes). Verification status of every reference is in `docs/references.md`.

### 2.2 How the review shapes decisions

- **Reused:** multi-label intent formulation (AGIF, NLU++); contrast pairs (Gardner); counterfactual training data (Kaushik); behavioral probes (CheckList); clause splitting (Lampert) for a baseline.
- **Baselines chosen:** single-intent fine-tuned encoder (Casanueva 2020), clause-split + single-intent classifier, cue-word rules, zero-shot LLM.
- **Standard metrics:** micro/macro-F1 and exact-set accuracy for multi-intent detection; accuracy/macro-F1 per attribute; contrast-pair accuracy; paired bootstrap.
- **Attribute tagging:** the state dimension relates to dialogue state tracking (Kim et al., 2020: which state values carry over vs change) and to in-turn revisions (Goel et al., 2023); we keep these as supporting works and do not add a literature phase.
- **Gap (qualified):** until the broader search is documented, the slide says: *"Among the six core studies we reviewed, none evaluates the four per-intent states used in QuotedScope."* A wider claim ("we did not find a banking dataset that labels each detected intent as done, declined, wanted now or wanted later") is used only after the structured search (Google Scholar, ACL Anthology, Semantic Scholar; queries "multi-intent detection", "multi-label intent", "contrast set", "counterfactual augmentation" + "banking"/"status") is logged in `docs/references.md` (task 1b).

---

## 3. Data, generation, annotation and EDA

### 3.1 Pools

| Pool | Source | Size | Use |
| --- | --- | --- | --- |
| Train sources | BANKING77 official train (HF `PolyAI/banking77`, revision recorded), stratified 90% | ≈9,003 utterances | Model A single-intent examples; the **only** source pool for any generated training data |
| Dev sources | BANKING77 official train, stratified 10% | ≈1,000 utterances | Sources for the frozen dev evaluation set |
| Dev tuning set | Generated from a disjoint half of the dev sources | 60 messages (k = 0/1/2/3 = 10%/30%/35%/25% = 6/18/21/15), one reviewer, plus the clean dev utterances **of the tuning source half only** | **All model selection**: Model A threshold and early stopping, Model B early stopping, clause-split τ, Qwen prompt choice |
| Dev evaluation set | Generated from the other half of the dev sources | **100 messages** (k = 0/1/2/3 = 10%/30%/35%/25% = 10/30/35/25) + **25 contrast pairs** + **20 cue-swap probes** (stretch: 150 / 40 / 30 if the timed review rate allows; sizes fixed on 12-07 before any model is scored). Each probe's **original** is one of the 90 standard messages with k ≥ 1 (never a k = 0 message), so only the 20 modified messages are new; zero-intent robustness is measured separately at the detection level on the k = 0 messages, incl. hard negatives; contrast pairs are 50 new messages | **Reporting only**; frozen 12-09, never edited, never used for selection. Interim scores are still labeled development results |
| Dev stress subset | Dev sources, made only if errors are rare | ≤ 50 messages | Reported separately |
| Main pilot training set | Generated from train sources | ≈ 1,000 standard messages (fallback 500) | Interim Model A and main Model B |
| Matched pilot (optional) | Generated from train sources, disjoint from the main pilot | S-small and CF-small, 150 k ≥ 1 specs → 300 messages each | Optional RQ2 pilot only |
| Full training arms | Generated from train sources | S and CF, 1,500 k ≥ 1 specs → 3,000 messages each (§4.1) | Final RQ2 experiment |
| Test (generated) | Distinct official-test sources; each source used in exactly one test record or pair | **300 messages + 100 contrast pairs + 50 cue-swap probes** (stretch 600 / 200 / 100; sizes fixed before any test scoring). Probe originals are drawn from the 270 standard messages with k ≥ 1 (50 new modified messages); contrast pairs are 200 new messages. **Subgroup targets** (proportions, see below; at base size: 150 held-out-style messages (75 each) and 150 training-style; ≥ 100 messages, 50 contrast pairs and 25 probes with a reserved cue); actual support reported | Final only; frozen + SHA-256 |
| Test (human-written) | Other official-test sources | target 40 messages written by the team (20 each). **Documented exception to blind review:** the author records the intended labels; the other team member annotates blind; disagreements are adjudicated and reported | Final only |
| Clean single-intent test | BANKING77 official test | 3,080 | Final only: checks that Model A still handles single-intent texts |

**Authoritative sizes.** The counts in this table are the **base** sizes. The selected size level (contingency / base / stretch), the exact counts per pool, the k-cardinality counts and the subgroup counts are recorded once in `docs/sizes.md` (task 3) and every construction, audit and reporting task follows that manifest. Subgroup targets are defined as proportions so that they fit every size level: 50% of standard generated test messages in held-out styles (split evenly between the two) and 50% in training styles; at least one third of standard messages, one half of contrast pairs and one half of probes contain a reserved cue phrase.

Source IDs are disjoint across the train, dev-tuning, dev-evaluation and test partitions, and between generated test families (standard, contrast, human-written), except that a probe reuses its original's sources by design. One intentional overlap is documented: the generated and human-written tests are built from BANKING77 **official-test** utterances, which are also the clean single-intent test; both are test-only, so no training or selection data touches them. `data/manifests/overlap_report.csv` records exact and near duplicates.

### 3.2 Test-access policy

No test pool is scored by any method until the experiment-lock milestone (task L, §6) is tagged in git. Interim results use the dev evaluation set; all model selection uses the dev tuning set only. Any accidental access is logged in `docs/test_access_log.md`.

**Development-data policy.** All model selection, threshold calibration, checkpoint selection, prompt selection, sequence-length decisions and sampling adjustments use training data and the dev **tuning** partition only; clean dev utterances used for selection belong to the tuning source half. The frozen dev **evaluation** set is used only for reporting, descriptive EDA and error analysis, never to modify the evaluated configurations. Any change informed by evaluation-set errors is documented as post-hoc development and re-reported.

### 3.3 Generation specification

| Parameter | Specification |
| --- | --- |
| Number of intents k | 0, 1, 2, 3 with target shares 10% / 30% / 35% / 25% |
| Intent labels | k distinct BANKING77 labels, each taken from a source utterance in the same pool; one mention per label per message |
| "Intent present" | The message refers to that banking service as something done, wanted now, wanted later or explicitly declined. An incidental mention is **not** an intent: a record that labels an incidental mention as an intent is rejected, while a message whose only banking mentions are incidental is a valid zero-intent **hard negative** |
| States | **Label first, then state** (task 3, team decision): drawing the four states at 25% each and then a compatible label made 86% of action-label intents DECLINED — the label name alone would have predicted the state. Instead, each intent slot first gets a label type (exactly 40% of slots use an *action* label), then the least-used label of that type, then that label's least-used allowed state, so states are balanced **within every label**. Expected shares: DECLINED 10%, DONE / NOW / LATER 30% each (measured on the 1,000-spec pilot: 10 / 30 / 30 / 30; action labels 25% per state). **Label types and refusable actions:** each label's type is in `configs/label_types.yaml` (reviewed by both team members); only *action* labels allow DECLINED, because a customer can refuse only an action, not a double charge or a swallowed card. BANKING77 labels are topics rather than speech acts, so each action label names exactly one **refusable action** in `configs/refusable_actions.yaml`, mined from the label's train and tuning utterances (request patterns). The generator prompt states it ("the customer firmly refuses exactly this action: change the PIN"), and "not yet" about that action is LATER. "DECLINED ⇒ action label" is true by definition; the reverse shortcut ("action label ⇒ DECLINED") is removed by the within-label balance and measured by a **label-only baseline** (§3.6). At least one non-DONE intent when k ≥ 1 is **not** required |
| Cue explicitness (task 3) | The round-1 timing-batch annotation showed that NOW was almost always marked by an urgency phrase and that labels were often named with their own words. Per spec, deterministically from the record id: **implicit NOW** with probability 0.6 — every NOW intent in the message is a plain request or problem report with **no** timing or urgency words; otherwise NOW gets a suggested cue. Per intent: **label paraphrase** with probability 0.5 — the label's content words must not appear as one phrase (in order, at most one other word between them), e.g. "declined cash withdrawal" is rejected but "my cash withdrawal was declined" is allowed. (The stricter round-2 rule, "not all words anywhere", made the generator write vaguely.) **Realism** (after Claude's review of round 2 kept 8 of 28 messages): the prompt shows two hand-written style examples per spec (`prompts/examples_v1.txt`, rotated by record id, topics not to be reused), requires one customer in one consistent situation, and forbids filler; zero-request messages are drawn from realistic situations (call opening, closing, acknowledgement; background product mention for hard negatives). DECLINED is a firm refusal (never "for now" / "yet", which reads as LATER) |
| Zero-intent messages | Half generic (greetings, thanks, small talk), half **banking hard negatives**: incidental mentions with banking vocabulary but no intent under the conventions ("I've had my debit card with you for years and I'm happy with it"). Zero-intent messages are used by Model A and in evaluation, never in Model B's S/CF arms |
| Mention order | Random permutation; for k ≥ 2 the position of each state is balanced |
| Training styles | phone-call turn · chat message · short email |
| Held-out test styles | disfluent phone transcript (fillers, self-corrections) · request relayed for someone else |
| Cue lexicon | Pools of temporal, completion, negation and deferral cue phrases (e.g. "already", "last week", "sorted it", "next week", "after that", "I don't want", "no need for"). Temporal cues are deliberately **shared across states** (each temporal cue is used with at least two states, e.g. "last week" with DONE and NOW). One third of each pool is **reserved for test only** |
| Held-out cue enforcement | Before reservation, each candidate reserved phrase is scanned against the original BANKING77 **train and dev-tuning** utterances only (the evaluation source half is not inspected for this decision); only phrases absent from them are reserved (an unavoidable occurrence is documented and that original utterance is excluded from use, never edited). A regex/lemma search for every reserved phrase then runs over all generated train and dev records (tuning and evaluation alike, as a fixed exclusion rule); any hit is rejected and regenerated. Held-out styles are confirmed by the reviewers on every test record |
| Cue-swap probes | **Label-preserving**: same intent set and gold states, wording changed to add a misleading cue. E.g. "I requested a replacement card and still haven't received it" (NOW) → "I requested a replacement card **last week** and still haven't received it" (still NOW). Reviewers verify that the intent set and gold states are unchanged. (By contrast, "… last week, and it has arrived" → DONE changes the label and is a **contrast pair**, not a probe.) A probe and its original share a group_id and are exempt from within-group duplicate filtering |
| Contrast transitions | Exactly one intent changes state; any of the 12 transitions between the four states is allowed if the reviewers judge the result coherent; incoherent transitions are rejected |
| Tone / length | neutral · polite · frustrated. Length depends on k (task 3: independent length bins forced padding or cramming). After the round-2 review the ranges are a **guide** in the prompt ("never pad") with lowered minimums, because hard minimums made the generator invent filler: k = 0: 6–40, k = 1: 12–60, k = 2: 25–90, k = 3: 35–120 words (the word-count check enforces the same range) |
| Generator | `meta-llama/llama-3.1-8b-instruct` via the **OpenRouter API**, pinned to one provider endpoint serving **bf16** weights (`coreweave/bf16`; `allow_fallbacks: false`, `require_parameters: true`). The provider exposes no weights hash, so each record stores model slug, provider, OpenRouter generation id, date and the raw response |
| Decoding | temperature 0.8, top-p 0.95, max_tokens 400 (a truncated response is a rejection), JSON-schema structured output, seed = first 4 bytes of SHA-256("record_id:attempt") read big-endian, masked to 31 bits (0 … 2^31−1, accepted by common API clients and local backends), i.e. a new reproducible seed per attempt; the integer actually sent is logged. OpenRouter does not guarantee seeded determinism, so the saved dataset, not regeneration, is the reproducible artifact |
| Prompt | `prompts/generate_v1.txt` (versioned) with four modes: **GENERATE** (new message from a spec: standard messages, zero-intent messages, S/CF shared first versions); **REWORD_EDIT** (given the shared original: different wording, identical intents and states — the **S** second version); **CONTRAST_EDIT** (given the original, one target intent and its new state: change only that state, preserve every other intent, state and as much wording as possible — contrast pairs and the **CF** second version); **PROBE_EDIT** (given the original and a misleading cue: insert that cue while **all** labels stay the same — cue-swap probes). Every mode returns the message plus one evidence span per intent; schema validation, the spec-match check, provenance logging and human checks apply to all modes; for PROBE_EDIT a **cue-present** check additionally requires the requested cue to appear verbatim in the modified message |
| Automatic checks (model-free) | (a) JSON schema and metadata; (b) not truncated and served by the pinned provider; (c) **spec match**: the returned (label, state) pairs equal the requested pairs exactly; (c2) **cue introduced** (PROBE_EDIT only): the requested misleading cue is **absent** from the original and present verbatim in the modified message; (c3) **text changed** (all edit modes): the normalized edited text (lower-cased, whitespace collapsed) must differ from the original — an unchanged message is rejected even though within-group near-duplicates are otherwise exempt; (d) word count in range; (e) every evidence span occurs verbatim in the message and spans do not overlap; (f) duplicate checks (scope below); (g) **implicit NOW** (specs drawn as implicit): no timing or urgency word anywhere in the message (regex: now, today, right away, as soon as possible, urgent, quickly, …); (h) **label paraphrase** (intents drawn for it): the label's content words do not appear as one phrase; (i) **firm DECLINED**: no "for now / yet / at this time / at the moment" in a DECLINED evidence span; (j) **no clichés** found in task 3: no salary / payday, no "I hope you're…", no "a few things" in single-intent messages |
| Duplicate scope | Exact and near duplicates (char 5-gram Jaccard ≥ 0.8) are removed within and across pools, **except** intended similarity inside a matched group (the two versions of a contrast pair; a cue-swap probe and its original; the shared first version and the S/CF second versions of the same skeleton), which is permitted and logged. No exemption across train, dev and test pools |
| Label-support verifier (task 3) | The generator labels its own text, so check (c) cannot detect **topic drift** (timing batch: a SWIFT-transfer sentence labelled `top_up_by_bank_transfer_charge`). After all model-free checks pass, `meta-llama/llama-3.3-70b-instruct` (OpenRouter, pinned to `deepinfra` fp8, temperature 0, strict JSON, `data_collection: deny`; `prompts/verify_v1.txt`) annotates the message **blind** — message and the 77 label names only, never the spec. The record is rejected (counted as a failed attempt) unless the verifier's **set of labels** equals the spec's. **States are never filtered**: rejecting messages whose state a strong model misreads would remove exactly the implicit cues under study; the verifier's states are stored and disagreements are shown to reviewers as flags. The verifier is a different, larger model than the generator, from the generator's family (licence already reviewed), and is **not** one of our baselines (Qwen) or models. Validation on the 34 timing-batch messages: it rejected every message whose topic both annotators had disputed and matched both annotators' labels on the doubly annotated messages. Cost ≈ $0.0001 per call |
| Semantic validity | A model may only **reject** a record (the verifier above), never accept one. **Evaluation records** (dev evaluation, generated test, human-written test) are each individually human-validated; dev-tuning records are individually single-reviewed; **training records** pass the automatic checks, including the verifier, and are validated by sampled audits (§3.4), not record by record. **Filter audit:** per pool, the verifier rejection rate is reported, and a random sample of 30 verifier-rejected messages (or all, if fewer) is human-reviewed blind to estimate its false-rejection rate; if it exceeds 20%, the verifier prompt is revised before the next pool and the change is logged. Model A/B and baseline predictions are stored after acceptance as diagnostics and never accept or reject a record |
| Retry / replacement | Up to 3 attempts per spec, each with its own seed and logged attempt number; afterwards the whole matched group is regenerated or replaced and distributions re-checked |
| Logging | Every attempt: record_id, group_id, attempt, seed sent, source_ids, spec, prompt ID, output, spans, check results, decision, rejection reason, finish reason, input/output tokens and cost. Provenance is backend-specific: **API** — model slug, endpoint, provider actually used, OpenRouter generation id, timestamp; **local fallback** — HF model revision, tokenizer revision, quantization config, library versions |

Licences (BANKING77 CC-BY-4.0; Llama 3.1 Community Licence; Qwen2.5-1.5B-Instruct Apache-2.0; DistilBERT Apache-2.0), API usage and cost are recorded in `docs/data_card.md`.

**Compute and generation backend.**
- **Training and local inference:** the team's RTX 4080 (16 GB VRAM, 64 GB RAM) is the primary platform for Models A and B, the DistilBERT baselines and Qwen2.5-1.5B zero-shot (all fit without quantization). Colab/Kaggle are emergency fallbacks only (e.g. hardware failure during tasks 6a–6c or 14a), using the same locked configs; any use is logged.
- **Generation (primary):** OpenRouter, `meta-llama/llama-3.1-8b-instruct` pinned to the `coreweave/bf16` endpoint. The API key is read from a git-ignored `.env` file.
- **Smoke test (task 3), saved to `reports/smoke_test.md` with the raw endpoint metadata JSON:** (1) confirm the exact endpoint slug, `bf16` quantization and that `seed` and structured output are listed as supported; (2) 20 requests confirming that the provider pin holds and the response passes the schema; (3) repeatability measured empirically — the same request with the same seed sent 3 times, identical-output rate reported (acceptance of the parameter is **not** treated as proof of determinism); (4) measured tokens and cost per call → forecast of total cost, including retries at the measured acceptance rate; (5) a **local fallback benchmark** on the RTX 4080 with representative requests (k = 1, k = 3 and a matched-edit pair): peak VRAM, tokens/s, acceptance rate and projected runtime. **Joint backend and size selection (end of task 3, before task 1b):** backend selection and dataset-size selection are finalized **jointly** at the end of task 3, after the smoke test, the local benchmark and the timing batch. The selected configuration must satisfy both the annotation-hour budgets in §3.4 and, when using OpenRouter, the $10 API cap including retries (the API is eligible only if checks (1)–(2) pass). The predefined size-reduction policy (§3.4) is applied if either budget is exceeded. If no acceptable API configuration fits, the benchmarked local fallback is selected, provided its projected runtime fits the schedule. If neither backend is feasible, the execution blocker is reported before scaling. The final backend and sizes are recorded in `docs/sizes.md` before task 1b, and the selected backend is used for **all** pools.
- **Budget enforcement:** a dedicated API key with a $10 credit limit set in the OpenRouter dashboard; before every request the generator checks cumulative logged cost (including retries and rejected attempts) plus the next request's maximum cost against the cap; at 80% it stops for review.
- **Mid-run failure policy:** temporary errors (rate limits, timeouts) → resume with the same endpoint after back-off. Permanent unavailability or budget exhaustion → stop; generators are **never mixed within a matched comparison** (S vs CF, a contrast pair, a test pool). The affected pools are regenerated entirely with the fallback backend and the change is documented in the data card. **Frozen datasets are never overwritten:** a regenerated pool is a new, separately versioned dataset with its own validation and hash; earlier results are kept and reported, and a test pool is never replaced in response to observed scores.
- **Local fallback configuration:** `meta-llama/Llama-3.1-8B-Instruct` (HF revision and tokenizer revision pinned), bitsandbytes 8-bit, the same prompt and decoding parameters (temperature 0.8, top-p 0.95, max_new_tokens 400, same seed rule), JSON validated locally against the same schema after generation; all automatic checks except the provider check apply unchanged. The label-support verifier (70B) cannot run on the RTX 4080, so it stays on the API under any generator backend (≈ $0.0001 per call, within the shared $10 cap).
- **Llama 3.1 licence compliance** (Community Licence §1.b.i, §1.b.iii, §1.b.iv and Acceptable Use Policy, read 2026-12-05; summary in `docs/references.md`; release check in task 17): the generated data are always labelled as **synthetic, generated by Llama 3.1 8B Instruct**, never presented as human-written; the README shows "Built with Llama" and links the licence; a full copy of the licence is included with any released dataset or classifier; the NOTICE file is added only if Llama Materials themselves are distributed; any published classifier checkpoint trained on generated data is named with the prefix "Llama" (conservative reading of §1.b.i), e.g. `Llama-QuotedScope-ModelA`; generated messages are scanned for PII-like strings (account/card numbers, e-mails, phone numbers, names) before release; no fraud or phishing templates and no financial advice are published.
- **Data handling:** requests contain only text derived from public BANKING77 utterances and generation specs — no personal or sensitive data. The provider's data policy is recorded in the data card; `data_collection: "deny"` is requested if the smoke test shows the pinned endpoint still serves it.

### 3.4 Human review protocol

- **Step 1 — blind judgments.** For dev-evaluation and generated test messages, Liza and Shai each annotate independently, seeing only the message (two documented exceptions: the dev tuning set is single-reviewed, §3.1; the human-written test uses author labels plus one blind annotation, §3.1). Fields: number of intents (0–3/unclear); for each intent: free-text description, BANKING77 label (or unclear), status, polarity, timing, evidence span; naturalness (ok/not ok).
- **Acceptance.** Both annotations match the intended intent set and every intent's state, and the message is natural. Single-reviewed dev-tuning messages must pass the same semantic validity rules with the one annotation. Otherwise → adjudication (labels revealed, joint discussion) → accept or reject, reason logged.
- **Step 2 — pair and probe validation** (labels visible). Contrast pairs: same intent set in both versions; exactly one intent's state differs, in the intended direction; all other states unchanged; no extra request or material change; both versions natural. Cue-swap probes: wording changed, intent set and all gold states unchanged. A failing pair or probe is rejected as a whole.
- **Agreement before adjudication:** intent-set exact agreement and Cohen's κ for each attribute dimension (on intents both reviewers found, with N per dimension).
- **Training data audit:** the sampling unit is the **standalone message** for the main pilot (no paired records) and the **complete matched group** for paired data (shared first version + its S and/or CF second version); two messages from one group are never counted as independent observations. A matched group is **valid** only if every constituent message passes the message-level rules and the intended relation holds (S: all states unchanged; CF: exactly the intended intent changes to the intended state, others unchanged). One reviewer audits a stratified random sample: main pilot 60 messages; S-small and CF-small **30 groups each**; full S and CF arms **60 groups each** (S: 120 messages; CF: 120 messages). Threshold per arm: observed validity ≥ 95% and Wilson 95% lower bound ≥ 88% (at 30 groups with no failures the lower bound is ≈ 88.6%, so the rule is attainable; at 60 groups ≈ 94.0%). Otherwise the failing style is fixed, its matched groups regenerated, and the arm re-audited. The final 30-message audit of Model A's zero-intent negatives uses the same rule (≥ 95% observed, Wilson lower bound ≥ 88%; 30/30 gives ≈ 88.6%).
- **Workload** (2 min per message per reviewer; to be replaced by the timed rate from task 3):

| Item | Messages | Reviews | Person-hours |
| --- | --- | --- | --- |
| Timing batch (task 3): 20 messages from train/tuning sources, independently double-reviewed | 20 | × 2 | 1.3 |
| Dev evaluation: 100 messages + 25 pairs (50 new) + 20 probes (20 new; originals reused) | 170 | × 2 | 11.3 |
| Dev tuning set | 60 | × 1 | 2.0 |
| Dev pair/probe validation + adjudication | — | — | ≈ 1.5 |
| Pilot audits (60 messages + 2 × 30 groups × 2 messages) | 180 | × 1 | 6.0 |
| **Interim total (12-07 – 12-11)** | | | **≈ 22.1** (≈ 11 each) |
| Test: 300 messages + 100 pairs (200 new) + 50 probes (50 new; originals reused) | 550 | × 2 | 36.7 |
| Test pair/probe validation, adjudication, retries | — | — | ≈ 6 |
| Full-arm audits (2 × 120) + zero-intent audit (30) | 270 | × 1 | 9 |
| Human-written test (write + cross-review 40) | 40 | — | ≈ 5 |
| **Final total (12-12 – 12-20)** | | | **≈ 57** (≈ 28.5 each) |

  **Size budget rule (task 3; applied jointly with the API budget, §3.3).** Total workload is recomputed from the timed rate (incl. pair/probe validation and adjudication) and the pilot acceptance rate (extra generations needed per accepted record). Stretch sizes are chosen only if the recomputed interim total fits **≤ 24 person-hours** (12-07 – 12-11) and the final total fits **≤ 60 person-hours** (12-12 – 12-20); otherwise base sizes are used. If even base sizes exceed the budget, the **annotation** budget is reduced first by dropping task 7 (its 120 audit messages) and, if still over budget, by the predefined **contingency sizes**: dev evaluation 70 messages + 15 contrast pairs + 10 probes; generated test 200 messages + 60 contrast pairs + 30 probes. Deferring the Qwen baselines saves implementation and inference time, not annotation time, and is used only for compute or schedule pressure (§6 cut order). Sizes are fixed before any scoring and never reduced after seeing results.

### 3.5 Data cards

Per pool: message count, intent count distribution, state distribution, label coverage (of 77), style/tone/length coverage, acceptance and rejection counts by reason.

### 3.6 EDA: four decisions, plus data-quality checks

| Observed evidence | Decision it supports |
| --- | --- |
| Token-length percentiles by k and style; % over 128/256 tokens | Max sequence length for Models A and B |
| Cue–state and intent–state association (heatmaps, Cramér's V) in accepted data; accuracy of the cue-word rule on dev; **label-only baseline** (state predicted from the intent label alone, majority state per label on train) vs the majority-state baseline on dev | How strong the cue and label shortcuts are; whether to rebalance cues or intent–state sampling |
| Rejections by style, k and state | Prompt revisions; keep or drop a style |
| Reviewer disagreement per attribute on the double-reviewed timing batch (train/tuning sources); source-label noise (sampled train/tuning sources vs Ying & Thomas flags) | Annotation rules finalized **before** the evaluation set is generated and frozen; exclude noisy sources |

Decision-driving analyses (the table above) use training, pilot and dev-tuning data only; statistics of the dev evaluation set are descriptive. Because task 8b runs after the main pilot is generated and training has started, its decisions (prompt revisions, cue or sampling rebalancing) apply to **subsequent** generation (tasks 11–13) and the final experiments; an earlier change is made only if it is actually implemented, logged and re-reported. Data-quality table: null/empty/malformed text, missing metadata, exact and near duplicates before/after filtering, cross-pool overlap, label distribution per pool, intent co-occurrence, k distribution, state distribution per position. Hypothetical consequences are never presented as actions taken.

---

## 4. Experimental design and baselines

### 4.1 Training data for the models

Model A and Model B use different training units. Model A learns from **messages** (including k = 0). Model B learns from **message–intent instances**: a message with k intents yields k instances `(intent, message) → state`; k = 0 messages yield none. Every data card reports both counts.

| Model / run | Training data | Size |
| --- | --- | --- |
| Model A (interim) | Train-pool BANKING77 single utterances (k = 1) + main pilot standard messages (k = 0–3) | ≈ 9,000 + 1,000 messages |
| Model A (final) | Same singles + 3,000 generated standard messages: **2,700 intent-bearing** messages (k = 1–3) taken from the S arm (first and reworded second versions, sampled to keep the k = 1/2/3 shares of the generation targets) + **150 generic zero-intent** + **150 banking hard negatives** (k = 0 = 10%) | ≈ 9,000 + 3,000 messages |
| Model B main (interim) | All instances from the main pilot messages with k ≥ 1 | ≈ 1,000 messages → estimated ≈ 1,750 instances from the target k distribution; actual count measured and reported |
| Model B S-small / CF-small (optional interim) | 150 k ≥ 1 specs each, as below | 300 messages each, equal instance counts |
| Model B **S** (final) | 1,500 specs with k ≥ 1. Each spec → a shared first version + a second version that **rewords it with all states unchanged** | 3,000 messages |
| Model B **CF** (final) | Same 1,500 specs. Same shared first version + a second version that **changes exactly one intent's state** | 3,000 messages |

**Matched between S and CF:** specs (all k ≥ 1), source utterances, intent sets, k distribution and therefore **identical instance counts**, the shared first version, styles, tone, length, cue pools, generator, decoding, filters, Model B configuration, initialization, seeds and checkpoint selection. **Not identical by construction:** state distribution (CF's changed versions shift it) and state diversity per skeleton. The changed intent and target state are chosen per spec so that CF's aggregate state distribution stays as close as possible to S's; remaining differences are measured and reported. CF − S is interpreted as the effect of the **complete counterfactual procedure**.

**Model A imbalance check:** in the interim, ≈ 90% of Model A's training messages are BANKING77 singles. Dev-tuning results by k are monitored; if Model A under-predicts k ≥ 2, generated messages are up-weighted (balanced batch sampling) and the change is reported.

### 4.2 Model configurations

- **Model A:** `distilbert-base-uncased`, 77 sigmoid outputs, binary cross-entropy; decision threshold tuned on the dev tuning set (single global threshold); empty set if no score passes it; output capped at the **top 3** scores above the threshold (task contract 0–3), with the number of capped messages reported.
- **Model B:** `distilbert-base-uncased`, input `"<intent label in words> [SEP] <message>"`; heads: status (2), polarity (2), timing (2); loss = sum of masked cross-entropies, with applicability masks taken from the **gold** parent attributes (polarity loss only on gold-open instances; timing only on gold open + want instances); a conditional loss term is skipped when a batch has no applicable instances; predicted state derived from the heads. An alternative 4-way single-head variant is a reported ablation if time allows.
- **Shared:** AdamW, lr 5e-5, weight decay 0.01, batch 32, linear schedule with 10% warmup, ≤ 5 epochs, early stopping on the dev tuning set (patience 1; Model A: micro-F1, Model B: state macro-F1), max_length set from EDA task 8a then locked, seed 13 for the interim, 13/21/42 for final. Saved per run: config YAML, checkpoint ID, library versions, hardware, runtime, git commit.

### 4.3 Baselines and diagnostics

| Method | Input | Type | Specification |
| --- | --- | --- | --- |
| Single-intent DistilBERT (BANKING77 only) | Raw message | End-to-end, intent detection | 77-way softmax; predicts exactly one intent — shows the cost of the one-intent assumption |
| Clause-split + single-intent DistilBERT | Raw message | End-to-end, intent detection | Split on sentence and conjunction boundaries; keep clause predictions with probability ≥ τ (tuned on the dev tuning set); de-duplicate |
| Cue-word rules | Message + intent label (gold in the oracle setting; in end-to-end, the predicted intents of the detector of the evaluated pipeline — Model A or clause-split) | Attribute tagging | Split the message into clauses; align the intent to the clause with the highest single-intent-classifier probability for that label; in that clause: DONE if a completion cue, else DECLINED if a negation cue, else LATER if a deferral cue, else NOW. Gold evidence spans are **never** used |
| Majority state | Intent label | Attribute tagging | **Intent-specific** majority state in the training data, with the global majority state as fallback for intent labels unseen in training; it also measures how much an intent–state shortcut alone achieves |
| Qwen2.5-1.5B-Instruct zero-shot — joint | Message + 77 label names with short definitions | End-to-end | One prompt returns intents and states as JSON |
| Qwen2.5-1.5B-Instruct zero-shot — tagging | Message + one gold intent | Oracle tagging | Separate prompt returns the state of the given intent |

Both Qwen prompts are chosen on the dev tuning set; greedy decoding; output parsed by exact match, then case/space-normalized match. Oracle results (gold intents supplied) and end-to-end results are reported in separate tables.

### 4.4 Metrics

**Evidence size.** Every metric is shown with its support. At base size, the **standard** dev-evaluation subset has 100 messages and ≈ 175 intent instances at the target cardinality distribution (the complete base evaluation set has 170 unique messages including contrast-pair and probe messages, which are reported as robustness subsets); macro-F1 is reported together with **how many of the 77 labels actually occur** (n/77), and small groups are shown as counts with percentages (e.g. "1 false alarm out of 10 zero-intent messages (10%)").

**Intent detection (Model A and baselines).** Micro- and macro-F1 over the 77 labels (macro over labels present in the gold set); exact-set accuracy; intent-count accuracy; breakdown by k; on k = 0 messages, the **zero-intent FP rate** (share with ≥ 1 predicted intent) and, separately, the **zero-intent failure rate** (FP or invalid output); invalid-output share in its own column.

**Attribute tagging with gold intents (oracle setting).** Two kinds of metrics are kept apart:
- **Cross-method comparison (all taggers):** every method's output is reduced to a **decoded state**; status, polarity and timing are then read off the decoded state (e.g. a decoded DONE yields no polarity/timing). **Decoded-attribute accuracy** is computed on gold-applicable instances, and a missing applicable attribute counts as incorrect. Plus 4-state accuracy, macro-F1 and a 4 × 4 confusion matrix with support — **which states are easy and which are hard**; accuracy by position and by k.
- **Model B head diagnostics only:** each conditional head's raw prediction on gold-applicable instances regardless of the predicted parent, with its N. These are not compared with rules or Qwen, which have no separate heads.

**End-to-end (A → B).** Tuple micro-F1 over (intent, state) pairs (correct only if both match); **exact tuple-set accuracy** per message (a k = 0 message is correct only if the prediction is empty).

**Robustness.** Contrast-pair accuracy: share of pairs where the changed intent's state is right in **both** versions and all unchanged intents' states are right. Cue-swap probes: **modified-message accuracy** (all intents' states correct in the modified message) and **pairwise probe robustness** (original and modified both fully correct; primary probe metric). Held-out styles and held-out cue phrases vs in-distribution. Human-written test (final).

**Invalid outputs** (Qwen; reported in their own column). Detection: an invalid output is scored as an empty prediction for set F1 (every gold intent becomes a false negative) and as **incorrect** for exact-set accuracy and k-accuracy, even when the gold set is empty. On k = 0 messages an invalid output counts toward the **zero-intent failure rate** but **not** toward the zero-intent FP rate (it predicts no intent). Tagging: an invalid state is wrong for every decoded attribute and for the decoded state; the state confusion matrix gets an extra **INVALID** prediction column (counts per gold state). End-to-end: invalid = no tuples, and the exact tuple-set is incorrect. Every table shows N per cell.

**RQ2** is measured in the **oracle tagging setting** (identical gold intents given to S and CF), which isolates attribute training from detection errors; end-to-end comparisons use the same frozen Model A for both taggers. Contrast pairs are built from distinct test sources, so pairs are independent resampling units. For each seed s, Δ_s = contrast-pair accuracy(CF_s) − (S_s) on the same pairs; report mean Δ and seed SD. Paired bootstrap, 10,000 resamples of contrast pairs; in each resample compute the mean over seeds of Δ_s; 2.5/97.5 percentiles give the 95% CI, **conditional on the three selected seeds**. The standard-test change in state macro-F1 (CF − S) gets its CI the same way, resampling standard test **messages** (the unit there, since that set has no pairs) with both arms aligned on each sample. No minimum effect size or tolerance is pre-set (H2, §1.1).

---

## 5. Initial results and error analysis (to be populated with measured values only)

### 5.1 Tables planned for the interim (frozen dev set)

| Intent detection | Micro-F1 | Macro-F1 | Exact set | k-accuracy | Zero-intent FP rate | Zero-intent failure rate | Invalid % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Single-intent DistilBERT | — | — | — | — | — | — | n/a |
| Clause-split + single-intent | — | — | — | — | — | — | n/a |
| Qwen zero-shot (joint prompt) | — | — | — | — | — | — | — |
| **Model A** | — | — | — | — | — | — | n/a |

| Attribute tagging (oracle: gold intents) | Decoded status acc. (N) | Decoded polarity acc. (N) | Decoded timing acc. (N) | 4-state macro-F1 | Contrast-pair acc. | Probe robustness | Invalid % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Majority | — | — | — | — | — | — | n/a |
| Cue-word rules | — | — | — | — | — | — | n/a |
| Qwen zero-shot (tagging prompt) | — | — | — | — | — | — | — |
| **Model B main (≈1,000-message pilot)** | — | — | — | — | — | — | n/a |

| End-to-end | Tuple micro-F1 | Exact tuple-set acc. | Invalid % |
| --- | --- | --- | --- |
| Clause-split + cue-word rules | — | — | n/a |
| Qwen zero-shot (joint prompt) | — | — | — |
| **Model A → Model B main** (or, if Model A is late, **clause-split → Model B main**, labelled as such) | — | — | n/a |

All three tables above are computed on the **standard** dev-evaluation messages only (count per `docs/sizes.md`; base 100, incl. 10 k = 0 messages). Contrast pairs and cue-swap probes are robustness subsets: the contrast-pair and probe columns use only those records, and they never enter the standard metrics. Optional separate table, only if task 7 is completed: Model B S-small vs CF-small (300 messages each, same configuration, seed 13), labeled "pilot, one seed, not a test of H2". If task 7 is not completed, neither row is shown. Plus the state confusion matrix with support and breakdowns by k, position and style.

### 5.2 Examples on slides

Three worked examples (§1.1) for the task; then real records only: 2 accepted messages, 2 rejected generations with reasons, 2 correct predictions, 4 errors sampled at random within error categories with a recorded seed.

### 5.3 Two-level error analysis

**Level 1 — observed outcomes, counted once each:**
- *Detection* (per gold/predicted intent): missed intent (FN) · spurious intent (FP). A wrong label is **not** a third count; it appears as one FN + one FP, and "confusable label" is a separately reported **subset analysis** of FN/FP pairs within the same message.
- *Tagging* (per correctly detected intent): wrong status (done ↔ open) · wrong polarity (want ↔ not_want) · wrong timing (now ↔ later), shown as the state confusion matrix specified in §4.4 (4 × 4 with support, plus the INVALID prediction column for Qwen).
- *Invalid output* (per message).

**Level 2 — suspected contributing causes** (multi-label; hypotheses until a diagnostic supports them):

| Cause | Diagnostic evidence | Impact | Candidate fix |
| --- | --- | --- | --- |
| Cue shortcut ("last week" → DONE) | Cue-swap probe failures; held-out cue gap | Wrong state when wording varies | CF training; cue rebalancing |
| Position bias | Accuracy by mention position | Phrasing-dependent tagging | Balanced positions |
| Confusable intents | Confusion between close BANKING77 labels | Wrong service | Report per-label; similarity-aware sampling |
| Implicit negation / deferral | Review tags | DECLINED or LATER read as NOW | More varied cues |
| Too many intents (k = 3) | Accuracy by k | Missed intents | More k = 3 data; threshold tuning |
| Truncation | Span beyond max_length | Missed intent | Longer max_length |
| Generator artefact | Generated vs human-written gap | Overstated scores | Held-out styles, human-written test |
| Source label noise / annotation ambiguity | Reviewer disagreement | Unclear gold | Exclude or tighten rules |

Denominators are labeled on the slide: FN over gold intents, FP over predicted intents, tagging errors over correctly detected intents, invalid over messages; Level-2 frequencies over errors only (causes may overlap). Which states are easy or hard is answered only from measured results. The main slide shows 2–3 informative cases; the full taxonomy goes to backup.

---

## 6. Completion plan

| # | Task | Scope | Owner | Due | Output | Depends on | Risk | Fallback |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **Provisional** design | Draft label schema + annotation guide, prompt v1, generation config, candidate cue pools, references verified, feedback log; update README/WORK_PLAN/TASKS to the current plan version (v4.17) | Both | 12-06 | Drafts of `docs/annotation_guide.md`, `prompts/`, `docs/references.md`, `docs/feedback_log.md` | — | Late decisions | Log later changes |
| 2 | Source partitioning + leakage audit | Stratified train/dev split; dev split into tuning and evaluation halves; test-source assignment to generated, human-written and probe families; manifests; data-quality checks | Shai | 12-07 | `data/manifests/*` | — | Near-dups | Drop sources |
| 3 | API smoke test + cue reservation + timing batch + size decision | 20-request OpenRouter smoke test (provider pin, bf16, seed, structured output, cost forecast) and local 8-bit fallback benchmark; reserve held-out cues using train/tuning originals only (§3.3); generate the 20-message batch from train/tuning sources **logging every attempt, acceptance and rejection** (provisional acceptance rate for the size budget), annotated independently by both reviewers: measures time and preliminary disagreement, which is used to finalize the annotation conventions. **Round 1 was stopped partway** (labels too obvious, NOW almost always explicit, topic drift; `reports/task3/annotation_round1_findings.md`); the cue-explicitness rules, checks (g)–(j) and the label-support verifier (§3.3) were added, and a **round-2 batch** (`t3b-*`, accepted only through the verifier) is annotated blind by both reviewers and replaces round 1 for time and agreement; round-1 partial annotations are kept as evidence. Then finalize backend and dev/test sizes (contingency / base / stretch) **jointly** under the annotation budget (§3.4) and the API budget (§3.3), and record the selected backend, sizes and subgroup targets in `docs/sizes.md` before any scoring | Both | 12-07 | `reports/smoke_test.md` + raw endpoint metadata JSON, local-fallback benchmark, selected backend config, reserved-cue list, workload estimate, `docs/sizes.md` | 1, 2 | Slow review | Apply the size budget rule in §3.4 |
| 1b | **Design lock** | Finalize annotation conventions from the timing-batch disagreements; lock prompt, generation config and cue pools; complete and log the structured literature search (§2.2) — if incomplete, the conservative novelty wording stays | Both | 12-08 | Locked `docs/annotation_guide.md`, `prompts/generate_v1.txt`, `configs/generation.yaml`; search log in `docs/references.md` | 1, 3 | Unresolved ambiguity | Reject ambiguous patterns explicitly |
| 4 | Dev tuning + evaluation sets | Using the dev halves from task 2 and the sizes in `docs/sizes.md`. Tuning set: 60 messages, one reviewer. Evaluation set (base: 100 messages + 25 contrast pairs + 20 probes); blind double review; pair/probe validation; κ; held-out-cue scan; freeze + hash | Both | 12-09 | `data/dev_tune/`, `data/dev_eval/` frozen | 1b, 2, 3 | Low acceptance | Simplify styles; report actual N |
| 5 | Main pilot training data | ≈ 1,000 standard messages (k = 0–3, incl. hard negatives) from train sources; held-out-cue scan; 60-message audit | Liza | 12-09 | `data/pilot/main` + audit | 1b, 2 | Generator quality | 500 messages |
| 8a | Length + quality EDA | Length percentiles on pilot and dev-tuning data, quality table → lock max_length | Liza | 12-09 | `notebooks/eda_length.ipynb`, `configs/*.yaml` | 2, 4, 5 | Time | 256 if > 1% exceed 128 |
| 6a | Baselines | Single-intent DistilBERT, clause-split, cue-word rules, majority, Qwen zero-shot on the frozen dev set | Shai | 12-10 | `results/interim/baselines.json` | 2, 4, 8a | GPU time | Colab/Kaggle |
| 6b | Model A + Model B main | Train both with locked config; evaluate detection, oracle tagging and end-to-end A → B on the frozen dev set; if Model A is late, also score **clause-split → Model B** end-to-end on the same set | Shai | 12-10 (Model A by 12-11 at the latest) | `results/interim/models.json` | 4, 5, 8a; 6a (clause-split detector, required only for fallback scoring) | Compute | Both models are mandatory. If Model A misses 12-11, the deck shows clause-split as a clearly labeled **interim fallback detector** and Model A is delivered by 12-16 (milestone 6c) |
| 7 | Matched pilot S-small vs CF-small (optional) | Generate 150 k ≥ 1 specs → 300 + 300 messages (disjoint train sources); audit 30 groups per arm; train both with seed 13 | Liza (data) / Shai (training) | 12-11 | `data/pilot/S_small`, `CF_small`, `results/interim/pilot_cf.json` | 1b, 2, 6b | Time | Drop both rows and say so; never at the expense of Models A and B |
| 6c | Complete Model A if deferred (fallback only) | Train Model A with the locked config; frozen-dev detection metrics and end-to-end A → B results | Shai | 12-16 | Trained detector, `results/interim/model_a.json` | 5, 8a | Compute | Colab/Kaggle GPU |
| 8b | Decision EDA | Cue–state and intent–state association, rejections, disagreement, distributions, co-occurrence (decisions from training/tuning data; dev-evaluation statistics descriptive only) | Liza | 12-10 | `notebooks/eda.ipynb`, figures | 4, 5 | Time | Priority: cues, rejections |
| 9 | Error analysis | Two-level taxonomy, state confusion, easy vs hard states; started as each run finishes. Uses **Model A → Model B**, or, if Model A is late, the **clause-split → Model B** interim pipeline on the same frozen dev set | Liza | 12-11 | Error tables + examples | 6a, 6b (Model B; Model A or the clause-split fallback) | Few errors | Stress subset |
| 10 | Evidence freeze + deck | Slides §7, rehearsal; the results slides **name the pipeline actually used** (Model A → Model B, or clause-split → Model B) | Both | 12-12 / 12-13 | `slides/midterm.pptx`, `slides/midterm.pdf` | 6a, 6b (as in task 9), 8a, 8b, 9 | Late results | Show only measured results |
| 11 | Generated test set | Sizes and subgroup counts from `docs/sizes.md` (base: 300 messages + 100 contrast pairs + 50 probes) from test sources; blind double review; pair/probe validation; held-out-cue and style checks; freeze + SHA-256 | Both | 12-18 | Frozen test | 1b, 2, 3 | Review ≈ 43 h (§3.4) | Sizes fixed in advance; shortfall reported as actual N |
| 12 | Full S and CF arms + Model A negatives | 1,500 specs → 3,000 messages each; 300 zero-intent messages for Model A (150 generic, 150 banking hard negatives); 60-group audit per arm and 30-message audit of the negatives; held-out-cue scan; matching report | Shai | 12-20 | `data/train/S`, `data/train/CF`, `data/train/A_negatives`, `reports/audit_S.md`, `reports/audit_CF.md`, `reports/audit_A_negatives.md`, `reports/matching.md` | 5, 11 | Quality | Template-assisted rewrite |
| 13 | Human-written test | 40 messages (20 per author); author labels + blind annotation by the other member; adjudication | Liza | 12-20 | `data/human_test/` | 1b, 2 | Time | Smaller N |
| 14a | Training runs | Model A × 3 seeds; Model B (S, CF) × 3 seeds; dev-only checks | Shai | 12-24 | Checkpoints, configs | 12 | Compute | Fewer epochs, keep 3 seeds |
| L | **Experiment lock** | Freeze configs, prompts, thresholds, seeds, checkpoints, baseline configs; git tag `exp-lock` | Both | 12-24 | Tag + log entry | 11, 13, 14a | Late changes | Post-lock changes reported as post-hoc |
| 14b | Final test scoring | Clean BANKING77 test: **intent detection only** (Model A and detection baselines). Generated and human-written tests: detection, oracle tagging and end-to-end. Tagging is scored only on state-annotated pools | Shai + Liza | 12-27 | Predictions | L | Compute | Drop Qwen3-4B if added |
| 16 | Statistics + error analysis | RQ1 tables, RQ2 bootstrap, seed SD, error analysis | Both | 01-03 | Results + CI | 14b | Inconclusive RQ2 | Report as negative/inconclusive |
| 17 | **Final presentation and repository submission** | Deck, README, code, configs, manifests, licences, clean-environment run; **licence-compliance release check**: synthetic-data labelling, "Built with Llama", a copy of the Llama 3.1 Community Licence with any released dataset or classifier, "Llama" name prefix on released checkpoints, NOTICE file only if Llama Materials are distributed, BANKING77 CC-BY-4.0 attribution, PII scan | Both | 01-07 deck / 01-17 repo | Final deck, reproducible repo | 16 | Env issues | Pinned requirements, single run script |

Interim execution order: 1 → 2 → 3 → 1b → {4, 5} → 8a → {6a, 6b} → {7, 8b} → 9 → 10.
Cut order if time slips: matched pilot (task 7) → Qwen baselines → 4-way single-head ablation. Never cut: frozen tests, experiment lock, the two fine-tuned models (Model A and Model B, as the lecturer requested), the end-to-end evaluation, the final S vs CF comparison, reproducibility. **Protected interim minimum (dependency-complete):** tasks 1, 2, 3, 1b, 4, 5, 8a, 6a (single-intent, clause-split, cue-word, majority), 6b, 8b, 9, 10.

---

## 7. Interim deck outline (13 slides + backup)

1. Title + research objective
2. Why mixed intents: the one-intent assumption, two worked examples (incl. a zero-intent case) plus **one measured example** from the frozen dev set: a reviewed message with its gold labels, the baseline prediction and the model prediction (ideally a case where both intents are found but one state is wrong — showing why detection and tagging are evaluated separately)
3. Task: attribute hierarchy diagram (status → polarity → timing → 4 states), RQ1, RQ2, H2
4. Lecturer feedback → what we changed (F1–F8 grouped)
5. Related work: 4 papers (full table in backup)
6. How the literature shaped the design
7. Two-model pipeline (main) + one compact S vs CF example
8. Data, splits, generation and review pipeline with real message and instance counts
9. EDA: four findings → four decisions (incl. cue–state heatmap)
10. Intent detection results (by k, zero-intent false positives) — detector named (Model A, or the clause-split interim fallback)
11. Attribute tagging (oracle) + end-to-end results for the pipeline actually used (Model A → Model B, or clause-split → Model B): which states are easy and which are hard
12. Error analysis with real examples
13. Completion plan, risks and fallbacks
Backup: full literature table, generation spec, annotation guide, oracle diagnostics, breakdowns.

## 8. Midterm checklist mapping

| Guide checklist item | Section |
| --- | --- |
| Project refined, changes explained | §1.2–1.3 |
| ≥3 papers in comparison table | §2.1 |
| Dataset with sizes, labels, splits | §3.1, §3.5 |
| EDA interpreted | §3.6 |
| Credible baseline evaluated | §4.3, §5.1 |
| Clean tables and graphs | §5.1 |
| Errors grouped by cause | §5.3 |
| Fine-tuned model planned/under way | §4.2 (Models A and B) |
| Concrete examples | §1.1, §5.2 |
| Completion plan with owners and dates | §6 |

## 9. Likely questions (short answers)

| Question | Answer |
| --- | --- |
| Is this not just "yesterday vs today"? | No: three attribute dimensions, 0–3 intents, held-out cue phrases and misleading-cue probes test exactly that shortcut. |
| Why two models? | Detection and tagging fail differently; separating them shows where errors come from (lecturer's suggestion). |
| Why not 10 attributes? | Three dimensions cover the main decisions a router needs and keep annotation reliable. |
| How are synthetic labels verified? | Blind double review with κ, pair validation, rejection logs, audits with intervals. |
| What exactly differs between S and CF? | §4.1; the residual state-distribution difference is measured and reported. |
| What if CF ≤ S or Qwen beats DistilBERT? | We report it; RQ1 results and the dataset remain contributions. |
| How big an improvement do you expect? | We predict a direction, not a size: there is no prior evidence for a specific number, so we measure the difference and report it with a 95% confidence interval. |

## 10. Revision history

| Version | Basis | Result |
| --- | --- | --- |
| v1 | Proposal + literature review | Reviewer bot: not approved (10 must-fix items) |
| v2 | Fixed the 10 items | Reviewer bot: not approved (R1–R4) |
| v3 | Fixed R1–R4 + 9 non-blocking items | Reviewer bot: approved |
| v4 | Lecturer feedback F1–F8: broadened to mixed-intent detection + per-intent status tagging, two models; all v1–v3 safeguards carried over (C6) | Reviewer bot: direction approved; not approved pending R1–R6 |
| v4.1 | Fixes R1–R6 and the non-blocking items (below) | Reviewer bot: approved, with 4 localized corrections |
| v4.2 | Fixes the 4 corrections: label-preserving cue-swap example + probe group exemption (§3.3); audit units and 30-group pilot audits (§3.4, §6 task 7); final Model A counts 2,700 + 150 + 150 (§4.1); task 6c row (§6) | Reviewer bot: approved; 12 minor items N1–N12 |
| v4.3 | N1 probe originals reused (§3.1, §3.4) · N2 official-test overlap documented (§3.1) · N3 incidental-mention rule (§3.3) · N4 decoded vs head metrics (§4.4, §5.1) · N5 separate dev tuning set (§3.1, §3.2, §4.2, §4.3) · N6 subgroup targets (§3.1) · N7 probe scoring (§4.4) · N8 negatives in task 12 · N9 valid matched group (§3.4) · N10 clean test detection-only (§6 task 14b) · N11 estimated instances (§4.1) · N12 orphan header removed | Reviewer bot: approved; 12 minor items M1–M12 |
| v4.4 | M1 tuning uses tuning-half clean dev only (§3.1) · M2 development-data policy + EDA decisions from train/tuning only (§3.2, §3.6, tasks 8a/8b) · M3 probe originals k ≥ 1, zero-intent robustness at detection level (§3.1) · M4 reserved cues absent from original utterances (§3.3) · M5 human-written test review exception (§3.1, task 13) · M6 zero-intent FP vs failure rate, invalid columns (§4.4, §5.1) · M7 percentages and counts (§3.1) · M8 negatives audit threshold (§3.4) · M9 RQ2 wording (§1.1) · M10 examples marked abbreviated (§1.1) · M11 version references (§1.3, task 1) · M12 task 12 outputs | Reviewer bot: approved; 8 minor items P1–P8 |
| v4.5 | P1 double-reviewed timing batch from train/tuning sources drives annotation rules (§3.4, §3.6, task 3) · P2 reserved-cue selection on train/tuning originals only (§3.3) · P3 invalid outputs in zero-intent failure rate, not FP rate (§4.4) · P4 INVALID column in state confusion (§4.4) · P5 review exceptions cross-referenced (§3.4) · P6 example wording (§1.1) · P7 cue-word detector input (§4.3) · P8 standard metrics vs robustness subsets (§5.1) | Reviewer bot: approved; 6 minor items Q1–Q6 |
| v4.6 | Q1 source partitioning before cue reservation and timing batch (§6 tasks 2, 3) · Q2 provisional design (task 1) → design lock after timing batch (task 1b); tasks 4, 5, 7, 11 depend on 1b · Q3 size budget rule (§3.4) · Q4 single-review acceptance for tuning (§3.4) · Q5 "dev-tuning results" (§4.1) · Q6 confusion-matrix reference (§5.3) | Reviewer bot: approved; 6 minor items T1–T6 |
| v4.7 | T1 acceptance rate logged in the timing batch (task 3) · T2 contingency sizes and deferral order (§3.4) · T3 task 13 depends on 1b · T4 evaluation vs training validation distinguished (§3.3) · T5 gold-parent loss masks (§4.2) · T6 intent-specific majority with global fallback (§4.3) | Reviewer bot: approved; 3 minor items U1–U3 |
| v4.8 | U1 `docs/sizes.md` authoritative; proportional subgroup targets (§3.1, §5.1, tasks 4, 11) · U2 annotation vs compute reductions separated (§3.4) · U3 task 8b decisions apply to subsequent generation (§3.6) | Reviewer bot: approved; 1 minor wording item V1 |
| v4.9 | V1 task 3 size wording (contingency / base / stretch) and fallback column | **Reviewer bot: fully approved — no remaining issues, including minor ones** |
| v4.10 | Compute decision: generation via OpenRouter (Llama 3.1 8B, pinned bf16 provider) + all training on an RTX 4080; per-attempt seeds; spec-match and truncation checks; max_tokens 400; smoke test in task 3; verified references (Zamula & Loskutov restored with its nuance) | Reviewer bot: approved; 8 technical items W1–W8 |
| v4.11 | W1 smoke test saves endpoint metadata and results · W2 dedicated key with $10 limit + pre-request budget check + forecast · W3 mid-run failure policy, no mixed generators · W4 repeatability measured, not assumed · W5 31-bit big-endian seed, logged · W6 local fallback config · W7 backend-specific provenance · W8 data policy; RTX 4080 primary, Colab/Kaggle emergency only (§3.3) | Reviewer bot: approved; 4 minor items X1–X4 |
| v4.12 | X1 backend selection also requires the cost forecast to fit the cap · X2 frozen datasets never overwritten; regenerated pools versioned separately · X3 local fallback benchmarked in task 3 · X4 task 3 outputs list the smoke-test report, metadata and selected backend config | Reviewer bot: approved; 1 minor item Y1 |
| v4.13 | Y1 backend and dataset sizes finalized jointly at the end of task 3 under both the annotation and API budgets (§3.3, §3.4, task 3) | **Reviewer bot: fully approved — no remaining issues, including minor ones** |
| v4.14 | Team peer review (no change to the experimental design): GENERATE / CONTRAST_EDIT / PROBE_EDIT prompt modes (§3.3); "open = not completed" and DECLINED = the customer's refusal, incl. `declined_*` labels (§1.1); tasks 9–10 usable with the clause-split → Model B interim pipeline; metric support and label coverage (§4.4); conservative novelty wording until the search log exists (§2.2); one measured example on slide 2 (§7); Llama 3.1 licence compliance (§3.3); references updated to published versions | Reviewer bot: approved; 6 minor items Z1–Z6 |
| v4.15 | Z1 REWORD_EDIT mode for the S arm · Z2 cue-present check for probes (§3.3) · Z3 fallback pipeline in task 6b, results template and slides 10–11 · Z4 evidence-size wording (§4.4) · Z5 literature search log in task 1b · Z6 licence-compliance release check in task 17 and licence copy (§3.3) | Reviewer bot: approved; 2 minor items AA1–AA2 |
| v4.16 | AA1 edit modes reject unchanged text; PROBE_EDIT cue must be absent from the original and present in the edit (§3.3) · AA2 task 6b depends on 6a for fallback scoring | **Reviewer bot: fully approved — no remaining issues, including minor ones** |
| v4.17 | Lecturer feedback on the success criterion: the fixed "≥ 5 pp" target and the "2 pp" tolerance are removed. H2 is directional (CF − S > 0); both the contrast-pair difference and the standard-test change are reported as estimates with paired-bootstrap 95% CIs (§1.1, §4.4, §9) | **Reviewer bot: fully approved — no remaining issues, including minor ones** |

**v4 → v4.1 mapping**

| Item | Where addressed |
| --- | --- |
| R1 — zero-intent vs CF contradiction; message vs instance counts | §3.3 (zero-intent row), §4.1 (training units, k ≥ 1 specs, equal instance counts) |
| R2 — annotation conventions, transitions, hard negatives, N/A masking | §1.1 (hierarchy + conventions table), §3.3 (zero-intent hard negatives, contrast transitions) |
| R3 — main pilot vs matched S-small/CF-small | §3.1, §4.1, §5.1, §6 tasks 5 and 7 (separate audits) |
| R4 — cue-word alignment, Qwen oracle prompt, hierarchical metrics, invalid scoring, exact tuple-set, top-3 cap, RQ2 in oracle setting | §4.2, §4.3, §4.4, §5.1 |
| R5 — held-out cue enforcement, probe validation, cue–state and intent–state correlations | §3.3, §3.4, §3.6 |
| R6 — workload, base/stretch sizes, two-model priority and Model A fallback | §3.1, §3.4, §6 (tasks 3, 6b, 11, cut order) |
| Non-blocking: Model A imbalance, matched-group audit unit, independent contrast sources, reconciled k distribution, FN/FP vs confusable subset, end-to-end on slide 11, no naturalness claim, DST/revision literature | §4.1, §3.4, §3.1, §4.4, §5.3, §7, §2.1, §2.2 |
