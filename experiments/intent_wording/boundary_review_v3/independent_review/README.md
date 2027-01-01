# QuotedScope · Blind reading of the 58 development messages

1 January 2027 · English · provisional decisions only

Open [the comparison](QuotedScope_Blind_Review_58_EN.html) locally to inspect each message, both readings, the reader’s notes and exact evidence. Open cases have equal alternatives. The first option carries no extra weight.

## Findings

| Comparison | Messages | Result |
| --- | ---: | --- |
| One provisional author key | 50 | 50 matched the full set of in-scope intents and states and the number of outside requests. This includes 13 explicitly withheld drafts. |
| Two earlier readings | 8 | All eight primary readings fit an earlier option. Four also carried an uncertainty flag. These are compatibility checks only. |
| Neighbouring request | 58 | All 58 retained the expected topic and state, including the two timing swaps. |
| Twelve main pairs | 24 | On the reader’s primary labels, 11 pairs differed in the target. The address pair had identical labels. |
| Naturalness | 58 | The reader marked all 58 as plausible. A single AI reader cannot validate how people actually write. |

The review found **five decisions**. IDs below are shuffled packet IDs. The first and second columns describe the original materials and the agent’s response. The final column contains recommendations from the subsequent comparison.

| Case | Blind reader | Next decision |
| --- | --- | --- |
| 48 · Activate online or at an ATM | `other` for a question about methods | Compare with [the activation examples](../../../../docs/post_midterm/02_task_and_labels.md#test-cases-for-the-definitions). The project counts help activating the card in hand as `ACTIVE`. Unless a different boundary is justified, treat the method question as current activation help. This could remove the contrast with 22. |
| 08 · Attached bill sufficient for new address | `edit_personal_details ACTIVE`, uncertain | The reader also chose this for the direct request in 35. Hold pair 5. Ask a second person to distinguish evidence of a goal from a request to carry it out. The general question in 39 changes the attachment context too. |
| 20 and 51 · Two receipts and a possible extra debit | `transaction_charged_twice ACTIVE`, uncertain in both | A reported concern about a real order can elicit help before a second debit is confirmed. Keep the concern, a mere receipt duplicate (15), a confirmed charge (09) and a hypothetical question (26) distinct. Rule 2 keeps recovery of a duplicate debit within the problem. |
| 21 · Card in Marrakech | `country_support ACTIVE` | Keep this outside the main comparison. A travel destination can stand for a country. Local merchant acceptance is a different request. |
| 46, 55 and 58 · Possible help with a future refund | `other` in all three. Uncertain only in 58. | The reader also suggested `DEFERRED` in 58. This possibility was absent from the two stored options for that draft, which were `other` and `ACTIVE`. Keep the new alternative in discussion. The wording leaves the time of help open. |

The account check (42) and the customer follow-up (06) both received `DEFERRED`. The overdue refund (04) received `ACTIVE` and the received refund (57) received `FULFILLED`. The phone update stayed current. Removing “so you can reach me” preserved both formal readings (46/55 and 28/37). These observations concern one story and one reader.

## How the comparison was made

- A separate AI agent started without the prior conversation. Its only supplied reading materials were the unmodified [v2 guide](../../../../docs/annotation_guide_v2.md) and the ID-and-message export from the v3 packet. No links, source keys, case numbers or proposed interpretations were supplied. The reader worked in shuffled order. It could recognise similar texts in the same batch. It was not an independent human or a different model family.
- [The prior decisions](author_v3.jsonl) were reconstructed from the saved v3 materials before inspecting the reader output. The 50 single readings comprise 21 pair members and 29 controls. Eight messages from five families had two readings each. This distinction was fixed before comparison. The [original agent output](reader.jsonl) remains unchanged.
- Match each ID to the exact message. Compare the complete unordered mapping of in-scope intent to state, then check the number of `other` requests separately. This comparison does not score the wording of an outside request. Check the neighbour against that row's key, including when its timing deliberately changes. The agent marked 114 matters including 11 outside requests. All 180 evidence extracts occur verbatim in the corresponding messages.
- This is descriptive agreement on selected development drafts. No training, independent human validation, performance estimate or decision to admit a disputed case follows from it. The study guide and all original labels remain unchanged.

## Reproduce

From the local project root with the v3 handoff in place, run with Python 3.12 and the standard library.

```bash
python -m experiments.synthetic_transfer.blind_review_58.compare
python -m unittest -q experiments.synthetic_transfer.blind_review_58.test_compare
```

The script verifies the guide and blind packet digests, reconstructs the author snapshot and validates the reader’s IDs, states and evidence before reporting counts. It requires no network or model calls. It reproduces the comparison of stored readings. A new reader might choose different answers.
