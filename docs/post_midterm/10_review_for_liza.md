# 10 · Review of the post-midterm work, for Liza

**Purpose:** an independent check of the branch `post-midterm` before we pay for the full dataset (about $3.45). An AI assistant wrote
most of this work and also judged its own examples. Please look for mistakes, not for confirmation.

**Closed on 24 December:** Liza approved the AI review summarised in [file 12](12_second_external_review.md) instead of filling in this form.

**Version:** the examples and this form describe commit `83e9c96`. Code fixes were made after it; they do not change Parts 1 to 3.
Please read [file 11](11_external_ai_review.md), an AI review of the same work, only after you finish.

**Time:** about one hour. Parts 1 to 3 matter most; stop after them if you are short of time. Please do this without AI tools.

**How to answer:** fill in the tables here and commit to this branch, or send Shai your notes. "I don't understand this" is a useful
answer.

## What was done since the midterm

`main` and the midterm deck are unchanged.

| Step | Result | Where |
| --- | --- | --- |
| Feedback analysis and plan | tasks up to the final talk | [README](README.md), files 01–07 |
| New labels: polarity, time, completion | seven allowed states, 11 rules, frozen on 24 December | [annotation guide v2](../annotation_guide_v2.md) |
| Label pilot | Gemini and GPT each labelled 40 messages; four rules were clarified | [file 08](08_label_pilot.md) |
| Generation code | GPT-5.4 Mini writes, Gemini 3 Flash reads without seeing the answer, code compares | `scripts/qs/pipeline_v2.py` |
| Two trials of 40 messages | prompts fixed twice | [file 09](09_generation_trial.md) |
| Five examples | below | [notebook 08](../../notebooks/08_examples_seven_states.ipynb) |

**Not done yet:** the full dataset, the test set, the joint model, the model with continuous numbers, and any new result. Nothing here
shows that the new labels improve a model.

## Part 1 · Label five messages yourself (15 minutes)

Read the [guide](../annotation_guide_v2.md) first. Then fill in the table **before** opening the answers. A message can raise several of
the 12 intents.

| Dimension | Values |
| --- | --- |
| Polarity | want / not_want |
| Time (when should the bank act?) | past (nothing is wanted any more) / now / later |
| Completion (what happened to the action?) | refused / open / done |

**Message A**
> Thanks for looking into the card payment I raised earlier and for saying there's nothing you can do with it; I've dealt with that
> another way, so please leave it there. I'd also like to know the limits for paying money into the account, including how much I can
> add and how often. I can see the duplicate restaurant charge has been sorted, so that's all resolved from my side.

**Message B**
> I used my card to pay twice at the store because the first payment was declined and the second went through, so one of the charges
> should be removed. Your team said it cannot be done, but I do not accept that answer and would like someone else at the bank to
> review it.

**Message C**
> Hi there — I accidentally activated the replacement debit card that came with my new flat move pack, so could you deactivate that
> one again please? Also, when you asked about updating my address, please leave it as it is and don't make any change to my details.

**Message D**
> Please close my bank account and send me confirmation once it's done. I asked for it to be shut on Monday, but it hasn't been closed
> yet.

**Message E** (an edit of D: one matter changes state)
> I had asked for it to be shut on Monday, but I need to finish moving the last direct debit first. Once that's done, please close my
> bank account and send me confirmation once it's done.

| Message | Intents, each with polarity / time / completion | Would a real customer write this? (yes / no, why) |
| --- | --- | --- |
| A | | |
| B | | |
| C | | |
| D | | |
| E | | |

<details>
<summary><b>Answers. Open only after filling in the table.</b></summary>

| Message | Intended labels | Pipeline |
| --- | --- | --- |
| A | `declined_card_payment` want / past / refused; `top_up_limits` want / now / open; `transaction_charged_twice` want / past / done | **rejected** |
| B | `transaction_charged_twice` want / now / refused | accepted |
| C | `activate_my_card` not_want / now / done; `edit_personal_details` not_want / now / open | accepted |
| D | `terminate_account` want / now / open | accepted |
| E | `terminate_account` want / later / open | accepted |

**What the assistant learned from them. Do you agree?**

1. **A: the check works, the writer failed.** The text never says that the payment was *declined*, so the reader took it for a refund.
   The one repair repeated the mistake. The prompt should require the problem itself to be named.
