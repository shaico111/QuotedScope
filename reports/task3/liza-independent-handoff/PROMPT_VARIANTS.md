# Prompt variants

The first screen used four original [A/B prompts](archive/screening-prompts.json), covering card delivery and expiry. The following sections preserve the later prompt variants and identify redacted template fields. See [method and runs](METHOD_AND_RUNS.md) and the [AI conversation record](AI_CONVERSATIONS.md) for their outputs and limits.

## Coverage and refusal retest

The coverage phase used two direct-text user prompts. Each was submitted to GPT-5.4 Mini and Gemini 3.8 Flash. The refusal retest submitted the same edited three-topic prompt to both models. The saved prompts differ by one added line: “Make the offered action and the customer’s decision to turn it down clear from this message alone.”

## Zero topics — user

```text
Write one natural English message from a customer in a bank support chat.

The customer acknowledges the agent's previous message, says their banking app is open now, and confirms they are ready to follow along. Keep the reply to that acknowledgement.

Return only the customer's message.
```

## Three topics — user

```text
Write one natural English message from a customer in a bank support chat.

Earlier in the conversation, the agent offered to order the customer's first physical card. The customer turns down that offer. They already got a virtual card through the app and do not need help getting one. The bank declined an online payment they just attempted with that virtual card, and the customer wants the bank to help find out why.

Express these three matters in one conversational reply. Choose the wording and order that sound natural. Return only the customer's message.
```

## Three topics with explicit refusal clarification — user

```text
Write one natural English message from a customer in a bank support chat.

Earlier in the conversation, the agent offered to order the customer's first physical card. The customer turns down that offer. They already got a virtual card through the app and do not need help getting one. The bank declined an online payment they just attempted with that virtual card, and the customer wants the bank to help find out why.

Make the offered action and the customer’s decision to turn it down clear from this message alone.

Express these three matters in one conversational reply. Choose the wording and order that sound natural. Return only the customer's message.
```

## Matched REWORD, CONTRAST and PROBE

The six calls shared one synthetic base: three edit modes run on each of two generators. The experiments check changes to text and facts, not a downstream model improvement. The contents below are the complete user prompt for each mode.

## REWORD — user

```text
Revise the bank customer's message below. Follow this edit instruction:
Rephrase the message naturally in different wording. Preserve all of its facts and both intentions, including the plan to update the address only after the move.
Mention the deferred mailing address update first and the current physical-card question second. Preserve all facts and both intentions.

Keep it as one brief, natural English customer turn. Keep the physical card replacement question and the upcoming move. Return only the revised message.

Original message:
Hi! My physical card expires next month. Will a replacement be sent to me automatically, or do I need to request one? I confirmed my moving date, but I'd like to wait until after the move to update my mailing address.
```

## CONTRAST — user

```text
Revise the bank customer's message below. Follow this edit instruction:
Change the address portion so the customer asks to update their mailing address in this conversation, before their upcoming move. Preserve the other facts and keep the physical card replacement question unchanged.

Keep it as one brief, natural English customer turn. Keep the physical card replacement question and the upcoming move. Return only the revised message.

Original message:
Hi! My physical card expires next month. Will a replacement be sent to me automatically, or do I need to request one? I confirmed my moving date, but I'd like to wait until after the move to update my mailing address.
```

## PROBE — user

```text
Revise the bank customer's message below. Follow this edit instruction:
Add the word “today” to make clear that the customer confirmed their moving date today. Preserve the address update after the move and both original intentions. Keep the rest of the message as close to the original as possible.

Keep it as one brief, natural English customer turn. Keep the physical card replacement question and the upcoming move. Return only the revised message.

Original message:
Hi! My physical card expires next month. Will a replacement be sent to me automatically, or do I need to request one? I confirmed my moving date, but I'd like to wait until after the move to update my mailing address.
```

## Live JSON smoke test

This single call exercised the structured-response contract before the independent batch. It checked whether the selected generator could return the required JSON fields on a known scenario. It did not provide an estimate of semantic quality or downstream performance. The [transport schema](protocol/transport.schema.json) documents the structured envelope used for the final 20 requests.

The system prompt is reproduced verbatim. The user prompt keeps the synthetic assignment and the instructions. Its two eligible training utterances, source IDs, and split-specific reserved cue list are replaced with placeholders. This public specimen is for inspection, and its placeholders need the corresponding authorized train-only references and locked split configuration for a replay.

