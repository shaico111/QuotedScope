# 13 · The first ten percent of the final data

25 December 2026. Before the full run we generated 31 of the 305 training assignments and checked the 74 accepted messages.
We approved the full run after the fixes below. All 74 are unchanged in the published [data](../../data/README.md); 73 are in the files that are used.

## Results

| | |
| --- | --- |
| Base messages accepted | 31 of 31 (24, then 28, in the two rounds before) |
| Complete families (base, rewording, edit) | 21 of 22 planned |
| Spent in the whole project so far | $5.81 of the $14.25 stop |

| State | Mentions in the plan (base) | Mentions in all accepted messages |
| --- | --- | --- |
| `ACTIVE` | 11 | 31 |
| `DEFERRED` | 7 | 20 |
| `FULFILLED` | 5 | 17 |
| `CONTESTED` | 16 | 39 |
| `REFUSED_CLOSED` | 13 | 28 |
| `UNWANTED` | 3 | 8 |
| `REVERSAL` | 6 | 11 |

## What was changed after reading the first version

The points come from a third review by ChatGPT, which read the first version (67 messages) and the code. We checked them one by one.

| Point | Verdict | What was done |
| --- | --- | --- |
| Edits also reword sentences about other matters | Right: 3 of 19 edits, and it blurs RQ2 | The code now names the sentences that must stay and rejects an edit that changes one (see the check below) |
| A message without a stated refusal by the bank passed as `REFUSED_CLOSED` | Right | "It couldn't be activated" alone no longer counts; the bank must be the one who refused |
| Unclear whether a cancellation was already done | Right | Writer and reader: a `REVERSAL` needs a change that has happened |
| Contradictions ("the only thing I need" next to a second request, pay running through a closed account) | Right, the labels were correct | New writer rules, and the reader is told to look for them |
| A refund that is not wanted while the charge is disputed | Right | The customer must be content without the money |
| Phrases that give the state away | Right; fixed now and not after the full run, because then the data would have to be made again | Each matter gets one of eight ways to say it |

| State | Phrase | Before | Now |
| --- | --- | --- | --- |
| `CONTESTED` | "look at it again", "someone else" | 20 of 29 | 1 of 33 |
| `FULFILLED` | "sorted" | 12 of 15 | 6 of 17 |
| `FULFILLED` | "thank" | 8 of 15 | 2 of 17 |
| `DEFERRED` | "after", "once" | 12 of 13 | 9 of 17 |
| `REFUSED_CLOSED` | "leave it" | 7 of 19 | 6 of 24 |
| `REVERSAL` | "again", "back" | 9 of 9 | 10 of 11 |

`REVERSAL` keeps its cue, partly because undoing is hard to say without "again" or "back". The words also appear with other states. The EDA must
test how well a model does with such words alone. The reader was changed slightly, so its rule sentences were run again: 25 of 27 as expected.

## Remarks on single messages, and what was fixed

**Do edits change only their own matter?** Our first count said that 0 of 22 edits change another sentence. It was wrong: it was measured with `protected()`, the same
function that decides what must stay. That function only knew sentences that the reader had quoted, so "Please get that sorted
anyway" was free to change. Compared sentence by sentence, without that function, it was **1 of the 18 edits**
with two or more matters; the other 4 edits have one matter, so everything in them may change. An unquoted sentence now belongs
to the matter before it, and the same direct comparison gives **0 of 18**. Known limit: an unquoted sentence that follows the changed
matter but is about another one is not recognised.

| Kind | Finding | Fix |
| --- | --- | --- |
| Label | Label in doubt: "no to my new card" may be about issuing it | New check: the quote must name the activation |
| Label | Label in doubt: "that's clear now" does not say that the bank solved it | New check: a solved problem needs words that say so |
| Wording | Sent to the wrong landlord and still wanted, without a reason | Remark, rewritten |
| Wording | "left inactive after that result" is unclear, also in the rewording | Remark, family rewritten |
| Wording | The reason for the refusal is muddled, "must not stand" is stiff | Remark, family rewritten |
| Wording | "later" hangs on the wrong part of the sentence | Remark, rewritten |
| Wording | "use that purchase without worrying" makes no sense | Remark, rewritten |
| Wording | "Already gone through" next to a cancellation note | Remark, rewritten |

A remark is stored in `scripts/qs/review_notes.json` with the exact text it is about, so it changes no other message. The general
prompts stayed as they were; one of the hints for a solved problem was replaced, because it led to "that's clear now".
16 of the 74 messages differ from the previous version.

**Words per state.** Notebook 13 tests every word and word pair automatically. Findings on this small sample: "appeal" appears in 6 of 15
`CONTESTED` families and "stopped asking" in 5 of 12 `REFUSED_CLOSED` families, and with no other state. Both come from our own
hints. "Said no" appears in 8 of 12 `REFUSED_CLOSED` families, with 80% precision; our instruction uses the same words.

**Hints asked and hints found.** In this sample the writer follows the hints almost literally: for 12 of 13 hints checked the share in the
text equals the share in the plan, and no hint appeared unasked. The share in the plan is still no promise, so the full data is
measured too.

**Words only (TF-IDF + logistic regression, folds split by family, 154 matters, mean of 3 seeds).** The bar for our models:

| Input | Accuracy | Macro-F1 | Edit pairs with both sides right |
| --- | --- | --- | --- |
| Most frequent state | 0.21 | 0.06 | 0 of 22 |
| Topic only | 0.15 | 0.16 | 0 of 22 |
| Whole message + topic | 0.28 | 0.23 | 0.7 of 22 |
| Only the sentences about the matter | 0.61 | 0.51 | 5.3 of 22 |

The numbers are from a very small sample and will change. A high score alone does not prove a shortcut, because states are said in
words; what counts is the distance between our models and this bar on the same dev messages.

**Planned before training on the full data:** (1) notebook 13 again, (2) a decision for every phrase with recall and precision of at least
0.5: keep it because the meaning needs it, or write those messages again, (3) this baseline trained on the full train part and scored
on dev with the same scorer as our models. The outcome is in [file 14](14_full_run.md) and [file 15](15_first_training.md).

An AI assistant wrote the prompts and also read the sample, so its reading is not an independent check.
