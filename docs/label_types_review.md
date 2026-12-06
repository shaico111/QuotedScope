# How to confirm `configs/label_types.yaml` (for Liza and Shai)

Time needed: about 20 minutes. You only edit one word per line.

## What the file controls

The generator gives every request in a message one of four states: DONE, DECLINED, NOW or LATER. Not every state makes
sense for every BANKING77 label. **DECLINED** means *the customer refuses an action*, and that only makes sense when the
label is an action the customer could ask for:

| Type | The customer... | Allowed states | Example |
| --- | --- | --- | --- |
| `action` | asks the bank (or themselves) to **do** something | DONE, DECLINED, NOW, LATER | `change_pin`: "I've decided not to change my PIN after all." (DECLINED works) |
| `problem` | reports something that **went wrong** | DONE, NOW, LATER | `transaction_charged_twice`: "I don't want to be charged twice" is not a refusal of an action, so no DECLINED |
| `info` | asks for **information** | DONE, NOW, LATER | `exchange_rate`: DONE = "I already found the rate, thanks" |

The type decides which states the generator may draw for that label. A wrong type produces incoherent messages that
you would then have to reject during review.

## The one question to ask for each label

> **Could a real customer naturally say "I do NOT want you to do <this>"?**
> Yes → `action`. No, because it is something that went wrong → `problem`. No, because it is a question → `info`.

A second, quicker check for `info` labels: does "DONE = I already found out" sound natural? If it never would, write
that in a comment; we can then remove DONE for that type.

## What to do

1. Open `configs/label_types.yaml`.
2. Read each line under `labels:`. If you agree, leave it. If not, change the word after the colon
   (`action` / `problem` / `info`).
3. Lines marked `# check` are the ones I was unsure about. Decide each one, then replace the `# check: ...` comment with
   `# confirmed <your initials>: <one-line reason>`.
4. Add one line at the top: `# Reviewed by <initials>, <date>`.
5. Commit, or send the file back to Claude.

If you two disagree on a label, keep both opinions in the comment. We decide together, and the rule is
"when in doubt, not `action`" (that only removes DECLINED for that label; it never creates a wrong label).

## The borderline labels (`# check`) and the evidence so far

| Label | Draft | Why it is unsure |
| --- | --- | --- |
| `compromised_card` | action | In annotation round 1, the generator wrote "please don't freeze it yet" as DECLINED; **both** annotators read it as a request (want). Most customers *report* a compromised card, so `problem` may be better. |
| `lost_or_stolen_phone` | action | Usually a report ("my phone was stolen, block the app"). Same question as above. |
| `card_about_to_expire` | action | Usually "send me a new card"; refusing ("don't send a new one") is possible but rare. |
| `top_up_by_cash_or_cheque`, `topping_up_by_card` | action | BANKING77 examples are mostly questions ("can I top up by card?"), so `info` is possible. Refusing ("I'd rather not top up by card") worked in round 1: both annotators agreed. |
| `receiving_money` | action | "How do I receive money?" is a question. |

Also worth a look: `card_arrival` (problem) vs `card_delivery_estimate` (info). In round 1, both annotators chose
`card_arrival` where the generator meant `card_delivery_estimate`. That is a label-confusion issue for the annotation
guide, not a type issue, but it is the same kind of decision.

## Step 2 (2026-12-06): refusable actions — `configs/refusable_actions.yaml`

Liza's question: one label can carry questions, problem reports and requests. *Which* action does a refusal refer to?
Answer: each `action` label now names exactly one **refusable action**, pre-filled by Claude from the data.
- **Evidence:** request patterns mined from that label's BANKING77 train and dev-tuning utterances; the share in request form and the top verb phrases are shown under each line.
- **How the generator uses it:** a DECLINED request is written as "the customer firmly refuses exactly this action: <phrase>". So the refusal cannot drift to a different action.
- **"Not yet":** "not yet" about that action is LATER, by the firm-DECLINED rule.

Review it the same way as the types:
1. Correct a phrase if it is not what customers of that label ask the bank to do.
2. Delete a line to remove DECLINED for that label.
3. Sign it off with your initials and the date.

The list at the bottom, `candidates_not_enabled`, has problem labels where customers often ask for one specific action (dispute, freeze, unblock). They stay `problem` per Liza's review. Enable one only as a team decision.

**On Liza's first risk (the state learned from the label name):** the main result is measured on contrast pairs, where the label is the same in both versions and only the state differs. A label-name shortcut therefore scores at chance there. On the standard test it could help, so EDA adds a **label-only baseline**, which predicts the state from the label alone, and reports it next to the majority baseline.
