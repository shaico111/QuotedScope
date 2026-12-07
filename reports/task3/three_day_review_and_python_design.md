# QuotedScope | Three days of evidence and a Python design for the next experiment

**Decision brief for Shai and Liza · 5–7 December 2026.** The team has a clean source partition, a measured topic-classification baseline and a reproducible negative result on matched-message generation. It has also demonstrated that an LLM can write structurally valid standalone turns. The unresolved question is whether independent readers recover the intended *set* of matters and the state of each, especially after a controlled edit. My recommendation is to spend the next development effort on human calibration and a small, capped Python comparison. Commit to production only after the complete recipe earns qualification.

**How to read this.** Sections 1–3 reconstruct the task, runs and requirements. Sections 4–7 define the graph, examples, prompts and cost bounds. Sections 8–10 compare options, identify decisions for Sasha and document the evidence trail. Examples below were written specifically for this report. The final-20 assignment key and item-level readings stay outside the report.

## 1. Sasha's task, translated into an input and an output

At 13:11–13:36 Sasha identifies the shortcut: a classifier might locate a past-time expression and appear to understand the request. At 13:42–15:12 he proposes detecting multiple matters in a realistic customer turn and tagging each matter. At 15:16–15:44 he explicitly allows three matters, ordering, concurrent requests and alternatives. At 17:11–17:23 he sketches separate detection and tagging models. At 18:46–19:52 he includes zero and one intent and asks for measurements of what was found and which statuses were confused. The “three or four” refers in context to manageable tagging complexity. Two topics was one worked example. The team's operational domain is **0, 1, 2 or 3 distinct BANKING77 topics per turn**. [Team task definition](../../MIDTERM_PLAN.md) · [Annotation guide](../../docs/annotation_guide.md)

| Layer | Input | Output | What can go wrong |
|---|---|---|---|
| Data design | Source partition, allowed topics, customer goals, targeted variation | Private assignment with a topic and intended state for each matter | A writer can follow an impossible or underspecified assignment literally. |
| Model A, detector | English customer turn alone | An unordered set of BANKING77 topics, possibly empty | A topic in the background gets counted as a request. A genuinely declined action disappears because nobody wants it done. |
| Model B, tagger | Turn and one candidate topic | Status, polarity and timing where applicable | A past event still needs help now. A question asked now can concern a future action. |
| Human evaluation | De-identified turn, then a separate pair comparison | Independent readings, exact evidence and adjudicated message/relation decisions | Seeing the answer key can make an ambiguous interpretation feel obvious. |

| Leaf state | Status | Polarity | Timing | Operational reading |
|---|---|---|---|---|
| DONE | done | N/A | N/A | The customer reports a resolution with a reason to mention it. |
| DECLINED | open | not_want | N/A | The customer rejects a particular eligible action. A declined payment can itself be a current issue. |
| NOW | open | want | now | An answer, intervention or investigation is wanted in the current turn. |
| LATER | open | want | later | The customer independently raises a wanted task and explicitly postpones it to a date, sequence or trigger. |

Two NOW matters can require different actions, or share one investigation. A choice between actions can leave the customer undecided. If the four-state scheme cannot faithfully encode that reading, flag it as ambiguous or outside the current design. Introducing an alternative-choice relation would change the target. An out-of-taxonomy banking request also needs its own exclusion flag. It cannot serve as a zero control.

**Where this began.** The November proposal used role-swap pairs: two banking matters appeared in the same order while the active request moved from one to the other. The archive discussed four training conditions (D0–D3) and a planned 300-pair evaluation. Those are historical proposal targets. Sasha broadened the task into a detector of several topics and a conditional tagger for each one. The useful idea carried forward is a controlled change in meaning. The broader task also needs ordinary single-topic turns, zero controls, simultaneous requests and states that cannot be read off the position of a time word.

## 2. What actually ran

~~~mermaid
flowchart TD
 A[Dec 5: BANKING77 partition and clean baseline] --> B[8B smoke test and five timing runs]
 B --> C[Human partial review: explicit cues and label copying]
 C --> D[Blind topic verifier and separate realism experiment]
 D --> E[Three-model comparison and original-slot reanalysis]
 E --> F[Dec 6: two generators on eight frozen assignments]
 F --> G[Replay validators and recover missing slots]
 G --> H[Targeted v2.1 revision and curated archive]
 H --> I[One stronger candidate fails the matched gate]
 A --> J[Liza: source replay and contract checks]
 J --> K[Four-model screen and fixed-base edits]
 K --> L[Original 20, fresh 15, standalone final 20]
 L --> M[Dec 7: human first readings and archived provider evidence]
 I --> N[Proposed next experiment]
 M --> N
~~~

Read each proportion with its unit. A provider call, a usable JSON object, a natural-looking turn, a valid topic/state set and a valid matched family answer five different questions. The historical snapshots contain overlapping assignments.

