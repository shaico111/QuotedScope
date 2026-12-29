# 02 · Task, labels and research questions

This is the proposed specification. The rules are final since 24 December, after the pilot
([file 08](08_label_pilot.md)).

## Problem

**Use case.** A support router receives one customer message. Knowing the topics is not enough: some matters need action
now, some later, some are finished, and some are things the bank must *not* do. Acting on the wrong one reopens closed
cases, ignores a complaint, or cancels a transfer the customer wanted to keep.

**Input.** One English customer turn (chat, email or transcribed phone style).
**Output.** 0–3 intents from a fixed set of 12. For each: polarity, time, completion.
**Not covered.** Other languages, multi-turn dialogue, amounts and dates, more than one event of the same intent.

**Definition of intent (from the midterm feedback).** *An action or answer the customer wants, wanted, or explicitly does not want from the
bank.* An event alone is not an intent. An unresolved problem reported to support counts as a request to handle it, even
without a question.

## The 12 intents, worded as actions

Names stay as in BANKING77, so sources, code and earlier results remain usable. Annotators, prompts and slides use the
action wording.

| Type | BANKING77 name | Action the bank would take |
| --- | --- | --- |
| action | `activate_my_card` | activate the new card |
| action | `change_pin` | change the card PIN |
| action | `cancel_transfer` | cancel a transfer already sent |
| action | `request_refund` | refund a purchase or payment |
| action | `terminate_account` | close the account |
| action | `edit_personal_details` | change name, address or other details |
| problem | `declined_card_payment` | investigate or fix a declined card payment |
| problem | `transaction_charged_twice` | investigate or fix a double charge |
| problem | `wrong_amount_of_cash_received` | investigate or fix a wrong ATM payout |
| info | `exchange_rate` | answer a question about the exchange rate |
| info | `top_up_limits` | answer a question about top-up limits |
| info | `country_support` | answer a question about supported countries |

**Alternatives considered.**

| Option | Verdict |
| --- | --- |
| **Keep 12, reword as actions** | **Recommended.** Fits this definition and reuses all data |
| Keep only the 6 action intents | Cleanest reading of the definition, but loses half the data and the most common real complaints. Fallback if the lecturer rejects the rewording |
| New intent list (loans, card orders) | New sources, new detector, no time |
| All 77 | Rejected earlier because of label noise; nothing has changed |

## The three dimensions

| Dimension | Question for the annotator | −1 | 0 | +1 |
| --- | --- | --- | --- | --- |
| **Polarity (P)** | Does the customer want the named action? | does not want it, or wants it undone | not raised | wants it, or wanted it |
| **Time (T)** | When does the customer want the bank to act? | in the past; nothing is wanted any more | now | later, or after a condition |
| **Completion (C)** | What has happened to the named action? | the bank explicitly refused | not done, or no answer yet | done |

If P = 0, T and C are not defined. They are not zero; they are left out of training and scoring.

## Seven allowed states

With P = ±1 there are 18 combinations. Seven are allowed:

| State | (P, T, C) | Meaning | Example | Bank's next step | Old state |
| --- | --- | --- | --- | --- | --- |
| `ACTIVE` | (+1, 0, 0) | wanted now, open | "How do I activate my card?" | act now | `NOW` |
| `DEFERRED` | (+1, +1, 0) | wanted later | "Once my new card arrives, I'll need the PIN changed" | schedule | `LATER` |
| `FULFILLED` | (+1, −1, +1) | was wanted, done | "The duplicate charge was refunded, thanks" | none | `DONE` |
| `CONTESTED` | (+1, 0, −1) | refused, still wanted | "You rejected my refund and I don't accept that" | act now, escalate | *new* |
| `REFUSED_CLOSED` | (+1, −1, −1) | refused, dropped | "You said the transfer can't be cancelled. Fine, leave it" | none | *new* |
| `UNWANTED` | (−1, 0, 0) | must not be done | "Please don't change the PIN" | respect it | `DECLINED` |
| `REVERSAL` | (−1, 0, +1) | done, wants it undone | "You closed my account, but I need it open again" | act now, undo | *new* |

**Allowed per type** (66 intent–state cells in total):

| Type | States |
| --- | --- |
| action (6) | all seven |
| problem (3) | `ACTIVE`, `DEFERRED`, `FULFILLED`, `CONTESTED`, `REFUSED_CLOSED` |
| info (3) | `ACTIVE`, `DEFERRED`, `FULFILLED` |

**Why not the other combinations.** Most are contradictions, for example (+1, +1, +1), wanted later and already done. A few
are possible but rare or ambiguous, such as (+1, +1, −1), refused and will try again later, and (−1, +1, 0), don't do it
yet. The feedback on the proposal told us to avoid exotic cases ([F4](../changes_since_proposal.md)). In the pilot, annotators enter such combinations as they
are and we count them. If one exceeds 5% of the pilot
mentions, we reconsider.

**Derived output.** The "next step" column is a fixed lookup, not a fourth model output. The [scoring code](../../scripts/qs/score_v2.py) maps ACTIVE to act, DEFERRED to schedule,
CONTESTED to review again, UNWANTED to do not do and REVERSAL to undo. FULFILLED and REFUSED_CLOSED have no pending step.

