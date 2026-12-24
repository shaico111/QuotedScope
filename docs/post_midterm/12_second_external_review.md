# 12 · Second external AI review, and what we did with it

ChatGPT filled in the ideas of [the review form](10_review_for_liza.md) on commits `83e9c96` and `3f05d88`. **Liza approved the
review on 24 December** (reported by Shai). It is an approved AI review, not an independent human check, and must not be reported as
human agreement. We checked each claim before acting on it.

## Bugs and gaps

| Claim | Our check | Action |
| --- | --- | --- |
| An edit that changes nothing leaves the export with two different labels | true in the code; 0 cases in the trial families | an edit must differ from the original in at least one word |
| A real quote can be false evidence: "My receipt is valid" passed as a bank refusal | reproduced with a simulated reader; the live reader did not make this error | the refusal must contain words that refuse, and the reader must say that the bank itself refused |
| The text can leave the topic open: "the card payment I raised earlier", "my question about topping up" | right, and we had accepted it: 2 of the 32 messages of the last trial | the reader marks each topic as stated or guessed, and guessed is rejected. The writer must also state the question for the three information intents |
| The number of matters gives a hint about the state | right, known since [file 11](11_external_ai_review.md) | baseline in the EDA; report results by number of matters |

## Rule clarifications, applied to the guide and the reader

| # | Rule | Clarification |
| --- | --- | --- |
| G-e | 9 | An explicit "don't do it" wins over a promise to come back. "Don't change my PIN yet, I'll come back to this on Friday" is `UNWANTED` |
| G-f | 1 | The usual confirmation of a requested action is part of it. A separate document, or a missing confirmation chased on its own, is `other` |
| G-g | 2 | Only going back to the earlier value is `REVERSAL`. Fixing a mistake in the new value, or a further change, is `ACTIVE` |

G-e settles a real conflict: rules 9 and 10 gave different answers for that sentence. File 09 said that the reader simply followed
the guide; that was too confident.

Not adopted: rewriting the five old examples (they are a record and are not used as data), and a separate paraphrase test set (no
time or budget before the talk).

## Result of the new checks

[Notebook 12](../../notebooks/12_stricter_acceptance.ipynb), $0.22 in total.

| Check | Result |
| --- | --- |
| Eight short messages that must fail or pass | 8 of 8 as expected |
| The 32 messages of the last trial | 30 pass; the two vague top-up messages now fail |
| Fresh batch of twelve assignments | 8 base messages accepted, 19 messages in all; 5 complete families of the 9 planned with a matter in the base |
| Nine short messages for the clarified rules | 8 of 9. "I've moved again" is counted as two matters, so such a message would be rejected, not mislabelled |

The assistant read the 19 accepted messages and would drop one: a customer who wants a transfer stopped but will "come back to having
it stopped later". The stricter checks reject more: 12 of 12 base messages were accepted in the last trial, 8 of 12 now. One small batch
does not show whether this is the checks or chance.

## Ten percent first

The full run is **not** approved. Notebook 02 now makes every tenth train assignment first: 31 assignments, 22 of them with a
rewording and an edit. Shai and Liza read them and decide. The rest starts only when both names are entered as approval. If the
prompts stay the same, the full run reuses these messages at no extra cost.

**Budget:** $4.36 of $9.50 is spent. The full run ($3.3 to $3.5), the test ($1.55) and the LLM baseline ($0.30) need about all of the
remaining $5.14. After the ten percent we will know the real price, and may have to make the training set smaller.
**Update, same day:** Shai added $5. The cap is $15 and the code stops at $14.25, so the training set need not shrink.
