# 03 · Data plan

## What we have

| Asset | Size | State | Reuse |
| --- | --- | --- | --- |
| BANKING77 partition (`data/manifests/sources.csv`) | 13,083 utterances, leakage-audited | done | as is |
| Single utterances, train pool | 9,005 (1,514 in our 12 intents) | done | in-scope: P = +1, T and C unknown; the rest: P = 0 for all 12 |
| run1 `train_main` | 184 messages, 315 mentions | labels confirmed by the blind reader, **never read by a person** | relabel |
| run1 S and CF children | 135 + 135 on the same 135 bases | same | relabel; most CF edits still change exactly one state |
| run1 `dev_tune` | 35 | same | relabel |
| run1 `dev_eval` | 56 standard + 6 pairs | double-annotated and adjudicated | relabel; stays development data |
| Out-of-scope challenge set | 615 items (`items_manifest.json`) | done; parts not human-validated | false-activation check |
| Test-split sources for our 12 intents | 464 eligible, 37–40 per intent | never used | seeds for the generated test |
| Generation loop, cache, budget guard, review sheets, audit | `scripts/qs/` | works | extend to seven states |

What run1 teaches us:

- 45 of 60 rejected generations had a state mismatch, and 32 of those were `LATER` read as `NOW`.
- Of 25 accepted dev contrast pairs, only **6 survived** human review (24%). Standard messages survived at 56 of 67 (84%).
  Without better prompts and pre-screening, 60 valid pairs would need about 250 generated ones.
- 59% of CF edits were `NOW`↔`LATER`, so RQ2 mostly tested one distinction.
- 65% of training messages open with "Hi" or similar.
- The reader costs four times as much as the writer ($2.12 against $0.49).

## Generation: what to change

The write → local checks → blind read → one repair → reject loop stays. It follows the course's synthetic-data guide: labels
chosen first, attributes sampled, prompts and outputs logged.

| # | Requirement | Reason |
| --- | --- | --- |
| D1 | Specs, prompts and reader use the seven states with the wording of file 02 | new labels |
| D2 | The reader returns P, T and C separately; code maps them to a state. A combination that is not allowed is a mismatch | tests the definitions, not the state names |
| D3 | Reader sees the action wording and the rules, never the intended labels | blindness |
| D4 | New attribute `deferral`: date, external condition, after another step, vague | conditional deferrals were the known failure |
| D5 | New attribute `explicitness`: direct or indirect, 30% indirect | current detector misses are indirect phrasings; needed for C8 |
| D6 | New attribute `opening`: greeting, straight to the point, context first; at most 35% greetings | 65% greetings in run1 |
| D7 | Refused, finished and unwanted matters need a stated reason to be mentioned | main cause of unnatural text |
| D8 | "For now" and "not yet" are not allowed in `UNWANTED` or `DEFERRED` | ambiguous by rule 10 |
| D9 | Quotas over intent × state cells; no cell empty; topic pairs balanced | thin cells in run1 |
| D10 | Local check: a `CONTESTED` or `REFUSED_CLOSED` quote must contain the refusal | keeps C = −1 observable |
| D11 | Every message with k ≥ 1 still contains something that needs a reason to write | as in run1, with `CONTESTED`, `REVERSAL` and `UNWANTED` counted as reasons |
| D12 | New prompts mean a new `RUN` name (`run2`); run1 files are never overwritten | cache is keyed by item |
| D13 | An `UNWANTED` intent needs a trigger in the message: an earlier request, an offer or notice from the bank, a similar action being taken, or a worry that it might happen. No refusals of things nobody raised | pilot feedback P1, [file 08](08_label_pilot.md) |
| D14 | No remarks about the channel ("I'm on a call"). Messages with no intent need a reason to be sent, not pure small talk | pilot feedback P2, P3 |

**Contrast and CF edits** use eight transitions, balanced:

| Transition | Dimensions changed |
| --- | --- |
| `ACTIVE` ↔ `DEFERRED` | T |
| `ACTIVE` ↔ `UNWANTED` | P |
| `ACTIVE` ↔ `CONTESTED` | C |
| `UNWANTED` ↔ `REVERSAL` | C |
| `CONTESTED` ↔ `REFUSED_CLOSED` | T |
| `FULFILLED` ↔ `REFUSED_CLOSED` | C |
| `ACTIVE` ↔ `FULFILLED` | T and C |
| `FULFILLED` ↔ `REVERSAL` | P and T |

No transition may exceed 20% of the edits. "One change" means one intent's state.

**Alternatives considered.**

| Option | Verdict |
| --- | --- |
| **Relabel run1 and add a targeted run2** | **Recommended.** Cheapest way to cover the three new states |
| Regenerate everything | Cleaner, but costs budget and human time for no clear gain |
| Relabel run1 only | Three states would have no examples |
| Real customer data | None public with these labels. The human-written test partly covers this |
| Templates | Cheap and exact, but teaches the template. Not used |

## Target sizes

| Set | Source pool | Accepted target | Minimum | Human review |
| --- | --- | --- | --- | --- |
| Pilot (gate G1) | run1 dev + hand-written | 40 | 40 | both, blind |
| run2 train, standard | train | 360 | 250 | automatic read, then sampled audit |
| run2 train, S and CF families | train | 180 families (within the 360) | 120 | sampled audit |
| run2 `dev_tune` | dev_tune | 60 | 40 | one person |
| run2 `dev_eval` | dev_eval | 40 + 10 pairs | 30 + 10 | both, blind |
| **Generated test**, standard | **official test** | **120** | 90 | both, blind |
| **Generated test**, pairs | **official test** | **60 valid** | 40 | both, blind |
| **Human-written test** | none | **40** (20 each) | 24 | written by one, labelled blind by the other |

