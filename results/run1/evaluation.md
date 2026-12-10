# Evaluation report

Gold: `C:\GitRepos\QuotedScope\data\pipeline\run1\datasets\dev_eval.jsonl` — 56 standard messages (96 intent instances; k distribution {0: 7, 1: 15, 2: 21, 3: 13}); 12 robustness-subset records excluded from standard metrics.

## Intent detection (standard messages)

| Method | N | Micro-F1 | Macro-F1 (labels present) | Exact set | k-accuracy | Zero-intent FP rate | Zero-intent failure rate | Invalid % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| single-intent | 56 | 0.487 | 0.391 (12/77) | 0.232 (n=56) | 0.268 (n=56) | 7/7 (100%) | 7/7 (100%) | 0/56 (0%) |
| ModelA | 56 | 0.830 | 0.842 (12/77) | 0.589 (n=56) | 0.679 (n=56) | 0/7 (0%) | 0/7 (0%) | 0/56 (0%) |
| ModelA-masked | 56 | 0.859 | 0.842 (12/77) | 0.625 (n=56) | 0.643 (n=56) | 0/7 (0%) | 0/7 (0%) | 0/56 (0%) |
| ModelA-12 | 56 | 0.945 | 0.940 (12/77) | 0.839 (n=56) | 0.839 (n=56) | 0/7 (0%) | 0/7 (0%) | 0/56 (0%) |

Breakdown by gold k (exact set / k-accuracy):

| Method | k=0 | k=1 | k=2 | k=3 |
| --- | --- | --- | --- | --- |
| single-intent | 0.000 (n=7) / 0.000 | 0.867 (n=15) / 1.000 | 0.000 (n=21) / 0.000 | 0.000 (n=13) / 0.000 |
| ModelA | 1.000 (n=7) / 1.000 | 0.867 (n=15) / 0.933 | 0.476 (n=21) / 0.571 | 0.231 (n=13) / 0.385 |
| ModelA-masked | 1.000 (n=7) / 1.000 | 0.933 (n=15) / 0.933 | 0.524 (n=21) / 0.524 | 0.231 (n=13) / 0.308 |
| ModelA-12 | 1.000 (n=7) / 1.000 | 0.933 (n=15) / 0.933 | 0.905 (n=21) / 0.905 | 0.538 (n=13) / 0.538 |

## Attribute tagging (oracle: gold intents)

| Method | Instances | State acc. | 4-state macro-F1 | Decoded status acc. | Decoded polarity acc. | Decoded timing acc. | Contrast-pair acc. | Probe robustness | Invalid % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| majority | 96 | 0.552 (n=96) | 0.214 (4/4 states) | 0.885 (n=96) | 0.882 (n=85) | 0.707 (n=75) | 0.000 (n=6) | n/a | 0/96 (0%) |
| cue-rules | 96 | 0.740 (n=96) | 0.642 (4/4 states) | 0.948 (n=96) | 0.976 (n=85) | 0.733 (n=75) | 0.167 (n=6) | n/a | 0/96 (0%) |
| B_main | 96 | 0.854 (n=96) | 0.846 (4/4 states) | 0.938 (n=96) | 0.976 (n=85) | 0.867 (n=75) | 0.167 (n=6) | n/a | 0/96 (0%) |
| B_S | 96 | 0.896 (n=96) | 0.891 (4/4 states) | 0.969 (n=96) | 0.976 (n=85) | 0.893 (n=75) | 0.000 (n=6) | n/a | 0/96 (0%) |
| B_CF | 96 | 0.906 (n=96) | 0.907 (4/4 states) | 0.979 (n=96) | 0.976 (n=85) | 0.893 (n=75) | 0.667 (n=6) | n/a | 0/96 (0%) |

**majority — confusion matrix** (rows gold, columns predicted):

| gold \ pred | DONE | DECLINED | NOW | LATER | INVALID | support |
| --- | --- | --- | --- | --- | --- | --- |
| DONE | 0 | 0 | 11 | 0 | 0 | 11 |
| DECLINED | 0 | 0 | 9 | 1 | 0 | 10 |
| NOW | 0 | 0 | 51 | 3 | 0 | 54 |
| LATER | 0 | 0 | 19 | 2 | 0 | 21 |

