# Review of 15 unscored replies

The [first outside-writer run](../../../../docs/post_midterm/23_outside_writers.md) scored 127 of 142 first replies. This review covers the remaining 15. It contains 16 texts because one reply has two versions for comparison. All 15 text decisions are complete. The suggested labels and new English translations still need an independent check.

## Independent labelling

Give a fresh reviewer only [messages.jsonl](messages.jsonl) and the [v2 annotation guide](../../../../docs/annotation_guide_v2.md). The input has 8 Hebrew, 6 Russian and 2 English texts in shuffled order. Each line has three fields, `message_id`, `language` and `text`.

> Read each message in its original language. Apply the v2 guide using only the words in that message. Save one result per message_id with the intents, polarity, time, completion, state and verbatim evidence. Preserve uncertainty and mark out-of-scope requests as other. Save all 16 results before opening the review file or the scenarios.

## Compare the results

Open [reviewed_15.json](reviewed_15.json) after the independent pass. Match each saved result to `records[].variants[]` by `message_id`. Check disagreements against the original-language text before consulting the English draft. Record uncertain cases separately.

- `source_record_id` links each group to the [first reply](../../../processed/outside1/messages_and_ai_labels.json) and the [round 1 index](../round1/outside1_index.csv).
- `source` distinguishes a writer revision, a writer follow-up, one text combining two passages by the writer, and 13 editorial adaptations. Some edits add facts from the assigned scenario.
- `suggested_annotations` includes the evidence spans. `in_scope_target` retains only the 12 project intents. Check `english_draft` for meaning and the 128-token input limit before running the models.
- Both versions of `outside-073` share one source. The writer's follow-up covers how to top up an account. The edit covers how often a top-up is allowed. Keep the two together when splitting data.

Treat these as review material. Keep versions of each source together, check writer and prompt overlap, and report any later run separately. The original 127 scores and the collection counts stay unchanged.
