# QuotedScope after the midterm: plan and entry point

Written 22 December 2026 on branch `post-midterm`, created from `main` at `2c36335` (the midterm state).
**Status, 29 December: the test was scored once ([file 19](19_test_results.md)).** Next: the talk, the script and the final repository.

Read this file first. It is enough to understand the direction; the numbered files hold the details.

| File | Contents |
| --- | --- |
| [01_feedback_analysis.md](01_feedback_analysis.md) | What the lecturer said after the midterm, sorted into instructions, suggestions and open points, and our critique of each |
| [02_task_and_labels.md](02_task_and_labels.md) | Problem definition, label schema, annotation rules, edge cases, research questions |
| [03_data_plan.md](03_data_plan.md) | Reuse of run1, new generation, annotation, test sets, budget, EDA |
| [04_models_and_experiments.md](04_models_and_experiments.md) | Architectures, alternatives, training, baselines, experiments, statistics |
| [05_schedule_and_tasks.md](05_schedule_and_tasks.md) | Tasks with owners, dependencies, outputs, acceptance criteria, gates, risks |
| [06_course_requirements.md](06_course_requirements.md) | Which course rules apply to us, and where we stand on each |
| [07_open_questions.md](07_open_questions.md) | Questions for Shai, Liza and the lecturer, each with a default so that work can continue |
| [08_label_pilot.md](08_label_pilot.md) | Pilot results and comments (AI check of the rules, not human annotation) |
| [09_generation_trial.md](09_generation_trial.md) | Trial of the seven-state generation: results, prompt changes, size of run2 |
| [10_review_for_liza.md](10_review_for_liza.md) | Review form for Liza: five examples to label, decisions and weak points to check |
| [11_external_ai_review.md](11_external_ai_review.md) | ChatGPT review of the branch: bugs fixed, suggestions decided, four guide clarifications waiting for approval |
| [12_second_external_review.md](12_second_external_review.md) | Second ChatGPT review, approved by Liza: stricter acceptance, clarifications G-e to G-g, ten percent first |
| [13_first_ten_percent.md](13_first_ten_percent.md) | The first 74 messages of run2, approved by Shai and Liza |
| [14_full_run.md](14_full_run.md) | The full run2, what was fixed, and how far words alone get |
| [15_first_training.md](15_first_training.md) | First training on run2, all systems under equal conditions (development data) |
| [16_error_analysis.md](16_error_analysis.md) | The hardest errors, no label problem found, one sentence added to the guide |
| [17_test_set.md](17_test_set.md) | The fixed test set and what Shai and Liza do with it |
| [18_llm_baselines.md](18_llm_baselines.md) | LLM baselines on development data: Haiku 5.5 is above our trained systems, Qwen far below |
| [19_test_results.md](19_test_results.md) | **The test results**: no clear winner in RQ1, edited pairs help (RQ2), and a large drop on messages written by people |
| [20_test_errors.md](20_test_errors.md) | **Error analysis of the test** (post-hoc): on our own messages the models fall back to `ACTIVE`; three successes and three failures |

## The project in one minute

HIT B.Sc. course project (*Large Language Models for NLP*) by Liza and Shai; lecturer Dr. Alexander (Sasha) Apartsin.
A bank customer writes one message that may mention several matters. We find which of 12 banking intents it raises and
what the customer wants for each one.

At the midterm (14 December 2026) the system was a pipeline: **Model A** (DistilBERT, 12 outputs) finds the topics, and
**Model B** (DistilBERT, reads `topic [SEP] message`) assigns one of four states: `NOW`, `LATER`, `DONE`, `DECLINED`.

The lecturer then suggested one model that outputs three values for every intent:

| Dimension | −1 | 0 | +1 |
| --- | --- | --- | --- |
| **Polarity** | customer does not want it | intent not raised | customer wants it |
| **Time** | past | now | future |
| **Completion** | the bank refused | still open | done |

## Main conclusions

1. **Adopt the three-dimension labels, with written rules.** They express cases our four states cannot: "you rejected my
   refund and I disagree", and "I closed the account, please reopen it". The proposal is not consistent as spoken; the
   rules in file 02 fix that by allowing 7 of the 18 possible combinations.
2. **Test the single model; do not assume it wins.** It is a suggestion with a good argument behind it, and the
   literature on a similar task supports it. Our data is small, though, and the pipeline shares what it learns about
   states across all 12 intents. A naive 36-output model does not. The comparison becomes research question 1.
