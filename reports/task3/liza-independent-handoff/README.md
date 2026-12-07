# QuotedScope independent handoff

This folder records the independent implementation checks, source audit and synthetic-text experiments developed alongside the main project. It starts from the midterm snapshot [3448b3c](https://github.com/shaico111/QuotedScope/commit/3448b3c2147d18c6047da8211ebff62dcb742a58). The historical 52-message pilot has its own [procedure](../pilot/README.md) and eligibility criteria.

| Start here | Contents |
|---|---|
| [Method and runs](METHOD_AND_RUNS.md) | Experimental decisions, phase-by-phase generation and cost |
| [Generation code and provider logs](STEP3_REPRODUCIBILITY.md) | Historical Python, complete saved API evidence, and offline verification |
| [Audit summary](AUDIT_SUMMARY.md) | What failed, what changed and how much review was completed |
| [Prompt variants](PROMPT_VARIANTS.md) | Submitted text and labeled templates for generation, edits and review |
| [Next-attempt review](NEXT_ATTEMPT_REVIEW.md) and [generation prompt](NEXT_ATTEMPT_GENERATION_PROMPT.md) | Final-20 findings, revised coverage and the standalone writing instructions |
| [AI conversations](AI_CONVERSATIONS.md) | Public transcripts and summaries from completed diagnostic rounds |
| [Version comparison](VERSION_COMPARISON.md) | Which parts of Shai's and Liza's workflows to combine |
| [Step verification](STEP_VERIFICATION.md) | Contract revisions, source-audit fixes, and integration checks for Steps 1–3 |
| [Pre-screen manual trials](PRE_SCREEN_MANUAL_TRIALS.md) | Early ChatGPT and Mistral prompt and edit diagnostics |
| [Research](RESEARCH.md) | Literature, search record and the resulting design decisions |
| [Source audit](SOURCE_AUDIT.md) | Dataset provenance, train reference checks, split restrictions and verification |
| [Protocol](protocol/) | Annotation, generation and response-format contracts |
| [Archive](archive/) | Earlier candidate messages and the original model-screening prompts |
| [Final 20](final20/) | Independent message-only annotation sheets for Shai and Liza |

## Annotate the final 20

1. Each annotator should use their own CSV in `final20/`. Each contains the same 20 unmodified synthetic texts in a different order. Row numbers are local to each sheet.
2. Start from the message alone. Enter a number of intents or mark it unclear. For each intent, record its description, BANKING77 label where attributable, status, polarity, timing and an exact supporting quote. Use Shai's [existing CSV definitions](../../../docs/v2_data_formats.md).
3. Record naturalness and the review time. Where it helps adjudication, note what the bank would need to do, answer or acknowledge, and whether the turn has two genuinely different requests.
4. Freeze the independent sheets before comparing with the assignment key or other reviewers. Use the matched row map only after that point.

The shipped CSVs are blank annotation instruments. The archived texts and model judgments belong to experimental evidence. Human gold, training and evaluation readiness require a separate decision after review.

Run `python3 reports/task3/liza-independent-handoff/verify_handoff.py` from the repository root to check the package. The check uses the standard library and works offline.
