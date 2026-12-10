# Evaluation report

Gold: `C:\GitRepos\QuotedScope\data\pipeline\run1\datasets\dev_eval.jsonl` — 57 standard messages (99 intent instances; k distribution {0: 7, 1: 15, 2: 21, 3: 14}); 28 robustness-subset records excluded from standard metrics.

## Intent detection (standard messages)

| Method | N | Micro-F1 | Macro-F1 (labels present) | Exact set | k-accuracy | Zero-intent FP rate | Zero-intent failure rate | Invalid % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| single-intent | 57 | 0.487 | 0.396 (12/77) | 0.228 (n=57) | 0.263 (n=57) | 7/7 (100%) | 7/7 (100%) | 0/57 (0%) |
| ModelA | 57 | 0.816 | 0.823 (12/77) | 0.579 (n=57) | 0.667 (n=57) | 0/7 (0%) | 0/7 (0%) | 0/57 (0%) |
| ModelA-masked | 57 | 0.844 | 0.823 (12/77) | 0.614 (n=57) | 0.632 (n=57) | 0/7 (0%) | 0/7 (0%) | 0/57 (0%) |
| ModelA-12 | 57 | 0.947 | 0.944 (12/77) | 0.842 (n=57) | 0.842 (n=57) | 0/7 (0%) | 0/7 (0%) | 0/57 (0%) |

Breakdown by gold k (exact set / k-accuracy):

| Method | k=0 | k=1 | k=2 | k=3 |
| --- | --- | --- | --- | --- |
| single-intent | 0.000 (n=7) / 0.000 | 0.867 (n=15) / 1.000 | 0.000 (n=21) / 0.000 | 0.000 (n=14) / 0.000 |
| ModelA | 1.000 (n=7) / 1.000 | 0.867 (n=15) / 0.933 | 0.476 (n=21) / 0.571 | 0.214 (n=14) / 0.357 |
| ModelA-masked | 1.000 (n=7) / 1.000 | 0.933 (n=15) / 0.933 | 0.524 (n=21) / 0.524 | 0.214 (n=14) / 0.286 |
| ModelA-12 | 1.000 (n=7) / 1.000 | 0.933 (n=15) / 0.933 | 0.905 (n=21) / 0.905 | 0.571 (n=14) / 0.571 |

## Attribute tagging (oracle: gold intents)

| Method | Instances | State acc. | 4-state macro-F1 | Decoded status acc. | Decoded polarity acc. | Decoded timing acc. | Contrast-pair acc. | Probe robustness | Invalid % |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| majority | 99 | 0.556 (n=99) | 0.214 (4/4 states) | 0.889 (n=99) | 0.886 (n=88) | 0.705 (n=78) | 0.000 (n=14) | n/a | 0/99 (0%) |
| cue-rules | 99 | 0.747 (n=99) | 0.643 (4/4 states) | 0.949 (n=99) | 0.977 (n=88) | 0.744 (n=78) | 0.143 (n=14) | n/a | 0/99 (0%) |
| B_main | 99 | 0.859 (n=99) | 0.847 (4/4 states) | 0.939 (n=99) | 0.977 (n=88) | 0.872 (n=78) | 0.071 (n=14) | n/a | 0/99 (0%) |
| B_S | 99 | 0.899 (n=99) | 0.892 (4/4 states) | 0.970 (n=99) | 0.977 (n=88) | 0.897 (n=78) | 0.286 (n=14) | n/a | 0/99 (0%) |
| B_CF | 99 | 0.909 (n=99) | 0.908 (4/4 states) | 0.980 (n=99) | 0.977 (n=88) | 0.897 (n=78) | 0.643 (n=14) | n/a | 0/99 (0%) |

**majority — confusion matrix** (rows gold, columns predicted):

| gold \ pred | DONE | DECLINED | NOW | LATER | INVALID | support |
| --- | --- | --- | --- | --- | --- | --- |
| DONE | 0 | 0 | 11 | 0 | 0 | 11 |
| DECLINED | 0 | 0 | 9 | 1 | 0 | 10 |
| NOW | 0 | 0 | 53 | 4 | 0 | 57 |
| LATER | 0 | 0 | 19 | 2 | 0 | 21 |