With run1 included, training has up to 315 families (135 + 180) and 544 distinct base messages (184 + 360). Each of the 24
new intent–state cells gets at least 10 base mentions.

**Is the test large enough?** Rough simulation for RQ2, assuming CF wins 30% of pairs and S wins 10%, a true difference of
20 points: with 60 pairs the 95% interval is about ±15 points, and with 40 pairs about ±19. So 60 pairs can show a large
effect and cannot settle a small one. We report the interval either way.

## Splits and leakage

- A source utterance, a family and all its edits stay in one split. Test sources come only from the official test split.
- The partition already divides eligible test sources for our 12 intents: 205 `standard`, 116 `contrast`, 48 `human`,
  95 `reserve`. The planned test needs about 260 standard and 220 contrast slots, so a source may be used at most twice
  within its family, and `reserve` covers any shortfall. `load_sources()` currently refuses the test split on purpose; T4.1
  adds an explicit opt-in.
- Test messages are generated only after the prompts are frozen, and are never used to change a prompt.
- Neither model selection nor thresholds may use `dev_eval` or any test set. Use `dev_tune`.
- Human test authors do not look at generated messages while writing. They get an intent–state list, not examples.
- S and CF use the same families, message counts and mention counts. A family enters only if base, S and CF all pass.

## Annotation

1. Write guide v2 from file 02. Keep the spreadsheet workflow in `scripts/qs/review.py`; replace status / polarity / timing
   with P / T / C dropdowns.
2. Claude or another assistant reads **every** message first and drops bad ones with a reason. This is a filter, not a
   label.
3. Shai and Liza label independently, blind to the intended labels and to model output.
4. Freeze both sheets, then compute agreement: intent-set match, κ for P, T, C and state, with counts.
5. Adjudicate together. Never remove an item because a model gets it wrong.
6. **Record real minutes.** In December one sheet had no times and the other had exactly 1 for every row, so our time
   estimates are assumptions.

**Training audit.** 30 families (15 from run1, 15 from run2), each read as base + S + CF. Also mark unnatural messages, and read
the run1 families with an unwanted intent first (pilot feedback P1). If more than 10% have a wrong label,
find the pattern, filter it, and audit another 15.

**Estimated human time at 2 minutes per message**

| Work | Messages | Hours per person |
| --- | --- | --- |
| Pilot and discussion | 40 | 2.0 |
| Relabel check of run1 dev | 103 | 1.0 (split) |
| run2 `dev_tune` | 60 | 1.0 (split) |
| run2 `dev_eval` | 60 | 2.0 |
| Training audit | 90 | 1.5 (split) |
| Generated test, including items later rejected | about 300 | 10.0 (minimum size, about 215: 7.0) |
| Human-written test | 40 | 2.0 |
| Adjudication | — | 2.5 |
| **Total** | | **about 22 (minimum size: about 19)** |

From 24 December to 2 January that is about **2 hours a day each at the minimum size**, and more at the target size. This is
the bottleneck of the project. Everything the computer does fits in a few hours.

## Budget

Based on run1: $2.62 for 636 accepted messages, about $0.0041 each.

| Item | Accepted messages | Cost |
| --- | --- | --- |
| Smoke tests and prompt pilot | about 70 | $0.30 |
| run2 train (360 + 180 S + 180 CF) | 720 | $2.95 |
| run2 dev | 120 | $0.50 |
| Generated test, with spare for rejects | 370 | $1.50 |
| LLM baseline through the API | — | $0.30 |
| **Total** | | **about $5.55** |

The test row covers about 150 standard messages and 110 pairs. It assumes about 55% of pairs survive review; in run1 only
24% did, so check this rate at G2 before paying for the test. The minimum sizes cost about $4.10 on the same basis.

We have $6.50 under the $10 cap, but the code stops at $8.00, which leaves only **$4.50**. Either approve raising the stop to
$9.50 (Q-T2), or use the minimum sizes. A cheaper reader could also help, but only if it matches the human labels on
`dev_eval` at least as well as the current one.

## EDA to run before training

One section in notebook 04 per item of the course's eight-point EDA guide:

| Check | What we compute | Pass |
| --- | --- | --- |
| Sanity | schema, allowed states, duplicates, random read | 0 invalid |
| Coverage | intent × state, P × T × C, transitions, topic pairs | every allowed cell filled, transitions ≤ 20% |
| Realism | length and vocabulary against BANKING77 and the human-written set | reported |
| Variability | openings, near-duplicates, embedding clusters | greetings ≤ 35% |
| Label quality | agreement, audit error rate | reported; audit ≤ 10% |
| Leakage | cross-split overlap; **state predicted from cue words alone and from message length alone** | overlap 0; shortcut scores reported |
| Balance | states, k, style, tone, explicitness by split | S and CF compared side by side |
| Difficulty | majority, cue rules and LLM against the trained model | room left between them |

## Publishing the data

The course asks for data or samples in the repository, and today a clean clone cannot train. Recommendation: after the final
scoring, publish the generated messages with labels, split and run, plus a data card. Before that:

- keep the BANKING77 attribution (CC-BY-4.0) and check the terms of the writer and reader providers;
- mark everything as synthetic;
- ask Liza about the human-written messages;
- publish test messages only after T6.1.

If this is not approved, publish about 50 samples and exact regeneration steps.
