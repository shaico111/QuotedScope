# Review of 26 replies received after the first handoff

This batch has **26 original replies and 8 edited versions**. The 18 replies in [after_handoff](../after_handoff/) are included once, along with eight new QS-21 replies. The edits add no respondents or submissions. Four edits form designated comparison pairs.

## Independent review

Use [messages.jsonl](messages.jsonl) and the [v2 annotation guide](../../../../docs/annotation_guide_v2.md). Each line contains only `message_id`, `language` and `text`. The file has 21 Hebrew, 11 English and 2 Russian texts.

Give lines 1–17 to one fresh session and lines 18–34 to another. Each session sees only its own lines and the guide. No session sees both versions of the same reply. These are review batches, not train and test splits.

From the repository root, extract the two batches separately.

```sh
head -n 17 data/collection/outside/reviewed_26/messages.jsonl
tail -n 17 data/collection/outside/reviewed_26/messages.jsonl
```

Use this prompt in each session.

> Label each message in its original language using only the supplied text and the v2 guide. Return one record per message_id. For each intent give polarity, time, completion, status and verbatim evidence. For other, return only the intent and evidence. Flag uncertainty and identify what the text leaves open. Do not infer missing facts from a scenario. Save the labels before reading any other project files.

## Compare after both sessions finish

1. Check that the two outputs contain exactly 34 distinct IDs. Join each result to a variant in [reviewed_26.json](reviewed_26.json) by `message_id` under `records[].variants[]`. Each group has one `source_record_id` and either one or two versions.
2. Compare the independent reading with `suggested_annotations` and `in_scope_target`. Record each disagreement with a quote and the applicable rule. A null target indicates incomplete or ambiguous evidence. An empty list would mean no in-scope intent. Text selection is complete. Labels and English translations are provisional.
3. For the four groups marked `comparison_pair`, report which intent or state changed and whether the other intents stayed stable. For the four `edited_copy` groups, check whether the edit clarified the ambiguity and identify facts added from the scenario. Keep all first replies unchanged.
4. Check the English drafts against the source language and the model's 128-token limit before any model run. Report results separately from the original 127 scored messages.

## Provenance and overlap

Use the [first-round index](../after_handoff/index.csv) for the 18 earlier IDs. All eight QS-21 slots belong to one participant, P10. Their `writer` values are null pending a writer code. QS-15 and QS-15B share scenarios, and W07 also appears in the first 142. Keep each source and its variants together in any future split and check for shared writers and prompts. The review batches do not establish independent test coverage.