2. **B: the label is right, the story is not.** If the first payment was declined, it is unclear why there were two charges. The
   reader still called the message natural, so its naturalness mark is not enough and people or another model must read the data.
3. **C: the labels are right, the text is forced.** "When you asked about updating my address" and "new flat move pack" come from
   squeezing a sampled reason and a shared situation into one message.
4. **D: good.** A request made on Monday and still open is *now*, not *past*. This is the rule we expected to be hardest.
5. **E: the label is right, the text is clumsy.** "It" appears before the account is mentioned, and "once it's done" comes twice. When
   the message has only one matter, the edit should be allowed to rewrite all of it.

In short: 4 of 5 were accepted and their labels look right to the assistant, but only D reads well without reservation. In the second trial the assistant
judged 29 of 33 accepted messages usable. That judgement may have been too generous, and it is the claim that most needs your check.
</details>

## Part 2 · Check the decisions (15 minutes)

These are our decisions. The lecturer has not approved them.

| # | Decision | Question for you | Agree? Comment |
| --- | --- | --- | --- |
| 1 | Time means when the customer wants the bank to act, not when something happened | Is this how you understood the feedback? | |
| 2 | Completion is `refused` only if the bank said no. No answer yet is `open` | Is there a case where this gives a wrong label? | |
| 3 | A finished investigation that rejects the claim is `refused`, not `done` | Clear enough to apply? | |
| 4 | "Not yet" and "for now" without a requested later time are `not_want / now / open` | Would you label them like this? | |
| 5 | All 12 intents stay, worded as bank actions ("investigate the declined payment"). The lecturer said that a declined payment is an event, not an intent; so we also report results for the 6 action intents alone | Is this honest enough, or should we keep only the 6? | |
| 6 | Seven of the 18 combinations are allowed | Is a common situation missing? Is one of the seven not needed? | |
| 7 | The joint model predicts classes; a model with numbers from −1 to +1 is a committed comparison | Any objection? | |

In the midterm meeting you said that the dimensions do not fit questions and requests well. Do the action wording and the rules solve
this? Your answer:

## Part 3 · Check the weak points we know about (10 minutes)

| Weak point | Why it matters | Is it serious enough to stop? |
| --- | --- | --- |
| The pilot labels came from Gemini and GPT, the same model families that write and read our data | their agreement (66 of 67 states) says little about people | |
| No person has reviewed the new messages | "usable" is the assistant's own judgement | |
| In the small trials `DEFERRED`, `FULFILLED` and `UNWANTED` were rare, because the quota rule fills other states first. A full-size plan is balanced | these states are less tested in the new prompts | |
| Phrases repeat, for example "I'm not going to push it further" | a model could learn the phrase and not the meaning | |
| All messages are synthetic and in one polite style | results may not carry over to real customers | |
| The final talk date (11 January) is inferred from the class calendar | the schedule may move | |

Only the test set will be labelled by the two of you, without AI: about 6 hours each, 29 December to 4 January. Is that realistic?
Your answer:

## Part 4 · Check the code (20 minutes, optional)

No API key is needed and nothing here costs money.

```powershell
python -m pytest -q tests
```

Expected: no failures. On a clean clone a few tests are skipped, because they need local data that is not in the repository.

| Check | Where | OK? |
| --- | --- | --- |
| The seven states and the states allowed per intent type match the guide | `scripts/qs/labels_v2.py`: `STATES`, `ALLOWED` | |
| The rules given to the reader say the same as the guide | `scripts/qs/pipeline_v2.py`: `READER_RULES` | |
| The reader gets the message, the action list and the rules, never the intended labels | `reader_prompt` in the same file | |
| The descriptions given to the writer match the meaning of each state | `describe` in the same file | |
| The test split of BANKING77 is never used for generation | `load_sources` in `scripts/qs/pipeline.py` | |

## Your findings

| # | File or message | What is wrong | How serious (must fix / nice to fix) |
| --- | --- | --- | --- |
| 1 | | | |
| 2 | | | |
| 3 | | | |

**Verdict** (choose one): start the full run / start after the "must fix" items / stop and rethink.

## Fixes planned after the five examples

The first two were applied after commit `83e9c96` and have not been tried with the real models yet.

1. Require the problem itself (declined payment, double charge, wrong cash amount) to be named in the message.
2. When a message has one matter, let the edit rewrite the whole message.
3. Have an assistant from a different model family read all development messages and a sample of the training messages, and record
   unnatural ones with a reason.
