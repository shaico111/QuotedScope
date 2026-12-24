# 05 · Schedule and tasks

## Deadlines

**No official date is published in Moodle.** Checked on 24 December: the course has no announcements and no assignments, and the
project registry has a column for the interim date only. The calendar lists the class meetings, which gives the best estimate:

| Fact in Moodle | What follows |
| --- | --- |
| Meetings every Monday, 8:00–12:00 on the upcoming ones, since 19 October. 14 December was the 9th | matches the interim week in the syllabus |
| 11 January is the 13th meeting | **most likely date of the final talk** (syllabus: week 13) |
| 18 January is also listed, the 14th | second round of talks, or an extra class |
| Interim talks were spread over more than one date | the final talks may be split too |
| Course slides: repository due two weeks after the last class | **25 January**, or 1 February if 18 January counts |

7 January, in our 5 December plan, is a Thursday with no class. 10 January, on the midterm deck, was our own estimate.

**Working dates: deck ready on Fri 8 January, talk on Mon 11 January, repository ready on Sun 17 January.** Ask the lecturer in the
28 December class (Q-S4). If the talk turns out to be on 4 January, cut E6–E7 and use the minimum sizes. Extra days are buffer, not
extra scope.

The midterm plan's tasks for 16–20 December (new data, audit, test sets) have not been done as far as the repository shows,
so this plan starts about a week behind the old one and is cut accordingly.

## Overview

| Phase | Dates | Result | Gate |
| --- | --- | --- | --- |
| 0 · Secure and decide | 22–23 Dec | backup, answers to the urgent questions | — |
| 1 · Labels | 23–25 Dec | guide v2, labelling pilot | **G1**, 25 Dec |
| 2 · Data | 25–28 Dec | code for seven states, run2 | **G2**, 27 Dec |
| 3 · Models on dev | 27–30 Dec | both designs, baselines, selection | **G3**, 31 Dec |
| 4 · Test sets | 28 Dec – 4 Jan | generated test, labelled by hand, frozen | **G4**, 4 Jan |
| 5–6 · Final runs | 4–5 Jan | locked runs, one scoring | — |
| 7 · Analysis and deck | 5–8 Jan | final deck | — |
| 8 · Repository | 11–17 Jan | submission | **G5**, 17 Jan |

Phases 3 and 4 run in parallel: models are mostly computer time, the test is mostly human time.

Owners are proposals. **AI** means an assistant does the work and the named person reviews and can explain it. Both team
members must understand the whole project.

## Tasks

### Phase 0 · Secure and decide

| ID | Task | Owner | Needs | Output | Done when |
| --- | --- | --- | --- | --- | --- |
| T0.1 | Back up private data and checkpoints outside the main drive; share the data with Liza privately | Shai | — | **Backup done 24 December** on a second drive of the same computer, with SHA-256 list and a git bundle | open: a copy outside the computer, and Liza can open it |
| T0.2 | Tag `2c36335` as the midterm version | Shai | approval | git tag | tag exists |
| T0.3 | Answer Q-T1 to Q-T4; decide whether to write to the lecturer | both | — | decision log | each has an answer or uses its default |

### Phase 1 · Labels

| ID | Task | Owner | Needs | Output | Done when |
| --- | --- | --- | --- | --- | --- |
| T1.1 | Write annotation guide v2 from file 02 | Liza + AI | — | [annotation_guide_v2.md](../annotation_guide_v2.md); v1 stays for run1 | covers all rules, with an example per state |
| T1.2 | Build a 40-message pilot: 20 from run1 dev, 20 new ones for `CONTESTED`, `REFUSED_CLOSED`, `REVERSAL` and hard cases | Shai + AI | T1.1 | sheets in `data/pipeline/label_pilot/`, code in `scripts/qs/pilot.py` | each state appears at least 4 times; the first 20 messages are enough for a short pilot |
| T1.3 | Fill the sheets with two AI models, compare, decide the rule questions | both + AI | T1.2 | agreement report | **G1** |
| T1.4 | Freeze the guide; migrate run1 labels with manual checks | Liza + AI | G1 | relabelled run1 | mapping test passes; every changed label has a reason |

### Phase 2 · Data

