# BANKING77 source audit

## Provenance

- Dataset: BANKING77 by Casanueva et al. (2020), distributed by PolyAI. Dataset revision: `1846984189f2bc0ac51c6fc3a600fa9e1714e0c6`. The dataset card declares CC BY 4.0. The audit preserved source text, official labels, and official test membership. QuotedScope adds its own state definitions and generates separate candidate text. [Dataset card](https://huggingface.co/datasets/PolyAI/banking77) · [Paper](https://arxiv.org/abs/2003.04807) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- Baseline: `shaico111/QuotedScope` at `3448b3c2147d18c6047da8211ebff62dcb742a58`. The local audit adopted the inherited source assignments after independently checking row IDs, indices, raw class metadata, manifest hashes, and duplicate evidence. [Pinned partition report](https://github.com/shaico111/QuotedScope/blob/3448b3c2147d18c6047da8211ebff62dcb742a58/reports/task2_partition.md) · [Pinned manifest metadata](https://github.com/shaico111/QuotedScope/blob/3448b3c2147d18c6047da8211ebff62dcb742a58/data/manifests/manifest_meta.json)

## Pool and overlap results

| Pool | Original rows | Inherited eligible | Locally recommended eligible |
| --- | ---: | ---: | ---: |
| train | 9,005 | 8,991 | 8,991 |
| dev_tune | 519 | 519 | 519 |
| dev_eval | 479 | 478 | 478 |
| test | 3,080 | 2,972 | 2,970 |

All 13,083 rows and 77 labels are accounted for. Independently reproduced 12 exact and 250 additional near-duplicate pairs and 218 non-singleton components. The search used NFKC, case and whitespace normalization, and a character 5-gram Jaccard threshold of 0.8 for near pairs. No recorded edge crosses train, dev_tune, and dev_eval. Eleven exact/near pairs have different official labels. A similarity signal alone does not establish a label error.

Two further test rows were locally held for future generation because their connected duplicate components reach development indirectly. The official benchmark still contains 3,080 rows. Its reported train overlap covers 92 distinct test rows with a direct exact or near relation. No downstream score effect was measured.

The audit exported optional references internally for 154 train and 154 dev_tune rows, all drawn from existing source text. It documented three train-only topic-anchor overrides at Step 2. The final independent 20 used three later train-anchor overrides with separate pinned row checks. Eligibility is a source-integrity judgment. It does not certify that a topic–state combination is feasible or that a generated record is acceptable.

### Why three Step 2 anchors were overridden

The handoff normally selects references deterministically by source ID, using different duplicate components for the two candidates available per label and selection pool. The following train-only changes improved the banking meaning of the examples. Source text, labels and partitions were preserved.

| BANKING77 topic | Selected train references | What changed |
| --- | --- | --- |
| `verify_source_of_funds` | `tr-06488`, `tr-06503` | The selected examples explicitly concern verifying source-of-funds evidence. The defaults could read as questions about where money came from. |
| `card_about_to_expire` | `tr-09516`, `tr-09526` | The selected references explicitly establish expiry, addressing a default about express fees. The DECLINED state is still deferred for this topic. |
| `apple_pay_or_google_pay` | `tr-09645`, `tr-09647` | The selected examples anchor the wallet as a top-up method and avoid an example that combined wallet context with failed funding. |

These source examples still need a separate scenario and state-feasibility check. Do not infer the generated speech act from the source question form or event date.

## Test access and contamination boundaries

The pinned official test bytes were read programmatically for leakage and integrity checks. Earlier baseline reports containing a few examples were read during context gathering. Some test labels also affect the inherited conflicting-label filter: four train sources and one dev_eval source are excluded through a near neighbor with a different official test label. That policy was retained and disclosed. The test-label-independent alternative was diagnostic.

No official test utterance was selected as a demonstration, style reference, or prompt anchor in these batches. The inspected topic-boundary signals use train/dev_tune evidence, and the final 20 use training anchors. Reference retrieval checks the selected pool but is not access-control encryption. Neither the audit nor that guard establishes complete test blindness or a model-performance result.

## Replay and limitations

- Step 2 historically passed 21 software tests and two complete audit runs with equal stable hashes. The local runner reproduced all reported pairs and components. The correctness review also replayed the upstream duplicate/allocation functions with no pair, pool, or test-family mismatch. It did not run the upstream network/download/write entry point. [Pinned upstream partition implementation](https://github.com/shaico111/QuotedScope/blob/3448b3c2147d18c6047da8211ebff62dcb742a58/scripts/task2_partition.py)
- The independent Step 2 archive used Python 3.13.2 and PyArrow 22.0.0, with the inherited manifests under `inputs/manifests/` and the pinned Parquet bytes staged under `inputs/raw/`. The reference commands were `python3.13 -B run_step2.py` and `python3.13 -B verify_step2.py` from the local Step 2 package, after installing its requirements and staging those inputs. These are historical procedures. This handoff report alone is not the complete runnable archive.
- Pin the original bytes for a replay. Train SHA-256: `8dc89b87a188509c42cce5a086e8f7c1ff4a225bdd9ae3f23e6cdfa5806e363a`. Test SHA-256: `1f40f777c33f0edfa6c530ff84fe2878db6490838c12d22d036f626948905341`. [Pinned train Parquet](https://huggingface.co/datasets/PolyAI/banking77/resolve/1846984189f2bc0ac51c6fc3a600fa9e1714e0c6/data/train-00000-of-00001.parquet) · [Pinned test Parquet](https://huggingface.co/datasets/PolyAI/banking77/resolve/1846984189f2bc0ac51c6fc3a600fa9e1714e0c6/data/test-00000-of-00001.parquet)

- The pinned upstream development-overlap check uses a Python `assert`. A diagnostic fixture was rejected in normal execution and passed with optimization level 2, which disables assertions. The original default-mode replay on the pinned data reproduced the reported partitions and duplicate checks. Use an explicit exception if the upstream guard must hold under optimized execution. [Pinned guard](../../../scripts/task2_partition.py#L225)

This document summarizes the Step 2 revision 0.2 report, correctness review, test-access log and verification record. No raw dataset rows are reproduced in this report.
