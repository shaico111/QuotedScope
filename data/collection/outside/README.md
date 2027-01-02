# Outside writers · collection log

**[Current status and assignments · QS-01 to QS-37](STATUS.md)**

## Latest collection handoff · 1 January 2027

[16 new QS-22/QS-37 originals](after_handoff_qs22_qs37/) contain eight Russian replies per form. The unlabelled originals and separate review index retain all 16: 9 ready for independent review, 5 requiring clarification and 2 context-empty diagnostics. No final labels or model scores were added. [Eight later QS-24 originals](after_handoff_qs24/) raised the collection to 192 distinct published originals; [eight later QS-26 originals](after_handoff_qs26/) increase it to 200 distinct published originals: 160 historical round 1 originals, 8 QS-21 originals, 16 QS-22/QS-37 originals, 8 QS-24 originals and 8 QS-26 originals. The QS-26 batch retains two unlabelled originals ready for independent review, six requiring clarification and three separate feedback remarks. The QS-24 set contains four ready for independent review and four requiring clarification; all eight originals are retained. None was part of the original 142-message handoff. This is a received/published count, not a finalized or scorable count. The 34 reviewed-26 versions and 16 reviewed-15 versions must not be counted again.

## Review of 26 later replies

[Review instructions](reviewed_26/) · [Unlabelled texts](reviewed_26/messages.jsonl)

This batch combines the 18 first-round replies received after the handoff with eight new replies to QS-21. Eight of the 26 replies also have an edited version. The 34 texts count as 26 submissions. The QS-21 replies were recorded after the 12:56 status snapshot on 1 January 2027.

## First-round snapshot · 1 January 2027

| Collection stage | Writers | HE | RU | EN | Messages |
| --- | ---: | ---: | ---: | ---: | ---: |
| [31 December handoff](../../processed/outside1/messages_and_ai_labels.json) | 18 | 56 | 46 | 40 | 142 |
| [After the handoff](after_handoff/) | 3, including one returning writer | 16 | 2 | 0 | 18 |
| Round 1 total | 20 distinct | 72 | 48 | 40 | 160 |

The first [outside-writer analysis](../../../docs/post_midterm/23_outside_writers.md) used 142 messages and scored 127. The **18 later messages were outside that Claude labelling run**. The [later review](reviewed_26/) provides provisional labels for these messages. The locked test, training data and published results are unchanged.

[Review of the 15 unscored replies](reviewed_15/) contains 16 versions for a separate check. Start with the [unlabelled messages](reviewed_15/messages.jsonl). These versions add no new submissions or scores.

## Round 1 · QS-01 to QS-20

[Assignments](round1/assignments.csv) show the first-round kits for 28 recipients. Twenty returned all eight messages. P26 switched from QS-08 to QS-18 before replying. We count the first message per person and item once. Revisions, resends and feedback do not increase the total. These are responses to fictional situations.

| Measure | At handoff | Round 1 snapshot |
| --- | ---: | ---: |
| Messages | 142 | 160 |
| Numbered items with a reply, out of 160 | 142 | 152 |
| Distinct descriptions with a reply, out of 153 | 138 | 148 |

Two people answered all eight items of QS-15. QS-18 is the only kit with no replies. Seven pairs of numbered items in the first round share identical descriptions in all three languages. Four of those pairs have replies to both items.

The [scenario table](round1/scenarios.csv) uses the first matching item ID as `prompt_group` for identical descriptions. For any future split, check both the writer and the prompt group for overlap. A kit suffix such as B or C preserves the assignment version. For example, item 4 in QS-15 and QS-15B shares the ID `K15-04`.

## How to read the files

- `P` identifies a person in the collection log, including a possible recipient. `W` identifies a writer who submitted a message. These numbers serve different purposes. The name key stays private.
- The [first 142 records](round1/outside1_index.csv) link the published `record_id` and writer to their kit and item. All 142 first messages matched the original-language texts in the published file exactly.
- The [later batch](after_handoff/) has a separate text file and index. Keep scenarios and assignment data away from reviewers during independent labelling.
- [Round 2](round2/) contains the 1 January dispatch list and corrected V2 files for chat and Word. [QS-31–37](qs31-37/) contains the earlier extension and scenario index; [round 3 QS-38–52](round3/) records the later kits and duplicate-comparison findings. The [status page](STATUS.md) tracks collection changes. Keep scenario and assignment material away from independent reviewers until their labels are saved.
