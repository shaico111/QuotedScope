# Pilot: old against new writing instructions

Prepared and run on 1 January 2027, after the team approved this version: 24 messages for $0.084. **There is no result yet:** the blind sheet has not been filled in.

**Question.** If the writer model gets only the facts of a situation, without topic names, state hints or usual terms, does it write messages that are still correct and sound more like customers?

- **Situations.** [situations.json](situations.json) holds 12. Topics and states come from 12 assignments of the training data; the facts are new. All 12 topics and all 7 states appear. The seven changes of the [card review](situation_review_20270101.md) are applied; in GP06 "close" and "closure" became "shut" and "request", so that the new arm does not see the usual word of the topic.
- **old**: the writer prompt of the training data plus these facts. **new**: the same facts as private notes, based on the [generation changes](../intent_wording/generator.md).
- **Equal for both**: generator, facts, style, tone, one repair at most, reader and checks. Checks that look for particular words are recorded but reject nothing.
- **Not exactly the old process.** The old prompt never had concrete facts, so the old arm may come out better here than in the original data.

## Rules, fixed before the run

One person fills a blind sheet: which text of each pair is more natural, and whether each message alone says what the customer should want. The person decides; disagreements with the AI reader are listed.

| Valid messages in the new arm | Next step |
| --- | --- |
| 10 to 12, and a real advantage | go on to the larger stage |
| 10 to 12, no real advantage | stop |
| 10 to 12, but fewer than 8 pairs with both messages valid | inconclusive, do not go on |
| 8 or 9 | fix the prompt once and use 12 other situations |
| 7 or fewer | stop |

A real advantage means both: among the pairs where both messages are valid, the new text is chosen as more natural more often than the old one, and the usual words of the three information topics appear at most half as often. Both are counted only in pairs where both messages are valid. Failed messages are listed separately. With 12 pairs this is a decision rule, not a statistical test.

## Run

```
python -m experiments.generation_pilot.pilot --show            dry run, no API call
python -m experiments.generation_pilot.pilot --generate HASH   about $0.1, hard cap $0.50
python -m experiments.generation_pilot.pilot --sheet
python -m experiments.generation_pilot.pilot --models          saved models on the texts, no training
python -m experiments.generation_pilot.pilot --report
```

`HASH` is printed by the dry run and changes with any change in situations, prompts or rules. Each version has its own cache, and the $0.50 covers all versions together. The report lists the valid messages of both arms and every rejected attempt. Paid calls also need `QS_ALLOW_PAID_API=1`. `--models` needs the local model weights.

The texts are for this decision only. They are not training or test data, and the locked test is not read.