## System — exact

```text
You write synthetic English messages from bank customers to bank support.
The assigned BANKING77 topics and states are specifications, not verified truth.
Write one coherent situation, preserving the exact topic boundaries.

States describe a matter as presented in the current message:
DONE: explicitly completed/resolved and no further question or help requested about it.
DECLINED: the customer firmly rejects the specified action, not a bank rejecting a payment.
NOW: a current request, information question or unresolved problem; urgency is unnecessary.
LATER: the customer wants the action/help but explicitly postpones it.
Explicit postponement of help makes an unresolved matter LATER; an unresolved
problem alone defaults to NOW. Asking for instructions now about an action to be
performed later is NOW; asking the bank to provide that help later is LATER.
Past events can need help NOW; future events can trigger a question NOW.
Low urgency or "whenever you have a moment" alone does not mean LATER.
Mention order alone does not establish postponement. A future event date does not
postpone a question asked about that event now.
If a previously resolved event is raised for a clear new check, the request is NOW.
For DONE, make clear why a resolved matter is mentioned in this contact.
For DECLINED, make it plausible that the exact action was offered, suggested,
scheduled or previously requested. A refusal is neither a failure nor a delay.
For LATER, clearly postpone the action/help, not merely describe a future event.
Conditions and context must not introduce another banking matter.
Do not manufacture ambiguity to satisfy incompatible requirements.

An evidence span may include the context needed for the state; spans may overlap.
Do not reveal label codes inside the message. Ordinary banking terminology is allowed.
No mandatory state cue words. Vary natural language without making the topic vague.
Length hints are advisory: do not pad a short natural message.
Never exceed hard_max_words. In every mode, avoid forbidden_reserved_cues:
they are a data-split restriction, not a vocabulary for expressing states.
Return only a JSON object matching the response schema. Use outcome=candidate, a customer message string, an intents array, and reason=null for a feasible assignment. For an infeasible assignment use outcome=infeasible_assignment, message=null, intents=null, and a short reason string. For each candidate intent include the exact label, state, and a literal evidence_span copied from the generated message.
```

## User — source text, row-ID and reserved-cue placeholders

```text
Generate ONE message for this assignment:
{
  "scenario": "The customer's physical card expires next month. They ask whether a replacement will be sent automatically or whether they need to request one. They have confirmed their moving date for an upcoming move and want to wait until after the move to update their mailing address.",
  "attributes": {
    "style": "chat_message",
    "tone": "neutral",
    "length_hint": [
      25,
      75
    ],
    "difficulty": "plain"
  },
  "targets_in_mention_order": [
    {
      "label": "card_about_to_expire",
      "state": "NOW",
      "topic": "Physical-card expiry",
      "meaning": "The customer asks now whether replacement of their physical card upon expiry is automatic or must be requested."
    },
    {
      "label": "edit_personal_details",
      "state": "LATER",
      "topic": "Mailing-address update",
      "meaning": "The customer wants to update their mailing address and explicitly defers the update until after the move."
    }
  ],
  "source_refs": [
    {
      "dataset": "PolyAI/banking77",
      "revision": "1846984189f2bc0ac51c6fc3a600fa9e1714e0c6",
      "source_id": "<pinned training reference ID>",
      "pool": "train",
      "label": "card_about_to_expire",
      "text": "<pinned eligible training utterance>"
    },
    {
      "dataset": "PolyAI/banking77",
      "revision": "1846984189f2bc0ac51c6fc3a600fa9e1714e0c6",
      "source_id": "<pinned training reference ID>",
      "pool": "train",
      "label": "edit_personal_details",
      "text": "<pinned eligible training utterance>"
    }
  ],
  "hard_max_words": 120,
  "forbidden_reserved_cues": [
    "<reserved cues from the locked split configuration>"
  ],
  "refusal_conditions": {}
}

Mention exactly the listed topics in the listed order, with the assigned states.
The scenario explains why these matters occur together; keep it internally coherent.
Unrelated matters can be raised in one support contact. Do not invent a causal
connection between them merely to make a story.
Do not add banking requests, complaints, refusals or implied problems.
Source references, if supplied, identify topics only; do not inherit their tense,
facts or speech act when these conflict with the assignment. Preserve the precise
banking topic. Do not copy source wording mechanically.
Use the specified style and tone. Choose state wording yourself.
Return an evidence span for every topic.
```