| ID | Task | Owner | Needs | Output | Done when |
| --- | --- | --- | --- | --- | --- |
| T2.1 | Implement schema, prompts, reader, review sheets (D1–D17) | Shai + AI | G1 | code + tests | tests pass, old ones included |
| T2.2 | 10 prompts by hand, then a 40-spec smoke run; read all of it | AI, Shai samples | T2.1, budget | notes, prompt v2 | **G2** |
| T2.3a | Generate every tenth train assignment and read all of it | Shai + Liza read | G2 | about 65 messages | both approve, or the prompts are fixed and it is repeated |
| T2.3 | Generate the rest of run2 train and dev | Shai | T2.3a approved by both | `data/pipeline/run2` | minimum sizes met; every state × type cell filled |
| T2.4 | Read and label all dev messages blind, with a model family other than the writer and reader | AI | T2.3 | dev v2 | differences from the intended labels resolved and logged; described as AI-checked |
| T2.5 | Audit 30 training families | AI | T2.3 | audit table | label errors ≤ 10%, or fixed and re-audited |
| T2.6 | Eight-point EDA | Shai + AI | T2.4 | notebook 04, figures | every row has a finding and an action |

### Phase 3 · Models on dev

| ID | Task | Owner | Needs | Output | Done when |
| --- | --- | --- | --- | --- | --- |
| T3.1 ✓ | Update the scorer; add the legacy view | Shai + AI | T2.1 | `scripts/qs/score_v2.py` | reproduces run1's 0.905 from saved predictions |
| T3.2 ✓ | Implement `U-att`, `U-cls` and `U-reg` | Shai + AI | T2.1 | `scripts/qs/joint.py` | overfits 20 messages; masking, decoding and thresholds tested |
| T3.3 | Retrain the pipeline on the new labels (code ready: `scripts/qs/staged.py`) | Shai | T2.3 | checkpoints | legacy score reported next to 0.905 |
| T3.4 | Equal tuning of all designs, `U-reg` included; E4 | Shai | T3.2, T3.3, T2.4 | run log | 8 configurations per design logged |
| T3.5 | LLM baselines and cue rules | Liza + AI | T2.4 | prompts, dev scores | at most 5 prompt versions logged; prompt frozen |
| T3.6 | Dev error analysis; one improvement round | both | T3.4 | error table | one change, measured before and after |

### Phase 4 · Test sets

| ID | Task | Owner | Needs | Output | Done when |
| --- | --- | --- | --- | --- | --- |
| T4.1 | Generate the test from official test sources with frozen prompts | Shai | G2 | raw test | no source shared with train or dev |
| T4.2 | Read and pre-filter; build one blind file per person | AI | T4.1 | sheets, rejection log | every message read |
| T4.3 | **The one manual pass:** label the file by hand, then discuss differences | both, no AI tools | T4.2 | frozen test + hash | **G4** |
| T4.4 | Optional: write 12 messages each, added to the other person's file | both | T1.4 | frozen human test + hash | authors did not look at generated messages |

### Phases 5–6 · Lock, train, score

| ID | Task | Owner | Needs | Output | Done when |
| --- | --- | --- | --- | --- | --- |
| T5.1 | Write and commit the experiment lock: configs, seeds, prompts, data hashes, primary metrics | both | G3, G4 | `results/run2/LOCK.md` | committed **before** scoring |
| T5.2 | Train E1, E3 and E5, 5 seeds | Shai | T5.1 | checkpoints, logs | all runs finished; failures listed |
| T6.1 | Score every system once on the test | Shai | T5.2 | metrics, predictions | produced by one notebook run |
| T6.2 | Statistics, tables, figures | Shai + AI | T6.1 | `results/run2/` | every number regenerable from saved predictions |

Any change after T6.1 is reported as post-hoc.

### Phase 7 · Analysis and final deck