## Annotation rules, in order

1. **Is it raised?** The customer wants, wanted or refuses the action, or reports an open problem. A passing mention is not
   an intent.
   A matter presented as settled counts, even if the customer settled it alone.
2. **Which intent?** If undoing one thing is a *different* intent on the list, use that intent only. "Stop the transfer I
   sent" is `cancel_transfer` `ACTIVE`. Going back on a change already made under the *same* intent is its `REVERSAL`,
   also when the bank made the change without being asked.
3. **Current wish wins.** "I wanted to close my account but changed my mind" → `terminate_account` `UNWANTED`.
   After a refusal, accepting it or no longer needing the action is `REFUSED_CLOSED`, not `UNWANTED`.
4. **Polarity and time describe the customer's current wish; completion describes the named action.** This makes the
   lecturer's loan example consistent.
5. **A past date is not past time.** "I asked last week and still have nothing" → `ACTIVE`.
6. **Completion −1 needs a stated refusal** by the bank or its system. Silence, delay or an app error is 0. Asking again
   after a refusal keeps −1 until the bank changes its answer. "We can't" from the bank is a refusal. A finished investigation
   that rejects the claim is −1, not +1: judge the result, not the process.
   If the customer only wanted an answer and got it, it is +1.
7. **A declined payment is an event, not completion −1.** "My card payment was declined, why?" → `ACTIVE`. It becomes
   `CONTESTED` only if the bank refused to deal with the problem.
8. **Not needed and never done is `UNWANTED`, not `FULFILLED`.** "The transfer already went through, so no need to cancel
   it" → `cancel_transfer` `UNWANTED`. This was our main source of disagreement in December (status κ = 0.73).
9. **Deferral needs a stated later time, step or condition.** "I'll deal with it later" counts. A present-tense request with "once X happens" is `DEFERRED`.
   A question asked now about a future event is `ACTIVE`.
10. **"At the moment", "for now", "not yet"** without a requested later time, step or condition is `UNWANTED`: not wanted now. Only when the
    phrase limits the customer's wish: "you haven't changed it yet, please do" is `ACTIVE`.
11. **One state per intent per message.** A corrected request counts once, with the final wish. Two events of the same
    intent → reject the message.

Rules 5, 9, 10 and 11 carry over from annotation guide v1.

## Test cases for the definitions

| Message | Label | Point |
| --- | --- | --- |
| "I just got my new card. What do I need to do to get it working? Please don't change the PIN." | `activate_my_card` `ACTIVE`; `change_pin` `UNWANTED` | The lecturer's example. Receiving a card is not one of our 12 intents |
| "I took the loan and now want to cancel it" | outside our 12; pattern = `REVERSAL` | example from the midterm feedback |
| "I changed my address last week but it was a mistake, put the old one back" | `edit_personal_details` `REVERSAL` | not a fresh `ACTIVE` edit |
| "Support told me the double charge is correct. It isn't." | `transaction_charged_twice` `CONTESTED` | refusal of a problem intent |
| "I asked for a refund two weeks ago. Nobody answered." | `request_refund` `ACTIVE` | silence is not refusal |
| "Your agent wouldn't close my account without ID, so I'll come back with it next month" | outside the seven states | (+1, +1, −1), excluded |
| "My payment was declined yesterday but it works now" | `declined_card_payment` `FULFILLED` | the event word "declined" has no effect on C |

## Migrating the existing labels

| Old | New | Manual check |
| --- | --- | --- |
| `NOW` | `ACTIVE` | does the text state a refusal or a reversal? |
| `LATER` | `DEFERRED` | none expected |
| `DONE` | `FULFILLED` | "no need to…" cases may be `UNWANTED` (rule 8) |
| `DECLINED` | `UNWANTED` | is it something already done? then `REVERSAL` |

A keyword search over all 454 training messages found no stated bank refusal of a request. All seven hits were the
declined payment event itself. The search is a screen, not proof; the check reads the text.

## Research questions

**RQ1 · Architecture.** On the same data and labels, does one joint model recover (intent, polarity, time, completion)
better than the two-stage pipeline?
*Two-sided.* The case for: shared information and no error propagation. The case against: little data and one encoder doing
two jobs.

**RQ2 · Training data.** With equal amounts of data, does counterfactual training (CF: change one state) beat rewording (S:
keep all states) on contrast pairs?
*Directional:* CF − S > 0, unchanged from the midterm. No preset effect size.

**Supporting questions**, reported as secondary: does learning time and completion improve detection? Classes or
continuous numbers from −1 to +1 (E5)?
How do fine-tuned small models compare with prompted LLMs? Which states and intents are hardest?

**Contribution as we would state it.** A dataset and label scheme that separates, for each intent in a message, what the
customer wants, when, and what the bank has done; and a controlled comparison of joint against staged models, and of
counterfactual against reworded training data. Detection, joint aspect models, contrast sets and counterfactual
augmentation all exist already, and we cite them ([references](../references.md)). We did not run a systematic literature search, so we do not claim to be the first.