3. **Predict classes, not regressed numbers.** On a −1…+1 regression scale, a model torn between "wants" and "does not
   want" outputs 0, which means "not raised", so the request disappears. We predict three classes per dimension and
   derive the −1…+1 score from the probabilities. A model with continuous outputs is
   a committed comparison (E5).
4. **The new labels need new data.** A keyword search over run1's 454 training messages found no case of the bank
   refusing a request. The four old states map onto four of the seven new ones; the other three have no examples.
5. **The evaluation is the largest gap, not the model.** There is still no test set, every tagging number is from one
   seed, RQ2 rests on 6 pairs, and there is no LLM baseline, which the course requires.
6. **RQ2 (counterfactual training) stays.** It is our clearest contribution and fits the same experiment grid.

## Decisions this plan makes

| Topic | Decision | Status |
| --- | --- | --- |
| Intents | Keep the 12, reworded as actions the bank can take | working decision; results also shown for the 6 action intents alone (Q-S1) |
| Labels | Polarity × Time × Completion, 7 allowed combinations | recommended; tested by a labelling pilot (gate G1) |
| Architecture | Compare pipeline against one joint model on identical data | recommended |
| Output form | Three classes per dimension; continuous numbers from −1 to +1 as a committed comparison | decided by Shai, 24 December |
| Data | Reuse run1 after relabelling, generate a smaller targeted run2 | recommended; budget approved |
| Test | One frozen generated test, labelled by hand, scored once. It is the team's only manual pass | required |
| Fallback | If the labels or the data fail their gate, finish with the midterm task and a proper test | fixed in advance |

## State of the repository on 22 December 2026

| Item | State |
| --- | --- |
| `main` | Midterm version; must not be changed. Contains everything from `model-a-scope` |
| Tests | `pytest tests`: 30 passed on 22 December |
| Midterm plan items due 16–20 December (new data, training audit, test sets) | no trace of them in any branch or in the local data folders |
| run1 messages, API ledger, checkpoints | on Shai's desktop, with a backup on a second drive there (git-ignored: `data/pipeline/`, `data/api_ledger.jsonl`, `models/`) |
| API spend | cap $15 (raised from $10 on 24 December); the code stops at $14.25 |
| Hardware | RTX 4080, 16 GB. A detector trains in under a minute and a tagger in about 10–15 seconds |

A new contributor without access to that desktop can read all results but cannot retrain. A copy outside that computer is still missing (T0.1).

### Branches

| Branch | What is in it | Use now |
| --- | --- | --- |
| `main` | midterm state | baseline for everything |
| `post-midterm` | this plan, later the implementation | **work here** |
| `model-a-scope` | detector study; merged. Differs from `main` only in the two midterm slide files | none |
| `midterm` | full history up to 10 December: earlier pilots, prompts, plans, feedback log, Hebrew script | reference: `docs/feedback_log.md`, `slides/midterm/script_he.md` |
| `presentation-ready` (local only) | preparation of `main`; merged | none |
| `proposal-kit` | proposal planning | none |
| `evidence/liza-final20` (remote) | Liza's independent generation and annotation experiments | reuse the advice on mixed states and varied wording: `reports/task3/liza-independent-handoff/NEXT_ATTEMPT_REVIEW.md` |
| `lizaafo-patch-1`, `lizaafo-patch-2` (remote) | early README and work-plan edits | none |

### Which documents to trust

| Document | Trust |
| --- | --- |
| `docs/post_midterm/*` | current plan |
| [docs/model_a_scope_investigation.md](../model_a_scope_investigation.md), `results/run1-a12/`, `results/model_a_scope/` | current results |
| [README.md](../../README.md) | accurate for the midterm system |
| [docs/midterm_report.md](../midterm_report.md) | accurate history. Its §6 completion plan is **superseded** by file 05 |
| [docs/annotation_guide.md](../annotation_guide.md) | valid for the four old states only; [v2](../annotation_guide_v2.md) is the frozen guide for the seven states |
| On `midterm`: `AGENTS.md`, `MIDTERM_PLAN.md`, `WORK_PLAN.md`, `TASKS.md`, `docs/HANDOFF.md`, `docs/PLAN_2026-12-10.md` | **outdated**. `AGENTS.md` there is the original proposal-stage request, not guidance |

## Rules for whoever continues

