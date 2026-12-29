# 11 · Clarified label rules and stricter acceptance checks

24 December 2026. Before the full generation run, ChatGPT reviewed the code and the guide twice. We checked each claim against the code and decided what to change.
These were reviews by an AI, not by independent people.

## Clarifications to the guide

G-a to G-d do not change a label that follows the guide as we meant it. G-e settles a real conflict: rules 9 and 10 gave different answers for that sentence.

| # | Rule | Clarification |
| --- | --- | --- |
| G-a | 10 | "You haven't changed my PIN **yet**, please do it" describes the state of the request: want / now / open. The rule on "not yet" applies only when the phrase limits the customer's own wish |
| G-b | 6 | Ask what the customer wanted. An answer: done once it is given. A correction or money that the bank denied: refused, even if the customer accepts the reason |
| G-c | 11 | One request that changes is one entry. Two different events, such as two transfers, are two entries, and the message is rejected |
| G-d | 2 | "You cancelled my transfer and I never asked for that. Put it back." is `REVERSAL` |
| G-e | 9 | An explicit "don't do it" wins over a promise to come back. "Don't change my PIN yet, I'll come back to this on Friday" is `UNWANTED` |
| G-f | 1 | The usual confirmation of a requested action is part of it. A separate document, or a missing confirmation chased on its own, is `other` |
| G-g | 2 | Only going back to the earlier value is `REVERSAL`. Fixing a mistake in the new value, or a further change, is `ACTIVE` |

## Faults found and fixed

| Claim | Our check | Fix |
| --- | --- | --- |
| A refusal that nobody stated can be accepted, with an invented quote and no naturalness mark | reproduced | a reading must have known values, quotes that are in the message, and a separate quote for a refusal; otherwise it is retried once and then rejected. Only an explicit "pass" is accepted |
| A quote with "..." can drop "never" or change the order | reproduced | parts must be in order, and the omitted words may not contain a negation |
| "230 families" gives only 207, because messages without a matter are counted | reproduced | only messages with a matter are counted. Run2 stays at 207, which is what our cost and size estimate assumed |
| After a prompt change the cache can return old text | true by design; we avoided it with new run names | the cache key now includes the prompt, model and settings |

| Claim | Our check | Action |
| --- | --- | --- |
| An edit that changes nothing leaves the export with two different labels | true in the code; 0 cases in the trial families | an edit must differ from the original in at least one word |
| A real quote can be false evidence: "My receipt is valid" passed as a bank refusal | reproduced with a simulated reader; the live reader did not make this error | the refusal must contain words that refuse, and the reader must say that the bank itself refused |
| The text can leave the topic open: "the card payment I raised earlier", "my question about topping up" | right, and we had accepted it: 2 of the 32 messages of the last trial | the reader marks each topic as stated or guessed, and guessed is rejected. The writer must also state the question for the three information intents |
| The number of matters gives a hint about the state | right, known since the first review: our rules never let `FULFILLED` or `REFUSED_CLOSED` stand alone | baseline in the EDA; report results by number of matters |

The first four faults were not found in the 179 matters of the trials. Two of the 32 messages of the last trial had an open topic, and the new check rejects them.

## Suggestions we did not take

| Suggestion | Reason |
| --- | --- |
| Compare four prompt variants, rated blind | too much time and cost for this project |
| Allow "limit today, close the account next month" | possible but rare |
| `CORRECTION` as an eighth state | its three values are the same as `REVERSAL` |
| A separate test set of paraphrases | no time or budget |

## Result of the stricter checks

[Notebook 12](../../notebooks/checks/12_stricter_acceptance.ipynb), $0.22 in total.

| Check | Result |
| --- | --- |
| Eight short messages that must fail or pass | 8 of 8 as expected |
| The 32 messages of the last trial | 30 pass; the two vague top-up messages now fail |
| Fresh batch of twelve assignments | 8 base messages accepted, 19 messages in all; 5 complete families of the 9 planned with a matter in the base |
| Nine short messages for the clarified rules | 8 of 9. "I've moved again" is counted as two matters, so such a message would be rejected, not mislabelled |

12 of 12 base messages were accepted in the trial before the change, 8 of 12 after it. One small batch does not show whether this is the checks or chance.
