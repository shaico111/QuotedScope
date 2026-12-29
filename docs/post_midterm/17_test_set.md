# 17 · The test set

25 December 2026. Code: [notebook 16](../../notebooks/16_build_test.ipynb). Fingerprint: [test_manifest.json](../../results/run2/test_manifest.json).

**The test is generated and fixed. The labelling is finished, the answers are fixed, and it was scored once on 29 December ([results](19_test_results.md)).** The public manifest records summary counts. Individual working sheets are private.

| Step | Standard messages | Pairs |
| --- | --- | --- |
| Assignments | 120 | 65 |
| Accepted by the checks and the blind reader | 101 | 51 |
| Left after reading | **101** | **48** |
| Minimum in the plan (gate G4) | 90 | 40 |

- **197 messages**, $1.25. At this stage, the cumulative spend was $10.28 of $15.
- The writer, reader and prompts are those of run2; nothing was changed for the test.
- Sources come only from the official BANKING77 test split. None was used in run2, and none is shared by standard messages and pairs.
- No test message is a near copy of a run2 message (highest 5-gram overlap 0.34, where 1 is the same text).
- The assistant read all 203 accepted messages without their labels and removed three pairs: two that contradict themselves or cannot be understood, and one whose edit
  also rewrote another matter. A disputed label was never a reason.

## Known limits

- 19 of 120 standard assignments (15.8%) did not pass the combined process. The public totals do not break down every rejection by cause. Local checks, blind reading, repair and review can favour clearer text.
- The same models wrote the training data and the test. The 24 human-written messages are the only other source.
- Some messages sound odd ("not before the shop has..."). They stay, and the sheet asks about naturalness.
- `UNWANTED` is the rarest state (27 of 375 intended matters), because the assignment quotas give it less weight, as in run2.

## How it was labelled

- We first wrote 12 messages each, before seeing the test.
- Then we labelled the 197 generated messages by the [guide](../annotation_guide_v2.md): Liza 128, Shai 129, of which 60 were the same. The assigned states were not in the sheets.
- We labelled the 60 shared messages separately and did not talk about them until both sheets were finished.
- Each of us also labelled the 12 messages of the other.
- The pre-discussion summary reports matching intent sets for all 60 shared messages. Across 112 common intent mentions, κ = 1.0 for polarity, time, completion and state. These figures cover the scored labels on prefiltered text. They say nothing about agreement on explanations, evidence spans or naturalness. A reader cannot recompute agreement from the single final answer per message.
- A message was discussed if our labels differed, if a label differed from the assignment, or if something was marked `unclear`. The readings were shown without saying whose they were.
- The team discussed three messages and retained all 221 during adjudication. Of the final answers, 219 matched the assignment. The manifest field `number_of_matters_marked_unclear` counts uncertainty about **how many** matters were present. Its value of zero is compatible with three cases requiring discussion.
- The answers are fixed ([manifest](../../results/run2/test_answers_manifest.json)): 101 standard messages, 47 valid pairs and 24 human-written messages. One pair is out because the
  changed matter has the same state in both messages of `r2-test-c0017`. Excluding both members from scoring leaves 101 + 94 + 24 = **219 scored messages**. The matching count above concerns assignments, a separate question.

### Assistance and interpretation

The authors worked separately on the shared items before comparing their results. The original plan called for unaided annotation. The workflow involved tools. Shai chose labels and used an AI assistant for the walkthrough and entry. Preparation also involved AI-assisted translation and review of possible readings. The published record does not track which suggestions, if any, affected individual final choices. The agreement figure therefore describes the two submissions under this workflow.

Each author composed 12 messages to assignments. An assistant checked these against their intended states and flagged unclear wording. An early assisted rewrite of Shai's messages was discarded. The authors labelled one another's messages. The 24 are distinct from the 60 shared generated messages and from the [40-message pilot](08_label_pilot.md).

Code: [notebook 17](../../notebooks/17_test_answers.ipynb). The scoring rules are in [LOCK.md](../../results/run2/LOCK.md), approved by both of us before any system was run on the test.
