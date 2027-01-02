# 40 outside messages, labelled again by people

Three people read 40 of the 142 [outside messages](../../docs/post_midterm/23_outside_writers.md). The aim is to see how far the published AI labels can be trusted. The sheets and how each was filled in are in the [handoff](review_handoff_20270101/).

**These are not independent human labels.** At least 35 of the 70 readings were made with AI help, and the method of 25 more is not confirmed.

| File | Content |
| --- | --- |
| [decided.json](decided.json) | 12 messages where the reviewers differed: 11 decisions, and H04 left open. According to the handoff, no AI labels were consulted |
| [accepted_after_ai_proposal.json](accepted_after_ai_proposal.json) | 4 answers changed afterwards: H05, H28, H33 and H38 |
| [score.py](score.py) | the comparison |

## The four later answers

After the decisions, an AI assistant (Claude) compared its own reading with the answers and proposed to change these four. The team accepted. All four new answers are the same as the earlier AI labels, which were also made by Claude agents. At the time of the proposal the team was not told this. For H38 all three reviewers had chosen `CONTESTED`, and the accepted answer is `ACTIVE`.

They are therefore not used to measure agreement. The answers of the reviewers stay, so the denominator does not change:

| Answers | Equal to the AI labels |
| --- | --- |
| **Reviewers and their decisions** | **34 of 39** |
| With the four later answers | 38 of 39 |

Leaving the four messages out would give 34 of 35. That would hide four real differences, so we do not use it. H04 is not counted, because it has no answer. "Equal" means the same topics from our 12 with the same states; a matter outside the 12 is ignored.

The models have not been scored with these labels yet.
