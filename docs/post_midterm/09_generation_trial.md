# 09 · Generation trial for the seven states

**Status, 24 December 2026: gate G2 passed after the second prompt round, by the count below. The full run came later: [file 14](14_full_run.md).**

Code: `scripts/qs/pipeline_v2.py` (specs, prompts, blind reader, checks), notebooks 01 and 02, tests in
`tests/test_pipeline_v2.py`. The midterm code in `pipeline.py` still reproduces run1.

## Results

Each trial planned 40 messages: 31 base messages and 9 one-state edits. The assistant that wrote the prompts read every message, so
"usable" is its judgement and not an independent review.

| | Round 1 | Round 2, new assignments |
| --- | --- | --- |
| Accepted by the pipeline | 34/40 | 33/40 |
| Usable after reading, of the accepted | 26/34 (76%) | 29/33 (88%) |
| Usable, of the 40 planned | 26 (65%) | 29 (73%) |
| Contrast pairs usable | 3/9 | 7/9 |
| Cost | $0.15 | $0.17 |

Usable mentions of the new states in round 2, of those accepted: `CONTESTED` 6/8, `REFUSED_CLOSED` 6/9, `REVERSAL` 6/8.

**How to read this.** The gate asks for 75% usable and no new state below 50%. We count accepted messages, because only those enter
the data. Counted from all planned messages it would be 73%. The numbers are small: they show that the prompts work, not an exact
error rate. In December only 6 of 25 accepted pairs survived a human review, so the pairs still need reading in run2.

## What went wrong and what changed

| Seen in round 1 | Change |
| --- | --- |
| "I need it changed **now**" in most open requests, "I'll leave that" in most dropped ones: words that would give the label away | descriptions no longer say "now"; the reason to protest, give up, undo or mention a finished matter is sampled |
| Edits contradicted themselves ("wrong details, please don't cancel") | the edit may rewrite the reason for that matter; other sentences stay |
| Closing the account while activating a new card | such combinations are not assigned |
| Refund reversals without a motive | the customer was not entitled to it: a replacement came, or it was paid twice |
| Doubtful messages passed because the reader only said "questionable" | "questionable" now triggers the repair, then rejection |
| Three readings cut off by the reader's hidden reasoning | higher limit and one retry |

After round 2 we fixed smaller problems: instructions repeated in the text ("no one has told me it can't be stopped"), a dropped matter
that was not clearly dropped, one stray word in another language, and the reader splitting one request into two. The nine affected
assignments were run again: 7 of 9 base messages were accepted, and all seven read well. This was a check of the fixes and is not part
of the table.

## Last small trial, after the fixes of file 11

[Notebook 09](../../notebooks/checks/09_reader_check_and_trial.ipynb), 24 December. Twelve assignments in a row from a run2-sized plan, each
with a rewording and a one-state edit where there is a matter.

| | Result |
| --- | --- |
| Accepted | 32 of 32 messages; all 10 families complete |
| Usable after the assistant read them | 31 of 32. One edit contradicts itself ("put it through after all… so that part is sorted") |
| Reader check: short sentences with a known label | 23 of 25 |
| Cost | about $0.0035 per accepted message; $0.27 for the whole notebook, including a repeat |

**Read this with care.** Twelve assignments are a small sample, and the same assistant wrote the prompts and read the results. We read the
messages once with 30 of 32 accepted, corrected one reader rule and read the same texts again; the two rejected ones then passed. Such
borderline readings can go either way.

**The two sentences the reader got wrong**

- "I missed the deadline, so there's nothing I can do now": fits none of the seven states and is not generated. After the correction
  the reader at least no longer calls it a refusal by the bank.
- "Please don't change my PIN yet. I'll come back to this on Friday": the external review expected `DEFERRED`; the reader said
  `UNWANTED`. Rules 9 and 10 disagreed about this sentence; G-e in
  [file 11](11_label_clarifications.md) settles it as `UNWANTED`.

## Still to watch in run2

- "I'm not going to push it further" and "I don't agree" repeat in dropped matters. The EDA's cue-word check will measure it.
- `REVERSAL` of a refund is rare in real life. If it stays unnatural, drop that one cell.
- All messages share the writer's even, polite style.

## Proposed size of run2

One accepted message costs about $0.0052, more than in run1 ($0.0041), because the reader's rules are longer. $3.85 was spent at that point; $5.65 was
left before the $9.50 stop. The target sizes in file 03 would leave nothing in reserve, so run2 is set just above the minimum:

| Part | Assignments | Expected accepted | Cost |
| --- | --- | --- | --- |
| Train | 305, of which 207 with S and CF children | about 250 base messages, 120 or more full families | $3.00 |
| Dev | 84 standard, 14 pairs | about 70 standard, 10 pairs | $0.45 |
| Left for the test and the LLM baseline | | | $1.90 after the later trials |

The test needs about $1.55 and the baseline $0.30.
