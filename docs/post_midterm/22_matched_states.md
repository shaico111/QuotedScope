# Does the mix of states explain the gain?

Follow-up on development data, 30 December 2026. It was planned and run after the test was scored. The test, its answers and the final models did not change.

## Question

On the test, training with state edits (CF) gave 8.5 points more fully correct pairs than rewordings (S). The CF set also has a different mix of labels, for example 65 `UNWANTED` mentions against 44. The gain could come from that mix and not from the edits.

## Method

For every intent we kept equal numbers of edits in both directions, for example from `ACTIVE` to `DEFERRED` and back. This leaves 92 of the 173 families. Each arm has the same 286 base messages and one variant from each of these families, 378 messages in total. The counts of **every intent and state are the same** in both arms.

We trained the joint model and the pipeline with the settings and the training code of [notebook 19](../../notebooks/19_final_models.ipynb), with five seeds each, and scored them on the 12 development pairs. The original models were scored on the same pairs.

## Result

Both messages of a pair completely right, mean of five seeds:

| Training data | Model | S | CF | CF − S, points [95% interval] |
| --- | --- | --- | --- | --- |
| Matched, 378 messages | Joint | 51.7% | 63.3% | +11.7 [−1.7, 30.0] |
| | Pipeline | 56.7% | 65.0% | +8.3 [−1.7, 21.7] |
| | **Average** | 54.2% | 64.2% | **+10.0** [0.8, 24.2] |
| Original, 459 messages | Joint | 55.0% | 63.3% | +8.3 [−3.3, 26.7] |
| | Pipeline | 53.3% | 68.3% | +15.0 [0.0, 35.0] |
| | **Average** | 54.2% | 65.8% | **+11.7** [−0.8, 30.0] |

The gain stayed similar after matching. In this small sample we see no sign that different label counts explain the gain. It is too small to rule this out.

## Limits

- **12 pairs.** One pair is 8.3 points. With matching, the average gain rose on five pairs, fell on one and was zero on six. One pair, about an `UNWANTED` account closure, gives 6.7 of the 10.0 points (8.3 of 11.7 before matching). Without it, both gains are 3.6 points. The interval comes from a bootstrap over these 12 pairs and is not reliable at this size.
- **Development data.** We had seen these messages, and used them to compare systems, before this check. The result suggests that the gain is not only due to label counts; it does not prove it.
- Matching covers the counts of intents and states. Wording, and which states appear together in a message, can still differ. The same generator wrote the training edits and the pairs.
- The matched arms are also smaller, so the two halves of the table differ in more than the label mix.

## Files

| File | Contents |
| --- | --- |
| [Notebook 24](../../notebooks/24_matched_states.ipynb) | matching, checks, training, saved outputs |
| [matched_states.json](../../results/supplementary/matched_states.json) | kept families, settings and all 40 sets of predictions |
| [matched_states.py](../../scripts/matched_states.py) | recomputes the table: `python -m scripts.matched_states`, CPU only |