Accuracy by mention position: 1: 0.531 (n=49), 2: 0.618 (n=34), 3: 0.462 (n=13)

Accuracy by k: 1: 0.667 (n=15), 2: 0.452 (n=42), 3: 0.615 (n=39)

**cue-rules — confusion matrix** (rows gold, columns predicted):

| gold \ pred | DONE | DECLINED | NOW | LATER | INVALID | support |
| --- | --- | --- | --- | --- | --- | --- |
| DONE | 8 | 0 | 3 | 0 | 0 | 11 |
| DECLINED | 2 | 8 | 0 | 0 | 0 | 10 |
| NOW | 0 | 0 | 54 | 0 | 0 | 54 |
| LATER | 0 | 0 | 20 | 1 | 0 | 21 |

Accuracy by mention position: 1: 0.714 (n=49), 2: 0.735 (n=34), 3: 0.846 (n=13)

Accuracy by k: 1: 0.733 (n=15), 2: 0.667 (n=42), 3: 0.821 (n=39)

**B_main — confusion matrix** (rows gold, columns predicted):

| gold \ pred | DONE | DECLINED | NOW | LATER | INVALID | support |
| --- | --- | --- | --- | --- | --- | --- |
| DONE | 7 | 0 | 4 | 0 | 0 | 11 |
| DECLINED | 0 | 10 | 0 | 0 | 0 | 10 |
| NOW | 2 | 0 | 48 | 4 | 0 | 54 |
| LATER | 0 | 0 | 4 | 17 | 0 | 21 |

Accuracy by mention position: 1: 0.898 (n=49), 2: 0.794 (n=34), 3: 0.846 (n=13)

Accuracy by k: 1: 0.933 (n=15), 2: 0.810 (n=42), 3: 0.872 (n=39)

Head diagnostics (gold-applicable instances, raw heads): status: 0.938 (n=96), polarity: 1.000 (n=85), timing: 0.893 (n=75)

**B_S — confusion matrix** (rows gold, columns predicted):

| gold \ pred | DONE | DECLINED | NOW | LATER | INVALID | support |
| --- | --- | --- | --- | --- | --- | --- |
| DONE | 9 | 0 | 2 | 0 | 0 | 11 |
| DECLINED | 0 | 10 | 0 | 0 | 0 | 10 |
| NOW | 1 | 0 | 49 | 4 | 0 | 54 |
| LATER | 0 | 1 | 2 | 18 | 0 | 21 |

Accuracy by mention position: 1: 0.878 (n=49), 2: 0.882 (n=34), 3: 1.000 (n=13)

Accuracy by k: 1: 0.933 (n=15), 2: 0.857 (n=42), 3: 0.923 (n=39)

Head diagnostics (gold-applicable instances, raw heads): status: 0.969 (n=96), polarity: 0.988 (n=85), timing: 0.920 (n=75)

**B_CF — confusion matrix** (rows gold, columns predicted):

| gold \ pred | DONE | DECLINED | NOW | LATER | INVALID | support |
| --- | --- | --- | --- | --- | --- | --- |
| DONE | 10 | 0 | 1 | 0 | 0 | 11 |
| DECLINED | 0 | 10 | 0 | 0 | 0 | 10 |
| NOW | 1 | 0 | 48 | 5 | 0 | 54 |
| LATER | 0 | 1 | 1 | 19 | 0 | 21 |

Accuracy by mention position: 1: 0.959 (n=49), 2: 0.824 (n=34), 3: 0.923 (n=13)

Accuracy by k: 1: 0.933 (n=15), 2: 0.929 (n=42), 3: 0.872 (n=39)

Head diagnostics (gold-applicable instances, raw heads): status: 0.979 (n=96), polarity: 0.988 (n=85), timing: 0.920 (n=75)

## End-to-end

| Method | N | Tuple micro-F1 | Exact tuple-set acc. | Invalid % |
| --- | --- | --- | --- | --- |
| A+B_main | 56 | 0.670 (gold tuples 96) | 0.500 (n=56) | 0/56 (0%) |
| A+B_S | 56 | 0.739 (gold tuples 96) | 0.536 (n=56) | 0/56 (0%) |
| A+B_CF | 56 | 0.750 (gold tuples 96) | 0.518 (n=56) | 0/56 (0%) |