| Date and pipeline | What worked | Observed failure or evidential limit | Consequence for the next run |
|---|---|---|---|
| Dec 5 · source partition and Model A precursor | Duplicate-aware source split. 9,005 training, 519 tuning, 479 development evaluation and 3,080 official test examples. Clean 77-class single-intent classifier reached 91.23% accuracy and 90.92% macro-F1 on dev evaluation, one seed. | Official train/test near-overlap required exclusions for generation. This baseline takes one topic per input. It has no measured mixed-intent or state accuracy. | Reuse the split, eligible clusters, checkpoint and baseline. Keep official test sealed. [Source audit](../task2_partition.md) · [Inventory](minimum_viable_experiment.md) |
| Dec 5 · provider smoke and timing v1 | Pinned Llama 3.1 8B returned valid JSON 20/20. Exact evidence spans passed 18/20. Five timing runs produced 0, 13, 14, 16 and 19 accepted slots out of 20 planned. Dedicated zero instructions and explicit cardinality helped execution. | Run 4 had an unfilled placeholder. Configurations and assignments changed between runs. On 19 review texts, ten contained urgency phrases and 12/34 intents exposed every content word of the label. Shai reviewed 8, Liza 10, with six overlapping. | Test rendered prompts. Record lexical shortcuts and human readings even for structurally successful drafts. [Smoke](smoke_test.md) · [Timing](task3_report.md) · [Round 1](annotation_round1_findings.md) |
| Dec 5–6 · implicit cues, topic verifier and realism judge | Label-first sampling and action compatibility made refusal assignments more coherent. A blind verifier used the 77 topic names; state disagreements were flagged. A separate message-only judge tested realism. | In the later 28 accepted messages Claude kept 8 on qualitative review. The realism experiment caught four gross cases and disagreed with some human naturalness ratings. Even a coherent message could have the wrong topic. | Preserve independent semantic and naturalness decisions. A single model's keep rate is a diagnostic. [Round-2 sequence](annotation_round1_findings.md) · [Judge prompt](../../prompts/judge_v1.txt) |
| Dec 6 · 8B vs 70B vs GPT-4.1-mini | Reanalysis recovered original-assignment denominators: 11/20, 15/20 and 15/20 passed automatic checks. | Redrawing failed slots changed the difficulty. Llama 70B verified itself in one arm. It missed intended DONE on 30/38 occasions in the GPT column. These disagreements include possible generator errors too. | Match assignments, count original failures and audit verifier rejections. Generator ranking remained unresolved. [Reanalysis](generator_comparison_reanalysis.md) |
| Dec 6 · frozen v2 eligibility | Each of two generators received eight bases and 18 edits, with at most three tries per slot. Offline replay corrected false duplicate rejection within a family and cue-check behavior. Seven extra calls recovered six missing Llama slots. Both reached 26/26 structural availability. | Exploratory human/AI-assisted screening found 7/12 probes and 4/12 contrasts unnatural. Lexically present cues attached to the wrong event, collided with existing time expressions or produced awkward prose. | Inspect the message and then its relation to the *exact* base. Keep family-aware duplicate checks. [Run and replay](pilot/RUN_REPORT.md) · [Screening](pilot/SCREENING_ROOT_CAUSE.md) |
| Dec 6 · v2.1 targeted revision and curated pilot | Regenerated 28 slots and retained 24. Later editorial work produced useful examples of recoverable defects. | In the curated 52, 35 messages received semantic or fluency correction. Counting those as original-generator successes changed what the qualification measured. | Keep original, machine-repaired and edited artifacts identifiable. The old 52-item selection sheets were stopped. [Revision](pilot_v2_1/REVISION.md) · [Close notice](../../outputs/quoted_scope_pilot_final/STOPPED.md) |
| Dec 6 · GPT-5.4 Mini on the frozen matched task | Larger response allowance removed truncation and increased raw availability from 22/26 to 25/26. Generation and QA together cost $0.12345 for this candidate. | One missing probe, two confirmed probe defects and a contradictory contrast left optimistic upper bounds of 3/6 valid probes and 14/18 valid relations. Required minima were 5/6 and 16/18. | Close that recipe. An increase in token budget cured a transport/output problem while semantic defects persisted. [Closeout](stronger_candidate_closeout.md) |
| Dec 6 · local 8B fallback | Hardware and checkpoint-access preflight established a concrete blocker. | Gated checkpoint returned HTTP 401. Model throughput, quality and cost under load remain unmeasured. | Consider only after access and benchmark. A local deployment changes compute economics, not the definition of a valid family. [Fallback](local_fallback.md) |
| Liza · manual prompts, structured contracts, source replay | Documented early ChatGPT/Mistral trials, distinctions between bank events and customer actions, source authentication, and matched-edit requirements. | Pre-screen trials differed in settings and tasks. Her four-field success/infeasible envelope required adaptation to the upstream two-field parser; overlapping spans also require an explicit policy. | Reuse the semantic rules. Test conversion and exclusions at the normal runner entry point. [Manual trials](https://github.com/shaico111/QuotedScope/blob/8d08464/reports/task3/liza-independent-handoff/PRE_SCREEN_MANUAL_TRIALS.md) · [Integration checks](https://github.com/shaico111/QuotedScope/blob/8d08464/reports/task3/liza-independent-handoff/STEP_VERIFICATION.md) |
| Liza · four-model A/B screen and follow-ups | 16 screening calls, four coverage calls, two refusal retests, six fixed-base edit calls and one live JSON check. GPT-5.4 Mini and Gemini advanced to targeted checks. | One sample per screening cell, three length-limited responses, and two of six edits lost a material fact. There is no controlled winner across workflows. | Retain all slices and lock facts. The screen did not select Llama as production generator. [Run history](https://github.com/shaico111/QuotedScope/blob/8d08464/reports/task3/liza-independent-handoff/METHOD_AND_RUNS.md) |
| Liza · 20 → fresh 15 → independent final 20 | GPT-5.4 Mini drafted the cohorts. All final 20 passed structural checks. Internal review provisionally kept 18. The fresh 15 had 14 first human readings. Final cohort first human reading reached 19/20 in the published update. | 25/33 planned final state instances were NOW. Only two assignments combined NOW and LATER. Liza recovered multiple topics in 9/19 read; the plan had 11/20. These denominators do not give an item-level error rate. Final 20 have no edit families. | Finish independent sheets, freeze before comparing, log exposure, align by private key and report agreement, time and actual state mix. Retire this familiar cohort from qualification and test. [Blind instruments](https://github.com/shaico111/QuotedScope/tree/8d08464/reports/task3/liza-independent-handoff/final20) |
| Dec 7 · independent audit and shared recovery | Six previously local midterm commits were published. Liza's follow-up explicitly refers to Shai's closeout. Her latest commit archives the Step 3 code and provider evidence. | Earlier recommendations used different snapshots. A verified default dev export can silently yield zero evaluable relations even with perfect predictions. | Read latest evidence by commit. Fix exporter/scorer before collecting a corpus. [Shared chronology](pipeline_recovery_plan.md) · [Archive inventory](https://github.com/shaico111/QuotedScope/blob/8d08464/reports/task3/liza-independent-handoff/STEP3_REPRODUCIBILITY.md) |

The deterministic minimum viable experiment (MVE), the new standalone allocation and the Python feedback loop below are proposals. Model A/B mixed-intent training, blind adjudication of the final 20, a frozen generated test and a measured counterfactual training effect are still outstanding in the reviewed evidence. The 77-way baseline is deliverable today. The midterm guide also expects a main dataset and exploration, which makes the outstanding validation a substantive gap. [Team handoff](../../docs/HANDOFF.md) · [Sasha's midterm guide](https://www.apartsin.com/teaching/guides/midterm-presentation.html)

## 3. Which commitments are binding?

| Authority | Preserve | What the team can decide |
|---|---|---|
| Sasha's classroom feedback and course guidance | Natural banking turns with variable numbers of intents, recoverable attributes per intent, clear examples, measured detection and tagging quality, real evidence of progress, comparison with related work. | He explicitly encouraged a manageable scope. His talk did not prescribe a vendor, orchestrator, dollar limit, 12 topics or 180 skeletons. [Course requirements](https://www.apartsin.com/teaching/guides/project-requirements.html) · [Generation guide](https://www.apartsin.com/teaching/guides/synthetic-data-generation.html) |
| Team's operational task | One English customer turn; 0–3 supported, distinct BANKING77 topics; four leaves under status/polarity/timing. Protect train/dev/test partitions, near-duplicate clusters, reserved cues and independent human evidence. | Select compatible labels and natural situations prospectively. Vary utterance length and mention order without padding. |
| Frozen scientific comparison | Same base and sources in S and CF, same training size and selection conditions, exactly one designated state flip in CF, state-preserving S and probe. Same detector for both taggers. Three paired seeds and predeclared pair endpoint under the current design. | A replacement method or narrower claim must be documented before observing confirmatory outcomes. The course bot's historical acceptance does not approve later amendments. [Design](../../MIDTERM_PLAN.md) |
| Frozen historical qualification | Eight bases with cardinalities 0/0/1/1/2/2/3/3. Six nonzero bases have S, CF and probe siblings. Require ≥7/8 valid bases, ≤1 topic error, ≥5/6 complete S/CF triples, ≥5/6 valid probes, ≥16/18 valid relations. | Preserve the historical failures. A proposed new recipe needs a fresh train-only run, fixed retries and prospective approval under the same or explicitly revised rules. [Frozen gate](pilot/FROZEN.md) |
| Team resources and implementation choices | Enforce the authorized budget, account for verification, record failures and preserve both human sheets. Existing reports used a $10 project ceiling; another provider's charges also need to fit the agreed budget. | Python is the team's current preference. Judge choice, a one-repair limit and exact dev screening thresholds below are design proposals. Verify remaining balances and reviewer availability before any spend. |

## 4. Proposed Python workflow

![Python generation and review graph. Each message can receive one repair before human review or a recorded stop.](python_pipeline_flow.svg)

The graph is a finite state machine over a single assignment and its descendants. Use ordinary Python functions, a small dispatcher and a durable ledger. The only back edge is a bounded, explicitly charged correction. This gives the team control over who sees the intended answer. LangGraph's evaluator/optimizer and checkpoint patterns provide a useful design reference if interactive pause/resume later becomes a deployment requirement. [LangGraph workflows](https://docs.langchain.com/oss/python/langgraph/workflows-agents) · [Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)

| Node | Reads → writes | Outgoing edges and failure handling |
|---|---|---|
| 1. Allocate and freeze | Eligible cluster IDs, label compatibility, quotas → spec ID, split, intended set, independent goals, immutable facts, target and edit rules | Feasible → draft. Infeasible → log slot and reason. Predeclare any development redraw; qualification has no replacement. |
| 2. Draft | Writer sees spec and authorized source examples → raw message, character spans, explicit infeasible outcome | Candidate → local checks. Infeasible or unrecoverable transport failure → stop. Reserve cost before each paid action. |
| 3. Local checks | Text, source hashes and schema → structured violations | Check valid envelope, exact substrings, cardinality, reserved cues, near copies and splits. Repairable format failure → correction if available. Leakage/invalid provenance → quarantine. Pass → blind reading. |
| 4. Blind reading and naturalness | Message, neutral definitions and eligible taxonomy only → recovered topic/state set, evidence and rubric issues | Start with local retrieval or existing topic model as a cheap signal. Compare a calibrated Jev route against a structured text reader. One uncertain result → human hold or one prebudgeted escalation. Preserve unresolved cases. |
| 5. Compare and route | Frozen assignment plus blind result → exact discrepancies and affected spans | Valid preliminary reading → freeze base. Localizable mismatch → one scoped repair. Ambiguous ground truth or two equally plausible readings → hold. Repeated or new unresolved error after repair → stop. |
| 6. Scoped repair | One failed candidate, allowed span, issue and locked facts → revised text linked to parent hash | Return to node 3 once; all checks rerun, including unaffected topics. Reader sees no previous verdict. Format and semantic corrections share the same counter. |
| 7. Render siblings | Frozen base → S, CF and probe, matched by family ID and parent hash | Render locally from versioned edit rules and separately reserved wording banks. No feasible slot → record failed relation. A changed base invalidates all children. |
| 8. Verify relations | Each child individually, then base and child together → separate message and relation verdicts | Check that S preserves all states, CF changes only its designated state and a probe preserves meaning while attaching its distractor to the intended matter. Reject an incomplete training triple in both arms. In qualification a failed probe still counts in its own denominator. |
| 9. Human review and export | Blind, shuffled turns followed by a separate pair view → frozen readings, adjudication, accepted IDs and typed relations | Validate expected denominators in export. Keep dev/test review and training audits at the prescribed levels. A failed audit sends the recipe to development. Final test is scored once. |

**State to persist.** Store assignment ID, split, source cluster IDs, parent and child hashes, rule/prompt/model versions, attempt number, validation issues, decision and reason, paid reservations, observed charges and elapsed time. Keep private expected labels in a separate object from the message-only payload. Give each paid operation a stable ID built from assignment, version, node and attempt. A checkpoint for a successful call prevents a resumed run from repurchasing it. If the provider may have charged a timed-out call, hold its reservation until reconciled.

**Example Python control flow.** The following is implementation pseudocode. The same dispatcher handles each assignment. Paid functions reserve from the shared ledger. The separate human review receives shuffled candidate IDs after the graph has produced its preliminary verdicts.

~~~python
candidate = write_draft(spec)
for version in range(2):                      # initial draft and at most one revision
    issues = check_structure_and_sources(candidate, spec)
    if not issues:
        reading = read_blind(candidate.message, neutral_taxonomy)
        issues = compare_with_spec(reading, spec)
    save_attempt(spec.id, version, candidate, issues)
    if not issues:
        return render_and_check_family(freeze(candidate), spec)
    if version == 1 or requires_human_decision(issues):
        return hold(spec.id, issues)
    candidate = repair_once(candidate, scoped_feedback(issues, spec))
~~~

A zero control returns its base alone. A terminal provenance or budget error, including a writer-declared infeasible assignment, short-circuits this pseudocode and is recorded against the original slot. Shadowing the judge on a random sample of passes and misses happens outside the paid repair loop.

**Integration points.** Reuse the parser, validators, budget logging and spec sampler. The current runner logs failure reasons but retries the same prompt. Introduce an explicit feedback argument at that boundary. Give the independent reader a new stateless request for each text hash. Make the relation table a first-class export keyed by family, parent, child, role and target. The dev converter maps originals to standard while the scorer looks for paired original roles. Test perfect and one-wrong-endpoint fixtures, missing originals, duplicate group roles and exact planned denominators in dev *and* generated test. [Generation loop](../../scripts/generate_v2.py) · [Validation](../../scripts/qs/gen_v2.py) · [Export](../../scripts/export_v2.py) · [Scoring](../../scripts/evaluate.py)

## 5. Cheap semantic checks and a defensible naturalness measure

**Try Jev as a candidate reader.** TypeSafe's Jev returns typed decisions over a supplied state. Group questions about the same message in one request. For a 12-topic experiment, present all 12 eligible topics with short definitions and ask independently about each. Supply a separate question for outside-taxonomy/unclear matters. One forced 77-way choice erases legitimate zero- and multi-topic answers. In a 77-topic pilot compare full-taxonomy checks against local retrieval over clauses plus the whole message. Measure shortlist recall on human cases with two or three topics before switching to a cheaper shortlist. An omitted label cannot be recovered downstream. [Jev introduction](https://docs.typesafe.ai/introduction) · [Batched questions](https://docs.typesafe.ai/patterns/fan-out)

For each topic, a single finite-choice question can return absent, NOW, DONE, LATER, DECLINED or unclear. Give balanced definitions and randomize or fix-and-record question order. This allows one batched call per candidate instead of another round trip per detected intent. It also entangles topic detection with state errors. Evaluate a two-step alternative on calibration data if detection recall drops. Record both outputs. If more than three topics are selected, flag the result rather than clipping it to the expected count. Number sentences locally so a typed question can select a supporting sentence or “insufficient evidence.” An exact span is still verified locally or supplied by a human/structured reader. Jev gives closed decisions. A quoted span and a named defect make any explanation independently inspectable.

| Naturalness test, scored separately | Example of an observable problem | What to record or do |
|---|---|---|
| Purpose of contact | A long account-history update with no intelligible reason to contact support | Ask what the bank would answer, do or acknowledge. Allow a plausible short acknowledgment and zero controls. Hold unclear cases. |
| Actor, chronology and referents | “They fixed it yesterday, please fix it” about the same unresolved act, with no explanation of what remains | Record both clauses, actor and issue type. A past event with an outstanding problem is perfectly plausible. |
| Voice and coherence | Three formally correct sentences resemble unrelated FAQ titles joined by “also” | Mark abrupt transition or copied label wording. Preserve natural multitopic turns even if their matters are independent. |
| Style across the batch | The same greeting, connective, urgent ending or target position recurs across unrelated assignments | Count repeated frames, cue/state correlation and position by arm. Compare these distributions with human writing. A single-message judge cannot see batch concentration. |

Retain the team's binary human naturalness field and free-text reason. Give the machine three routing outcomes: acceptable, questionable, implausible. Return an issue code, offending sentence IDs and one observable reason where a text reader is used. Avoid an unanchored “8/10.” A fluent, ambiguous turn can pass naturalness while failing semantic validity. A phrase carrying no evidence of a second intent should stay in the text if it is ordinary background. [Historical realism prompt](../../prompts/judge_v1.txt) · [FED dialogue evaluation](https://aclanthology.org/2020.sigdial-1.28/) · [G-Eval and evaluator bias](https://aclanthology.org/2023.emnlp-main.153/)

**Calibration before automation.** Finish both current sheets independently, match by private key after freeze, report raw agreement on counts, exact topic sets and state on aligned topics, plus missing/extra topics, naturalness disagreements and review time. Use these familiar items to develop the rubric. Test the fixed judge on a fresh, independently double-read train-sourced diagnostic that includes zeros, rare states, ambiguous negatives and genuinely natural multi-request controls. Compare local baseline, Jev and a structured blind reader on the *same* texts. Report exact-set and per-state recall, naturalness false accepts and false rejects with counts/denominators, abstention coverage, observed spend and reviewer minutes. Audit random passes as well as failures. Thresholds are chosen on development evidence and frozen before qualification. Until a judge proves sufficiently reliable for its assigned routing decision, its outputs are flags and human verification supplies the acceptance evidence. Twenty examples cannot validate rare-state performance.

## 6. Prompts, contrasting examples and expected outputs

**Historical prompt index.** These are the actual checked-in templates. V1 specifies ordered requests and exact spans. V2 defines distinct generation, reword, contrast and probe modes. V2.1 makes local corrections for eligibility screening. The topic verifier sees the message and taxonomy and flags state discrepancies. The realism prompt asks whether a customer would plausibly send the message. Liza's archive separates submitted screen prompts, other experimental variants and the unexecuted next-attempt prompt. Her raw provider archive contains answers for blind sheets, so consult it only after freezing those ratings. [V1](../../prompts/generate_v1.txt) · [V2](../../prompts/generate_v2.txt) · [V2.1](../../prompts/generate_v2_1.txt) · [Topic verifier](../../prompts/verify_v1.txt) · [Liza's prompt variants](https://github.com/shaico111/QuotedScope/blob/8d08464/reports/task3/liza-independent-handoff/PROMPT_VARIANTS.md) · [Next standalone prompt](https://github.com/shaico111/QuotedScope/blob/8d08464/reports/task3/liza-independent-handoff/NEXT_ATTEMPT_GENERATION_PROMPT.md)

**Proposed writer prompt.** The application substitutes the input fields. Design the k=0 branch explicitly. Return the private metadata to the parser, never to the blind reader.

~~~text
Write one English customer turn addressed to bank support. Use the supplied support
context, channel and register. For each assigned matter preserve its actor, product,
event, distinguishing facts, and what the customer wants the bank to do or acknowledge.
Interpret each timing constraint as applying to its assigned action. Use source examples
for the meaning of the topics. Write fresh wording. You may use an implicit current
request. Give a resolved or refused matter a plausible reason to appear.
For k=0 write the specified greeting, acknowledgment or supported non-request control.
Return {outcome, message, intents, reason}. Each intent needs its exact label, state
and contiguous evidence from the turn. If the assignment requires a contradiction
or an implausible customer act, return infeasible with a brief concrete reason.
INPUT: k, assigned matters, support context, anchors, immutable facts, style, forbidden cues.
~~~

**Proposed blind reader and naturalness prompt.** For a free-text model use this in a fresh context. For Jev use the finite questions underneath it. Never include k, intended states, target position or writer spans.

~~~text
Read this customer turn using the supplied BANKING77 definitions. Recover all banking
matters that the customer independently raises. A consequence or background event
alone adds no topic. Report a missing taxonomy entry or an equally plausible alternative.
For each matter return label, state, exact evidence, and the action, answer or
acknowledgment the customer wants. State which action or answer a time phrase modifies.
Separately assess plausible support purpose, consistency of facts, and fluent customer
voice. Return pass, questionable or implausible with a short reason and exact quote
for each concrete problem. A natural turn may still have an ambiguous state.
INPUT: message and neutral taxonomy. OUTPUT: matters[], alternatives[], naturalness, issues[].
~~~

~~~text
Jev state: customer turn with numbered sentences; neutral state definitions.
For each eligible label: "How is [label + definition] independently raised?"
Choices: absent / NOW / LATER / DONE / DECLINED / unclear.
"Is there a genuine banking request outside the supplied taxonomy?" yes / no / unclear.
"Can a bank employee tell why this person is contacting them?" clear / unclear / implausible.
"Does the turn contradict itself about the same event?" yes / no / unclear.
"Which issue most impairs naturalness?" none / unsupported purpose / contradictory facts /
unclear referent / implausible action / stitched wording / other.
"Which numbered sentence best supports that issue?" sentence IDs / multiple / none.
~~~

**Proposed repair and relation prompts.** Deterministic comparison should identify set differences and protected text first. Ask the writer for one localized repair only when the discrepancy is specific. Relation review happens after individual readings have been saved.

~~~text
REPAIR: Given this candidate, the allowed clause, the expected customer act and the
specific discrepancy, rewrite only that clause. Preserve the facts and every other matter.
Return the full revised turn and exact changed span, or infeasible with a reason.
Do not add urgency, an extra date or an explicit state word merely to satisfy the judge.
RELATION REVIEW: Compare the supplied base and child. First state which matter, event
facts and customer acts changed. Then check the requested relation. In S every state
must be preserved. In CF exactly the designated topic must undergo the named transition.
In a probe the distractor must attach to its intended matter and leave all states intact.
Return observed changes, affected spans, cue attachment and pass / fail / unclear.
~~~

**Invented development fixtures.** These are teaching examples with intended readings. They have no gold or production status.

| k | Customer turn | Intended reading and diagnostic |
|---|---|---|
| 0 | “Thanks for staying on the line while I got my notes together.” | Empty set. A credible acknowledgment in an ongoing call. No actionable banking issue is recoverable. |
| 1 | “Yesterday the ATM gave me forty pounds instead of sixty. Could you check that withdrawal?” | wrong_amount_of_cash_received NOW. “Yesterday” dates the event. |
| 2 | “The cash machine kept my card. Can you help me get it back? And please don't close my account as you suggested.” | card_swallowed NOW, terminate_account DECLINED. The earlier suggestion supplies a reason for the refusal. |
| 3 | “I managed to activate the card you sent, thanks. Can you explain the fee on my cash withdrawal? I'd also like help changing my PIN, but let's leave that for my branch visit.” | activate_my_card DONE, cash_withdrawal_charge NOW, change_pin LATER. Three independently recoverable matters. |

**Trace one failure through the graph.** For the three-topic case, suppose the writer ends with “Can you tell me how to change my PIN when I visit?” A blind reader can reasonably return NOW: the customer asks for an explanation today. The comparator records *PIN timing ambiguous* and protects the first two matters verbatim. A scoped repair can use the final sentence in the table. Freeze that version. An S sibling could replace only that sentence with “Can we go over changing my PIN at my branch visit instead? It can wait until then.” A CF sibling could use “Could you help me change my PIN while we're on this call?” The intended flip is PIN LATER → NOW. A probe should keep the original wording and add a distractor affecting the same matter, for example “I thought about changing it this morning.” Reviewers must verify the referent, misleadingness and preserved deferral. If “it” could refer to another matter, or the timing phrase fails to tempt the specified shortcut, record a failed probe. These qualities cannot be certified by substring matching.

## 7. Cost control and a proof that the loop ends

For the **development candidate below**, reserve at most one writer draft, one repair and one blind evaluation per produced version. All siblings are deterministic renders with one batched decision request each if local checks pass. A separately budgeted relation request may inspect all three siblings together after their individual readings are frozen. No paid retry or escalation falls outside a counter. The table is a worst-case design bound, not a forecast.

| Unit | Writer calls | Blind decision calls | Relation calls | Maximum paid requests |
|---|---:|---:|---:|---:|
| Standalone base, including one repair | 2 | 2 | 0 | 4 |
| Nonzero qualification family, base plus S/CF/probe | 2 | 5 | 1 | 8 |
| Eight-base qualification, two zero bases plus six families | 16 | 34 | 6 | **56** |

Normal early acceptance reduces these numbers. A format failure spends a writer attempt and consumes the shared repair opportunity. A network retry consumes the same node's reserved call allocation or closes the slot. An uncertain blind decision goes to human hold when escalation has no remaining allowance. Implement a monotone counter for each node and a global paid-call limit. A timeout, unchanged response hash, exhausted repair, repeated defect after repair or budget denial routes to a terminal record. A recursive framework limit alone cannot enforce dollar spend.

At TypeSafe's published rate on 7 December, a 1,000-billed-input-token request costs **$0.000042** and 34 such decision calls would cost about **$0.00143**. The state and the question text both consume input tokens. This is only the Jev component under the stated assumption. Writer calls, six optional relation checks, retries, large taxonomies and review time have separate costs. Liza's archived standalone final 20 cost $0.04235175 to generate. Shai's stronger-candidate generation and QA cost $0.12345 on a different task. Neither is a price per validated family. [TypeSafe pricing](https://typesafe.ai/pricing) · [Liza's accounting](https://github.com/shaico111/QuotedScope/blob/8d08464/reports/task3/liza-independent-handoff/STEP3_REPRODUCIBILITY.md) · [Shai's accounting](stronger_candidate_closeout.md)

For each request reserve the worst-case charge from actual model rates and maximum billed input/output tokens. Reject a request if settled spend + outstanding reservations + this reservation would exceed the family, provider or run cap. Reserve in a single database transaction before dispatch, then settle with actual usage. Disable uncounted SDK retries, count reasoning tokens where billed, set finite timeouts and cap simultaneous requests. Use conservative token bounds, including schema and instructions; historical character-based estimates are unsuitable for a hard spend guarantee. A budget stop is a recorded experimental outcome. For the comparison, report paid calls and dollars per **human-valid complete family**, plus how many original slots failed. If zero families qualify, report the spend and zero successes; the ratio is undefined.

## 8. Four ways forward

| Route | Benefit | Cost, risk and stop rule | When I would choose it |
|---|---|---|---|
| **A. Bounded hybrid in Python**: LLM base, one evidence-guided repair, deterministic S/CF/probe | Closest to Sasha's natural mixed-intent turns and to the team's original LLM-generation goal. Preserves the controlled comparison; directly tests whether targeted feedback earns its cost. | Judge error can push writing toward explicit cues. A local edit can sound mechanical. Requires human calibration, a separate development comparison and a fresh qualification. Stop if upper bounds fail or the budget cannot cover independent review. | **First choice**, provided review time is available and Sasha accepts the reduced scope and qualification of a complete recipe. |
| **B. Source-anchored deterministic MVE**: versioned phrase/structure banks, local edits and independent review | Easiest to audit, lowest drafting cost, strong control of unaffected facts and pair lineage. The repo already contains a detailed feasibility analysis. | Handwritten patterns can produce awkward calls or template shortcuts. Tight development-source capacity. Expensive human review remains. Qualify separately and test on independent student writing. | Fallback when factual drift, verification cost or unreliable repairs dominate A. [MVE](minimum_viable_experiment.md) |
| **C. Standalone mixed-intent benchmark and two-model demonstration**: expand Liza's targeted allocation, human-adjudicate, train detector and tagger if data suffice | Directly addresses Sasha's explicit question about finding several topics and tagging each. Enables state-confusion and workload analysis without fragile matched edits. | Changes the frozen research question if it replaces the S/CF comparison. Twenty texts are a diagnostic, insufficient to claim the detector/tagger was trained successfully. Needs new source-disjoint training/evaluation and instructor agreement on the changed deliverable. | If Sasha values the detection/tagging demonstration most and full paired validation is infeasible. Liza's proposed 20 include 15 multi-topic and 12 mixed-state cases. |
| **D. Evidence-only midterm, postpone production** | Delivers defensible partition, baseline, pipeline failure analysis and concrete recovery plan at minimal extra cost. | No mixed-task score or validated main synthetic corpus yet. Identify that gap explicitly against the midterm guide. Set a follow-up experiment or revise final scope. | Immediate presentation fallback even while developing A. |

**Order of execution.** First finish the two independent final-20 sheets, time the work and freeze them. In parallel repair the export fixture and estimate per-slot source capacity. Then use new train-sourced development assignments spanning 0–3 topics. Compare the current blind-retry control with one feedback-guided repair using matched specifications, base writer, maximum calls and total spend. For a clean intervention, save the same initial draft for both arms and give the control a fresh draw on the original prompt; the treatment gets the localized discrepancy. Score first-pass yield, rescue rate conditional on initial failure, newly introduced errors, reader time, cost per valid family and final yield by original slot. Blind reviewers to variant and randomize presentation. Freeze rules before prospective qualification. The chat export records the team's previous decision to freeze the assignments *before* generating. Repeat that discipline here. [First qualification design](pilot/FROZEN.md)

If route A passes qualification and the revised scale is approved, use the MVE's 12 topics, six directed transitions, 180 shared training skeletons, three paired seeds, 60 held-out contrast pairs and separate 24-message student set. Double-review generated reporting/test data, audit 60 groups per arm and 30 zero controls under the MVE's observed and Wilson-bound rules. Report Model A exact-set accuracy, micro/macro-F1 and cardinality including zeros. For B report state macro-F1 and confusion by state with gold topics; then report end-to-end tuples with frozen A. For H2 use whole-pair accuracy, the paired difference with interval and seed variability. Show probe performance and human-written transfer separately. Below-zero, above-zero and inconclusive intervals all answer the prespecified comparison honestly. [MVE quantities and workload](minimum_viable_experiment.md) · [Analysis plan](../../MIDTERM_PLAN.md)

## 9. Decisions for Sasha and the midterm

**What would make us change direction?**

| Finding in the next development run | Action |
|---|---|
| Humans repeatedly disagree about what counts as a matter | Resolve the rubric on diagnostic items, then check fresh examples. Another generator cannot settle an ambiguous research target. |
| Jev misses a second topic, a refusal or a completed matter, even at high confidence | Track misses by label, state and cardinality. Use it for prioritization only; keep an independent reader and review a random sample of high-confidence passes. |
| Feedback improves the judge score while humans see more obvious cues | Stop optimizing against that judge. Compare human naturalness and cue-only baseline performance across conditions. Reject a recipe that wins by making labels conspicuous. |
| Bases pass human checks while triples or probes keep failing | Move to controlled edits with narrower feasible slots, or route B under a separately approved qualification. Count missing families rather than quietly replacing them. |
| A standard/contrast/probe count disappears after export | Halt scoring and fix the integration fixture. Compare expected counts and stable IDs to the manifest, including probe origins that also belong in standard scoring. |
| Both hybrid and deterministic construction fail, or human review hours exceed capacity | Publish the failure counts. Ask for route C or a revised milestone. Protect the held-out sources for the approved experiment. |

**One question is worth taking to Sasha.** “We can preserve variable-cardinality intent detection and per-intent state tagging. May we run the controlled S/CF comparison on 12 BANKING77 topics with one source anchor per intent, an LLM-written base with at most one logged repair, deterministic variants, the existing prospective quality thresholds and a separate 24-message student-written test? If matched qualification fails, would a separately validated mixed-intent detection/tagging experiment satisfy the final project?” This asks for decisions that change the scientific claim or deliverable. Record the answer and applicable constraints before the confirmatory run.

The team can independently choose Python, design a ledger, fix the export bug, calibrate a possible Jev reader and finish independent annotation. Sasha already explicitly answered the question about two versus several intents. His talk supports two separately evaluated model roles. Confirm a specific course assessment requirement or milestone deadline only if the published instructions leave it unresolved.

**What to show on 13 December.** Start with an invented three-topic example and its output, then the split and clean baseline. Show how a 25/26 structurally successful run can still fail a 5/6 probe requirement. Explain what Liza's standalone cohort measures and why a NOW-heavy assignment mix matters before the model even starts. End with the comparison to run next, a dated scope decision and any remaining dataset gap. Add human agreement only after both sheets are frozen. [Midterm guide](https://www.apartsin.com/teaching/guides/midterm-presentation.html)

## 10. Research and verification record

| Evidence inspected | How it was used and what it can establish |
|---|---|
| Instructor feedback supplied in this chat and dated course guides | Mapped timed excerpts to input/output, label hierarchy and risks. Distinguished the instructor's broad goal from numerical commitments adopted by the team. |
| Private Claude export, QuotedScope_full_export_2026-12-07.zip, SHA-256 f343ec95fa42c0423944f229c6136974cb8f8469f210cc9cb605f69ef5c95a03 | In the main thread e425d3b4, the team specifies masking polarity and timing where undefined. In fork 359e8271, Shai explicitly authorizes two topic references, matched reword freedom, eight fixed assignments, no replacements, a diagnostic-only verifier and a $0.08 pilot ceiling inside $10. This is direct evidence of why counting a revised one-anchor recipe as the original would be misleading. Used the inventory and dated conversations to recover the November role-swap proposal as background, the Dec 5 shift to implicit requests and blind verification, the Dec 6 agreement to fixed assignments/attempts, and the Dec 7 audit recommendation. Seven conversation files include deduplicated forks. Chat messages exclude tool outputs. Compared their claims with run reports and Git history. A chat proposal or a reviewer-bot response is evidence of a discussion. A frozen manifest, run artifact or instructor decision has a different status. The private export remains with the team. |
| Local Hebrew audit and midterm history through 0a3ea03; Liza evidence through 8d08464 | Compared commit ancestry, prompted experiments, results and later closeout. The audit predates Liza's publication of provider logs. Independently checked both archive hashes and all 289 payload digests against their manifest. It records 85 request/result pairs, 84 provider responses, one pre-response failure, three length stops and $0.13859395 billed. This checks file integrity and recorded totals; independent human agreement and external billing reconciliation remain separate. |
| Existing generator, verifier, realism prompt, exporter and scorer | Traced inputs visible at each stage and the paths a rejected item follows. The generator already logs attempts and the reasons for rejection. The proposed intervention is a bounded, evidence-specific repair and independent re-read. The previously reproduced empty robustness result on a perfect fixture identifies an exporter/scorer contract problem. |
| BlendX, Self-Refine, G-Eval and FED | BlendX shows mixed-intent composition has precedent and motivates looking beyond simple conjunctions. Self-Refine motivates a feedback-versus-resampling experiment. G-Eval and FED motivate measuring distinct aspects of plausible language and calibrating automatic judges against people. These papers do not establish performance on QuotedScope. [BlendX](https://aclanthology.org/2024.lrec-main.218/) · [Self-Refine](https://proceedings.neurips.cc/paper_files/paper/2023/hash/91edff07232fb1b55a505a9e9f6c0ff3-Abstract-Conference.html) · [G-Eval](https://aclanthology.org/2023.emnlp-main.153/) · [FED](https://aclanthology.org/2020.sigdial-1.28/) |
| TypeSafe and LangGraph first-party documentation | Checked the available decision interface, multi-question billing and graph design. All proposed Jev results, budget bounds and workflow comparisons are design estimates unless explicitly identified as measured here. No new model calls, training or human labels were produced for this review. |
