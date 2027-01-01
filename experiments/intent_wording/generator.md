# QuotedScope | Generation changes for a new experiment

Use a new run directory and a new data manifest. Keep run2, test1 and outside1 fixed. This design retains the 12 topics, v2 state definitions, validation of evidence and an independent reading pass. It changes what the writer sees and what the acceptance step measures.

## 1. Plan the situation

Store a private key with the intended topic and state, secondary topics, the source family, and the experiment arm. In scripts/qs/pipeline_v2.py, build a separate view of the assignment before calling the writer. Replace the label-bearing output of _matters and the literal WAYS prompts in that view. Preserve the underlying facts required by FACTS. The current generator already requests indirect language in some cases. The relevant change is to vary the facts and wording shown to the writer.

Prepare a message card with the reason to write today, the event, what the customer wants from the bank, what has happened so far, the trigger for an answer, and any unrelated detail. A future condition needs a plausible way for the bank to learn that it happened. If a reply is needed before travel, the trip can be conditional while the request is current.

Example of one writer input

```json
{
  "reason_to_write": "A school trip has to be paid for this afternoon.",
  "facts": "The parent put 300 into the child's prepaid balance on Monday. Another 180 would cover the coach.",
  "desired_outcome": "Before moving any money the parent needs to know whether adding that much again this week is allowed.",
  "other_context": "The school sent the same reminder twice.",
  "voice": "Short phone message, one or two sentences."
}
```

Keep the answer key separate. For this example the only scored intent is top_up_limits, ACTIVE. The reminder is background.

## 2. Writer prompt

> Write a single message in English from this person to the bank. Use the facts on the card as private context. Include enough information for another person to understand the customer's current wishes from the message alone. Let an event, a short follow-up, a pronoun or a consequence carry part of the meaning when that is natural. Preserve who did what and whether an action or an answer is wanted now, later or no longer. You can mention a prior event without asking the bank to act on it. Do not add requests or copy the card as a checklist. If there is no credible reason to send this message, return infeasible with a reason. Otherwise return the message alone.

Use independent calls for two wordings. In one arm supply the usual term in the card. In the matched arm describe the same practical decision with amounts, actions or a specific place. Reserve some cases for a familiar term that is merely part of the background. Record the actual wording after generation, including when the writer independently chose the familiar term. Count every attempt in its assigned arm.

## 3. Reader prompt

> Read only this customer message and the frozen v2 guide. Identify each matter actually raised. For each in-scope matter give its label, polarity, time, completion and the smallest exact text spans that justify the topic and the state. Identify the event or request that each time expression, negation and refusal modifies. If the evidence is split, give separate exact spans. Report background details, extra requests outside the twelve and unresolved ambiguity separately. Do not infer missing facts from what the questionnaire might have intended. Distinguish a declined card transaction from a bank refusing to investigate. A question asked today about using a card next week is a current question. Return uncertain judgments explicitly.

Validate each span against the original string. Track separate spans for the matter, the bank response and the final wish when needed. Retain the previous checks for explicit bank refusal. If writer and reader disagree, keep the original and the reason. A reviewer can mark a coherent alternative meaning, missing information or a generation error. Report acceptance and repair rates by wording, state and number of matters. Test label-specific regular expressions on indirect messages before using them to reject a sample.

Allow an explicitly planned out-of-scope request in compare(). Keep it as metadata and exclude it from the twelve outputs. Add difficult zero-in-scope banking messages. Preserve the original zero examples as controls. Allow a standalone confirmation or acceptance of a refusal in a separate branch of has_reason() when an acknowledgement, correction or end to follow-up explains why the person writes. The reader must still find evidence that the matter is settled.

## 4. Paired checks

- Same intent and state, independent wording. The answer should stay the same.
- A familiar term refers to background, then to a genuine request. The correct set of topics changes.
- The wording is almost unchanged but the condition governs a different event. A future trip and a future answer have different timing.
- Present both bank decisions before either customer reaction. Swap the reaction targets while holding word counts fixed. This is a two-topic diagnostic. Keep it separate from the original one-state CF score.
- For originals in Hebrew or Russian, review whether negation, order, reference and phrasing survived translation. Test natural English and literal renderings separately within the same group. Keep an untouched original.

## 5. Evaluation

First compare two new synthetic arms matched on scenario, label counts, topic count, training steps, seed and threshold-selection rule. Change only the writer's view of the situation. Then test added background examples and crossed roles separately. A useful additional comparison matches the topic and state counts of the human training portion while using entirely new synthetic situations. Use only training-side material to design these cards.

Assign connected groups of writer, shared prompt, translations, revisions and descendants to a single split. For new questions and new writers, screen for reused prompt groups across kit numbers. Use a separate human-labelled development set for thresholds, then freeze everything. Two people should label fresh messages independently without the situation descriptions. Save agreement before discussion and document unresolved messages.

Report intent precision and recall by topic with and without the cue, state accuracy given true topics, tuple micro-F1, exact-message accuracy, false ACTIVE, extra topics on background, and both-halves-correct per pair family. Break out original English and each translation direction. Use writer-level or connected-group uncertainty where sample size permits. A gain in recall accompanied by many more false positives needs a separate decision about operating thresholds.
