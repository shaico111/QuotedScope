# 04 · Models and experiments

## Architectures

All fine-tuned models use `distilbert-base-uncased`, maximum length 128, so that RQ1 compares designs and not encoders.

### P · Pipeline (the midterm system, retrained)

- **Detector:** 12 sigmoid outputs, "is this intent raised?" (P ≠ 0). Same recipe as today's `h12-all-high`.
- **Tagger:** reads `action wording [SEP] message`; three heads: polarity (2 classes), time (3), completion (3). One pass
  per detected intent.

### U · One joint model

```
message → DistilBERT → token vectors H
for each intent i:   h_i = attention(query_i, H)              12 learned queries
shared heads:        P(h_i): 3 classes   T(h_i): 3 classes   C(h_i): 3 classes
```

**`U-att` is the main joint model.** Two reasons for this form:

- *Attention per intent* lets each intent look at its own clause. A known failure is one "later" spilling onto the other
  intents in the message (`dev_eval-s0042`). Per-label attention is an established idea
  ([Mullenbach et al., 2018](https://arxiv.org/abs/1802.05695)).
- *Shared heads* let "refund rejected" teach the model about "transfer cancellation rejected". The pipeline's tagger already
  has this advantage, because it handles all intents with one set of weights.

**`U-cls` is the literal version of the suggestion:** one message vector and 12 × 3 separate outputs. It is the simplest
joint model and shows whether attention and sharing matter.

Both produce 12 × 3 = 36 values. Each value is reported as a class, and as a score from −1 to +1 computed as
p(+1) − p(−1). For polarity, "is it raised" is 1 − p(0), kept separate from direction.

### Alternatives and why

| Alternative | For | Against | Decision |
| --- | --- | --- | --- |
| Pipeline only | works today | ignores the main suggestion | comparator |
| **`U-att`** | targets known errors, shares data | custom module, about 60 lines | **main joint model** |
| `U-cls` | simplest | thin data per output | comparator |
| **`U-reg`**: 36 numbers from −1 to +1 with thresholds | the idea from the midterm feedback, respects order | polarity not ordered (C2) | **committed comparison (E5)** |
| One 8-way output per intent (7 states + absent) | cannot contradict itself | hides the three dimensions | not run |
| 13th "none" output | explicit empty case | all-zero polarity already says it | not run |
| Larger encoder (RoBERTa, DeBERTa) | maybe better | confounds RQ1 | stretch, once, on the winner |
| Fine-tuned small LLM (QLoRA on Qwen2.5-1.5B) | close to course content | `peft` not installed, more time | stretch |

## Decoding

The heads are independent, so they can produce a combination that is not allowed. For **every** system:

1. An intent is raised if its score (pipeline: sigmoid; joint: 1 − p(P=0)) ≥ τ. Keep at most 3. τ is tuned on `dev_tune`.
2. Among the states allowed for that intent type, choose the highest p(P) · p(T) · p(C).
3. Also report how often the unconstrained choice was not allowed. This measures how well a model learned the structure.

## Training

| Item | Setting |
| --- | --- |
| Inputs per epoch | generated messages plus BANKING77 singles, mixed by share |
| Singles | in-scope: P = +1 for the label, T and C masked. Out-of-scope: P = 0 for all 12 |
| Joint loss | CE(P) over 12 intents + λ · [CE(T) + CE(C)] over raised intents only |
| Pipeline loss | detector: BCE; tagger: masked CE, as today |
| Optimiser | AdamW, lr 5e-5 for the encoder and **1e-3 for the new layers**, weight decay 0.01, 10% warm-up, batch 32. The same rule for the new layers of the pipeline, so that the comparison is fair |
| Budget | fixed number of steps, best checkpoint on `dev_tune` |
| Seeds | 13, 21, 42, 87, 100 for final runs; 3 of them during selection |
| Selection metric | tuple micro-F1 on `dev_tune`; ties go to the simpler model |

**Tuning, equal for all designs:** 8 configurations each. Joint (`U-att` and `U-reg`): λ ∈ {0.5, 1}, generated share ∈ {0.11, 0.3},
lr ∈ {3e-5, 5e-5}. Pipeline: generated share and lr for the detector, lr and epochs for the tagger. Use the same rule and
the same `dev_tune`. Log every run, including poor ones.

**Changed on 25 December after a pilot on `dev_tune`:** generated share ∈ {0.3, 0.6}, 800 steps, last checkpoint instead of the best one, and eight
settings for `U-cls` too. Reasons and results: [file 15](15_first_training.md).

**The second learning rate matters.** With 5e-5 for every layer, `U-att` could not even memorise 20 messages (tuple F1 0.30), while
`U-cls` could. With 1e-3 for the new layers it reaches 1.00 without a change of design. Other changes tried on dev (starting values of
the queries, two extra terms) did not solve it. See [notebook 10](../../notebooks/checks/10_joint_model_check.ipynb).

**Known trap:** with 5 epochs and patience 1, Model B predicted `NOW` for everything on this small corpus. Check the
prediction distribution after every first run.

**Data given to a model.** One training set per arm: singles + standard messages + all family bases + that arm's children.
Both designs get the same set, and so do both of the pipeline's models. In the midterm the arms trained only Model B; here
they train the whole system.

## Baselines and off-the-shelf models

| System | Role | Status |
| --- | --- | --- |
| Majority state per intent | floor for tagging | code exists |
| Cue rules | does a word list solve it? | code exists; add refusal and reversal cues |
| Single-intent DistilBERT, 12 classes | what one-intent classifiers miss | trained |
| **Qwen2.5-1.5B, zero-shot and few-shot** | local LLM | code in `scripts/baselines.py`; adapt to 12 intents and P/T/C. Model already downloaded |
| **A larger API model, zero-shot and few-shot** | strong LLM | to add. Must **not** be the writer or reader: the reader filtered the data, so it agrees by construction. Choose a third provider and check the current price first |

Write the prompts on `dev_tune`, at most 5 versions, logged, then freeze. Few-shot examples come from training data. LLM
output is JSON; invalid output counts as wrong and is reported.

This meets the course requirement to compare several models, both off-the-shelf and fine-tuned.

## Experiments

| ID | Question | Runs | Priority |
| --- | --- | --- | --- |
| **E1** | **RQ1 and RQ2 together:** {pipeline, joint} × {S, CF} | 4 cells × 5 seeds | must |
| **E2** | Baselines and LLMs on the same test | 6 systems | must |
| **E3** | Does learning T and C help detection? Joint model with λ = 0 against λ > 0 | 5 seeds | must |
| **E4** | `U-cls` against `U-att` | 3 seeds, dev only | must; selects the joint model |
| **E5** | Classes (`U-att`) against continuous numbers from −1 to +1 (`U-reg`) | both arms × 5 seeds, scored on the test | must |
| **E6** | Out-of-scope false activation on the challenge set | no training | should |
| **E7** | Larger encoder or QLoRA for the winner | 1 configuration | stretch |

**Reading E1.** RQ1 is the difference between designs averaged over the two arms. RQ2 is the difference between arms averaged
over the two designs. Both come from the same 20 systems. We also show the four cells, since the effect of CF may differ by
design; with this test size that is descriptive only.

**E5 in detail (`U-reg`).** This is the lecturer's version with continuous numbers. Same encoder and attention as `U-att`, but each
dimension is one `tanh` output between −1 and +1, trained with squared error against −1, 0, +1; T and C are masked when the intent is
not raised.

- *Decoding:* an intent is raised if |P| ≥ τ, and the sign gives the direction. T and C each get two thresholds. All five thresholds
  are tuned on `dev_tune`: first those of T and C on the gold intents, then τ on tuple F1. If the result is not an allowed state, take the allowed state nearest to the three numbers.
- *Tuning:* the same number of configurations as the other designs.
- *Reported:* the same tuple F1 and pair accuracy as `U-att`, plus how often a true `UNWANTED` or `REVERSAL` is predicted as "not
  raised", the failure predicted in C2. We also show the raw numbers for a few messages.
- *Role:* a planned secondary comparison. It does not replace RQ1 or RQ2, and its interval is descriptive.

**Order.** E4 and tuning of all designs, `U-reg` included, on dev → freeze → E1, E2, E3, E5 on the test, **once**.

Compute: a detector run took 32–54 seconds and a tagger 9–13 seconds in run1. Even with twice the data and 100 runs this is
a few hours.

## Metrics

| Level | Primary | Secondary |
| --- | --- | --- |
| Whole system (RQ1) | **micro-F1 over exact (intent, P, T, C) tuples**, standard test | whole message correct; by k; macro over states |
| Contrast pairs (RQ2) | **share of pairs with both messages fully correct** | by transition; both designs separately |
| Detection | — | micro-F1, recall by state, direct against indirect wording, false activation |
| States | — | macro-F1 over states and per dimension, given gold intents; confusion matrix |
| Use | — | share of messages where everything the bank must do next is right; matters that need nothing are ignored |
| Cost | — | parameters, milliseconds per message, price per 1,000 messages |

**Two views, fixed in advance:** every main result is reported for all 12 intents (primary) and for the 6 action intents alone.

"Given gold intents" works for both designs: read the joint model's T and C, and its P restricted to ±1, at the gold
intents.

At the midterm, RQ2 used gold intents. Here the primary RQ2 measure is end to end, because the arms now train the whole
system. The gold-intent version is reported next to it for continuity.

## Statistics

- Average over seeds inside each message or pair, then bootstrap messages or pairs (10,000 resamples, paired, 95% interval).
  Seeds are not extra data points.
- Report the mean and standard deviation over seeds separately.
- Two primary comparisons, RQ1 and RQ2. If we give p-values, use Holm's correction for these two. Everything else is
  descriptive.
- If human-written messages are added, report them separately, as a small reality check.
- An interval that includes zero is reported as inconclusive, not as "no difference".

## What would change our mind

| Result | What we say |
| --- | --- |
| Joint better | The suggestion holds here; E3 shows whether shared information is the reason |
| Pipeline better | With this little data, conditioning on the intent beats sharing one encoder; show where the joint model fails |
| No clear difference | The joint model needs one pass instead of 1 + k; choose on cost |
| A prompted LLM beats both | Likely enough to prepare for. Report it plainly and compare cost, latency and privacy |
| CF not better than S | The midterm signal from 6 pairs did not replicate |

## Error analysis

On dev during development and on the test after scoring:

1. Assign each wrong tuple to one type: missed intent, extra intent, wrong P, T or C, state given to the wrong intent.
2. Count by state, transition, k, `deferral` type, explicitness and intent.
3. Read at least 30 errors of the best system. Give each a likely cause, labelled as a hypothesis.
4. Re-check the known cases: `s0042`, `s0054`, `s0056`, and the notebook 07 message with three states.
5. Pick 3 successes and 3 failures for the deck.

## Code changes

| File | Change |
| --- | --- |
| `scripts/qs/schema.py` | seven states, P/T/C mapping, allowed table, legacy mapping, next-step lookup |
| `scripts/qs/pipeline.py` | D1–D17: specs, prompts, reader format, transitions |
| `scripts/qs/review.py` | P/T/C columns, κ per dimension |
| `scripts/qs/score_v2.py` (**done**) | new scorer: tuples, next step, pairs, seeds, bootstrap, legacy view. `scripts/evaluate.py` stays for run1; it no longer writes local paths |
| `scripts/qs/staged.py` (**done**) | the pipeline with P/T/C; same decoding and thresholds as the joint models |
| `scripts/qs/joint.py` (**done**) | the three joint models, loss, decoding, thresholds, save and load |
| `scripts/baselines.py` | 12 intents, new states, few-shot, API model |
| Notebooks 01–07 | parameter `RUN = "run2"`; training loops stay visible in notebook 06 |
| `tests/` | allowed states, legacy mapping round trip, masking, decoding, S/CF integrity, no split overlap |

Keep the four-state path working until the legacy comparison is done, so run1 results remain reproducible.