Accuracy by mention position: 1: 0.520 (n=50), 2: 0.629 (n=35), 3: 0.500 (n=14)

Accuracy by k: 1: 0.667 (n=15), 2: 0.452 (n=42), 3: 0.619 (n=42)

**cue-rules — confusion matrix** (rows gold, columns predicted):

| gold \ pred | DONE | DECLINED | NOW | LATER | INVALID | support |
| --- | --- | --- | --- | --- | --- | --- |
| DONE | 8 | 0 | 3 | 0 | 0 | 11 |
| DECLINED | 2 | 8 | 0 | 0 | 0 | 10 |
| NOW | 0 | 0 | 57 | 0 | 0 | 57 |
| LATER | 0 | 0 | 20 | 1 | 0 | 21 |

Accuracy by mention position: 1: 0.720 (n=50), 2: 0.743 (n=35), 3: 0.857 (n=14)

Accuracy by k: 1: 0.733 (n=15), 2: 0.667 (n=42), 3: 0.833 (n=42)

**B_main — confusion matrix** (rows gold, columns predicted):

| gold \ pred | DONE | DECLINED | NOW | LATER | INVALID | support |
| --- | --- | --- | --- | --- | --- | --- |
| DONE | 7 | 0 | 4 | 0 | 0 | 11 |
| DECLINED | 0 | 10 | 0 | 0 | 0 | 10 |
| NOW | 2 | 0 | 51 | 4 | 0 | 57 |
| LATER | 0 | 0 | 4 | 17 | 0 | 21 |

Accuracy by mention position: 1: 0.900 (n=50), 2: 0.800 (n=35), 3: 0.857 (n=14)

Accuracy by k: 1: 0.933 (n=15), 2: 0.810 (n=42), 3: 0.881 (n=42)

Head diagnostics (gold-applicable instances, raw heads): status: 0.939 (n=99), polarity: 1.000 (n=88), timing: 0.897 (n=78)

**B_S — confusion matrix** (rows gold, columns predicted):

| gold \ pred | DONE | DECLINED | NOW | LATER | INVALID | support |
| --- | --- | --- | --- | --- | --- | --- |
| DONE | 9 | 0 | 2 | 0 | 0 | 11 |
| DECLINED | 0 | 10 | 0 | 0 | 0 | 10 |
| NOW | 1 | 0 | 52 | 4 | 0 | 57 |
| LATER | 0 | 1 | 2 | 18 | 0 | 21 |

Accuracy by mention position: 1: 0.880 (n=50), 2: 0.886 (n=35), 3: 1.000 (n=14)

Accuracy by k: 1: 0.933 (n=15), 2: 0.857 (n=42), 3: 0.929 (n=42)

Head diagnostics (gold-applicable instances, raw heads): status: 0.970 (n=99), polarity: 0.989 (n=88), timing: 0.923 (n=78)

**B_CF — confusion matrix** (rows gold, columns predicted):

| gold \ pred | DONE | DECLINED | NOW | LATER | INVALID | support |
| --- | --- | --- | --- | --- | --- | --- |
| DONE | 10 | 0 | 1 | 0 | 0 | 11 |
| DECLINED | 0 | 10 | 0 | 0 | 0 | 10 |
| NOW | 1 | 0 | 51 | 5 | 0 | 57 |
| LATER | 0 | 1 | 1 | 19 | 0 | 21 |

Accuracy by mention position: 1: 0.960 (n=50), 2: 0.829 (n=35), 3: 0.929 (n=14)

Accuracy by k: 1: 0.933 (n=15), 2: 0.929 (n=42), 3: 0.881 (n=42)

Head diagnostics (gold-applicable instances, raw heads): status: 0.980 (n=99), polarity: 0.989 (n=88), timing: 0.923 (n=78)

## End-to-end

| Method | N | Tuple micro-F1 | Exact tuple-set acc. | Invalid % |
| --- | --- | --- | --- | --- |
| A+B_main | 57 | 0.659 (gold tuples 99) | 0.491 (n=57) | 0/57 (0%) |
| A+B_S | 57 | 0.726 (gold tuples 99) | 0.526 (n=57) | 0/57 (0%) |
| A+B_CF | 57 | 0.737 (gold tuples 99) | 0.509 (n=57) | 0/57 (0%) |

