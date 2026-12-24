# 06 · Course requirements and where we stand

Checked on 22 December 2026 against the live site and the course files Shai received.

## Which course is ours

**Large Language Models for NLP** ("LLMs and Agents" in the site's offerings list), HIT, B.Sc. in Computer Science, Fall
semester. The site's offerings page labels it "2026, Fall"; it does not state exact dates.

| Source | Applies? | Weight |
| --- | --- | --- |
| [Undergraduate LLM syllabus](https://www.apartsin.com/teaching/large-language-model-nlp-undergraduate-syllabus.html) and the PDF `LLM4NLP_Syllabus_V3` | yes | **binding** |
| Course slides: *Course Structure* (1022), *Project Requirements* (1023) | yes | **binding** for deliverables; described there as templates to adapt |
| [Project requirements](https://www.apartsin.com/teaching/guides/project-requirements.html), 1–13 | yes, LLM and GenAI courses | standard we are judged by |
| Same page, "For Graduate Students" 1–6 | **no** | useful ideas only |
| [Assessment criteria](https://www.apartsin.com/teaching/guides/project-assessment-criteria.html) | yes | standard we are judged by |
| [Final presentation](https://www.apartsin.com/teaching/guides/final-presentation.html), [GitHub submission](https://www.apartsin.com/teaching/guides/github-submission.html) | yes | detailed expectations for the two graded parts |
| [Synthetic data](https://www.apartsin.com/teaching/guides/synthetic-data-generation.html), [EDA](https://www.apartsin.com/teaching/guides/eda-for-synthetic-datasets.html) | yes, except the image steps | how-to guides |
| [Weekly plan](https://www.apartsin.com/teaching/guides/weekly-project-plan.html) | template; it puts the midterm in week 8, our syllabus in week 9 | recommendation |
| [Presentation preparation](https://www.apartsin.com/teaching/guides/in-class-presentation-prep.html), [technical talks](https://www.apartsin.com/teaching/guides/technical-presentations.html), [writing to your instructor](https://www.apartsin.com/teaching/guides/writing-to-your-instructor.html) | yes | recommendation |
| [What innovation is expected](https://www.apartsin.com/teaching/guides/course-expectations.html) | yes, names the LLM course | explains "novelty" |
| Vision and medical-technology guides, GenAI bots, M.Sc. syllabi | **no** | ignore |

**Moodle**, checked on 24 December: no announcements, assignments, final date or talk length. The meeting calendar and the
project registry are summarised in [file 05](05_schedule_and_tasks.md#deadlines).

**Grade:** proposal 0%, midterm 20% (done), **final presentation 40%, repository 40%**. The repository counts as much as the
talk, and most of its missing parts are documentation.

## Binding requirements

| Requirement | Now | Closed by |
| --- | --- | --- |
| Novel task using course concepts | partly: claim is worded carefully, but no logged search | T7.1 |
| Generate synthetic training data | done; extended in run2 | T2.3 |
| Compare several models, **off-the-shelf and fine-tuned** | **gap**: no off-the-shelf LLM result | T3.5, E2 |
| Final in-class presentation | open | T7.3 |
| Repository with slides (PPT + PDF), code, data, results, visuals, README | partly | phase 8 |
| Team owns and can explain all AI-assisted work | continuous | T7.4 |

## The 13 project requirements

| # | Requirement | Now | What is missing |
| --- | --- | --- | --- |
| 1 | Domain understanding, with evidence | partly | cited evidence that messages carry several requests or that misrouting is costly |
| 2 | Significance and value | partly | a named user (support routing) and the "next step" output |
| 3 | Problem formulation | being revised | file 02, gate G1 |
| 4 | Novelty | partly | logged search; position against joint aspect-sentiment work |
| 5 | State of the art | partly | joint against pipeline literature; recent LLM intent work |
| 6 | Data methodology | strong | record prompts and rejections for run2 |
| 7 | EDA and baselines | good for run1 | run2 EDA on all eight points; LLM baseline |
| 8 | Several approaches, one fine-tuned | partly | joint model, LLMs, same test |
| 9 | Clear results | good for the midterm | final tables with intervals |
| 10 | Repository and reproducibility | partly | see below |
| 11 | Rigour and iteration | strong for the detector | tagger has one seed; no test set |
| 12 | Response to feedback | strong so far | the RQ1 comparison is the direct answer |
| 13 | Depth and critical thinking | strong | show the reasons for the seven states and for classes as the default, and what E5 shows about continuous numbers |

## Synthetic-data guide

| Step | Now |
| --- | --- |
| 1 Look for real data first | done: BANKING77 as seeds, no public data with these labels found; NLU++ is the closest |
| 2–4 Choose labels and variety first; vary attributes, not text blocks | done; run2 adds deferral, explicitness, opening |
| 5 Turn vague ideas into checklists | file 02 rules |
| 6 Try prompts by hand first | T2.2 |
| 7 Use the API and save everything | done locally; prompts are in `scripts/qs/pipeline.py` |
| 8 Fine-tune a generator | not needed |
| 9 Image control | does not apply |
| 10–12 Small batches, debug, read the data | T2.2, T2.4, T2.5. **Gap:** run1 training data was never read by a person |
| 13 Compare methods | done: closed Llama pilots against the current loop; S against CF edits |

## Final presentation

Seven parts, each with our source. The guide asks for a **standalone** talk about the final state, not a diary.

| Part | Our content | Source |
| --- | --- | --- |
| 1 Definition | router use case, one example, 12 intents, three dimensions | file 02 |
| 2 Achievements, separate from future work | dataset, label scheme, two designs, controlled experiment | T6.2 |
| 3 Methodology, with reasons and rejected options | generation loop, splits, blind labels, both designs, lock | files 03, 04 |
| 4 Results on the same test, with variation | E1, E2, E3 | T6.2 |
| 5 Interpretation and errors | per state and transition; hypothesis confirmed or not | T7.2 |
| 6 Conclusions, specific future work | from the results | T7.2 |
| 7 Effort as evidence | pilots → loop; 77 → 12 outputs; four states → three dimensions | existing reports |

**Suggested deck, about 15 slides** (adjust to the allowed time):

1. Title with one message
2. The router's problem
3. Input, output, three dimensions
4. Seven states and why not 18
5. Closest work and what is different
6. How data is made and checked
7. The data at a glance
8. Pipeline against joint model
9. Experiment design and what was locked
10. RQ1 result
11. RQ2 result
12. LLM comparison with cost
13. Successes and failures
14. Error analysis
15. Conclusions and next steps

Backup: labelling agreement, training details, ablations, per-intent table, detector study.

**Checklist before the talk**

- [ ] problem clear within two minutes
- [ ] at least three models, one fine-tuned, zero- and few-shot included
- [ ] same data, split and metrics for all; best, baseline and variation marked
- [ ] every figure has a title, axis names and a caption
- [ ] failures shown, not only successes
- [ ] no claim beyond the intervals; synthetic test named as such
- [ ] model scores are called scores, not probabilities
- [ ] numbers match `results/run2/` and the README
- [ ] course bot *Final Presentation Reviewer* used (the **LLM** one)
- [ ] rehearsed twice with a timer

**One guide we do not follow literally.** The preparation guide says to update the midterm slides after feedback. Shai decided
that the presented midterm deck stays as it was shown. The feedback is answered in the final deck and in file 01.

## Repository submission

| Item | Now | To do |
| --- | --- | --- |
| Meaningful name | done | — |
| One-line description on GitHub | **missing** (empty) | Shai sets it |
| Structure | good; `scripts/` instead of `src/` is allowed | keep |
| README: motivation, problem, examples | done for the midterm | rewrite for the final task |
| Visual abstract | **missing** | `visuals/visual_abstract.png` |
| Datasets: source, licence, size, splits, limits | partly | data card |
| Generation: prompts, sampling, filters, counts | partly | point to prompts; add run2 numbers |
| Training and evaluation details and **exact commands** | partly: notebooks only | list the notebook order and one command to run each without the interface |
| Results: README = slides = files | done for the midterm | regenerate |
| Predictions and logs | **missing** publicly | publish after scoring, if approved |
| Data or samples | **missing** | Q-T3 |
| `LICENSE` | **missing** | Q-T4 |
| Team and contributions | **missing** | Q-T4 |
| Proposal, midterm and final slides, PPT + PDF | 2 of 3 | T7.3 |
| `requirements.txt`, Python version, `.env.example` | done | recheck in a clean environment |
| Inference example with expected output | notebook 07 | update; the current three-topic demo message fails |
| No local absolute paths | **problem**: `C:\GitRepos\...` in `results/interim/*.json`, `results/run1*/evaluation.*` and in some notebooks | fix the scorer; clean before submission |
| Notebooks run top to bottom | not verified for 01–03 and 06 as a whole | T8.2 |
| Course bot *Repository Submission Validator* (LLM) | used in December on an earlier version | T8.3 |
