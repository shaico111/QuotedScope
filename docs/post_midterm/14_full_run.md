# 14 · The full run2: what came out, what was read, what the words give away

25 December 2026. Nothing has been trained on this data yet. Dev is described by counts only.

## Result

| Part | Generated | Accepted |
| --- | --- | --- |
| Train, base | 305 | 286 |
| Train, rewordings (S) | 201 | 190 |
| Train, edits (CF) | 201 | 182 |
| **Train, all** | **707** | **658** |
| Dev for tuning | 48 | 40 |
| Dev for evaluation, base | 50 | 42 |
| Dev for evaluation, edits | 13 | 12 |
| **All** | **818** | **752** |

173 of 207 train families are complete (base, rewording and edit). Cost of run2: $4.60. Whole project so far: $9.03 of $15.

| Matters per state | ACTIVE | DEFERRED | FULFILLED | CONTESTED | REFUSED_CLOSED | UNWANTED | REVERSAL |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Train | 310 | 157 | 165 | 211 | 184 | 82 | 138 |
| Dev for tuning | 17 | 11 | 9 | 15 | 11 | 4 | 9 |
| Dev for evaluation | 32 | 9 | 9 | 20 | 13 | 5 | 12 |

Per-state scores on dev will be noisy: `UNWANTED` has only 4 and 5 cases there.

## Reading

The assistant read every accepted message, train and dev. The assistant also wrote the prompts, so this is not an independent check.

- **18 messages were written again** (16 train, 2 dev), each through a remark in `scripts/qs/review_notes.json` (remarks on
  dev quote dev text, so they stay in a local file). Typical problems: a text that
  did not show what the label says ("the transfer I asked you to cancel has gone through"), a contradiction (£100 *put into* the cash
  machine), a delay without a believable reason, lost capital letters. The prompts were not changed.
- When a base was written again, its rewording and edit were made again too. One of these rewordings was then rejected.
- **Edits stay on their matter.** All 136 edits of messages with several matters were compared sentence by sentence with their base, without
  using `protected()`, the function that guides the writer. One edit added a sentence about another matter; it is fixed. A few edits
  still join or split a sentence, or change a linking word.
- Some sentences are stiff or a little odd but have a clear label. They were left as they are.

## Words that give a state away (notebook 13)

| Phrase | State | Share of the state's families | Precision |
| --- | --- | --- | --- |
| said | `REFUSED_CLOSED` | 0.86 | 0.60 |
| no | `REFUSED_CLOSED` | 0.67 | 0.62 |
| said no | `REFUSED_CLOSED` | 0.58 | 0.68 |
| once | `DEFERRED` | 0.55 | 0.78 |

**Recommendation: keep all four.** The label requires that the bank refused, and "said no" is the plain way to say it. Of the other 25 cases of
"said no", 21 are the same refusal in the state `CONTESTED`. "Once" is the plain way to put a request later.

Our own hints appear about as often as planned: every way to give up is found in 5% to 23% of the `REFUSED_CLOSED` matters, so no single one
marks the state.

## Words alone reach 0.92 when the right sentences are given

TF-IDF + logistic regression on train, five folds split by family, mean of three seeds:

| Input (the topic is given) | Accuracy | Macro-F1 | Changed matter right in both | Both messages fully right |
| --- | --- | --- | --- | --- |
| Most frequent state | 0.25 | 0.06 | 0 | 0 |
| Topic only | 0.14 | 0.13 | 0 | 0 |
| Whole message + topic | 0.58 | 0.57 | 78 | 48 |
| **Whole message x topic** (interactions) | **0.63** | **0.62** | **85** | **52** |
| Only the sentences about the matter | 0.92 | 0.91 | 143 | 133 |

Pairs are out of 182. The two pair columns are different measures. The first looks only at the matter the edit changed. The second needs every
matter of both messages to be right; it is the project's official measure (`pair_units`). An earlier version of this file showed only the
first one without saying so.

The interaction row was added after Shai's remark: with message and topic side by side, a linear model has one weight per word for all topics. With
interactions "refused" can weigh differently for each topic, so this row is the fair words-only opponent.

On the first ten percent the last row was 0.61, so the jump was checked for a leak. None was found: no family is in two folds, shuffled labels
give 0.17, and the score grows step by step with the training families (10: 0.46, 40: 0.73, 80: 0.83, 212: 0.90). The same classifier
gives 0.92 on the 76 matters of dev for tuning (last cell of notebook 13; interactions give 0.74 there).

What this means:

- **Naming the state is mostly a matter of words here.** One language model wrote all messages, and the blind reader removed the unclear
  ones. Real customers would be less regular, so 0.92 must not be read as "the task is solved".
- **The hard part is which words belong to which matter.** The same method falls to 0.63 on the whole message, even with interactions. This is the project's
  question, scope, and it is where our models have to show an advantage.
- The 0.92 is not a fair competitor: the sentences were found with the blind reader's quotes. A model does not get them.
- In the talk we should show both rows. A model that does not clearly beat the interaction row has not learned scope. The comparison
  under equal conditions is in notebook 14.

## Decisions (Shai, 25 December)

1. The four phrases stay, no more generation, training may start.
2. The small human-written test (24 messages) stays in the evaluation plan. It does not hold up training.
3. The words-only baseline gets topic x word interactions, and both pair measures are reported separately.
