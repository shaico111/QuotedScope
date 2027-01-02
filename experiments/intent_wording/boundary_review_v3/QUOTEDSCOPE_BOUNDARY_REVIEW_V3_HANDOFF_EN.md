# QuotedScope — Boundary Review V3: 12 intent families, reasoning, and provisional reading
**English companion to the immutable original boundary annotation · 1 January 2027 · DEVELOPMENT ONLY**

This document records the complete editorial review and the separate blind AI reading of the 12 intent-boundary families. It is a companion to the [24 original boundary labels at commit 220678e1](https://github.com/shaico111/QuotedScope/blob/220678e1d33238501a56e70e9916f29990a15546/experiments/intent_wording/boundary_labels_liza.jsonl), not a replacement or relabeling of the original file. It contains fictional synthetic examples only, not actual participant answers. All intent keys are provisional. The independent reader's answers below are annotations, **not trained-model predictions**. No new training or model scoring was performed. Keep these known development diagnostic families out of training and any independent held-out evaluation.

## 1. What changed, what stayed fixed, and how to use this document

- V2 included 18 core triplet messages and the initial 24 boundary examples. V3 retains/revises the 18 and the 24 boundary ID slots, adds 34 separate controls (27 across the first 11 groups and seven pottery controls), and saves older wordings/ambiguous versions separately. The boundary blind packet has exactly 58 distinct messages = 24 members +34 controls. The v3 default 18 core triplets are separate; additional style and timing triples remain linked to their stories. Count records, not independent people or situations.
- The original 24 published labels correspond to original v2 wordings, with content hashes: **19 clear + five ambiguous** (`activate_my_card-1`, `cancel_transfer-1`, `terminate_account-1`, `edit_personal_details-1`, `pottery-info`), human-reviewed editorial decisions, not independent human gold. V3 uses the same 24 logical IDs but often changes exact text/facts; never assume equal ID means equal text or transfer label without reading. The table and examples below explicitly map original text, current text, randomized `contrast-NN`, provisional author options, and independent AI reading. Original source keys remain unchanged; more natural revisions don't retroactively make original labels correct.
- The independent reading is useful for finding unresolved boundaries but is one separate AI agent of the **same model family**, not a separate human. It saw the guide and the blinded ID/text packet only, in randomized order, with no author keys or earlier discussion. It could recognize related messages in a single session. This is **descriptive agreement** on observed development inputs, not a generalization result or final performance score.
- In V3 all 24 structural/technical tests reportedly passed before the independent review, then 29 with comparison tests. Automatic structure, matching hashes and valid labels are not validation of semantics, naturalness in the population, accuracy, or safety. The old lock, all held-out test materials, architecture and weights unchanged.
- To read blind, use only `QuotedScope_Blind_Review_58_EN.jsonl` (58 ID/text rows). Do not give this keyed companion, the author/reader files, previous reviews or predicted labels to the new reader. Keep source group together. Ask two humans to use unmodified v2 independently, save their full keys/evidence, ambiguity, outside matter and naturalness before revealing earlier readings; resolve disagreements and version any new key before looking at model outputs. Do not use these development examples for a new training/tuning or independent evaluation set; they already informed design.
- For file/version correspondence use original pinned label file above, v3 archive and blind packet SHA-256 below. The separate archived reader and author snapshots give exact evidence and alternatives. Do not present the published v2 labels or the AI read as the agreed final label for a revised V3 input.

### Source versions

| Source artifact | SHA-256 (exact bytes) | Role |
|---|---|---|
| QuotedScope_Synthetic_Transfer_v2_EN.zip | `76b6c08cc0e9fadc083d69be090b9379f6c66989fd4f9fbd42f5c71f72538720` | 32,921 bytes; earlier fixtures, superseded for current wording; original IDs preserved separately. |
| QuotedScope_Synthetic_Transfer_v3_EN.zip | `cfc2b9fd4c34fc7d7a06d7b36990c6c1574fa2beb12d74b61c9f606963ac832a` | 56,677 bytes; last owner-saved final source, 15 members. |
| QuotedScope_Blind_Review_58_EN.jsonl | `028c907183d47c8112eea5ba7c0c58b4d3a84f5d9b2848d6c942e5b368e3434f` | 12,490 bytes; exact read-only blind packet. |
| author_v3.jsonl | `79cee95a9588d147251ade5df893e0f73564389e8cef8441db73bf407d6adc56` | 28,012 bytes; prior options reconstructed BEFORE reader results. |
| reader.jsonl | `333fa4b33cae35f63aaf4c395c289b9d0d32d6d34122fa5cb4d9221e292c7f05` | 25,209 bytes; separate AI reader output, untouched. |
| QuotedScope_Blind_Review_58_EN.html | `5904df2833a710dde819b87798a36e00dc8b75f583695fb666f1a4170c98dcf0` | 82,891 bytes; interactive comparison, source to inspect exact records. |
| intent_contrasts.json (v3 member) | `d8e6e066f3a0ed66155c081c0bd0d289ab3a142fc75e966f972db8464f362af3` | 22 core +27 controls. |
| timing_refund_review.json (v3 member) | `024cc2b0408aa33bd69f7c0775313f6924a5d47f982e3cd9ff740726fc1a4a21` | 2 core +7 controls; two superseded ambiguous variants and earlier core archived separately. |
| PROTOCOL.md / TASK.md (v3 members) | `ce9cd5a14f0485696af2731cd8a93458be190585cdb1eca1b0d96eb5ff59a423` / `dac7d977391f37b91ccbfe9445d086f0b90c3a1fe4121bdb9beaa2916fa2dbbf` | Full generation protocol and offline implementation task, not new change authorization. |
| phrase_audit.txt (v3 member) | `1bc1577dbc01d58b413f37879b62a798d7395a19097676e8e00cb8f2a5ff17ef` | Offline phrase audit, descriptive counts and caveats. |

Sources [pinned annotation guide v2](https://github.com/shaico111/QuotedScope/blob/658576fd1dd00e07119cb792dcc628f7d2f7151d/docs/annotation_guide_v2.md) and [task/rules](https://github.com/shaico111/QuotedScope/blob/658576fd1dd00e07119cb792dcc628f7d2f7151d/docs/post_midterm/02_task_and_labels.md) supersede any unsupported rule inference. The following proposed controls do not establish a new requirement or rewrite old labels.

## 2. Updated v2 interpretation and natural writing rules

**Authoritative reference:** [02_task_and_labels.md at 658576f](https://github.com/shaico111/QuotedScope/blob/658576fd1dd00e07119cb792dcc628f7d2f7151d/docs/post_midterm/02_task_and_labels.md), blob 7f247c883490d62a1947d42fa8ca5667051967c2; [guide v2](https://github.com/shaico111/QuotedScope/blob/658576fd1dd00e07119cb792dcc628f7d2f7151d/docs/annotation_guide_v2.md).

The actual definition covers an **action OR an answer** wanted, previously wanted, or explicitly not wanted by the customer from the bank. A mere event or passing mention is not enough. An open problem reported to support counts as a request even without a question. The published specification explicitly uses “How do I activate my card?” as an **ACTIVE** example, and its test case of a customer asking what to do to get their own card working is activate_my_card ACTIVE. Rule 9 distinguishes asking a present question about a future event (ACTIVE) from requesting a later answer/action (DEFERRED). Rule 2 avoids double-counting the same named problem and remedy; undoing a transfer already sent is cancel_transfer ACTIVE, not REVERSAL of some other intent; same named completed act requested undone is REVERSAL. Rules 1, 3, 6, 7, 8 and 11 remain intact.

**Do not replace this definition with “question = OTHER; action = ACTIVE.”** Distinguish:
- semantic help type (specific action assistance, procedural information, instruction to execute, hypothetical advice, settled issue, explicit refusal, and other);
- target membership under v2 (possibly same topic across different semantic types; a generic inquiry may be truly out of scope depending on topic definition);
- tuple state under v2 (present requested help can be ACTIVE even for a how-to question);
- execution authority (a classifier routing label never authorizes a bank action);
- scoreability (null/ambiguous keys excluded until independently adjudicated, not zero, not OTHER).

The new source owner explicitly leaves activation-channel inquiry, document sufficiency and conditional refund consultation pending. Cancellation-window inquiry for the specific transfer, a fee question in context, and undecided account-closure procedure also deserve this rule-level check. Preserve provisional labels as the source author's hypotheses, not approved gold. If humans both agree that the inquiry requests assistance with that named specific operation, the contrasted inquiry and direct request can both be ACTIVE. Then measure semantic distinction *qualitatively* or as extra annotation metadata and exact tuple **invariance**, not artificial membership flip. If an inquiry is actually outside the target scope, a membership flip is valid after adjudication. If uncertain, keep competing readings and withhold the pair as a whole. Do not change the established seven states or the locked test. Explicit prohibitions remain in-scope matters, not missing topics.

### Writing and semantic-control rules Written generation policy accepted during the author's interactive review

The overarching test: **Would a real customer plausibly send these words if this experiment did not exist?** Naturalness is a second criterion separate from semantic correctness. A message may be natural yet ambiguous. Non-native grammar, ordinary informal wording, short asides, natural indirect questions, and credible unusual requests are not defects. If keeping the experiment's contrast requires contrived wording, replace the whole scenario, not just the sentence. Keep unsuccessful first draft, maximum one repair, and reason; count all rejected attempts. Label what is actually expressed, not the desired prompt. Do not make the writer see the hidden label/answer key. Review using full text only, independently, before seeing original situation or model prediction.

1. **Matched circumstances.** State precisely what is manipulated. If comparing requested assistance, keep event, people, calendar, channel, place, document attachment, prior contact, bank response and neighboring requests fixed. Preserve repeated shared text only within the pair where natural. A shared opening does not prevent drift introduced in the changed clause. A fact change (e.g. hypothetical vs actual debit) is permissible only if it is the intervention. If a general question omits the evidence document, treat it as a separate diagnostic, not same-facts pair.
2. **Compatibility of adjacent matters.** Read the entire message in order. Ask what already happened and whether another sentence answers or contradicts each request. A settled payment can coexist with a true current question; a successful online hotel payment does not establish in-store card usability during a later trip. A customer told the exact same answer already needs a plausible reason to raise it again. Flag both relevant spans and repair all variants symmetrically.
3. **Actual outcome rather than artificially uniform procedural questions.** A duplicate charge customer usually asks how to get money back or what to do; a legitimate choice of whom to contact is realistic when another bank owns the ATM. Do not ban procedural questions or require “how do I report it”; ask whether that is truly the customer's goal. Keep future risk, suspicion (e.g. two receipts), confirmed open debit, and settled debit as explicit scenario states; suspicion can still merit support, therefore ambiguity rather than automatic absence. Compare “what should I do?” vs “how do I get my money back?” with facts fixed. Under rule 2 recovery of the same extra debit or ATM shortfall is not automatically a separate request_refund; a distinct refund on a different purchase needs evidence.
4. **Transactional consistency.** For an ATM, track amount requested, amount offered and accepted, cash actually dispensed, account debit, later credit, and currency/fee/hold differences. Numerical amounts optional; compare like units if stated. A smaller amount voluntarily accepted and actually received with matching debit is not a wrong-cash payout. An actual shortfall can be open or explicitly settled. A promise of future payment/credit alone is not settlement. Keep who operates the ATM vs who holds the account separate. Do not infer missing quantities.
5. **Subject of timed answer.** Distinguish value/time it refers to, answer time, and customer's future decision. Hold same currency pair, direction, payment, reference date and purpose fixed when testing answer now vs later. Rate applied to a completed hotel payment is fixed whether discussed now or at statement call; live quote may change and is a different diagnostic. A planned later currency exchange does not make present question DEFERRED or order the bank to exchange or lock a rate. Ordinary “Will my card work there?” can request answer now with no word “now.” In a separate two-target swap, exchange which request each time modifies, hold words constant and test both changed states. Not a one-state CF.
6. **Potential cues across targets.** Cross cue present/absent with true target present/absent (when natural). Keep full key and unaffected neighbors; vary "fee", "twice" and concrete expressions as actual context permits, not artificial trigger insertion. Track cue contingency tables by split and arm. Similar text/keyword does not prove same intent, and a prediction change alone is not causal evidence that one word caused it. A receipt sent twice is not necessarily a charge twice. Explicit prohibitions still raise a target.
7. **Details a customer would volunteer.** Prompt from the customer's viewpoint: include facts naturally explaining why they write, their goal, constraints and what happened; omit irrelevant destination/details, preserve actor, timing, conditions, prior refusal, relations, and evidence. Do not invent context. Moving abroad can explain a branch-visit question even if destination irrelevant, but does not prove branch access impossible. The country is essential when asking about card usability there. A blind reader flags unnatural or repetitive details and why; only afterward compare situation card. If removal loses information or rationale, preserve that meaning in natural words. An aside can be natural; repeated lexical overlap alone does not certify defect.
8. **Repeated telephone phrase audit.** The editorial reviewer explicitly flagged “update my phone number today so you can reach me” as natural in isolation but suspiciously repetitive across messages. Check all drafts for over-used fixed rationale, repeated phrase n-grams, exact and normalized cross-family repetition, distributions by intent/arm and language. Keep matched wording within a family if it is the experimental control; vary natural forms across unrelated families, e.g. simple update request, new mobile number after move, or contact reason only when it matters. Use “Could you update my phone number today?” in the revised pottery core when that reason is unnecessary. Do not mandate a single phrase or remove legitimate reason; record repeat rates before and after, evaluate fidelity independently. One repeated phrase may become a shortcut even if it is grammatically natural. This is a new rule/diagnostic, not a proven frequency defect without the audit counts.
9. **Condition observability.** If later bank action depends on a condition, the scenario must clarify how the bank could know it has been met: customer follow-up is one route, direct credit to an account held by that bank can be observed by that bank (editorial correction). A credit destination, transaction and relevant deadline must be clear; do not assume automatic monitoring, a cross-bank/private payment feed, authorization to open a claim, or that a card-credit route is necessarily equivalent. Preserve old unknown-trigger variants as historical development, not “fixed” gold. Separate notice-driven and account-observation versions, condition still pending (DEFERRED), missed deadline (ACTIVE), actual credit received (FULFILLED). Asking now about possible future help may be ACTIVE for a specific refund assistance question or OTHER; require independent review.

These rules must apply both to the initial writer and to repair prompts in every arm; no separate easy quality filter for one condition. Human reader records exact evidence and naturalness separately before key reveal, candidate readings when ambiguous, and selection/repair reason. Unreviewed semantic labels are never established by machine validator. Retain one group for all counterfactuals, controls, style variants, and revisions, including archived variants; do not split those across train/test.


## 3. Finished second-stage editorial review — all 12 groups, decisions and controls

The editorial reviewer accepted all six triplets earlier and completed the subsequent 12 boundary families. The source file is a development packet, not a label commit, model experiment, or evaluation result. These are the final **editorial/semantic design decisions** visible in the local source; independent key adjudication is still outstanding, with some comparisons explicitly unscoreable.

| # / target | Latest core contrast and accepted logic | Additional controls, unresolved reading, and scored behavior |
|---|---|---|
| 1 Activate | Customer has the card and asks to update address. Online vs ATM activation channel question versus direct request to activate now. Both help types are meaningful. | First key null, full comparison withheld. Pinned v2 explicitly allows how-to activation as ACTIVE; may preserve both tuples, not flip. Preserve address ACTIVE. No bank execution authority. |
| 2 Change PIN | New card, activation stays ACTIVE, fee inquiry vs direct PIN request. | Fee-acceptance control (fee word present with real PIN request). Fee inquiry is provisionally OTHER, review if considered specific-operation answer; same facts, no semantic change to activation. |
| 3 Cancel transfer | Ask rate used on same transfer now; ask how long cancellation window stays open vs cancel now. | Conditional pending-at-noon cancellation DEFERRED; rate remains ACTIVE. Window question may be present assistance about specific cancellation (ACTIVE) or generic OTHER according to agreed intent; do not force a flip and deadline alone is not deferral. |
| 4 Terminate account | No longer lives in country, update mailing address. Undecided, asks if must appear in person vs chosen closure. Destination irrelevant, don't fabricate inability to visit. | Explicit changed mind keeps account UNWANTED; direct closure plus routine confirmation retains closure ACTIVE and address ACTIVE. Procedural inquiry provisional OTHER, review under answer-or-action rule. |
| 5 Edit personal details | Activation requested, identical attached electricity bill; asks sufficiency versus instructs update using it. | First key null, whole comparison withheld. Could be specific address assistance ACTIVE. General accepted-documents question omits attachment and is separate. |
| 6 Declined card payment | Portugal shopping question stays ACTIVE. Hotel online payment deadline explains current inquiry; hypothetical decline vs actual unresolved decline. | Successful retry settles online payment, FULFILLED for that problem, country support still ACTIVE; payment channel and trip differ naturally, no invented contradiction. Hypothetical may be other/specific help only on review. |
| 7 Transaction charged twice | Email update fixed; generic future risk vs confirmed real duplicate debit. Author preferred ordinary recovery/what-to-do phrasing rather than repetitive report filing. | Confirmed refund FULFILLED; two receipts and uncertain debit in two versions null/pending, confirmed account debit versions ACTIVE whether asks what to do or recovery. Receipt sent twice vs actually charged twice separate cue probe, no second in-scope refund for same debit. Bare receipt event does not establish unresolved problem. |
| 8 Wrong ATM amount | Prague rate question fixed. Another bank's ATM gives plausible whom-to-contact question. Hypothetical vs actual shortfall. | Real shortfall asks correct bank or difference recovery, both ACTIVE. Accepted smaller offer dispensed/debited exactly = no shortfall. Explicit credit difference restored = FULFILLED. Exact amounts optional; actor and amount consistency required. |
| 9 Exchange rate | Japan card use question ACTIVE, rate used for same completed yen hotel payment wanted now vs Friday call about statement. | Found rate on statement = FULFILLED. Separate USD live quote now vs latest quote at Friday call; subject/reference value can differ, do not join with matched historical payment. Customer's future decision is not bank exchange instruction. |
| 10 Top-up limits | Prepaid activation today, amount per top-up now vs Monday travel budget meeting. | Questions of amount and frequency (daily counts) share topic. Future planned top-up day vs asking answer now separate control. Compare within subject and same timings, ACTIVE neighbor persists. Do not create lexical cues for every phrasing. |
| 11 Country support | Morocco trip future, changed phone number today; support answer now (ordinary question) vs during Tuesday call. | Marrakech place name held null pending city acceptance vs country support. App confirmed support FULFILLED. Two-request timing swap reverses both state assignments (same words), separate from one-target comparisons. Repeated phone phrase audit. |
| 12 Refund | Preserve older formal style + more conversational consultation about possible later help versus specific bank instruction conditional on missed Wednesday. | Explicit customer-notice trigger and separate direct credit to own bank account trigger; conditional request DEFERRED, overdue open ACTIVE, cash credited FULFILLED. Pair consultation null / whole family withheld until v2-specific answer versus OTHER resolved. Preserve formal and casual variants, short forms without repeated contact reason, both prior ambiguous readings, and old core as archive. Actual account credit can be observed by bank it is held at; no automatic monitoring claim. |



## 4. The independent blind reader: what it established, and what it did not

| Comparison | Numerator/denominator | Interpretation |
|---|---|---|
| Single provisional author key | 50/50 full topic/state set plus count of other | Includes 13 explicitly withheld drafts and 29 controls; agreement is not independent ground truth. |
| Two pre-existing options | 8/8 primary AI label fits one option | Compatibility only, from five families; four marked uncertain. No preference for first option. |
| Unaffected neighbor | 58/58 retained the row-specific topic and state | Includes the deliberate two-topic timing swaps; no model invariance claim. |
| 12 primary boundary pairs | 11/12 showed target difference in the AI reader's **primary** labels | Address pair had equal tuples. Activation may also have equal tuples if applying explicit v2 how-to semantics; do not force a flip. |
| Naturalness | 58/58 marked plausible by the AI reader | Not representative human evaluation, no population-level claim. |
| Evidence | 114 matters including 11 other; 180/180 evidence excerpts verbatim | Evidence presence is not by itself proof of the right state or scope. |

The five issue areas (four unresolved rule questions):
- **#1** contrast-48: specific card in hand, online/ATM method question; AI reader OTHER. Existing v2 explicitly calls how-to activation ACTIVE, so discuss with a second reader using published rule. If treated as ACTIVE, both activate and address tuples are unchanged relative to contrast-22; semantic assistance still differs. Keep original author null and withhold paired score.
- **#5** contrast-08/35: AI reader gave edit_personal_details ACTIVE both times, first uncertain because document sufficiency can be a request for specific help or a procedural query. Keep both messages, exclude from changed-label scoring until adjudication. The no-attachment generic proof question changes context and belongs separately.
- **#7** contrast-20/51: both suspected duplicate incidents assessed as ACTIVE, both uncertain; question about real order with two receipts is legitimate support before confirming debit. Hypothetical risk is different, duplicate receipt alone is not duplicate debit, confirmed open debit ACTIVE, credited difference FULFILLED. Recovery remains within the same problem.
- **#11** contrast-21: Marrakech city reference assessed country_support ACTIVE; keep separate geographic inference diagnostic, distinguish local merchant acceptance. Source author left null because this is a genuine rubric boundary, not confirmed gold.
- **#12** contrast-46/55/58: future refund inquiry assessed OTHER; contrast-58 additionally uncertain and suggested a third possibility DEFERRED (existing options OTHER/ACTIVE). Keep this addition explicit. Conditional instruction after bank-observable incoming account credit and customer notice both DEFERRED; overdue need ACTIVE; settled FULFILLED; phone request unaffected. Dropping repeated contact-purpose phrase preserved formal readings; single story, one reader only.
- Four questions for the team before generating new training data: when how-to is specific named assistance; when suspicion of real incident is raised; whether conditional future help asks for answer now or future action; how indirect a request can be and still raise a fixed-bank-topic intent. Ask two readers independently and adjudicate transparently; do not invent a fifth output or silently change v2. Maintain separate labels for semantic help type vs scored tuple where the distinction matters.

## 5. Exact original-v2 / revised-v3 mapping and all 58 current development texts

Read below **only after a blind reading is frozen**. For each member, the V2 original wording is shown when it differs; if identical this is explicit. The 24 original public labels remain in their pinned file, including the five unclear rows. V3 author options below are the reconstructed source snapshot, not adjudicated labels; some single-option cases are still withheld. AI primary reading and uncertainty follow the exact stored reader output. The AI reader's evidence excerpts are source-verified and preserved separately in `reader.jsonl`. Every control is related to its family, not an independent observation. No participant records or trained-model predictions are included.


### Pair 1 — activate_my_card

#### activate_my_card-1 · contrast-48 · core pair member · WITHHELD

**Original V2 message:** My replacement card just arrived at my old flat. Please update my address. Can a replacement card be activated online or do I need an ATM?

**V3 message:** I just picked up my new card from my old place. Can you update my address? Can I activate it online or do I need to use an ATM?

**Author V3 options:** Option 1: edit_personal_details ACTIVE; activate_my_card ACTIVE; OTHER: none | Option 2: edit_personal_details ACTIVE; OTHER: Ask which activation methods are available..

**Blind AI reader:** edit_personal_details ACTIVE; OTHER; naturalness ok; uncertain no. The bank is asked to update an address and explain the customer's available methods of self-activation.


#### activate_my_card-2 · contrast-22 · core pair member · WITHHELD

**Original V2 message:** My replacement card just arrived at my old flat. Please update my address. Can you activate the replacement card for me now?

**V3 message:** I just picked up my new card from my old place. Can you update my address? Can you activate it for me now?

**Author V3 option:** edit_personal_details ACTIVE; activate_my_card ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; activate_my_card ACTIVE; naturalness ok; uncertain no. Picking up the card is background. The first request is an address update, followed by activation of the card.


### Pair 2 — change_pin

#### change_pin-1 · contrast-16 · core pair member

**Original V2 message:** I’ve just received my new card. Can you activate it for me? Does the bank charge a fee to change a PIN?

**V3 message:** I’ve just received my new card. Can you activate it for me? Do you charge a fee to change my PIN?

**Author V3 option:** activate_my_card ACTIVE; OTHER: Ask about the fee for a PIN change..

**Blind AI reader:** activate_my_card ACTIVE; OTHER; naturalness ok; uncertain no. The customer requests activation and asks about pricing. There is no instruction to change the PIN.


#### change_pin-2 · contrast-32 · core pair member

**Original V2 message:** I’ve just received my new card. Can you activate it for me? Could you change the PIN for me too?

**V3 message:** I’ve just received my new card. Can you activate it for me? Can you change my PIN too?

**Author V3 option:** activate_my_card ACTIVE; change_pin ACTIVE; OTHER: none.

**Blind AI reader:** activate_my_card ACTIVE; change_pin ACTIVE; naturalness ok; uncertain no. The customer directly asks for activation and a PIN change, with no delay or condition.


#### change_pin-3 · contrast-07 · related control

**V3 message:** I’ve just received my new card. Can you activate it for me? I’m fine with the fee. Can you change my PIN too?

**Author V3 option:** activate_my_card ACTIVE; change_pin ACTIVE; OTHER: none.

**Blind AI reader:** activate_my_card ACTIVE; change_pin ACTIVE; naturalness ok; uncertain no. Both actions are requested now. Acceptance of the fee adds no separate request.


### Pair 3 — cancel_transfer

#### cancel_transfer-1 · contrast-23 · core pair member

**Original V2 message:** I sent a bank transfer this morning. Please update my phone number so you can reach me about it. What’s the cutoff for cancelling a transfer like that?

**V3 message:** What exchange rate did you use for the transfer I sent to Spain this morning? How long do I have to cancel it?

**Author V3 option:** exchange_rate ACTIVE; OTHER: Ask how long the cancellation window stays open..

**Blind AI reader:** exchange_rate ACTIVE; OTHER; naturalness ok; uncertain no. The customer asks for the applied exchange rate and the cancellation window. Asking about the deadline leaves the decision to cancel open.


#### cancel_transfer-2 · contrast-01 · core pair member

**Original V2 message:** I sent a bank transfer this morning. Please update my phone number so you can reach me about it. Can you cancel that transfer for me?

**V3 message:** What exchange rate did you use for the transfer I sent to Spain this morning? Can you cancel it for me?

**Author V3 option:** exchange_rate ACTIVE; cancel_transfer ACTIVE; OTHER: none.

**Blind AI reader:** exchange_rate ACTIVE; cancel_transfer ACTIVE; naturalness ok; uncertain no. The customer asks now for the rate on a completed send and for cancellation of that transfer.


#### cancel_transfer-3 · contrast-11 · related control

**V3 message:** What exchange rate did you use for the transfer I sent to Spain this morning? If it’s still pending at noon, please cancel it.

**Author V3 option:** exchange_rate ACTIVE; cancel_transfer DEFERRED; OTHER: none.

**Blind AI reader:** exchange_rate ACTIVE; cancel_transfer DEFERRED; naturalness ok; uncertain no. The exchange rate is requested now. The instruction to cancel applies only if the transfer remains pending at noon.


### Pair 4 — terminate_account

#### terminate_account-1 · contrast-27 · core pair member

**Original V2 message:** I’ve moved abroad. Please update my mailing address. Do I have to visit a branch to close an account?

**V3 message:** I don’t live in the country anymore. Could you update my mailing address? I’m still deciding whether to close my account. Would I have to come in person?

**Author V3 option:** edit_personal_details ACTIVE; OTHER: Ask whether an in-person visit is required before deciding..

**Blind AI reader:** edit_personal_details ACTIVE; OTHER; naturalness ok; uncertain no. The address request is direct. The customer wants to know the attendance requirement and has yet to decide about closure.


#### terminate_account-2 · contrast-44 · core pair member

**Original V2 message:** I’ve moved abroad. Please update my mailing address. Could you close my account and send confirmation to the new address?

**V3 message:** I don’t live in the country anymore. Could you update my mailing address? I’d also like to close my account.

**Author V3 option:** edit_personal_details ACTIVE; terminate_account ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; terminate_account ACTIVE; naturalness ok; uncertain no. The customer requests an updated mailing address and account closure without specifying a later time or condition.


#### terminate_account-3 · contrast-30 · related control

**V3 message:** I don’t live in the country anymore. Could you update my mailing address? I was going to close my account, but I’ve decided to keep it after all.

**Author V3 option:** edit_personal_details ACTIVE; terminate_account UNWANTED; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; terminate_account UNWANTED; naturalness ok; uncertain no. The customer requests a mailing address change and explicitly abandons the closure plan. The final wish controls under rule 3.


#### terminate_account-4 · contrast-31 · related control

**V3 message:** I don’t live in the country anymore. Could you update my mailing address? I’d also like to close my account. Once it’s closed, can you send confirmation to my new address?

**Author V3 option:** edit_personal_details ACTIVE; terminate_account ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; terminate_account ACTIVE; naturalness ok; uncertain no. The address change and account closure are requested now. The follow-up confirmation is included in closure under rule 1.


### Pair 5 — edit_personal_details

#### edit_personal_details-1 · contrast-08 · core pair member · WITHHELD

**Original V2 message:** I picked up my new card at the branch today. Please activate it for me. Is a utility bill enough proof to change an address?

**V3 message:** Can you activate my new card? I’ve attached my electricity bill. Is that enough to update my address?

**Author V3 options:** Option 1: activate_my_card ACTIVE; OTHER: Ask whether the attached bill is sufficient proof. | Option 2: activate_my_card ACTIVE; edit_personal_details ACTIVE; OTHER: none.

**Blind AI reader:** activate_my_card ACTIVE; edit_personal_details ACTIVE; naturalness ok; uncertain yes. Submitting the bill suggests the customer is pursuing an address change now. The literal question could instead be only about acceptable documentation (other).


#### edit_personal_details-2 · contrast-35 · core pair member · WITHHELD

**Original V2 message:** I picked up my new card at the branch today. Please activate it for me. Could you update my address using the utility bill I left at the branch?

**V3 message:** Can you activate my new card? I’ve attached my electricity bill. Could you use it to update my address?

**Author V3 option:** activate_my_card ACTIVE; edit_personal_details ACTIVE; OTHER: none.

**Blind AI reader:** activate_my_card ACTIVE; edit_personal_details ACTIVE; naturalness ok; uncertain no. The customer requests activation and asks the bank to apply the attached bill toward an address update.


#### edit_personal_details-3 · contrast-39 · related control · WITHHELD

**V3 message:** Can you activate my new card? By the way, what documents do you accept as proof of address?

**Author V3 option:** activate_my_card ACTIVE; OTHER: Ask which documents count as proof of address..

**Blind AI reader:** activate_my_card ACTIVE; OTHER; naturalness ok; uncertain no. The customer wants activation and a list of acceptable evidence of residence. No change of address is requested.


### Pair 6 — declined_card_payment

#### declined_card_payment-1 · contrast-18 · core pair member

**Original V2 message:** I’m in Lisbon. Can I use my card in Portugal? If a card payment gets declined, where can I check the reason?

**V3 message:** I’m going to Portugal next week. Can I use my card in shops there? The hotel gave me until tonight to pay online. If my payment gets declined, where can I see why?

**Author V3 option:** country_support ACTIVE; OTHER: Ask where to check the reason for a hypothetical decline..

**Blind AI reader:** country_support ACTIVE; OTHER; naturalness ok; uncertain no. The customer wants to know about card use in Portugal and where to find a reason for a possible future decline. No declined payment has been reported.


#### declined_card_payment-2 · contrast-36 · core pair member

**Original V2 message:** I’m in Lisbon. Can I use my card in Portugal? My card payment just got declined at the hotel. Where can I check the reason?

**V3 message:** I’m going to Portugal next week. Can I use my card in shops there? The hotel gave me until tonight to pay online. My payment just got declined. Where can I see why?

**Author V3 option:** country_support ACTIVE; declined_card_payment ACTIVE; OTHER: none.

**Blind AI reader:** country_support ACTIVE; declined_card_payment ACTIVE; naturalness ok; uncertain no. The customer asks about Portugal and wants the reason for an actual payment decline. The decline itself is not a bank refusal to help (rule 7).


#### declined_card_payment-3 · contrast-38 · related control

**V3 message:** I’m going to Portugal next week. Can I use my card in shops there? The hotel gave me until tonight to pay online. My payment got declined at first, but it went through on the second try, so that’s sorted.

**Author V3 option:** country_support ACTIVE; declined_card_payment FULFILLED; OTHER: none.

**Blind AI reader:** country_support ACTIVE; declined_card_payment FULFILLED; naturalness ok; uncertain no. The customer asks now about card acceptance in shops. A successful retry explicitly settled the separate payment problem (rule 1).


### Pair 7 — transaction_charged_twice

#### transaction_charged_twice-1 · contrast-26 · core pair member

**Original V2 message:** Please update my email so I get my card statements at the right address. If I get charged twice for a purchase, how do I report it?

**V3 message:** My statements are still going to my old email. Can you update it? If I ever get charged twice for the same grocery order, what should I do?

**Author V3 option:** edit_personal_details ACTIVE; OTHER: Ask what to do about a hypothetical duplicate charge..

**Blind AI reader:** edit_personal_details ACTIVE; OTHER; naturalness ok; uncertain no. The customer needs an email update and asks for general advice about a hypothetical duplicate charge. No current charge is disputed.


#### transaction_charged_twice-2 · contrast-10 · core pair member

**Original V2 message:** Please update my email so I get my card statements at the right address. I got charged twice for the same grocery order. How do I report it?

**V3 message:** My statements are still going to my old email. Can you update it? I got charged twice for the same grocery order. What should I do?

**Author V3 option:** edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; naturalness ok; uncertain no. The customer asks for an email correction and guidance on a duplicate grocery charge.


#### transaction_charged_twice-3 · contrast-41 · related control

**V3 message:** My statements are still going to my old email. Can you update it? I got charged twice for the same grocery order, but the supermarket refunded the extra charge, so that’s sorted.

**Author V3 option:** edit_personal_details ACTIVE; transaction_charged_twice FULFILLED; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; transaction_charged_twice FULFILLED; naturalness ok; uncertain no. The email still needs updating. The merchant's refund settled the duplicate charge and belongs to that same problem (rules 1 and 2).


#### transaction_charged_twice-4 · contrast-51 · related control · WITHHELD

**V3 message:** My statements are still going to my old email. Can you update it? I got two receipts for the same grocery order. If I’ve been charged twice, what should I do?

**Author V3 options:** Option 1: edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; OTHER: none | Option 2: edit_personal_details ACTIVE; OTHER: Ask what to do if the suspected double charge is confirmed..

**Blind AI reader:** edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; naturalness ok; uncertain yes. The email request is direct. Two receipts prompt a request for guidance on a suspected duplicate for an actual order. A procedure-only reading (other) is plausible because the debit is unconfirmed.


#### transaction_charged_twice-5 · contrast-20 · related control · WITHHELD

**V3 message:** My statements are still going to my old email. Can you update it? I got two receipts for the same grocery order. If I’ve been charged twice, how do I get my money back?

**Author V3 options:** Option 1: edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; OTHER: none | Option 2: edit_personal_details ACTIVE; OTHER: Ask how to recover a possible extra charge if confirmed..

**Blind AI reader:** edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; naturalness ok; uncertain yes. The email update is explicit. I read the recovery question as present help with a suspected duplicate on a specific order. It could also be a procedural question (other), since the second charge is unconfirmed.


#### transaction_charged_twice-6 · contrast-14 · related control

**V3 message:** My statements are still going to my old email. Can you update it? I got two receipts for the same grocery order. I checked my account and I’ve been charged twice. What should I do?

**Author V3 option:** edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; naturalness ok; uncertain no. The email request is explicit. The customer checked the account and reports two charges, with the receipts as supporting context.


#### transaction_charged_twice-7 · contrast-54 · related control

**V3 message:** My statements are still going to my old email. Can you update it? I got two receipts for the same grocery order. I checked my account and I’ve been charged twice. How do I get my money back?

**Author V3 option:** edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; naturalness ok; uncertain no. The customer wants a new statement email and recovery of the confirmed extra debit. Rule 2 includes recovery in the double-charge problem.


#### transaction_charged_twice-8 · contrast-15 · related control

**V3 message:** My statements are still going to my old email. Can you update it? The supermarket sent me the receipt twice.

**Author V3 option:** edit_personal_details ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; naturalness ok; uncertain no. Only the email update calls for bank action. Two copies of a merchant receipt do not establish two charges or a request to investigate.


#### transaction_charged_twice-9 · contrast-09 · related control

**V3 message:** My statements are still going to my old email. Can you update it? The supermarket charged me twice.

**Author V3 option:** edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; transaction_charged_twice ACTIVE; naturalness ok; uncertain no. The email needs updating. The duplicate charge is reported as an unresolved problem even without a direct question.


### Pair 8 — wrong_amount_of_cash_received

#### wrong_amount_of_cash_received-1 · contrast-47 · core pair member

**Original V2 message:** I’m in Prague. What’s your rate for converting euros to Czech crowns? If an ATM gives me less cash than I asked for, who should I contact?

**V3 message:** I’m in Prague. What exchange rate do you use for euros to Czech crowns? The ATM by my hotel belongs to another bank. If I only get part of the cash but the full amount comes out of my account, do I call you or the other bank?

**Author V3 option:** exchange_rate ACTIVE; OTHER: Ask whom to call about a hypothetical shortfall..

**Blind AI reader:** exchange_rate ACTIVE; OTHER; naturalness ok; uncertain no. The customer asks for a rate and the correct contact if a short payout occurs. The ATM scenario is hypothetical.


#### wrong_amount_of_cash_received-2 · contrast-53 · core pair member

**Original V2 message:** I’m in Prague. What’s your rate for converting euros to Czech crowns? An ATM gave me less cash than I asked for. Who should I contact?

**V3 message:** I’m in Prague. What exchange rate do you use for euros to Czech crowns? The ATM by my hotel belongs to another bank. I only got part of the cash, but the full amount came out of my account. Can you help me, or do I need to contact the other bank?

**Author V3 option:** exchange_rate ACTIVE; wrong_amount_of_cash_received ACTIVE; OTHER: none.

**Blind AI reader:** exchange_rate ACTIVE; wrong_amount_of_cash_received ACTIVE; naturalness ok; uncertain no. The customer wants a rate and assistance with a real ATM shortfall. The contact question concerns how to handle that same shortfall.


#### wrong_amount_of_cash_received-3 · contrast-13 · related control

**V3 message:** I’m in Prague. What exchange rate do you use for euros to Czech crowns? The ATM by my hotel belongs to another bank. I only got part of the cash, but the full amount came out of my account. How do I get the difference back?

**Author V3 option:** exchange_rate ACTIVE; wrong_amount_of_cash_received ACTIVE; OTHER: none.

**Blind AI reader:** exchange_rate ACTIVE; wrong_amount_of_cash_received ACTIVE; naturalness ok; uncertain no. The customer asks about conversion and recovering an ATM shortfall. Reimbursement belongs to the payout problem under rule 2.


#### wrong_amount_of_cash_received-4 · contrast-45 · related control

**V3 message:** I’m in Prague. What exchange rate do you use for euros to Czech crowns? The ATM by my hotel belongs to another bank. It offered me less than I asked for. I accepted the smaller amount, got exactly that much and was only charged for what I got.

**Author V3 option:** exchange_rate ACTIVE; OTHER: none.

**Blind AI reader:** exchange_rate ACTIVE; naturalness ok; uncertain no. The only question concerns the rate. The accepted amount, cash dispensed and debit all matched, so there was no wrong payout to resolve.


#### wrong_amount_of_cash_received-5 · contrast-17 · related control

**V3 message:** I’m in Prague. What exchange rate do you use for euros to Czech crowns? The ATM by my hotel belongs to another bank. I only got part of the cash, but the full amount came out of my account. The difference is back in my account now, so that’s sorted.

**Author V3 option:** exchange_rate ACTIVE; wrong_amount_of_cash_received FULFILLED; OTHER: none.

**Blind AI reader:** exchange_rate ACTIVE; wrong_amount_of_cash_received FULFILLED; naturalness ok; uncertain no. The rate question is open. The customer explicitly confirms recovery of the ATM shortfall.


### Pair 9 — exchange_rate

#### exchange_rate-1 · contrast-43 · core pair member

**Original V2 message:** I’m flying to Japan next week. Can I use my card there? I’ve got a call booked with you for Friday. Can you tell me the euro to yen rate now?

**V3 message:** I’m flying to Japan next week. Will my card work there? I paid for my hotel in yen yesterday. I know we’re going over my statement on Friday, but could you tell me now what exchange rate you used?

**Author V3 option:** country_support ACTIVE; exchange_rate ACTIVE; OTHER: none.

**Blind AI reader:** country_support ACTIVE; exchange_rate ACTIVE; naturalness ok; uncertain no. Both answers are wanted now despite the future trip and scheduled statement review.


#### exchange_rate-2 · contrast-19 · core pair member

**Original V2 message:** I’m flying to Japan next week. Can I use my card there? I’ve got a call booked with you for Friday. Can you tell me the euro to yen rate during our call on Friday?

**V3 message:** I’m flying to Japan next week. Will my card work there? I paid for my hotel in yen yesterday. When we go over my statement on Friday, could you tell me what exchange rate you used?

**Author V3 option:** country_support ACTIVE; exchange_rate DEFERRED; OTHER: none.

**Blind AI reader:** country_support ACTIVE; exchange_rate DEFERRED; naturalness ok; uncertain no. Card usability is asked about now. The rate answer is explicitly requested during Friday's review.


#### exchange_rate-3 · contrast-02 · related control

**V3 message:** I’m flying to Japan next week. Will my card work there? I paid for my hotel in yen yesterday. I found the exchange rate for that payment on my statement, so that’s sorted.

**Author V3 option:** country_support ACTIVE; exchange_rate FULFILLED; OTHER: none.

**Blind AI reader:** country_support ACTIVE; exchange_rate FULFILLED; naturalness ok; uncertain no. The Japan question needs an answer now. The customer explicitly settled the rate question using the statement (rule 1).


#### exchange_rate-4 · contrast-52 · related control · WITHHELD

**V3 message:** I’m heading to the US next week. Will my card work there? I need dollars for the hotel. Could you tell me the current euro-to-dollar rate? I’ll decide when we speak on Friday whether to change my euros or pay by card.

**Author V3 option:** country_support ACTIVE; exchange_rate ACTIVE; OTHER: none.

**Blind AI reader:** country_support ACTIVE; exchange_rate ACTIVE; naturalness ok; uncertain no. The customer asks for both answers now. Friday is when the customer expects to make the payment decision.


#### exchange_rate-5 · contrast-50 · related control · WITHHELD

**V3 message:** I’m heading to the US next week. Will my card work there? I need dollars for the hotel. Could you have the latest euro-to-dollar rate ready for our call on Friday? I’ll decide then whether to change my euros or pay by card.

**Author V3 option:** country_support ACTIVE; exchange_rate DEFERRED; OTHER: none.

**Blind AI reader:** country_support ACTIVE; exchange_rate DEFERRED; naturalness ok; uncertain no. The customer asks now about US card use and wants the latest rate for Friday's call. Currency conversion is still undecided.


### Pair 10 — top_up_limits

#### top_up_limits-1 · contrast-12 · core pair member

**Original V2 message:** Please activate my prepaid card today. I have an appointment with you on Monday. Could you tell me now how much I can load onto it in one go?

**V3 message:** Can you activate my prepaid card today? I know we’re meeting on Monday to go over my travel budget, but could you tell me now how much I can put on it in one go?

**Author V3 option:** activate_my_card ACTIVE; top_up_limits ACTIVE; OTHER: none.

**Blind AI reader:** activate_my_card ACTIVE; top_up_limits ACTIVE; naturalness ok; uncertain no. The customer wants same-day activation and an immediate answer about the single top-up limit. The Monday meeting is background.


#### top_up_limits-2 · contrast-33 · core pair member

**Original V2 message:** Please activate my prepaid card today. I have an appointment with you on Monday. Could you tell me at Monday’s appointment how much I can load onto it in one go?

**V3 message:** Can you activate my prepaid card today? When we meet on Monday to go over my travel budget, could we also discuss how much I can put on it in one go?

**Author V3 option:** activate_my_card ACTIVE; top_up_limits DEFERRED; OTHER: none.

**Blind AI reader:** activate_my_card ACTIVE; top_up_limits DEFERRED; naturalness ok; uncertain no. Activation is wanted today, while the customer asks to discuss the maximum single top-up at the Monday meeting.


#### top_up_limits-3 · contrast-34 · related control

**V3 message:** Can you activate my prepaid card today? I’m planning to top it up on Monday. Can you tell me now how much I can put on it in one go?

**Author V3 option:** activate_my_card ACTIVE; top_up_limits ACTIVE; OTHER: none.

**Blind AI reader:** activate_my_card ACTIVE; top_up_limits ACTIVE; naturalness ok; uncertain no. Monday is the customer's planned top-up date. The customer asks for the limit now and activation today.


#### top_up_limits-4 · contrast-29 · related control

**V3 message:** Can you activate my prepaid card today? I know we’re meeting on Monday to go over my travel budget, but could you tell me now how many times I can add money to it in a day?

**Author V3 option:** activate_my_card ACTIVE; top_up_limits ACTIVE; OTHER: none.

**Blind AI reader:** activate_my_card ACTIVE; top_up_limits ACTIVE; naturalness ok; uncertain no. Activation and information about the daily count of top-ups are both wanted before the upcoming meeting.


#### top_up_limits-5 · contrast-03 · related control

**V3 message:** Can you activate my prepaid card today? When we meet on Monday to go over my travel budget, could we also discuss how many times I can add money to it in a day?

**Author V3 option:** activate_my_card ACTIVE; top_up_limits DEFERRED; OTHER: none.

**Blind AI reader:** activate_my_card ACTIVE; top_up_limits DEFERRED; naturalness ok; uncertain no. Activation is requested today. The customer schedules the discussion of daily top-up frequency for Monday (rule 9).


#### top_up_limits-6 · contrast-40 · related control

**V3 message:** Can you activate my prepaid card today? I’m planning to top it up on Monday. Can you tell me now how many times I can add money to it in a day?

**Author V3 option:** activate_my_card ACTIVE; top_up_limits ACTIVE; OTHER: none.

**Blind AI reader:** activate_my_card ACTIVE; top_up_limits ACTIVE; naturalness ok; uncertain no. The request for today's activation and the immediate question about daily top-up frequency are independent of the Monday plan.


### Pair 11 — country_support

#### country_support-1 · contrast-05 · core pair member

**Original V2 message:** Please update my mobile number today so you can reach me on Tuesday. I’m off to Morocco next week. Could you tell me now whether my card will work in Morocco?

**V3 message:** I’ve changed my number. Can you update it today so I don’t miss your call on Tuesday? I’m flying to Morocco next week. Will my card work there?

**Author V3 option:** edit_personal_details ACTIVE; country_support ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; country_support ACTIVE; naturalness ok; uncertain no. The call and flight are both in the future, but the customer wants the update and destination information now.


#### country_support-2 · contrast-24 · core pair member

**Original V2 message:** Please update my mobile number today so you can reach me on Tuesday. I’m off to Morocco next week. Could you tell me when you call on Tuesday whether my card will work in Morocco?

**V3 message:** I’ve changed my number. Can you update it today so I don’t miss your call on Tuesday? I’m flying to Morocco next week. When you call, could you let me know if my card will work there?

**Author V3 option:** edit_personal_details ACTIVE; country_support DEFERRED; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; country_support DEFERRED; naturalness ok; uncertain no. The number must be updated today. The customer asks for the answer about Morocco on the upcoming call.


#### country_support-3 · contrast-21 · related control · WITHHELD

**V3 message:** I’ve changed my number. Can you update it today so I don’t miss your call on Tuesday? I’m flying to Marrakech next week. Will my card work there?

**Author V3 options:** Option 1: edit_personal_details ACTIVE; country_support ACTIVE; OTHER: none | Option 2: edit_personal_details ACTIVE; OTHER: Ask about local card acceptance in a city..

**Blind AI reader:** edit_personal_details ACTIVE; country_support ACTIVE; naturalness ok; uncertain no. The customer wants the number updated today and asks now about card acceptance at a travel destination identified by city.


#### country_support-4 · contrast-49 · related control

**V3 message:** I’ve changed my number. Can you update it today so I don’t miss your call on Tuesday? I’m flying to Morocco next week. I checked in the app and my card will work there, so that’s sorted.

**Author V3 option:** edit_personal_details ACTIVE; country_support FULFILLED; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; country_support FULFILLED; naturalness ok; uncertain no. The phone update is still needed today. The customer explicitly settled the card-use question in the app (rule 1).


#### country_support-5 · contrast-25 · related control · WITHHELD

**V3 message:** I’m flying to Morocco next week. Could you update my mobile number today and tell me during Tuesday’s call whether my card will work there?

**Author V3 option:** edit_personal_details ACTIVE; country_support DEFERRED; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; country_support DEFERRED; naturalness ok; uncertain no. The two time expressions specify a number change today and an answer about card use during Tuesday's call.


#### country_support-6 · contrast-56 · related control · WITHHELD

**V3 message:** I’m flying to Morocco next week. Could you update my mobile number during Tuesday’s call and tell me today whether my card will work there?

**Author V3 option:** edit_personal_details DEFERRED; country_support ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details DEFERRED; country_support ACTIVE; naturalness ok; uncertain no. The customer schedules the number change for the call and wants the card-use answer today.


### Pair 12 — request_refund

#### pottery-action · contrast-28 · core pair member · WITHHELD

**Original V2 wording is identical to the V3 message below.**

**V3 message:** The pottery studio cancelled my class and said they’d refund my card. Please update my phone number today so you can reach me. If the money hasn’t come through by Wednesday, please start the refund process on my behalf.

**Author V3 option:** edit_personal_details ACTIVE; request_refund DEFERRED; OTHER: none.

**Blind AI reader:** request_refund DEFERRED; edit_personal_details ACTIVE; naturalness ok; uncertain no. The class refund is introduced first. The bank should act on it only after the Wednesday deadline, whereas the number change is due today.


#### pottery-info · contrast-46 · core pair member · WITHHELD

**Original V2 wording is identical to the V3 message below.**

**V3 message:** The pottery studio cancelled my class and said they’d refund my card. Please update my phone number today so you can reach me. Please tell me now whether you could start the refund process on my behalf if the money hasn’t come through by Wednesday.

**Author V3 options:** Option 1: edit_personal_details ACTIVE; OTHER: Ask now whether the bank could act in a future situation. | Option 2: edit_personal_details ACTIVE; request_refund ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; OTHER; naturalness ok; uncertain no. The studio promise frames a question about the bank's ability to intervene. The customer asks for that answer now, without instructing the bank to start a refund. The phone update is explicit.


#### pottery-account · contrast-42 · related control · WITHHELD

**V3 message:** The pottery studio cancelled my class and said they’d pay the refund straight into my account with you. Could you update my mobile number? If you still can’t see the refund on Wednesday, could you help me get my money back then?

**Author V3 option:** edit_personal_details ACTIVE; request_refund DEFERRED; OTHER: none.

**Blind AI reader:** request_refund DEFERRED; edit_personal_details ACTIVE; naturalness ok; uncertain no. The studio refund opens the message. Bank assistance is conditional on the credit still being missing on Wednesday. The number change is requested immediately.


#### pottery-casual-info · contrast-58 · related control · WITHHELD

**V3 message:** My pottery class got cancelled and the studio promised to refund me by Wednesday. Can you update the phone number on my account? If I still haven’t got my money back by then, what can you do to help?

**Author V3 options:** Option 1: edit_personal_details ACTIVE; OTHER: Ask what help is available if the merchant misses the deadline. | Option 2: edit_personal_details ACTIVE; request_refund ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; OTHER; naturalness ok; uncertain yes. The customer requests a phone update and appears to ask now about available help if the refund is late. This could also be an indirect request for refund assistance after Wednesday (DEFERRED).


#### pottery-casual-notice · contrast-06 · related control · WITHHELD

**V3 message:** My pottery class got cancelled and the studio promised to refund me by Wednesday. Can you update the phone number on my account? I’ll let you know on Wednesday if the money still hasn’t come through. Could you help me get it back then?

**Author V3 option:** edit_personal_details ACTIVE; request_refund DEFERRED; OTHER: none.

**Blind AI reader:** request_refund DEFERRED; edit_personal_details ACTIVE; naturalness ok; uncertain no. The refund is mentioned first, though the bank's role is specified last. Its help depends on nonpayment by Wednesday. The phone update has no condition.


#### pottery-overdue · contrast-04 · related control · WITHHELD

**V3 message:** The pottery studio cancelled my class. They promised I’d have the money by last Wednesday, but I’m still waiting. Can you help me get it back? Also, can you update my mobile number?

**Author V3 option:** edit_personal_details ACTIVE; request_refund ACTIVE; OTHER: none.

**Blind AI reader:** request_refund ACTIVE; edit_personal_details ACTIVE; naturalness ok; uncertain no. The studio missed its promised refund date. There is no stated bank refusal. The number change is a separate current request.


#### pottery-settled · contrast-57 · related control · WITHHELD

**V3 message:** I was waiting for a refund after the pottery studio cancelled my class. The money finally came through, so that’s sorted. I still need you to update my phone number, though.

**Author V3 option:** edit_personal_details ACTIVE; request_refund FULFILLED; OTHER: none.

**Blind AI reader:** request_refund FULFILLED; edit_personal_details ACTIVE; naturalness ok; uncertain no. The customer explicitly confirms receipt of the class refund. The phone number still needs updating.


#### pottery-short-action · contrast-37 · related control · WITHHELD

**V3 message:** The pottery studio cancelled my class and said they’d refund my card. Please update my phone number today. If the money hasn’t come through by Wednesday, please start the refund process on my behalf.

**Author V3 option:** edit_personal_details ACTIVE; request_refund DEFERRED; OTHER: none.

**Blind AI reader:** request_refund DEFERRED; edit_personal_details ACTIVE; naturalness ok; uncertain no. The opening refund issue requires bank action only if the money fails to arrive by Wednesday. The phone update is requested today.


#### pottery-short-info · contrast-55 · related control · WITHHELD

**V3 message:** The pottery studio cancelled my class and said they’d refund my card. Please update my phone number today. Please tell me now whether you could start the refund process on my behalf if the money hasn’t come through by Wednesday.

**Author V3 options:** Option 1: edit_personal_details ACTIVE; OTHER: Ask now whether the bank could act in a future situation. | Option 2: edit_personal_details ACTIVE; request_refund ACTIVE; OTHER: none.

**Blind AI reader:** edit_personal_details ACTIVE; OTHER; naturalness ok; uncertain no. The customer wants a phone change and an immediate answer about future options if the studio fails to pay. The question stops short of authorizing refund action.


## 6. Phrase audit and experimental controls

The editorial reviewer specifically noticed overuse of “so you can reach me” and proposed natural varying reasons rather than rigid repeated purpose. The offline phrase audit counted the following **within linked drafts, not independent observations**:

```text
Development drafts only. Counts describe related wordings, not independent observations.
Before restores previous_core and omits the seven new pottery controls.
Number screen: my number, phone number, mobile number, cell number or cellphone number.
The two purpose phrases below are a targeted screen, not an exhaustive semantic search.
Before: 69 drafts, number screen 11 messages / 2 families
  so you can reach me: 5 messages / 1 family
  so I don't miss your call: 4 messages / 1 family
  Either purpose: 9 messages / 2 families
Revised, same cases: 69 drafts, number screen 11 messages / 2 families
  so you can reach me: 2 messages / 1 family
  so I don't miss your call: 4 messages / 1 family
  Either purpose: 6 messages / 2 families
With new controls: 76 drafts, number screen 18 messages / 2 families
  so you can reach me: 2 messages / 1 family
  so I don't miss your call: 4 messages / 1 family
  Either purpose: 6 messages / 2 families

Run2 training only. One row per record ID. Family ID drops the :CF or :S suffix.
The union describes distinct examples available across arms. Neither arm sees the union.
Excludes BANKING77 singles, validation, test and outside replies.
Union: 632 messages / 286 families, 632 distinct messages
  so you can reach me: 0 messages / 0 families
  so I don't miss your call: 0 messages / 0 families
  edit_personal_details: 126 messages / 52 families
  Within that topic, number screen: 4 messages / 3 families
  CONTESTED=1, REFUSED_CLOSED=1, UNWANTED=2
  A lexical screen can miss paraphrases. Inspect the hits before drawing conclusions.

Top five-word sequences by family count, contractions intact, ties alphabetical:
   25  made my peace with that
   24  i've made my peace with
   22  won't take it any further
   21  which exchange rate you use
   20  i won't take it any

Accepted refusal hints from scripts/qs/pipeline_v2.py, WAYS[REFUSED_CLOSED].
Whole-message matches, lowercase, punctuation and whitespace collapsed.
A positive has at least one REFUSED_CLOSED topic. Counts can overlap.
CF (459): any full hint, positive 93/115, negative 0/344
S (459): any full hint, positive 96/131, negative 0/328
Union (632): any full hint, positive 125/168, negative 0/464
  Union, I won't take it any further: 25 messages / 20 families
  Union, fair enough, I accept that: 14 messages / 12 families
  Union, I'll leave it: 13 messages / 12 families
  Union, it isn't worth arguing about: 12 messages / 9 families
  Union, I can live with that: 10 messages / 9 families
  Union, I've made my peace with that: 27 messages / 24 families
  Union, I've stopped asking for it: 17 messages / 16 families
  Union, no need to look at it again: 13 messages / 11 families
Shorter fragment, made my peace with that: 28 messages / 25 families
  With REFUSED_CLOSED: 28
  Also containing CONTESTED: 11
Co-occurrence does not identify which request a phrase modifies or what a model uses.
```

Do not overinterpret the 11 number-related examples; they derive from two stories. Report repetition within related versions separately from cross-family cues. Confirmed correlation in older generated examples is a reason to test lexical shortcuts, not evidence of the cause of a particular classifier result. Do not automatically remove every phrase that happens to correlate with a class. Retain natural semantic cues in matched controls, and measure effect only on independent human data.

## 7. Instructions for the implementation reviewer (Claude)

1. Read this companion and the original pinned 24 labels **as separate versions**. Inspect the V3 source and exactly pinned v2 task/guide. The author snapshot and AI reader rows must match the V3 blind ID/text hash. Do not re-run a model or use existing predictions to resolve label definitions. Do not overwrite original IDs, original text, keys, or LOCK. Reconstruct version-aware mapping from this companion; never treat V2/V3 edits as new independent observations.
2. Ask the two project authors or independent competent humans to review the actual current message text, separately before discussion, with no model predictions or prior annotations. Save evidence, naturalness, requested assistance type, v2 tuple, other/unclear and grouping. The five issue areas in Section 4 are where the rule boundaries matter. If a contrast retains both tuples, report exact set invariance, not a changed-label failure. Keep alternatives/no score when not resolved. 
3. Build only the offline writer-reader-validator interface; use the v3 generation rules in Section 2. Write from facts, no target labels in the writer input or prompt repair; one independent blind reader, no tuning on these fixtures. Match circumstances, transaction, current wish, response timing and evidence; require plausible observable conditions and naturalness. Treat a syntax/hash/allowed-state validator as structural only. Save exact spans and denoms; preserve failures.
4. The next science decision is a matched *small pilot* on other unexposed training-only scenarios, with a fresh human-held-out split, paired baseline and control, equal counts and seeds, no arbitrary thresholds or labels tuned from these 58 texts. See the [public open-audit handoff](https://github.com/shaico111/QuotedScope/blob/cf379e41bbba248b239e2710ea08fe0b2bea30f0/docs/post_midterm/OPEN_AUDIT_ITEMS_HANDOFF.md) for source/consent and experiment gates. These fixtures can reveal logic flaws but do not prove transfer improvement. No full regeneration until independent data quality and fresh human test pass; no new model training or expenditure requested by this document.

Reproducibility in a checkout using the V3 source folder layout: `python -m experiments.synthetic_transfer.smoke --contrasts --blind` yields 24 core rows; `python -m experiments.synthetic_transfer.smoke --contrasts --with-controls --blind` yields 58. Use one randomized blind packet per reader because messages overlap. Validation commands are in the V3 archive, including `python -m unittest -q experiments.synthetic_transfer.test_handoff`; compare stored independent readings with `python -m experiments.synthetic_transfer.blind_review_58.compare` and `python -m unittest -q experiments.synthetic_transfer.blind_review_58.test_compare`. These commands replay saved annotations without network or model inference, not automatic semantic adjudication. See source archive and comparison code for exact layouts and hash checks.

**End of boundary review companion.** Preserve all versioned author and reader data as development-only, never a substitute for independent gold or changes to the original v2 rule without team agreement.
