# 17 · The test set

25 December 2026. Code: [notebook 16](../../notebooks/16_build_test.ipynb). Fingerprint: [test_manifest.json](../../results/run2/test_manifest.json).

**The test is generated and fixed. The labelling is finished, the answers are fixed, and it was scored once on 29 December ([results](19_test_results.md)).** This file gives counts only.

| Step | Standard messages | Pairs |
| --- | --- | --- |
| Assignments | 120 | 65 |
| Accepted by the checks and the blind reader | 101 | 51 |
| Left after reading | **101** | **48** |
| Minimum in the plan (gate G4) | 90 | 40 |

- **197 messages**, $1.25. The project has spent $10.28 of $15.
- The writer, reader and prompts are those of run2; nothing was changed for the test.
- Sources come only from the official BANKING77 test split. None was used in run2, and none is shared by standard messages and pairs.
- No test message is a near copy of a run2 message (highest 5-gram overlap 0.34, where 1 is the same text).
- The assistant read all 203 accepted messages without their labels and removed three pairs: two that contradict themselves or cannot be understood, and one whose edit
  also rewrote another matter. A disputed label was never a reason.

## Known limits

- The checks reject messages that the blind reader did not understand as intended (15.8% of the standard messages). So the test may be somewhat easier than real text.
- The same models wrote the training data and the test. The 24 human-written messages are the only other source.
- Some messages sound odd ("not before the shop has..."). They stay, and the sheet asks about naturalness.
- `UNWANTED` is the rarest state (27 of 375 intended matters), because the assignment quotas give it less weight, as in run2.

## How it was labelled

- We first wrote 12 messages each, before seeing the test.
- Then we labelled the 197 generated messages by the [guide](../annotation_guide_v2.md): Liza 128, Shai 129, of which 60 were the same. The assigned states were not in the sheets.
- We labelled the 60 shared messages separately and did not talk about them until both sheets were finished.
- Each of us also labelled the 12 messages of the other.
- On the 60 shared messages the two sheets agree on every intent and every state (112 intents, κ = 1.0). The messages were already filtered for clarity by the blind
  reader, so expect less agreement on real text.
- A message was discussed if our labels differed, if a label differed from the assignment, or if something was marked `unclear`. The readings were shown without saying whose they were.
- 3 of the 221 messages were discussed and decided together. No message was removed, and 219 of 221 final answers equal the assignment.
- The answers are fixed ([manifest](../../results/run2/test_answers_manifest.json)): 101 standard messages, 47 valid pairs and 24 human-written messages. One pair is out because the
  changed matter has the same state in both messages.

Shai used an AI tool as a helper to go through the messages and write down the labels Shai chose. An AI assistant also checked our 24 messages
against their assigned states and pointed out what was unclear; the wording is ours. An early version of Shai's messages that an AI tool had edited was not used. Using AI tools here differs from our plan, which said no AI tools for this file.

Code: [notebook 17](../../notebooks/17_test_answers.ipynb). The scoring rules are in [LOCK.md](../../results/run2/LOCK.md), approved by both of us before any system was run on the test.
