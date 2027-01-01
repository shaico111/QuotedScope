# Boundary diagnostic review — final V3 handoff

**1 January 2027 · development review only · not model test results**

This directory records the final source owner's V3 synthetic package, the separately shuffled 58-message reader input, the independent AI reader's archived output and comparison, and an English companion describing the 12 interactive review decisions and generation rules. The 18 triplet examples and 58 boundary variants are artificial scenarios: 24 main pair members and 34 additional controls. They are not independent customer data, do not replace the locked test, and must not be admitted to training or scoring solely because they appear here.

## Start here

- [English companion](QUOTEDSCOPE_BOUNDARY_REVIEW_V3_HANDOFF_EN.md): author decisions, exact versions, why each change was made, new generation rules, and reviewer caveats.
- [V3 source bundle](QuotedScope_Synthetic_Transfer_v3_EN.zip): exact 15-member owner archive containing fixture JSON, protocol, task brief, public sources and offline checks. It was verified byte-for-byte against the source owner's saved files. Its replay script concerns the historical outside1 aggregate, not trained-model predictions for these 12 boundary pairs.
- [Shuffled blind reader packet](QuotedScope_Blind_Review_58_EN.jsonl): 58 unique `record_id` / `message` rows, no labels or case mapping. Give only this file and the fixed v2 guide to a fresh reader; do not show the companion, reader output, author mapping, or comparison before that reader's responses are saved.
- [Independent comparison report](independent_review/QuotedScope_Blind_Review_58_EN.html): download and open locally to use its offline filter. No network calls; not a trained-model performance report.
- [Independent AI reader output](independent_review/reader.jsonl) and [author's V3 key snapshot](independent_review/author_v3.jsonl): 58 rows apiece with identical packet IDs, and exact source text alignment in the author snapshot. Prior key alternatives remain explicit.
- [Independent review README](independent_review/README.md): source-owner methods and caveats (relative paths refer to the original reproducibility layout described below).

The previously published [boundary_labels_liza.jsonl](https://github.com/shaico111/QuotedScope/blob/220678e1d33238501a56e70e9916f29990a15546/experiments/intent_wording/boundary_labels_liza.jsonl) remains untouched. That file has 24 original V2 IDs and per-text hashes, not 58 revised V3 records. Do not join original annotations to rewritten messages by ID alone. The V3 archive contains exactly 22+2 core IDs retained from the earlier review plus separate controls and wording changes. The 58 shuffled IDs are mapped in `author_v3.jsonl`. The older `scope.jsonl` role-* cases are another dataset.

## Reproduced findings

On the archived independent AI reader comparison, without training or using new model predictions:

| Check | Result |
|---|---:|
| Technical/source tests | 24/24 |
| Source + independent comparison tests | 29/29 |
| Single proposed key incl. outside-request count | 50/50 (13 previously withheld) |
| Two candidate readings: compatibility only | 8/8 (4 flagged uncertain) |
| Neighbor topic/state retained | 58/58 |
| Main pairs where reader's primary target differs | 11/12 |
| Evidence excerpts verified verbatim | 180/180 |
| Intents/readings marked | 114 incl. 11 outside requests |
| Naturalness by this reviewer | 58/58 marked plausible |

The reader was a separate AI agent with the v2 guide and shuffled ID/message-only input; **not an independent human, human gold, or a different verified model family**. The 50 single-key matches are descriptive agreement on selected drafts, not accuracy, and include 13 intentionally withheld items. The 8/8 checks only say the primary reading fit an earlier candidate; four uncertain items and a new DEFERRED possibility remain open. The address pair did not flip under the reader's primary labels. Neither this report nor the companion resolves pending annotation policy or authorizes a new training run.

## Reproduce offline in a scratch checkout

These original files retain exactly the source owner's names and code. The relocation into this branch subfolder intentionally does not modify their imports. To reproduce, first obtain a scratch checkout of `analysis/intent-wording` or the original analysis base (3f16c5ee573e3da7be7645d9dfcb367701159d0e), and copy the handoff directory outside that checkout if needed. Extract the V3 ZIP into the scratch repository root so it creates `experiments/synthetic_transfer/`. Copy the six files in `independent_review/` to `experiments/synthetic_transfer/blind_review_58/` (directory name matters). Then, from the scratch repository root, with Python 3.12 and standard-library-compatible project imports:

```sh
python -B -m unittest -q experiments.synthetic_transfer.test_handoff
python -B -m unittest -q experiments.synthetic_transfer.test_handoff experiments.synthetic_transfer.blind_review_58.test_compare
python -B -m experiments.synthetic_transfer.blind_review_58.compare
```

No network, API, GPU, or new model inference is necessary. The checker verifies the v2 guide and blind packet hashes, compares archived reader data and exact evidence, and reproduces counts. The report HTML locally includes an offline search/filter. The original guide in the source-owner review has SHA-256 `120cd53010453de44e4053dbb7f0497336b370b639bf2b2e3aec9154cb563c59`.

## Exact source artifact digests (SHA-256)

| File | SHA-256 |
|---|---|
| QuotedScope_Synthetic_Transfer_v3_EN.zip | cfc2b9fd4c34fc7d7a06d7b36990c6c1574fa2beb12d74b61c9f606963ac832a |
| QuotedScope_Blind_Review_58_EN.jsonl | 028c907183d47c8112eea5ba7c0c58b4d3a84f5d9b2848d6c942e5b368e3434f |
| independent_review/README.md | 4ae795903a2dbbee33d3899c0cb05ab919e872678c3fddd94c489d34cd7b1572 |
| independent_review/author_v3.jsonl | 79cee95a9588d147251ade5df893e0f73564389e8cef8441db73bf407d6adc56 |
| independent_review/reader.jsonl | 333fa4b33cae35f63aaf4c395c289b9d0d32d6d34122fa5cb4d9221e292c7f05 |
| independent_review/compare.py | 9c42b0dfee54f8ca72ce974808aeab4d3ce58c171aae8452e9ed7534dd6d0bd6 |
| independent_review/test_compare.py | a445c0e0e8f104d61b87b7a1b7ead2b49c2aab948504f3e10ae990a76984017e |
| independent_review/QuotedScope_Blind_Review_58_EN.html | 5904df2833a710dde819b87798a36e00dc8b75f583695fb666f1a4170c98dcf0 |

All eight input artifacts retain exact bytes; no source text was redacted or rewritten. The English companion file SHA-256 is `f2bb3793e24a02eab33b14139f145dd10eec7bb9d45ce554ab0c8898b926f5d1`. The manifest and English companion are additional explanatory documents. The directory contains no participant records, credentials, private links, trained-model predictions for the boundary examples or model weights. No locked test artifact, original labels, existing data or PR was changed.
