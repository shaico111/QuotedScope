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
| D8 | "For now" and "not yet" may appear in `UNWANTED`, in at most a fifth of its cases, and never in `DEFERRED` without a stated time, step or condition | clear since rule 10 was simplified, but it must not become a cue |
| D9 | Quotas over intent × state cells; no cell empty; topic pairs balanced | thin cells in run1 |
| D10 | Local check: a `CONTESTED` or `REFUSED_CLOSED` quote must contain the refusal | keeps C = −1 observable |
| D11 | Every message with k ≥ 1 still contains something that needs a reason to write | as in run1, with `CONTESTED`, `REVERSAL` and `UNWANTED` counted as reasons |
| D12 | New prompts mean a new `RUN` name (`run2`); run1 files are never overwritten | cache is keyed by item |
| D13 | An `UNWANTED` intent needs a trigger in the message: an earlier request, an offer or notice from the bank, a similar action being taken, or a worry that it might happen. No refusals of things nobody raised | pilot comment P1, [file 08](08_label_pilot.md) |
| D14 | At most a quarter of the messages with no intent may be pure small talk; the rest are thanks, a greeting, or a banking remark with no request | pilot comment P2 |
| D15 | In a base message, at most one matter that needs no action (`UNWANTED`, `FULFILLED`, `REFUSED_CLOSED`) when k ≤ 2, and at most two when k = 3 | both pilot models called stacked side remarks artificial |
| D16 | The matters in one message share a plausible situation (a trip, a new card, moving home), or one leads and the others are short additions. Topic pairs stay balanced (D9), so this guides the writer and does not filter pairs | pilot comment 4 |
| D17 | Do not generate: impossible without a stated refusal (+1, −1, 0); a case closed with no result; information the customer found without the bank | unclear or borderline by rules 1 and 6 |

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
| Real customer data | None public with these labels. Optional human-written messages would partly cover this |
| Templates | Cheap and exact, but teaches the template. Not used |

## Limits set in advance

| Gate | Question | Limit | If it fails |
| --- | --- | --- | --- |
| G1 | Are the label rules clear? | differences between the two AI pilot sheets come from messages or models, not from the rules | fix the rule, or drop the unclear state |
| G1b | Do the two people agree? | κ of at least 0.7 per dimension, as a guide | report it as it is; no relabelling after seeing model results |
| G2 | Are the new states written naturally? | at least 75% usable, no new state below 50% | two prompt rounds at most, then write by hand or drop the state |
| G3 | Do both designs learn the task on development data? | both beat the cue rules and predict all states | report a negative result |
| G4 | Is the test large enough? | at least 90 standard messages and 40 pairs | report wider intervals; no new messages after seeing results |

## Target sizes

| Set | Source pool | Accepted target | Minimum | Human review |
| --- | --- | --- | --- | --- |
| Pilot (gate G1) | run1 dev + hand-written | 40 | 40 | none; AI check |
| run2 train, standard | train | 360 | 250 | none; AI audit of a sample |
| run2 train, S and CF families | train | 180 families (within the 360) | 120 | none; AI audit of a sample |
| run2 `dev_tune` | dev_tune | 60 | 40 | none; AI check |
| run2 `dev_eval` | dev_eval | 40 + 10 pairs | 30 + 10 | none; AI check |
| **Generated test**, standard | **official test** | **120** | 90 | **blind; 60 messages shared, the rest split** |
| **Generated test**, pairs | **official test** | **60 valid** | 40 | **same file** |
| Human-written test | none | 24 (12 each) | 0 | written by one, labelled blind by the other |

With run1 included, training has up to 315 families (135 + 180) and 544 distinct base messages (184 + 360). Each of the 24
new intent–state cells gets at least 10 base mentions.

**Is the test large enough?** Rough simulation for RQ2, assuming CF wins 30% of pairs and S wins 10%, a true difference of
20 points: with 60 pairs the 95% interval is about ±15 points, and with 40 pairs about ±19. So 60 pairs can show a large
effect and cannot settle a small one. We report the interval either way.

## Splits and leakage

- A source utterance, a family and all its edits stay in one split. Test sources come only from the official test split.
- The partition already divides eligible test sources for our 12 intents: 205 `standard`, 116 `contrast`, 48 `human`,
  95 `reserve`. The planned test needs about 260 standard and 220 contrast slots, so a source may be used at most twice
  within its family, and `reserve` covers any shortfall. `load_sources()` currently refuses the test split on purpose; building
  the test needs an explicit opt-in.