| ID | Task | Owner | Needs | Output | Done when |
| --- | --- | --- | --- | --- | --- |
| T7.1 | Logged literature search; update references and claims | Liza + AI | — (start any time) | `docs/references.md` | queries and dates logged; papers read, not only abstracts |
| T7.2 | Test error analysis, 3 successes, 3 failures | both | T6.1 | tables, examples | at least 30 errors read |
| T7.3 | Final deck in English; Hebrew text only in the speaker notes, no separate script file | both | T6.2 | `slides/final.pptx`, `.pdf` | file 06 checklist passes; each number has a source file |
| T7.4 | Course review bot, then two timed rehearsals | both | T7.3 | fixes | within the time limit (Q-T1); each can answer for the whole project |

### Phase 8 · Repository

| ID | Task | Owner | Needs | Output | Done when |
| --- | --- | --- | --- | --- | --- |
| T8.1 | README, visual abstract, data card, licence, team contributions, samples | Liza + AI | T6.2 | files | file 06 checklist passes |
| T8.2 | Clean clone on another folder or machine; run the README commands | whoever did not write them | T8.1 | log | main table reproduced |
| T8.3 | Secret and privacy scan; link check; repository validator bot | Shai + AI | T8.2 | fixes | nothing found |
| T8.4 | Decide what goes to `main`; open a PR | Shai | T8.3 | PR | **G5**, only with Shai's approval |

## Gates and fallbacks

| Gate | Question | Continue if | Otherwise |
| --- | --- | --- | --- |
| **G1** labels | Are the rules clear? | after reading every difference between the two AI sheets, what remains comes from unclear messages or model errors, not unclear rules | fix the rule; if a state stays unclear, drop `REFUSED_CLOSED` first, then `REVERSAL`. If completion still fails, keep the four old states |
| **G1b** people | Do Shai and Liza agree? First known from the 60 shared test messages | κ ≥ 0.7 per dimension as a guide | report it as it is, discuss, and show results without the weakest state as well. Do not relabel after seeing model results |
| **G2** generation | Are the new states written naturally? | at least 75% of the smoke run is usable, and no new state is below 50% | two prompt rounds at most; then hand-write or edit examples for the weak state, or drop it |
| **G3** models | Do both designs learn the task on dev? | both beat cue rules and predict all states | debug one more day; if the joint model still fails, report it as a negative result |
| **G4** test | Enough valid items? | at least 90 standard messages and 40 pairs | keep what is valid, report wider intervals. Do **not** generate more after seeing results |
| **G5** submission | Reproducible? | clean clone reproduces the main table | fix before submitting |

These numbers are quality checks for our process. They are not success criteria for the research questions.

## What to cut, in order

1. E7 (larger encoder, QLoRA)
2. E6 (challenge set)
3. Test size down to the minimum
4. Few-shot variant of the API model
5. 3 seeds instead of 5

**Never cut:** the pilot (G1), blind human labels on the test, one-time scoring, E1, E5, at least one LLM baseline, the
clean-clone run.

## Risks

| Risk | Likelihood | Effect | Response |
| --- | --- | --- | --- |
| The manual pass is skipped or done with AI | medium | no independent evidence for the final results | one file, minimum size, about 6 hours each including discussion; reserve the time between 29 December and 4 January |
| Shai and Liza read the rules differently, found only in the test | medium | noisy test labels | the 60 shared messages come first; if the first 20 differ a lot, stop and clarify the guide before going on |
| Contrast pairs fail review, as before (6 of 25 survived) | high | weak RQ2 | better prompts, spare pairs, pre-filter |
| New states sound artificial | medium | models learn a phrase | read the smoke run; shortcut check in the EDA |
| Presentation is earlier than 11 January | low | no buffer | ask on 28 December; cut as described under Deadlines |
| Loss of the desktop's data | low | cannot reproduce anything | T0.1 first |
| Budget runs out | low | generation halts | cap raised to $15, stop at $14.25; check the pair survival rate at G2 |
| Lecturer disagrees with the 12-intent wording | medium | weaker claims for 6 intents | every main result is also reported for the 6 action intents alone |
| Joint model needs long debugging | medium | delays E1 | tiny-overfit test first; the pipeline result stands alone |

## Next three days

1. **Today:** T0.1 (backup) and the urgent questions in file 07.
2. **23 December:** guide v2 and the pilot sheets.
3. **24–25 December:** the second AI sheet, comparison, and G1. Coding of the parts that do not depend on the labels
   (scorer paths, joint model skeleton) can start meanwhile.
