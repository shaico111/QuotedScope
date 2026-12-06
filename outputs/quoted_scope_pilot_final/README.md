# QuotedScope final blind pilot

Use the CSV with your name in this folder. Each reviewer independently annotates all 52 messages once. Keep the
item numbers, messages and column names. Save the file as CSV UTF-8. Review each message on its own, even if another
row sounds familiar. Send back only your completed CSV.

## What to enter

1. Enter the number of distinct banking matters as `0`, `1`, `2`, `3` or `unclear`. Skip unused intent blocks.
2. For each intent, enter a short description, the BANKING77 label or `unclear`, the three state attributes and a
   short verbatim evidence span supporting the topic and state. Use notes for unsupported topics, contradictions,
   plausible alternative interpretations and any issue you cannot classify. For an ambiguous state, mark the row
   `unclear` and record the competing interpretations in notes.
3. Rate naturalness and record minutes from reading the message through finishing the row. Liza selects `ok` or
   `not ok`. Shai can additionally use `borderline / ok` or `borderline / not ok`. Both borderline choices are
   borderline for the engineering screen and retain the binary assessment for formal annotation.

| State | Status | Polarity | Timing |
| --- | --- | --- | --- |
| DONE | `done` | `N/A` | `N/A` |
| DECLINED | `open` | `not_want` | `N/A` |
| NOW | `open` | `want` | `now` |
| LATER | `open` | `want` | `later` |

Count a separate resolution or firm refusal when the text expresses a distinct banking matter. Treat greetings and
incidental banking references as context. Past-tense context does not establish completion. A temporary hesitation
does not establish refusal. Identify when the customer wants help from the bank, even if their own action is later.
When a row has a numeric intent count, check that the number of filled intent blocks matches it.

Both original ratings are frozen before agreement is computed. Discuss message and pair validity only at the
separate adjudication step, after the blind submissions are locked. The same ratings supply the engineering screen
and formal blind review. There is no separate rating sheet or scheduled pilot rerating.
