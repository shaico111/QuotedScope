# Audit summary

## Findings that changed the next batch

| Observation | Change |
|---|---|
| Strict reliance on a question marker made messages feel repetitive and obscured the distinction between topic count and support work. | Plan and check questions, unresolved reports and explicit support actions separately. Count one “check both” request as a shared request even when it covers two topics. |
| A future action could serve as background to a current question. | Mark a separate `LATER` matter only when the turn independently raises and explicitly postpones it. Preserve a clear current question as `NOW`. |
| Interpretability did not guarantee a reason to contact a bank. Human review questioned completion-only updates, some deferments and a chat re-entry line that model reviewers considered natural. | Give each turn a credible conversational function and use natural follow-ups only when the purpose is recoverable. |
| Surface variety could hide repeated frames. The independent 15 repeated the same “still isn't showing” construction in a cash-deposit issue and a merchant refund issue. | Check scenarios and substantive sentence frames across the batch. Distinct banking events can still share a formula. |
| A valid target-state edit could erase a fact or make a transition incoherent. | Lock substantive facts before producing variants and compare each variant with its exact base. |

The human first pass of the independent 15 covered fourteen supplied texts. Five of the seven intended multi-topic texts in that subset had only `NOW` topics. Reviewers also flagged whether a future card order was a separate deferral, whether a resolved purchase still left a live contactless issue, and whether two intended support actions sounded like one request. These observations motivated the final assignment mix and a separate check of what support would need to do next.

## Upstream pilot diagnosis

The [midterm screening explanation](../pilot/SCREENING_ROOT_CAUSE.md) identified counterfactual naturalness and temporal probes as priorities. Our later qualitative review examined the 52 historical texts from eight assignments and two generators. The local version comparison found that 42 of 52 messages changed between the prior run and the release candidate, including nine of twelve banking base messages. Twelve probes retained the base verbatim and inserted text. This is evidence about prompt behavior and revision effort. The historical release status did not establish independent human agreement, and the edited versions cannot estimate the raw generators' quality on their own.

We kept the distinction between raw generation and revised candidates, required separate edit relation judgments, and reviewed cues in their event and timing context. Similar-looking strings were treated as a diagnostic check for repetition and factual preservation. The separate final-20 sheets contain no edited siblings and use their own review and acceptance procedures.

## Final independent 20

- All 20 saved outputs met the structured-response contract. Internal comparison found no repeated event-plus-goal pair or substantial identical wording within the batch. A stock refusal opening resembled one earlier candidate. Some turns use the same connective for a second matter.
- Provisional internal review retained 18 candidates and held two. One changed a requested fee-removal action into a general check. In the other, the reader could see a postponed transfer task but could not establish its funding direction from the turn.
- Gemini 4 Neon Medium completed a blind review of all 20 in Antigravity. GLM 5.3 and DeepSeek V4.1 Flash completed their own 20-item reviews in Vibe. Claude Opus 5.5 Medium hit an Antigravity quota and returned no review. The prompt contained only unannotated messages and shared state definitions.
- The per-item external model readings are preserved separately while the human sheets are open. They can support later adjudication. The final 20 has no completed human gold sheet in this handoff.
