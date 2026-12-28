# 17 · The test set

25 December 2026. Code: [notebook 16](../../notebooks/16_build_test.ipynb). Fingerprint: [test_manifest.json](../../results/run2/test_manifest.json).

**The test is generated and fixed. The labelling is finished, the answers are fixed, and it was scored once on 29 December ([results](19_test_results.md)).** This file gives counts only, so Shai and Liza can read it.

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

## What Shai and Liza do

Everything is in `data/pipeline/test1/review/` on Shai's computer. It is not in git: send Liza her two files privately.

| File | What to do | Size |
| --- | --- | --- |
| `test_shai.xlsx`, `test_liza.xlsx` | label every message by the [guide](../annotation_guide_v2.md) | 129 and 128 messages, about 4.3 hours each at 2 minutes |
| `write_shai.xlsx`, `write_liza.xlsx` | write 12 messages in English from the list | about 30 minutes (a guess) |

1. Write your 12 messages **first**, before you see the test.
2. Write every message and decide every label yourself, without AI suggestions, and no talking about messages until both sheets are finished.
3. The first 60 messages are the same in both sheets. After 20, stop and check that the **rules** are clear, without discussing single messages.
4. Do not open `PRIVATE_*.json`, `results.jsonl`, `specs.json`, `removed.json` or `_read.txt`: they contain the intended labels or the pairs.
5. Check the format, which does not show any answers:

```powershell
.venv\Scripts\python.exe -m scripts.qs.pilot check data/pipeline/test1/review/test_shai.xlsx
```

### Status, 29 December

- Both have written their 12 messages, and the sheets to label each other's messages exist.
- Liza has labelled all 128 test messages and Shai's 12.
- Shai has labelled all 129 test messages and Liza's 12. Notebook 17 accepts an empty `minutes` cell.
- On the 60 shared messages the two sheets agree on every intent and every state (112 intents, κ = 1.0). The accepted messages were already filtered for clarity by the blind
  reader, so expect less agreement on real text.
- 3 of the 221 messages were discussed and decided. No message was removed, and 219 of 221 final answers equal the assignment.
- The answers are fixed ([manifest](../../results/run2/test_answers_manifest.json)): 101 standard messages, 47 valid pairs and 24 human-written messages. One pair is out because the
  changed matter has the same state in both messages. **Gate G4 passed** (minimum 90 and 40).

## After the labelling

Run [notebook 17](../../notebooks/17_test_answers.ipynb) at any time: it does the next possible step and says what is missing. It makes the sheets for each other's 12 messages, measures agreement
on the 60 shared messages, lists the messages to discuss, and writes the final answers. The whole path was tried on a copy with made-up answers.

The list to discuss also contains messages where you agree with each other but not with the assignment, and every message where one of you wrote `unclear`, also if only the
number of matters is unclear. The readings are shown without saying whose they are.

**Do not change a labelling sheet once you have written decisions in `discuss.xlsx`.** A number there means the reading printed in that file. If the labels change, the notebook
stops and names the messages. When the answers are fixed, a run with different answers stops too and changes neither file. Liza's review found that the first version did
none of this; it was corrected on 25 December, before anyone had labelled.

The rules for scoring are in [LOCK.md](../../results/run2/LOCK.md), approved by both on 29 December, before any system was run on the test.
