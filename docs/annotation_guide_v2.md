# Annotation guide v2

**Status: frozen on 24 December 2026**, approved by Shai and Liza after the [labelling pilot](post_midterm/08_label_pilot.md).
Clarified the same day in rules 2, 6, 10 and 11 ([G-a to G-d](post_midterm/11_external_ai_review.md))
and in rules 1, 2 and 9 ([G-e to G-g](post_midterm/12_second_external_review.md)). On 25 December rule 2 got one more
sentence ([G-h](post_midterm/16_error_analysis.md)), before the test was generated; it changes no existing label.
Any later change needs an entry in the decision log and a check of the labels already made. Labels in run1 and the midterm results use
[guide v1](annotation_guide.md). The reasoning behind v2 is in
[02_task_and_labels.md](post_midterm/02_task_and_labels.md).

## What you do

Read one customer message at a time. Decide which of the 12 intents it raises, and answer three questions about each one.
Work alone, use only the text in front of you, and do not discuss items until both sheets are finished.

An **intent** is an action or answer the customer wants, wanted, or explicitly does not want from the bank. An event alone is
not an intent. An unresolved problem reported to the bank is one: the customer wants it handled.

## The 12 intents

| Type | Label | The action |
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

Anything else the customer wants from the bank is `other`. For `other`, fill the label and evidence only.

## Three questions per intent

| Column | Question | Values |
| --- | --- | --- |
| `polarity` | Does the customer want this action? | `want` (+1): wants it, or wanted it · `not_want` (−1): does not want it, or wants it undone |
| `time` | When does the customer want the bank to act? | `past` (−1): nothing is wanted any more · `now` (0) · `later` (+1): later, or after a condition |
| `completion` | What has happened to this action so far? | `refused` (−1): the bank said no · `open` (0): not done, or no answer yet · `done` (+1) |

Polarity 0 means "not raised". You never enter it: an intent that is not raised gets no row.

## The combinations we expect

| Polarity | Time | Completion | State | Example |
| --- | --- | --- | --- | --- |
| want | now | open | `ACTIVE` | "What's your rate for Swiss francs?" |
| want | later | open | `DEFERRED` | "Close the account once my rent has gone out." |
| want | past | done | `FULFILLED` | "The new address is showing now, thanks." |
| want | now | refused | `CONTESTED` | "You said no to refunding the tickets. Please reconsider." |
| want | past | refused | `REFUSED_CLOSED` | "You wouldn't refund the tickets. Never mind, I've moved on." |
| not_want | now | open | `UNWANTED` | "Leave my PIN alone, I like it." |
| not_want | now | done | `REVERSAL` | "You've updated my address, but I'm not moving. Change it back." |

`CONTESTED` and `REFUSED_CLOSED` do not apply to info intents. `UNWANTED` and `REVERSAL` apply only to action intents.

**If your honest answers give another combination, enter them anyway** and add a note. Do not change an answer to make it fit.
We want to know which combinations we missed. Use `unclear` only when you cannot decide between two values.

## Rules, in order

1. **Is it raised?** A banking word mentioned in passing, or as background to another request, is not an intent.
   *"I used my card in Oslo and it was lovely"* → no intent.
   A matter the customer presents as settled does count, even if they settled it themselves: *"I checked that the card works in
   Peru, so that's sorted"* → `country_support`, want / past / done. Without *"that's sorted"* or similar, it is only background.
   Asking for the usual confirmation of a requested action (*"close my account and send me confirmation"*) is part of that
   action. A separate document, or a confirmation that never came and is chased on its own, is a matter of its own (`other`).
