# Final blind pilot handoff

## Course and reviewer-bot alignment

The pilot addresses a gap in BANKING77. Single-intent source utterances support the topic taxonomy, while
QuotedScope needs controlled multi-intent messages with explicitly specified state changes and misleading,
state-preserving cues. Sasha’s course guidance supports a small chat prototype followed by reproducible scripted
generation with documented inputs, human inspection and held-out evaluation. The direct-chat scratch examples are
outside the blind pilot, generator eligibility evidence, training and evaluation. The planned human-authored test
still requires student authorship and cross-review. [Undergraduate HIT LLM syllabus](https://www.apartsin.com/teaching/large-language-model-nlp-undergraduate-syllabus.html) · [Synthetic data generation guide](https://www.apartsin.com/teaching/guides/synthetic-data-generation.html) · [Project requirements](https://www.apartsin.com/teaching/guides/project-requirements.html)

Sasha’s LLM Midterm Report Reviewer reviewed the abstract protocol without access to messages, keys, item-level QA
or intended labels. After a follow-up disclosed the correction rate and the limits on generator selection, the bot
found no methodological blocker to the single final curated blind pilot. Its assessment covers the described
synthetic-data method. Formal instructor approval remains separate. [Course bot review](https://chatgpt.com/g/g-6a68aec7d7a0819193fc8c0716ec5674-llm-course-midterm-report-reviewer/c/6b15761e-10f4-83ed-b297-bb9eddfb0f0e)

## Completed before handoff

| Safeguard | Verification |
| --- | --- |
| Freeze corpus and annotation rules | Final text, blind key and reviewer instructions have content fingerprints. |
| Blindness | Each CSV has the same 52 messages in a different order. Only row numbers and message text are populated. Intended annotations, variants, generator identities, diagnostic comments and editorial history stay private. |
| Ambiguity and validity | The guide tells reviewers how to mark uncertain counts and attributes and record unsupported or contradictory content. |
| Provenance | Raw generator attempts, rejections and previous candidate snapshots are retained. Bounded regenerations, chat-style greeting edits and semantic editorial changes have separate records. |
| Partition integrity | 24 distinct referenced sources belong to the eligible BANKING77 official training pool. All descendants and matched-family members remain together. No cross-partition source or cross-group link was found. |
| Reviewer independence | The two student ratings are collected once and frozen before agreement. Advisory-model and Codex trial ratings remain private and carry no formal credit. |

## What the preflight found

Codex read both CSV orders and performed a private message-level annotation pass, including intent count, topic,
status, polarity, timing, evidence and naturalness. The initial independent read found 17 topic disagreements among
52 records. The recurring problems were insufficiently specific product descriptions, broad descriptions of card
problems and wording that suggested a different banking issue. Direct reading also caught wording that reopened a
resolved matter or blurred the timing of the requested help. The final reread supported the intended counts, labels
and states in all 52 messages and the expected label/state relation in all 36 pairs. That reread had access to earlier
findings. It is a consistency review, and it does not supply independent human results or establish cue strength.

The final pilot contains 52 rows. Four generated edits were routed for targeted retry. Thirty-five distinct messages
received semantic or fluency editorial changes, with some overlapping retry slots. Chat-style greeting normalization
was applied across every version of the affected families, reducing Hi/Hello openings from 46 to 30. Overall, 42 texts
differ from the v2.1 snapshot. These counts describe a **curated pilot**, and none is a raw generator quality result.
The independent model's two full QA passes and focused recheck were diagnostic. The direct manual review found defects
they missed. Cumulative generation, verification and pilot QA spend was $0.07742 under the $0.08 pilot ceiling.

## Frozen review and selection rules

The human naturalness screen counts 10 fully natural rows out of 12 in each edit mode. Borderline rows stay out of the
numerator. This engineering gate is separate from human semantic judgments and pair adjudication. Formal validation
still checks intended topics and states, no extra or missing intents, unchanged non-target states in contrasts, and
target attachment, misleadingness and complete label/state preservation in probes.

Original per-generator thresholds remain 7/8 valid bases, at most one topic error across 26 messages, at least 5/6
valid reword/contrast triples, at least 5/6 valid probe pairs, and at least 16/18 valid groups. The same thresholds are
also checked without credit for manual semantic repairs before any generator can qualify for automated production.
The cheaper eligible option may be selected only if projected generation stays within the remaining project cap.
The amount of editorial intervention makes relying on the curated pilot alone to select a raw generator inappropriate.
If the screen or eligibility criteria fail, report that result and keep production paused. No automatic new pilot or
new human rating round follows. This handoff covers the final eligibility pilot round, with normal later evaluation
on the planned held-out datasets still part of the project.
