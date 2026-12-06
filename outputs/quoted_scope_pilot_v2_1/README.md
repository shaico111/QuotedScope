# QuotedScope blind pilot review

**Historical package.** This round is stopped. Use the [project handoff](../../docs/HANDOFF.md) for current status. The instructions below are preserved with the blank workbooks for traceability.

Each reviewer fills their own workbook once. Read each message independently and follow the existing [annotation
guide](../../docs/annotation_guide.md). Keep the item numbers and message text as supplied.

- For each message, enter the intent count, your annotation for each intent, naturalness, and time spent in minutes.
  Use `N/A` for inapplicable intent attributes and `unclear` where the guide calls for it. Use notes for ambiguity or
  awkward phrasing when helpful.
- **Liza:** choose `ok` or `not ok` for naturalness.
- **Shai:** choose `ok` for clearly natural wording and `not ok` for clearly unnatural wording. If the wording is
  borderline, choose `borderline / ok` or `borderline / not ok` to record your binary judgement in the same cell.
  Both borderline choices count as borderline for the engineering screen.

### Before you start

- Treat greetings and incidental background as context. Count each distinct banking matter once, including a
  separately reported resolution or firm refusal.
- Separate the banking topic from the customer's current stance. Past timing alone does not show a resolution.
  A temporary hesitation does not establish a firm refusal. For timing, check what the customer wants from the bank
  and when. A request for instructions in this contact can concern an action the customer plans to take later.
- Use `unclear` and a short note when the wording supports multiple plausible interpretations. Explain anything
  unsupported by the label list in notes. Copy a short, verbatim evidence span supporting both topic and state,
  and double-check that the number of filled intent blocks matches a numeric intent count.
- Judge each message on its own. Several messages use similar wording, so another row's interpretation can bias yours.

Save the completed workbook and return it independently. The same ratings supply the engineering screen and formal
blind review, so there is no separate rating sheet or scheduled rerating pass.