- Test messages are generated only after the prompts are frozen, and are never used to change a prompt.
- Neither model selection nor thresholds may use `dev_eval` or any test set. Use `dev_tune`.
- Human test authors do not look at generated messages while writing. They get an intent–state list, not examples.
- S and CF use the same families, message counts and mention counts. A family enters only if base, S and CF all pass.

## Annotation

### One manual pass

Shai and Liza go over **one file by hand, once: the test set.** Everything else is checked by AI. The test is where human labels
matter most, because every final claim rests on it. A test labelled only by models would measure agreement with models from the
same families that wrote and filtered the data.

| Set | Checked by | How we describe it |
| --- | --- | --- |
| Pilot, run1 relabelling | AI; the team decides rule questions | AI-assisted rule check |
| run2 train | blind reader, plus an AI audit of 30 families | synthetic, AI-checked |
| run2 `dev_tune`, `dev_eval` | AI, from a different model family than the writer and reader | AI-checked development data |
| **Test** | **Shai and Liza, blind** | labelled by us ([how](17_test_set.md)) |

**The test file**

1. An assistant reads every generated test message first and removes broken or unnatural ones, with a reason. It never removes a
   message because its label is disputed: that would leave only easy items.
2. Each person gets one file, `.xlsx` or `.csv`, with the message and empty label columns. No intended labels, no model output.
3. **60 messages are the same in both files** and come first. Agreement (κ) is computed on these. The rest is split; both
   messages of a pair go to the same person.
4. **No AI tools for this file.** If a tool is used anyway, we say so and do not call the test human-labelled.
   This was the plan. What was done: [file 17](17_test_set.md).
5. After both files are frozen, compare with the intended labels and discuss only the differences.

**Estimated time per person**

| Work | Rows | Hours at 2 minutes each |
| --- | --- | --- |
| Test file, minimum size (about 215 messages before rejects) | about 140 | 4.7 |
| Test file, target size (about 300) | 180 | 6.0 |
| Joint discussion of differences | — | 1.0 |

The 2 minutes are an assumption: no reliable times exist. The minimum size is the default.

**Alternatives considered**

| Option | Verdict |
| --- | --- |
| **Split test with a shared part** | **Recommended**: about 6 hours each, and agreement can still be measured |
| Both label everything | stronger, about 8 hours each at minimum size |
| Show the intended label and only confirm it | faster, but people tend to accept what they see |
| AI labels only | no manual work, and no independent evidence for any result |

**Human-written messages** are a fixed part of the evaluation (Shai, 25 December): the only text that no language model wrote. Each person writes 12;
they are added to the other person's file. Without them, the report says that the test is fully synthetic.

**Training audit.** An assistant reads 30 families (15 from run1, 15 from run2) as base + S + CF, marks unnatural messages, and
starts with the run1 families that have an unwanted intent (pilot comment P1). If more than 10% have a wrong label, find the
pattern, filter it, and audit another 15.

## Budget

Based on run1: $2.62 for 636 accepted messages, about $0.0041 each. **Updated on 24 December:** the trial cost about
$0.0052 each, so run2 uses the smaller sizes in [file 09](09_generation_trial.md). The table below is the earlier estimate.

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

**Later on 24 December Shai raised the cap to $15; the code stops at $14.25.** Before that:

**Approved on 24 December:** spending up to $9.50 of the $10 cap. After the $3.50 already spent, that leaves $6.00, enough for the
target sizes with a small reserve. The stop in `scripts/qs/openrouter.py` is set to this limit. The manual test file can still use
the minimum size, because its limit is time and not money.

## EDA to run before training

The midterm data is analysed in notebook 04 and the final data in [notebook 23](../../notebooks/23_eda_run2.ipynb). The plan was one section per item of the course's eight-point EDA guide:

| Check | What we compute | Pass |
| --- | --- | --- |
| Sanity | schema, allowed states, duplicates, random read | 0 invalid |
| Coverage | intent × state, P × T × C, transitions, topic pairs | every allowed cell filled, transitions ≤ 20% |
| Realism | length and vocabulary against BANKING77; how often the channel is mentioned | reported |
| Variability | openings, near-duplicates, embedding clusters | greetings ≤ 35% |
| Label quality | agreement, audit error rate | reported; audit ≤ 10% |
| Leakage | cross-split overlap; **state predicted from cue words, message length, the intent, or the number of matters alone** | overlap 0; shortcut scores reported |
| Balance | states, k, style, tone, explicitness by split | S and CF compared side by side |
| Difficulty | majority, cue rules and LLM against the trained model | room left between them |

## Publishing the data

The training and development messages are published with labels and splits ([data card](../../data/README.md)). They are synthetic, and the BANKING77
attribution (CC-BY-4.0) is kept. The test messages were published after the test was scored: [data/processed/test1](../../data/processed/test1/).