2. **Which intent?** If undoing one thing is a *different* intent on the list, use that intent. *"Stop the payment I sent to
   Dan"* is `cancel_transfer`, want / now / open. If the customer wants to go back on a change that was already made under the
   *same* intent, it is a `REVERSAL` of that intent, not a new request: a changed name, address or PIN put back as it was.
   It does not matter who made the change. *"You cancelled my transfer and I never asked for that. Put it back"* is also a
   `REVERSAL` of `cancel_transfer`.
   Only going back to the earlier value is a `REVERSAL`. Correcting a mistake in the new value (*"you misspelt my new street,
   please fix it"*) or asking for yet another value after a new event is a current request: want / now / open.
   Getting the money back for a double charge or a wrong cash payout is part of that problem, not a separate `request_refund`:
   *"You refused to refund the duplicate charge"* is only `transaction_charged_twice`. `request_refund` is a second matter only
   when it is about another purchase or payment.
3. **The current wish wins.** *"I was going to close the account but I'm staying"* → `terminate_account`, not_want / now / open.
   **After a refusal it is different:** a customer who accepts the refusal, gives up, or no longer needs the action is want /
   past / refused. They did want it, and nothing is asked of the bank now.
4. **Polarity and time describe what the customer wants now. Completion describes what has happened to the named action.**
   In *"You've updated my address, but change it back"* the customer does not want the change (not_want), wants the bank to act
   now, and the change itself was done.
5. **A past date is not past time.** *"I asked on Monday and I'm still waiting"* → now.
6. **`refused` needs a stated refusal by the bank.** Silence, delay or a technical error is `open`. If the bank
   refused and the customer asks again, even for a new reason, it is still `refused` until the bank changes its answer.
   **"Can't" counts as "won't":** if the bank told the customer that the action is impossible, that is `refused`. If it became
   impossible and the message does not say that the bank told them (*"I missed the deadline, so there's nothing to do"*), no state
   fits: enter want / past / open and add a note. Such messages are not generated and are removed from the test with a reason.
   **Judge the result, not the process:** if the bank investigated and rejected the claim, the completion is `refused`, although
   the investigation is finished. Ask what the customer wanted. If it was an answer, it is `done` once the answer is given. If it
   was money or a correction and the bank denied it, it is `refused`, even if the customer accepts the reason.
   A case closed with no stated result is `open`.
7. **"Declined" in `declined_card_payment` is the event, not a refusal.** *"My card was declined at the till, why?"* → want /
   now / open. It is `refused` only if the bank refused to deal with the problem.
8. **Not needed and never done** → not_want / now / open. It is not `done`.
9. **`later` needs a stated later time, step or condition.** *"I'll deal with that later"* and *"I'll come back to it"* count,
   even if the customer plans to take the next step. A question asked now about a future event is `now`.
   **An explicit "don't do it" wins over a promise to come back.** *"Please don't change my PIN yet. I'll come back to this on
   Friday"* → not_want / now / open: the customer promises to write again but does not ask for the change. *"Don't change it yet,
   do it on Friday"* is `later`.
10. **"At the moment", "for now", "not yet"**, when they limit the customer's own wish → not_want / now / open: the customer does
    not want it now. *"I don't need to change my PIN at the moment"*, *"Don't activate the card yet, I'm not ready"*. It is `later` only if the customer asks for the action
    at a later time, step or condition: *"Don't activate it yet, do it on Sunday when I'm back"*.
    The words alone decide nothing: *"You haven't changed my PIN yet, please do it"* describes the bank's progress and is want /
    now / open.
11. **One row per intent.** A request that the customer changes or corrects is one row, with the final wish. Two different
    events, such as two transfers, do not fit in one row: set `n_intents` to `unclear` and add a note.

## Filling the sheet

| Column | What to enter |
| --- | --- |
| `n_intents` | 0–3, or `unclear`. Count `other` as an intent |
| `i1_…`, `i2_…`, `i3_…` | one intent each, in order of appearance. Leave unused columns empty |
| `iN_evidence` | copy the shortest words that show the label and its state |
| `naturalness` | `ok` or `not ok`: could a real customer have written this? |
| `minutes` | real minutes for this row; decimals are fine. We plan the remaining work from this |
| `notes` | anything that made you hesitate, and the rule number if one was unhelpful |

The first 20 messages are the core of the pilot: they cover every state and the hardest rules. You may both stop there; the
other 20 make the result firmer. Scoring uses the messages that both of you filled.

Before you call the sheet finished, check its format. This does not read the key:

```powershell
.venv\Scripts\python.exe -m scripts.qs.pilot check data/pipeline/label_pilot/review/label_pilot_<you>.xlsx
```

When both sheets are finished, score them:

```powershell
.venv\Scripts\python.exe -m scripts.qs.pilot score
```

Then discuss every disagreement and decide whether the message is unclear or a rule is. A rule problem changes this guide; a
message problem does not.
