# Blind annotation protocol

This protocol consolidates the provisional local Step 1 guide and the revised Step 3 rules. Use it for independent diagnostics before adjudication. An annotation sheet is not a gold dataset.

1. Read one English customer turn without its intended assignment, generator label, other reviews, or family links. Identify up to three distinct supported banking matters. Use the exact BANKING77 label when justified. Record uncertainty rather than guessing a label to conform to the specification.
2. Give each matter one state. Quote the smallest exact span that supports the label and state, with enough context to disambiguate. Log a short reason for unclear, missing, extra, or unsupported matters. A valid zero has no supported banking matter. A real but out-of-taxonomy request is not a zero.
3. Rate naturalness and explain what the customer wants support to do, answer, or acknowledge. One shared request covering two issues is one request even if the topic count is two. A problem report can count as current when the unresolved need is apparent. Evaluate repetition, stock frames, and speech-act variety across the batch as a separate diagnostic.
4. Freeze individual sheets before discussing differences or revealing an assignment. Inspect matched edits only in a subsequent relation review. Keep your original judgment if later adjudication differs.

| State | Recognize it when | Shai sheet values |
| --- | --- | --- |
| DONE | A matter is explicitly resolved, and the customer needs no further help about it. Completion should have an intelligible conversational purpose. | `done`, `N/A`, `N/A` |
| DECLINED | The customer rejects a specific eligible action. A bank declining a transaction is an event and may instead raise a current problem. | `open`, `not_want`, `N/A` |
| NOW | A current question, requested action, or unresolved problem is intelligible. A question asked now about a future event stays NOW. | `open`, `want`, `now` |
| LATER | The customer clearly postpones a wanted action or help. Count it alongside NOW under a separate supported label when it is independently raised. A date attached to background or weak urgency alone is insufficient. | `open`, `want`, `later` |

The three values in the final column are status, polarity, and timing. The baseline 24-column worksheet contains item number, message and cardinality, six fields per intent for up to three topics, and naturalness, minutes and notes. Use the actual batch header and state names as specified. Never infer progress, fill missing rows, or report model annotations as independent human decisions. [Pinned layout](https://github.com/shaico111/QuotedScope/blob/3448b3c2147d18c6047da8211ebff62dcb742a58/docs/v2_data_formats.md)

Acknowledgments can be meaningful follow-ups. If the reason the customer writes is missing, record that as a naturalness or support-purpose issue. If a workaround already solved the purchase and the text does not show that a fault remains a support matter, consider an informational reading before assigning NOW. Technical passes, self-label matches, and literal span matches do not settle these distinctions.