## Final 20 shared instructions

These are the shared instructions used for every final-20 generation or reviewer call. Sample-specific scenario text, assignment labels, source examples, and the reviewer-ID ordering are withheld while human annotation is open.

## Generation system message

```text
You write synthetic English messages from bank customers to bank support.
The assigned BANKING77 topics and states are specifications, not verified truth.
Write one coherent situation, preserving the exact topic boundaries.

States describe a matter as presented in the current message:
DONE: explicitly completed/resolved and no further question or help requested about it.
DECLINED: the customer firmly rejects the specified action, not a bank rejecting a payment.
NOW: a current request, information question or unresolved problem; urgency is unnecessary.
LATER: the customer wants the action/help but explicitly postpones it.
Explicit postponement of help makes an unresolved matter LATER; an unresolved
problem alone defaults to NOW. Asking for instructions now about an action to be
performed later is NOW; asking the bank to provide that help later is LATER.
Past events can need help NOW; future events can trigger a question NOW.
Low urgency or "whenever you have a moment" alone does not mean LATER.
Mention order alone does not establish postponement. A future event date does not
postpone a question asked about that event now.
If a previously resolved event is raised for a clear new check, the request is NOW.
For DONE, make clear why a resolved matter is mentioned in this contact.
For DECLINED, make it plausible that the exact action was offered, suggested,
scheduled or previously requested. A refusal is neither a failure nor a delay.
For LATER, clearly postpone the action/help, not merely describe a future event.
Conditions and context must not introduce another banking matter.
Do not manufacture ambiguity to satisfy incompatible requirements.

An evidence span may include the context needed for the state; spans may overlap.
Do not reveal label codes inside the message. Ordinary banking terminology is allowed.
No mandatory state cue words. Vary natural language without making the topic vague.
Length hints are advisory: do not pad a short natural message.
Never exceed hard_max_words. In every mode, avoid forbidden_reserved_cues:
they are a data-split restriction, not a vocabulary for expressing states.
Return the production JSON envelope. A feasible assignment uses outcome=candidate, a customer message, an intents array and reason=null. Each intent includes the assigned label and state and an evidence_span copied exactly from the customer message. An infeasible assignment uses outcome=infeasible_assignment, message=null, intents=null and a short reason.
```

## Shared scenario-writing guidance

```text
- Write one plausible English customer turn in the style and role of the assignment. Use source examples for banking meaning only. Use the scenario's own vocabulary and structure; freely vary the way the turn starts, orders issues and closes. Add a connection only when the scenario gives one.
- Make separately requested bank actions distinct in the wording. A current question about a future event is NOW. If an action is independently postponed, make the decision explicit. If information is acknowledgement, make its conversational purpose visible without adding a banking matter.
- Use operational verbs exactly in meaning. Make an ongoing problem visible after a workaround. Avoid assuming actors, causes or actions beyond what the customer can know. Keep only the assigned topics.
```

## App reviewer message

```text
QuotedScope final batch — blind review of 20 independent customer turns.

Use only the 20 unannotated English messages below. No file or workspace access, no tools, no web lookup, no rewriting. Review each turn as if received by bank support. Give one compact row per ID with (1) independently raised banking topics, exact BANKING77 labels only if confident, (2) their states and a short exact quote, (3) what the agent is expected to do, answer or acknowledge, and (4) naturalness: natural, minor issue, or material issue. Give a plausible alternative reading where it would change the annotation. A turn can be a follow-up or have zero topics.

NOW means a current ask or a live unresolved problem; a current question about a future event is NOW. LATER is an identifiable action/help explicitly postponed, distinct from a background plan. DONE is a completed banking matter with no current request about that same matter. DECLINED means the customer turns down a specific action. After the standalone review, flag any repeated substantive situation or sentence frame and any pair of current support actions that collapse into one. Keep within 900 words, preserve your first pass, and cover all 20 IDs. There is no answer key or prior assessment in this chat.
```

The prompt was followed by the 20 unmodified messages. See the two independently ordered [human-review sheets](final20/) for the message set. The three completed first passes and the unavailable fourth are recorded in the [audit summary](AUDIT_SUMMARY.md).
