# Changes since the proposal

These are the changes up to the midterm. What changed after it: [feedback and answers](post_midterm/01_feedback_analysis.md).

## Lecturer feedback on the proposal

| # | Feedback | What we changed |
| --- | --- | --- |
| F1 | Labelling only "already done vs. now" risks a model that just looks for phrases like "last week" | Each intent gets several attributes, and the contrast-pair experiment (RQ2) tests directly whether the model follows the meaning rather than surface cues |
| F2 | Treat it as multi-intent detection: BANKING77 assumes one intent per text | The task detects a **set** of 0–3 intents |
| F3 | Give each detected intent labels on a few dimensions: done, want / don't want, now / later | Three attributes per intent: status (done / open), polarity (want / not want), timing (now / later) |
| F4 | Keep it to three or four label dimensions, without exotic edge cases | Three attributes combine into four states: `NOW`, `LATER`, `DONE`, `DECLINED` |
| F5 | Not every message has exactly two intents | Messages have 0, 1, 2 or 3 intents |
| F6 | Generate longer, natural texts from BANKING77, like a turn in a phone call | 20–120-word messages in chat, email and phone-call styles |
| F7 | Use one model to detect the intents and a separate model to tag each one | Model A (detector) + Model B (tagger) |
| F8 | Report how well intents were found, where the state was wrong and which states are hard; show 2–3 examples | Detection, tagging and end-to-end metrics; per-state results; error analysis; worked examples of successes and failures |
| F9 | A pre-set success threshold ("≥ 5 pp") is not meaningful | The hypothesis is directional (CF better than S), reported as an estimate with a 95% confidence interval |

## The proposal and the project at the midterm

| | Proposal (Nov 2026) | Midterm (Dec 2026) |
| --- | --- | --- |
| Task | Two intents per message, exactly one active: predict the one BANKING77 label of the active request | 0–3 intents per message: detect each one and tag its state (`NOW`, `LATER`, `DONE`, `DECLINED`) |
| Labels | all 77 BANKING77 intents | 12 BANKING77 topics (6 action, 3 problem, 3 info) |
| Data generation | a script picks two requests and which one is active; a local Llama 3.1 8B writes the message; automatic checks and human review | a script picks 0–3 topics, a state for each, a style and a tone; GPT-5.4 Mini writes the message; local checks; Gemini 3 Flash reads it blind; one repair, then reject; every evaluation message is read and annotated blind by both of us |
| Model | one fine-tuned DistilBERT: message → 1 of 77 labels; alternative: Qwen2.5-1.5B extracts the active request, then a classifier labels it | two fine-tuned DistilBERT models: **Model A** detects the topics (12 multi-label outputs; 77 until 13 December), **Model B** tags the state of each detected topic |
| Experiment | D0 clean BANKING77, D1 paraphrases, D2 two-intent pairs with the same active request, **D3 role-swap pairs** (the active request swapped) | **S** reworded copies with every state kept vs **CF** copies with exactly one state flipped, built from the same 135 base messages and equal in size. CF is the role-swap idea generalised to states |
| Main metric | pairwise accuracy: a pair counts only if both versions are right | the same pairwise accuracy on contrast pairs, plus detection micro-F1, state accuracy and (topic, state) tuple F1 |
| Success criterion | D3 at least +5 pp over D2, at most 2 pp loss on clean messages | directional: CF better than S, reported with a 95% confidence interval |
| Baselines | Qwen2.5 / Qwen3 zero-shot, position and cue-word heuristics | single-intent DistilBERT, majority state, cue-word rules (Qwen2.5-1.5B zero-shot planned for the final round) |

What stayed: BANKING77 as the source, synthetic messages built under script control, DistilBERT, pairs that differ in one controlled detail, scoring a pair only when both halves are right, and a human-written test set for the final round.

## Changes during development

**Data generation.** Our first approach used open-weight generators (Llama 3.1 8B and 3.3 70B) with fixed phrase banks and a strict acceptance gate. Too few messages passed the gate, so we replaced it with a simpler loop: GPT-5.4 Mini writes each message, Gemini 3 Flash reads it blind, and the writer gets one repair before the message is rejected.

**Label scope.** We reduced the 77 BANKING77 labels to 12 topics (6 action, 3 problem, 3 info). Label noise and near-duplicate label families in BANKING77 made reliable 77-way generation impractical. The 12 topics keep the multi-intent and state problem intact.

## After the midterm draft

**Detector outputs (13 December 2026).** Model A now scores the 12 topics only, and learns the other BANKING77
utterances as "no topic". It scored all 77 labels before. Evidence and limits:
[model_a_scope_investigation.md](model_a_scope_investigation.md). The research questions, Model B and the data
are unchanged.
