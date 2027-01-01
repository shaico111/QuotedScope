# Run 2 supplementary checks

Reproduce with `python -m scripts.verify_release --supplement`. All calculations use the frozen predictions. The extra analyses were made after scoring. They leave the two primary tests unchanged.

Intervals use 10,000 paired percentile bootstrap draws with seed 13, resampling messages or intact pairs. They hold training runs and authors fixed. The exploratory comparisons have no adjustment for multiple testing.

## Both messages correct

Each arm averages five runs per architecture and gives att and pipeline equal weight. The planned six-action view keeps action edits and scores only the six action labels. All other rows score the complete messages. Mixed means each message in the pair contains at least two distinct states. UNWANTED can occur in either message.

| View | Pairs | S | CF | CF − S | 95% interval |
|---|---|---|---|---|---|
| Primary | 47 | 0.597872 | 0.682979 | +0.085106 | [0.023404, 0.146809] |
| Planned six actions | 28 | 0.635714 | 0.707143 | +0.071429 | [0.000000, 0.146518] |
| Exploratory single topic | 9 | 0.555556 | 0.766667 | +0.211111 | [0.022222, 0.411111] |
| Exploratory multiple topics | 38 | 0.607895 | 0.663158 | +0.055263 | [-0.002632, 0.113158] |
| Exploratory mixed states | 28 | 0.546429 | 0.607143 | +0.060714 | [-0.014286, 0.132143] |
| Exploratory with UNWANTED | 13 | 0.476923 | 0.623077 | +0.146154 | [0.046154, 0.269231] |
| Exploratory without UNWANTED | 34 | 0.644118 | 0.705882 | +0.061765 | [-0.011765, 0.138235] |

There are 9 one-topic, 27 two-topic and 11 three-topic pairs. Only 18 pairs occur in both the action and mixed subsets. The action interval reaches zero. The subgroup intervals alone cannot establish a difference between subgroups.

The 9 single-topic pairs account for 19 of 40 net extra correct pair decisions (47.5%) across both architectures and five seeds. This is an arithmetic breakdown of the observed gain. Each pair is counted ten times. The interval for the multiple-topic subset includes zero.

### RQ2 by matched training seed

Each row averages att and pipeline on the same 47 pairs. These point estimates share test examples. They cannot be treated as five independent test sets.

| Seed | S | CF | CF − S |
|---|---|---|---|
| 13 | 0.606383 | 0.648936 | +0.042553 |
| 21 | 0.595745 | 0.691489 | +0.095745 |
| 42 | 0.617021 | 0.702128 | +0.085106 |
| 87 | 0.585106 | 0.680851 | +0.095745 |
| 100 | 0.585106 | 0.691489 | +0.106383 |

The mean of the five differences is +0.085106.

## E3 and the decision threshold

The lambda-zero topic and tuple thresholds differ in 8 of 10 runs. The first row uses saved E3 thresholds. The second uses the tuple thresholds from final_models.json on the same 101 standard messages.

| Topic F1, att minus lambda zero | Difference | 95% interval |
|---|---|---|
| Recorded E3 | -0.006319792 | [-0.013519240, -0.000001474] |
| Sensitivity | -0.003153360 | [-0.013340215, 0.006116480] |

The recorded upper bound rounds to zero at four decimals. The sensitivity interval includes zero. These data give little support for a stable advantage.

## Qwen and the three-topic limit

Counts cover all 219 messages. F1 uses the 101 standard messages. The hypothetical strict rule treats a decoded list longer than three as an invalid, empty prediction. It cannot reconstruct the original raw replies.

| Prompt | Over three | Recorded invalid | Strict invalid | Recorded tuple F1 | Strict tuple F1 |
|---|---|---|---|---|---|
| qwen zero-shot | 9 | 25 | 34 | 0.262108 | 0.244776 |
| qwen few-shot | 2 | 14 | 16 | 0.439024 | 0.439024 |

## E5 topic omissions

The 32 standard UNWANTED or REVERSAL mentions each contribute five predictions. Only an absent topic counts as a miss here. A wrong state on a detected topic is a separate error.

| System | Missed / predictions |
|---|---|
| reg S | 11/160 |
| reg CF | 5/160 |
| att S | 0/160 |
| att CF | 1/160 |
| pipeline S | 8/160 |
| pipeline CF | 4/160 |

## Next steps and false activations

Exact accuracy compares sets of topic and next-step pairs. FULFILLED and REFUSED_CLOSED require no step. An invalid answer is wrong. False activation counts nonempty outputs on empty gold messages. Each of the five standard and two author-written empty messages appears once per run, so the repeated predictions are dependent.

| System | Standard accuracy | Standard false | Author accuracy | Author false |
|---|---|---|---|---|
| pipeline S | 0.8752 | 1/25 | 0.3167 | 0/10 |
| pipeline CF | 0.8832 | 0/25 | 0.4167 | 0/10 |
| att S | 0.8594 | 0/25 | 0.2833 | 0/10 |
| att CF | 0.9010 | 0/25 | 0.3750 | 0/10 |
| reg S | 0.8198 | 1/25 | 0.2250 | 0/10 |
| reg CF | 0.8634 | 0/25 | 0.2583 | 0/10 |
| words S | 0.5050 | 0/5 | 0.3333 | 0/2 |
| words CF | 0.5149 | 0/5 | 0.3750 | 0/2 |
| words x topic S | 0.4950 | 0/5 | 0.3333 | 0/2 |
| words x topic CF | 0.5545 | 0/5 | 0.4167 | 0/2 |
| haiku zero-shot | 0.9703 | 0/5 | 0.9167 | 0/2 |
| haiku few-shot | 0.9703 | 0/5 | 0.9167 | 0/2 |
| qwen zero-shot | 0.1188 | 2/5 | 0.1250 | 0/2 |
| qwen few-shot | 0.3069 | 0/5 | 0.2500 | 0/2 |

## State errors with gold topics supplied

The denominator includes every true topic once per run. A single wrong state can affect more than one dimension.

| Split | System | Polarity accuracy | Time accuracy | Completion accuracy |
|---|---|---|---|---|
| Standard | att CF | 0.9855 | 0.9888 | 0.9821 |
| Standard | pipeline CF | 1.0000 | 0.9721 | 0.9687 |
| Standard | reg CF | 0.9844 | 0.9765 | 0.9922 |
| Authors | att CF | 0.8842 | 0.7158 | 0.7737 |
| Authors | pipeline CF | 0.9579 | 0.7158 | 0.7579 |
| Authors | reg CF | 0.8368 | 0.7105 | 0.7211 |

With gold topics, att CF predicts ACTIVE in 64/81 wrong state decisions on the 24 author messages across five runs.

With matching end-to-end topics, att CF predicts ACTIVE in 54/71 wrong state decisions on the 24 author messages across five runs.

## Exploratory comparison on 24 author-written messages

The same message indices are sampled for both systems. F1 is computed per run and then averaged. These messages come from the project authors. The intervals describe this small sample and do not measure performance on customer traffic.

| System or comparison | Tuple F1 or difference | 95% interval |
|---|---|---|
| Haiku zero-shot | 0.947368 | [0.861111, 1.000000] |
| att CF | 0.527436 | [0.405480, 0.642746] |
| Haiku zero-shot minus att CF | 0.419933 | [0.283242, 0.546069] |