- Work on `post-midterm`. Do not change `main` or `slides/midterm.*`. Push, open PRs and merge only when Shai asks.
- Commit after each complete change, with tests passing.
- Never commit keys, `.env`, or evaluation messages before they are frozen and scored.
- Never read the official BANKING77 test split except to seed the generated test (T4.1). Never tune on a test set.
- The pipeline runs from the numbered notebooks with visible logic; `scripts/` holds shared code only.
- AI-filled sheets are never reported as human annotation. The test file is labelled without AI tools.
- Read every generated message before it goes to an annotator, and drop bad ones with a recorded reason.
- Paid API calls need `QS_ALLOW_PAID_API=1` and budget approval.
- On Windows, import `torch` before `pandas`.
- Repository text is in English. No success thresholds for research effects (lecturer's feedback F9).
- When a decision changes, edit the relevant file here and add a line to the log below.

## Decision log

| Date | Change |
| --- | --- |
| 2026-12-22 | Plan created |
| 2026-12-24 | Guide v2 drafted as a separate file. An assistant labelled the 40 pilot messages first: 34 matched the intended labels. The six differences led to clearer rules 2, 3, 6, 9 and 10 and one replaced message |
| 2026-12-24 | The first 20 pilot messages form a core that can be used alone |
| 2026-12-24 | First pilot sheet analysed; it was filled with Gemini. One comment adopted (D13), one softened (D14), one dropped; two label questions wait for GPT's sheet |
| 2026-12-24 | Team decision: one manual pass only. It goes to the test set; pilot, dev and training audit are checked by AI. Human-written messages become optional |
| 2026-12-24 | API spending up to $9.50 approved. Private data and checkpoints backed up to a second drive |
| 2026-12-24 | Moodle checked: no official final dates. Working dates from the class calendar: talk 11 January, repository 17 January |
| 2026-12-24 | GPT's sheet compared with Gemini's: they differ on one message. Rules 1, 6 and 10 clarified (R1–R4, awaiting approval); D15–D17 added |
| 2026-12-24 | R1–R4 approved and guide v2 frozen. "Not yet" without a later time is now `UNWANTED`, not unclear |
| 2026-12-24 | Generation code for the seven states and two trial rounds. Run2 is set just above the minimum sizes, because a message now costs about $0.0052 |
| 2026-12-24 | Continuous outputs from −1 to +1 (`U-reg`, E5) moved from optional to committed, scored on the test with 5 seeds (Shai). Classes stay the main joint model |
| 2026-12-24 | The lecturer is contacted only if we are stuck. Q-S1 to Q-S4 are closed with our own working decisions; main results are also reported for the 6 action intents alone |
| 2026-12-24 | Five examples generated (4 accepted, one reads well without reservation). The full run waits for Liza's review |
| 2026-12-24 | External AI review checked against the code. Four acceptance, counting and cache bugs fixed; four guide clarifications (G-a to G-d) proposed, not applied |
| 2026-12-24 | G-a to G-d approved and applied. Last small trial: 32 of 32 accepted, 31 usable by the assistant's reading. The full run still waits |
| 2026-12-24 | Joint model code written (`att`, `cls`, `reg`); all three memorise 20 messages. New layers get their own learning rate, 1e-3, in every design. No result about quality yet: training needs run2 |
| 2026-12-24 | New scorer reproduces the midterm (0.842 / 0.884 / 0.905; pairs 0/6 and 4/6). Pipeline code for the new labels written; it memorises 20 messages. Both designs share decoding, thresholds and learning-rate rule |
| 2026-12-24 | Liza approved the second AI review. Stricter acceptance and G-e to G-g applied. The full run waits until Shai and Liza have read and approved the first ten percent |
| 2026-12-24 | Shai raised the API cap from $10 to $15; the code stops at $14.25 |
| 2026-12-24 | First ten percent of run2 generated: 24 of 31 base messages, 18 of 22 families, $0.28. Waiting for both approvals |
| 2026-12-24 | Writer instruction for `REFUSED_CLOSED` fixed; eight ways to give up, so that no phrase marks the state. Now 28 of 31 base messages, 19 of 22 families |
| 2026-12-25 | Third external AI review checked: edits must keep the other sentences word for word, the refusal must come from the bank, wordings vary for five states. Ten percent made again: 31 of 31 base messages, 21 of 22 families, 74 messages |
| 2026-12-25 | Shai approves the full run after point fixes; Liza's approval is open. Flagged messages fixed, gap in `protected()` closed, the report of 0 of 22 corrected, notebook 13 added (words per state) |
| 2026-12-25 | Shai: no more polishing of the sample. Before training on the full data: count the hints in the generated text, and a words-only baseline (TF-IDF + logistic regression) as the bar for our models. Both are in notebook 13 |
| 2026-12-25 | Liza approved the first ten percent as well. Full run2 generated: 752 of 818 messages accepted (658 train), $4.60. All were read; 18 written again. Words alone reach 0.92 on the right sentences and 0.58 on the whole message (0.63 with topic x word interactions); no leak found. No training before Shai and Liza have seen this |
| 2026-12-25 | Shai approves training on run2 with the phrases as they are, no more generation. Words-only baseline with topic x word interactions added; the two pair measures (changed matter / both messages fully right) are reported separately. The 24 human-written messages are now a fixed part of the evaluation |
| 2026-12-25 | First training on run2 (notebook 14). On held-out train families: `att` with CF 0.892 tuple F1 and 0.692 of pairs fully right; words x topic 0.588 and 0.220. `att` against the pipeline is undecided; CF is better than S; `reg` loses 14-21% of unwanted matters; `cls` fails. Development data only |
| 2026-12-25 | Models and settings frozen. Error analysis on train: 111 hard messages read, no wrong label found. Proposed G-h: the money back for a double charge or wrong payout is part of that problem, not a separate `request_refund`. Not applied until approved |
| 2026-12-25 | G-h approved by Shai and added to rule 2 of the guide, before the test was generated |
| 2026-12-25 | Test set generated and fixed: 101 standard messages and 48 pairs, $1.25. Three pairs removed after reading without labels. A rerun replays the recorded calls, so it cannot change the test |
| 2026-12-25 | E3 on development data: learning time and completion does not help to find topics (−0.006 [−0.010, −0.002]). Settings stay frozen |
| 2026-12-25 | Draft of the experiment lock written; not in force until Shai and Liza approve it |
| 2026-12-25 | Liza's review of notebook 17: three real faults fixed (an unclear number of matters passed unseen, the gold was written before it was checked, a decision number could change its meaning). She proposes answers to the three open points of the lock; Shai still has to approve them, and the Haiku version and cost are open |
| 2026-12-25 | Shai chose Claude Haiku 5.5 as the API model. Prompts chosen on `dev_tune` and frozen, $0.10. On `dev_eval` Haiku reaches 0.981 tuple F1 without training, `att` with CF 0.931, Qwen2.5-1.5B 0.400 at best. Small set, and the data may favour an LLM |
| 2026-12-25 | Shai approved Liza's two rules for the lock: `other` is not scored but its message stays; a pair counts only if just the changed matter differs. No open points are left; the lock waits for the test answers and the approval of the whole text |
| 2026-12-28 | The 24 human-written messages exist. Shai's two labelling sheets are full; Liza has done 20 of 128 and still has Shai's 12 |
| 2026-12-29 | Liza's test sheet is full (128 of 128, no format problem). She then labelled Shai's 12, so all sheets are full. Full agreement on the 60 shared messages; 3 of 221 messages were discussed and decided. Test answers fixed: 101 standard, 47 pairs, 24 human-written; gate G4 passed. Both approved the experiment lock; it is in force |
| 2026-12-29 | Final models trained and frozen, test scored once. RQ1 inconclusive (-0.002), RQ2 +0.085 [+0.023, +0.147]. The fine-tuned models drop to about 0.5 tuple F1 on the 24 human-written messages; Haiku stays at 0.947 |
| 2026-12-29 | Error analysis of the test, post-hoc (notebook 21, file 20): on our own messages 79% of the wrong states of `att` CF say `ACTIVE`; unfamiliar wording fits as the reason. Three successes and three failures picked. No label or model changed |
| 2026-12-29 | Final deck built (`slides/final.pptx`, `.pdf`): 17 slides and 5 for questions, numbers read from `test_results.json`. It shows the full text of six test examples, approved by Shai; no other test message is public |
| 2026-12-29 | Repository tidy-up, first part: new README for the final task, visual abstract and result figure (notebook 22), data card, 50 training samples, `scripts/predict.py`. Local paths removed from saved outputs; no result number changed. |
| 2026-12-29 | Shai approved publishing all training and development messages: `data/processed/run2/`, with `scripts/run2_data.py` to restore them. In a clean clone they give the locked data id `b8a2b6adef`. No test message is among them. |
| 2026-12-29 | A separate agent reviewed the repository against the course guides. Fixed: one rounded number in the README, the run instructions, missing training details, a system diagram, an exploratory analysis of the final data (notebook 23, written after the test and changing nothing). |
