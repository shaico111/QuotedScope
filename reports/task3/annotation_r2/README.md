# Task 3 - blind annotation of the timing batch

You each annotate the same customer messages, in a different order, **independently and blind**.

- Annotate on your own. Do **not** discuss the messages and do **not** open `data/generated/` until both of you are done
  (it contains the intended labels).
- Follow `docs/annotation_guide.md` (draft).
- Fill in your file: `annotation_shai.csv` (Shai) or `annotation_liza.csv` (Liza). Leave `item_no` and `message` unchanged.
- Allowed values:
  - `n_intents`: 0, 1, 2, 3 or unclear
  - `iN_label`: one of the 77 BANKING77 labels, or unclear
  - `iN_status`: done / open
  - `iN_polarity`: want / not_want / N/A
  - `iN_timing`: now / later / N/A
  - `naturalness`: ok / not ok
- `iN_description` and `iN_evidence_span` are free text (shortest supporting span).
- Write `minutes_spent` for every message (time from first reading to finished annotation).
- When done, save the CSV and tell Claude.

**Pre-review (2026-12-06):** Claude read all 28 accepted messages before this package was made and kept only the 8 it would accept itself (coherent, realistic, labels clearly supported). Reasons for the 20 rejected: `reports/task3/annotation_round1_findings.md`.

> **SUPERSEDED (2026-12-06):** do not annotate. The eligibility pilot (`../pilot/`) replaces the remaining timing-batch annotation.
