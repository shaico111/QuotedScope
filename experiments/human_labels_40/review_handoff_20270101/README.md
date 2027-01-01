# 40-message review handoff (2027-01-01)

**Status:** reviewer discussion finished for all 12 discrepancies; 11 user-reviewed decisions and 1 explicitly unresolved case. Pending team verification and formal lock. This is not independent gold, a scored dataset, or a change to the v2 definitions. No AI labels or model predictions were consulted for the adjudication, and no comparison or training has been run.

## Files and provenance

- `reviewer_A.json`, `reviewer_B.json`, `reviewer_C.json`: 70 source annotation assignments (separate files; see `reviewer_manifest.json` for counts and method mapping), 40 opaque H-IDs, three opaque reviewers A/B/C. The original count, topic-state slots, repeated topics, missing selections and noncanonical flags are retained (English codes only). Null means a missing or nonapplicable selection per its status, not a newly assigned label. The raw workbooks and free-text notes are not reproduced.
- `adjudication_decisions.json`: all 12 reviewed discrepancies, with the explicit user-selected or accepted decisions, English rationale and evidence caveats. H04 remains unresolved; its two identifiable components are retained without inventing the first operation or count. H24 was initially unresolved and is now a user-reviewed decision after discussion. No hidden answer key is included.
- `coverage.json`: one record per H-ID; distinguishes discussed, unresolved, agreement without adjudication, and single-review-only cases. It is not a merged reference-label set.

All 70 input rows matched their English texts in the already published outside1 dataset exactly. The 40 H-IDs identify 40 distinct public-source records; the source dataset bytes match the previously recorded snapshot sha256. The private mapping to source IDs, original-language texts, author identities, personal records, reviewer names, raw workbook notes, and model outputs are intentionally excluded. The original source data was not copied or modified.

## Annotation method

| Opaque reviewer | Assignments | Recorded method |
| --- | ---: | --- |
| A | 20 | First 10 without recorded AI assistance; next 10 AI-suggested and human-confirmed or corrected |
| B | 25 | AI-assisted |
| C | 25 | Method unconfirmed; damaged workbook mechanically recovered without changing decisions |

The 40 messages have 20 single-review, 10 double-review and 10 triple-review cases (70 assignments). Of the 20 multiple-review cases, 8 had full agreement before adjudication and 12 differed. The eight agreements and twenty single-review decisions were not automatically declared gold. Reviewer A completed discussion of the 12 differences: 11 accepted decisions and 1 unresolved H04. H29, H31 and H07 have explicit evidence caveats; verify these rather than treating the selected interpretation as uniquely correct. Expert-comment exposure before the decision is recorded per case.

Reviewer independence and any possible self-authorship overlap still require verification; the mechanically recovered records do not assert human-only annotation. Do not infer an independent-human accuracy score or compare model predictions yet. No data was relabelled retrospectively, and the v2/frozen test remains unchanged.

## Gate before any run

Before any generation/training or scoring: Shai must check the completed annotation handoff; Shai and Claude must resolve or explicitly defer the open issues in the 40-message review and the 12 GP situation-card decisions. If agreement requires another decision from the reviewer, wait until the reviewer is available. Only then consider a formal lock and run under the separately authorized scope; this commit itself authorizes no run.

The already published [12-card review](../../generation_pilot/situation_review_20270101.md) is a separate decision log, not part of this 40-message annotation set.
