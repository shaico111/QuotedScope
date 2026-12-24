# 11 · External AI review of commit `83e9c96`, and what we did with it

**Liza: fill in [your review form](10_review_for_liza.md) before reading this file.**

Shai had ChatGPT review the branch and propose edits to the guide. It is an AI review, not a human one, and it says so itself. We
checked every technical claim against the code before acting on it.

## Bugs it reported: all four are real

| Claim | Our check | Fix |
| --- | --- | --- |
| A refusal that nobody stated can be accepted, with an invented quote and no naturalness mark | reproduced | a reading must have known values, quotes that are in the message, and a separate quote for a refusal; otherwise it is retried once and then rejected. Only an explicit "pass" is accepted |
| A quote with "..." can drop "never" or change the order | reproduced | parts must be in order, and the omitted words may not contain a negation |
| "230 families" gives only 207, because messages without a matter are counted | reproduced | only messages with a matter are counted. Run2 stays at 207, which is what our cost and size estimate assumed |
| After a prompt change the cache can return old text | true by design; we avoided it with new run names | the cache key now includes the prompt, model and settings |

**Effect so far:** none found. In the 179 matters that the reader returned in the trials, every quote was in the message and no naturalness
mark was missing. The fixes close a possible failure; they do not correct existing data. They are covered by offline tests and have
since run with the real models in a small trial ([file 09](09_generation_trial.md)).

It also found that an emoji was reported as non-English text. Fixed. A message in Spanish still passes this check; the reader and the
reading by hand would catch it.

## Suggestions

| Suggestion | Decision |
| --- | --- |
| Require the problem itself to be readable from the text, without a fixed phrase | **Adopted** in the writer prompt |
| Allow a full rewrite when a message has one matter; keep people, amounts and dates | **Adopted** |
| Report usable messages out of accepted and out of planned | already in [file 09](09_generation_trial.md) |
| Test whether the state can be guessed from the intent, the number of matters, length or cue words alone | **Adopted** in the EDA. Our rules never let `FULFILLED` or `REFUSED_CLOSED` stand alone, so the number of matters does give a hint |
| Compare four prompt variants, rated blind | **Not adopted.** Too much time and cost for this project. One new trial with all fixes, read in full, is enough |
| Allow "limit today, close the account next month" | **Not adopted.** It is possible but rare; leaving it out costs nothing |
| `CORRECTION` as an eighth state (separate suggestion: the bank acted without being asked) | **Not adopted.** Its three values are the same as `REVERSAL`. An example was added to the guide |

## Clarifications to the frozen guide

**Approved on 24 December (Shai reports for both) and applied** to the guide, the specification and the reader's rules. None of them
should change a label that follows the guide as we meant it.

| # | Rule | Problem | Clarification |
| --- | --- | --- | --- |
| G-a | 10 | read literally, "You haven't changed my PIN **yet**, please do it" would be `not_want` | The rule applies only when the phrase limits the customer's own wish. "Not changed yet" describes the state of the request: want / now / open |
| G-b | 6 | "done if the customer accepts the explanation" can clash with "a rejected claim is refused" | Ask what the customer wanted. An answer: done once it is given. A correction or money that the bank denied: refused, even if the customer accepts the reason |
| G-c | 11 | the guide marks two events as `unclear`, but the reader is told to merge them | One request that changes is one entry. Two different events, such as two transfers, are two entries, and the message is rejected |
| G-d | 2 | no example of a bank that acted without being asked | "You cancelled my transfer and I never asked for that. Put it back." is `REVERSAL` |

Points already covered by the guide: matters the customer settled alone (rule 1), "impossible" without a refusal (rule 6), a request
repeated after a refusal (rule 6), questions about a future event (rule 9).

One suggestion we would not take: to reopen the rule 8 example "the transfer already went through, so no need to cancel it". "No need"
states that the action is not wanted, so `UNWANTED` stays.
