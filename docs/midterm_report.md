# QuotedScope: Midterm Report (December 2026)

**Team:** Shai, Liza · **Course:** LLM Course 5

**Status of the numbers.** All results are from one training seed on a generated development set (dev_eval). Its labels were confirmed by a blind LLM reader, by a full read, and by **blind double annotation by the two of us (10 December), followed by joint adjudication** (§5.1). All dev_eval numbers below are on the adjudicated set. dev_eval message text appears only in the successes and failures of §5.3, chosen after the annotation was frozen; the other examples come from the training data.

The structure follows the course Midterm Presentation guide.

---

## 1. Project review and refinement

**Use case.** Intent classifiers are trained on datasets with one intent per message, BANKING77 included. A real customer turn often mentions several banking matters, each in a different state: one already done, one wanted now, one for later, and one the customer explicitly does not want. A support router has to know which matters are present and what state each one is in.

**Main contribution.** A two-stage fine-tuned system that detects up to three banking intents in one message and tags each with its state. It is trained and evaluated on a controlled generated dataset. The development labels are validated by two blind human annotators (state κ 0.89) and joint adjudication. A matched experiment tests whether counterfactual training data (one state flipped) teaches the state better than equally sized standard data.

**Formal task.** The input is one English customer turn, in chat, email or phone-call style. The output is a set of **zero to three intents from a fixed subset of 12 BANKING77 labels**, with one state for each detected intent.

| Type | Labels (BANKING77 names) | Allowed states |
|---|---|---|
| action | `activate_my_card`, `change_pin`, `cancel_transfer`, `request_refund`, `terminate_account`, `edit_personal_details` | DONE, DECLINED, NOW, LATER |
| problem | `declined_card_payment`, `transaction_charged_twice`, `wrong_amount_of_cash_received` | DONE, NOW, LATER |
| info | `exchange_rate`, `top_up_limits`, `country_support` | DONE, NOW, LATER |

No two of the 12 labels come from the same confusable BANKING77 family. Each state is a combination of three hierarchical attributes:

| State | Meaning | status / polarity / timing |
|---|---|---|
| DONE | already resolved; nothing more needed | done / – / – |
| DECLINED | the customer explicitly refuses an action the bank could take | open / not_want / – |
| NOW | wanted now; includes a current question or an unresolved problem | open / want / now |
| LATER | wanted, but explicitly postponed to a later time, step or condition | open / want / later |

The word "declined" inside a BANKING77 label (`declined_card_payment`) describes the bank's action. It is not the DECLINED state.

**Scope rules.**

- *Zero intents* means the message contains no in-scope matter that meets the annotation criteria in any of the four states. A resolved matter (DONE) or a refused action (DECLINED) still counts as an intent, even though nothing is requested now. The generated zero-intent messages are greetings, thanks and small talk.
- The generated messages contain no requests outside the scope, by construction: the writer gets only the listed topics, and the blind reader flags any extra request as "other", which leads to a rejection.
- Human annotators mark an out-of-scope request as `other`. It counts as an extra intent in agreement and in the comparison with the key.
- Model A has **77** outputs (it is also trained on BANKING77 single-intent utterances). A prediction outside the 12 topics counts as a false positive.
- Model A predicts at most three intents: the labels with probability ≥ τ, capped at the top 3.

**Pipeline.**

- **Model A** (DistilBERT, multi-label sigmoid head) detects the intent set.
- **Model B** (a DistilBERT cross-encoder on `[intent] [SEP] message`, with three masked heads for status, polarity and timing) tags each intent.
- **End-to-end** = Model B applied to Model A's output.

Model B is conditioned on each intent rather than predicting one state per message, because one message holds several intents in different states. The same sentence can be NOW for one intent and DONE for another.

**Research questions.**

- **RQ1.** How well does the two-stage pipeline detect 0–3 intents and tag each one's state? Which states are hard? How do errors grow with the number of intents k?
- **RQ2** (controlled). Does training Model B on **counterfactual** data improve state tagging on contrast pairs, compared with an equally sized **standard** set?
  - Counterfactual (CF): the same base message with exactly one intent's state flipped.
  - Standard (S): the same base message reworded, with every state kept.
  - RQ2 is evaluated with gold intents (oracle tagging), so detection errors do not confound it. End-to-end numbers are reported as well.
- **H2** is directional: CF − S > 0. It is reported as an estimate with a paired-bootstrap 95% CI and no pre-set effect size, following lecturer feedback F9.

**Evaluation criteria.**

| Stage | Metrics |
|---|---|
| Detection | micro- and macro-F1, precision, recall, exact-set accuracy, all by k |
| Tagging with gold intents | state accuracy, macro-F1, per-state F1 and support, confusion matrix |
| End to end | (intent, state) tuple micro-F1 and exact tuple-set accuracy |
| RQ2 | whole-pair accuracy on contrast pairs (both halves fully correct), CF − S with paired bootstrap; the same comparison on the standard messages |

**Changes since the proposal.**

| Change | Why |
|---|---|
| From "which of two intents is active" to "detect 0–3 intents and tag each with a state" | Lecturer feedback F1–F5 ([changes since the proposal](changes_since_proposal.md)) |
| Two fine-tuned models: A detects, B tags | F7 |
| Directional H2, with no "≥ 5 pp" target | F9 |

**Changes during development, and why.** Our first generation attempts (5–7 Dec) used open-weight generators, frozen phrase banks and a 26-slot qualification gate.

- Llama 3.1 8B accepted 9 of 20 timing-batch messages after 192 attempts.
- Llama 3.3 70B accepted none in 56 attempts.
- The strongest candidate produced 25 of 26 valid slots. Its matched families still failed the frozen gate: at most 3 of 6 probes and at most 14 of 18 relations.

We closed these as negative results and replaced the generation stage with a simpler, bounded loop:

| Kept | Changed | Reason |
|---|---|---|
| BANKING77 source partition, sealed official test, source-disjoint splits | 77 labels → **12 topics** | BANKING77 label noise and near-duplicate families made 77-way state generation unreliable at our budget. The 12 topics keep the multi-intent and state problem intact. |
| Matched S/CF arms from the same bases; a family enters only if base, S and CF are all accepted | Writer GPT-5.4 Mini plus a **blind reader**, Gemini 3 Flash, which sees only the message and the topic definitions. One repair is allowed, then the message is rejected. | The earlier gate rejected too much. A second, different model reading blind is a cheap, auditable label check. |
| Blind human double review of the evaluation set, κ before adjudication | Human review covers dev_eval only. Training data gets a sampled audit later. | Annotation hours |
| Paired bootstrap; 3 seeds planned | Interim numbers use **1 seed** | Time |
| Cue-swap probes; Qwen2.5-1.5B zero-shot baseline | **Postponed** until after the midterm | The probes are the hardest part to generate, with the least value for the interim. The Qwen baseline is planned for the final round. |

## 2. Previous work

| Paper (year, venue) | Task | Methods | Data | Metrics | Main result (as reported) | Limitation | Relation to us |
|---|---|---|---|---|---|---|---|
| Casanueva, Temčinas, Gerz, Henderson, Vulić. *Efficient Intent Detection with Dual Sentence Encoders* (2020, NLP4ConvAI @ ACL) | single-intent detection | USE and ConveRT encoders plus a classifier, vs BERT fine-tuning | BANKING77 (introduced), CLINC150, HWU64 | accuracy | dual encoders outperform BERT-Large fine-tuning, especially few-shot | one intent per utterance | source data, label space, single-intent baseline |
| Qin, Xu, Che, Liu. *AGIF: An Adaptive Graph-Interactive Framework for Joint Multiple Intent Detection and Slot Filling* (2020, Findings of EMNLP) | multi-intent detection plus slots | graph-interactive network, multi-label head | MixATIS, MixSNIPS (concatenated utterances) | intent accuracy, slot F1 | better than prior multi-intent models | intents have no state; data built by concatenation | Model A's multi-label formulation |
| Casanueva, Vulić, Spithourakis, Budzianowski. *NLU++: A Multi-Label, Slot-Rich, Generalisable Dataset for NLU in Task-Oriented Dialogue* (2022, Findings of NAACL) | multi-label intents plus slots | encoders, QA-style models | banking, hotels | F1 | multi-label fine-grained intents stay hard with little data | no done / declined / later | supports the multi-label banking framing; we add the state |
| Gardner et al. *Evaluating Models' Local Decision Boundaries via Contrast Sets* (2020, Findings of EMNLP) | minimal label-changing evaluation | expert contrast sets | 10 datasets | accuracy, consistency | up to 25% lower on contrast sets | evaluation only | our contrast pairs and whole-pair accuracy |
| Kaushik, Hovy, Lipton. *Learning the Difference that Makes a Difference with Counterfactually-Augmented Data* (2020, ICLR) | training on label-flipping edits | original plus revised data | sentiment, NLI | accuracy, transfer | combined data improved transfer | human editing cost; volume confound | the CF arm; the matched S arm controls volume |
| Joshi, He. *An Investigation of the (In)effectiveness of Counterfactually Augmented Data* (2022, ACL) | when CAD generalizes | theory plus controlled experiments | CAD datasets | OOD accuracy | narrow edits can suppress other robust features | not intent tagging | reason to vary styles and test on human-written messages |

- **Reused from prior work.** Multi-label detection (AGIF, NLU++), contrast pairs (Gardner), and counterfactual training with a volume-matched control (Kaushik; Joshi & He).
- **Difference from dialogue-state tracking.** DST tracks slot values across the turns of a dialogue (e.g. Kim et al. 2020). We tag the status of each requested intent within a single turn. The two are related, but DST does not label requests as done, declined, now or later.
- **Gap (qualified).** None of the six core studies evaluates per-intent states such as done / declined / now / later.

Supporting works are listed in [references.md](references.md).

## 3. Dataset and exploratory data analysis

### 3.1 Source data: BANKING77

BANKING77 has 13,083 utterances and 77 labels. It has no nulls, empty texts or out-of-range labels, and 61 texts are non-ASCII.

| Pool | Utterances | Use |
|---|---:|---|
| train | 9,005 | sources for generated training data |
| dev_tune | 519 | dev_tune sources |
| dev_eval | 479 | dev_eval sources |
| official test | 3,080 | sealed; used once, after the experiment lock |

We split the pools ourselves, with seed 13. Near-duplicates were audited at char 5-gram Jaccard ≥ 0.8, and confusable utterances are excluded as generation sources ([report](../data/manifests/partition_report.md)). Source utterances are short: the train median is 10 words, p95 is 30.

Ying & Thomas (2022) estimate that about 14% of the training utterances may be mislabelled. That, together with the confusable families (e.g. `pending_transfer` / `failed_transfer` / `transfer_not_received_by_recipient`), motivated the 12-topic scope.

### 3.2 How a message is generated (one family, from training data)

1. A spec assigns topics, states, a style and a tone, and draws one BANKING77 source utterance per topic.
2. The writer produces the message.
3. Local checks run: JSON format, exact evidence quotes, 6–90 words, and no near-copy of a source.
4. The blind reader labels the message without seeing the assignment.
5. If the reading differs, the writer gets **one** repair, with the reader's discrepancy as feedback. If the reading still differs, the message is rejected.

S and CF are edits of an accepted base. Real family `train-s0184`, where CF flips `terminate_account` from NOW to LATER:

| Version | Message | Labels |
|---|---|---|
| base | "Hi, the ATM I used yesterday gave me less cash than the amount I selected, but that has already been sorted out. I'd also like to close my account—can you tell me what I need to do to make that happen?" | `wrong_amount_of_cash_received` DONE · `terminate_account` NOW |
| S (reword) | "Yesterday the ATM gave me less cash than I had chosen, but that issue has already been taken care of. I'd like to close my account as well—what do I need to do to make that happen?" | unchanged |
| CF (one flip) | "Hi, the ATM I used yesterday gave me less cash than I asked for, but that's already been sorted out. I'd like to close my account at a later date—could you let me know what I need to do when the time comes?" | `terminate_account` **LATER** |

Other real training messages:

- **k = 3** (`train-s0031`): "Hey, I got my new card activated already, so that part's sorted. I also sent a transfer this morning, but if it hasn't gone through by later today I may want to cancel it. The bigger issue is my card payment just got declined at checkout even though I thought everything should be fine — can you tell me why?" → `activate_my_card` DONE · `cancel_transfer` LATER · `declined_card_payment` NOW
- **DECLINED** (`train-s0178`): "I've been charged twice for the same grocery payment and need help checking why. I'll ask about which countries my card works in later. Please leave my PIN as it is; I don't want it changed." → `transaction_charged_twice` NOW · `country_support` LATER · `change_pin` **DECLINED**
- **k = 0** (`train-s0060`): "Hey, just wanted to say thanks for the quick help earlier. Hope your shift's going smoothly today." → no intent

Rejected generations, with the reader's reason:

- **State** (`train-s0134`, CF, target `activate_my_card` LATER): "…I just received my new card and tried to activate it, but the system says it can't verify it. I'm going to try again later—what should I do then?"
  - The reader returned NOW twice, before and after the repair.
  - The question is asked now, so the reader is defensible. This is the typical LATER→NOW failure.
- **Label overlap** (`train-s0044`, S): "…the same card payment has been charged twice… Could you please refund the duplicate charge?"
  - The reader did not find the separate `request_refund` intent. It read the refund as part of the double charge.

### 3.3 Generated corpus, run 1

338 specs, 636 messages accepted, $2.62, 6 minutes. Aggregates: [`results/run1/`](../results/run1/).

| Split | Messages | k = 0 / 1 / 2 / 3 | NOW / LATER / DONE / DECLINED | Words, median (min–max) |
|---|---:|---|---|---|
| train_main | 184 | 20 / 57 / 63 / 44 | 153 / 84 / 50 / 28 | 36 (10–74) |
| arm S (135 bases + 135 S) | 270 | 0 / 70 / 118 / 82 | 246 / 160 / 96 / 50 | 40 (18–74) |
| arm CF (135 bases + 135 CF) | 270 | 0 / 70 / 118 / 82 | 235 / 165 / 101 / 51 | 38.5 (7–74) |
| dev_tune | 35 | 4 / 10 / 13 / 8 | 30 / 13 / 7 / 10 | 34 (12–71) |
| dev_eval, adjudicated standard | 56 | 7 / 15 / 21 / 13 | 54 / 21 / 11 / 10 | — |
| dev_eval, adjudicated contrast pairs | 6 pairs (12 halves) | — | 12 / 6 / 4 / 2 | — |

**Generation funnel.**

| Part | Train pool: accepted / produced | All pools: accepted / produced |
|---|---|---|
| Base | 184 / 200 (92%) | 316 / 338 (93.5%) |
| S | 159 / 164 (97%) | 159 / 164 (97%) |
| CF | 136 / 164 (83%) | 161 / 194 (83%) |

**From accepted messages to datasets.**

| Step | Messages |
|---|---:|
| Accepted by the generation loop (all pools) | 636 |
| − S rewordings whose family is incomplete (CF rejected) | −24 |
| − CF flip whose family is incomplete (S rejected) | −1 |
| − dev contrast halves whose partner was rejected | −5 |
| − dev_eval messages removed when we read them (10 standard messages, 11 pairs) | −32 |
| **Distinct records audited** (train_main 184, S 135, CF 135, dev_tune 35, dev_eval 85) | **574** |
| of which training: 184 base messages + 135 S + 135 CF (each arm shares the 135 bases with train_main) | 454 |
| dev_eval after human adjudication: 85 − 1 standard message − 8 pairs (16 halves) | 68 |

60 generated items were rejected. In 45 of them the reader assigned a different state, and **32 of those 45 were LATER read as NOW**. The reader costs four times as much as the writer.

**Per-topic counts (training).** Every topic has 21–35 intents in train_main, and 36–62 in each arm. The full intent × state table is in notebook 03 and figure 1 of notebook 04 (backup slide). DECLINED appears only for the 6 action topics.

### 3.4 Data-quality and leakage audit

Measured by `corpus_audit` in notebook 03. The audit covers 574 distinct records in 290 families.

| Check | Result |
|---|---|
| Missing or invalid fields: empty message, more than 3 or repeated labels, label outside scope, state not allowed for the topic | 0 |
| Exact duplicate messages between families (within and across splits) | 0 |
| Near-duplicates between families (char 5-gram Jaccard ≥ 0.8) | 0 |
| BANKING77 source overlap train ∩ dev_tune, train ∩ dev_eval, dev_tune ∩ dev_eval | 0 / 0 / 0 |
| Tokens: Model A input max 91 (p95 71); Model B pair input max 95 (p95 78), with max_length 128 | 0 truncated |

Similarity *within* a family is intended (base, S, CF; the halves of a contrast pair) and is not counted.

The BANKING77 sources are partitioned between splits in notebook 01, before any message is generated, and a family (base, S, CF, or both halves of a pair) never crosses splits. These checks find **no overlap**; they do not rule out semantic similarity between different sources of the same topic, which the human-written test set addresses.

**What EDA showed and what we change:**

| Finding | Decision |
|---|---|
| NOW dominates every split (about 45% of matters). DECLINED is rare (about 9%) because only action topics allow it. | Report per-state F1, support and macro-F1. Keep DECLINED limited to action topics. |
| LATER causes 32 of the 45 state rejections. The dev read found LATER matters with no reason to contact the bank. | The run-2 writer prompt requires a concrete deferral reason. LATER is a focus of the error analysis. |
| 65% of training messages open with "Hi" or a similar greeting | Style-diversity constraint in run 2; check that the models do not key on openers |
| CF transitions are unbalanced: NOW→LATER 44, LATER→NOW 35, NOW→DONE 14, LATER→DONE 10, DONE→NOW 9, others ≤ 6 (59% NOW↔LATER) | Balance CF transitions over all allowed state pairs in run 2 |
| Messages are 7–74 words, shorter than the 20–120 planned | max_length 128 truncates nothing (measured). Run 2 asks for longer phone and email turns. |
| Reading every dev_eval message rejected **10 of 67 standard messages** and **11 of 25 contrast pairs**. Reasons: unsolicited refusals, ambiguous "for now", incoherent facts, label overlap. | Rejections are recorded with reasons. Blind human review of the remaining 85 items (57 messages and 14 pairs), done 10 Dec, rejected 1 more message and 8 more pairs (§5.1). |

### 3.5 Exploratory figures: what we learned and what it changed

The figures are in [`results/run1/eda/`](../results/run1/eda/) and their numbers are in `eda_tables.json`. Notebook 04 draws them, with this interpretation under each figure. They show aggregates only.

| Figure | What it shows | What it changes |
|---|---|---|
| [Topic × state](../results/run1/eda/fig1_topic_state.png) (454 unique training messages) | NOW is the largest state for 10 of 12 topics. Some cells are thin: `activate_my_card` DECLINED 4, `change_pin` DONE 5, `declined_card_payment` DONE 5, `cancel_transfer` LATER 6. | Per-topic state results on thin cells are not reliable. Run 2 samples specs balanced over topic × state. |
| [States by split](../results/run1/eda/fig2_states_by_split.png) | NOW is the largest state in every split (43–51%). The other states vary more: DECLINED is 17% of dev_tune vs about 9% in training. dev_eval mixes standard messages and contrast halves. The dev samples are small, so we do not draw conclusions about distribution shift. | We report macro-F1 and per-state support next to accuracy. |
| [Intents per message](../results/run1/eda/fig3_k_by_split.png) | 58–65% of messages have k ≥ 2 (train_main 107/184, dev_tune 21/35, dev_eval 44/68; dev_eval counts standard messages and contrast halves together). The S and CF arms have no k = 0, because families start from k ≥ 1 bases. | Multi-intent messages are the norm, so a missed second or third intent is the main detection risk (§5). The arms feed only Model B, where k = 0 has nothing to tag. |
| [Message length](../results/run1/eda/fig4_length.png) | The 594 BANKING77 utterances used as generation sources have a median of 9 words (the full 9,005-utterance train pool: 10, §3.1). Generated messages have a median of 38 words (training 7–74, dev 12–71). | Model A trains on 9,005 short single-intent utterances and 184 long multi-intent ones. This mismatch is a hypothesis for its low recall on k ≥ 2, not a demonstrated cause: length and intent count change together (see the A-12 comparison in §5). The proposal targeted 20–120 words. The acceptance rule is 6–90 words, and the observed range is 7–74. Nothing is truncated at 128 tokens. |
| [Length by style](../results/run1/eda/fig4b_length_by_style.png) | The style medians are close: 35 (short email) to 42 words (phone-call turn). | The style instruction changes wording more than length. Run 2 asks for longer phone and email turns. |
| [Topic co-occurrence](../results/run1/eda/fig5_cooccurrence.png) (307 multi-intent training messages) | The most frequent pairs appear 21–25 times. 4 of 66 pairs never appear, for example `request_refund + terminate_account`. | Spec sampling did not spread topic pairs evenly. Run 2 balances the pairs, and the error analysis checks whether dev errors cluster on rare pairs. |
| [CF transitions](../results/run1/eda/fig6_cf_transitions.png) | 79 of 135 flips (59%) are NOW↔LATER. DECLINED appears in only 17 flips. | RQ2 mostly tests NOW vs LATER. We report RQ2 by transition type and balance the transitions in run 2. |
| [Generation outcome](../results/run1/eda/fig7_generation_funnel.png) | Rejected: base 22 of 338 (7%), S 5 of 164 (3%), CF 33 of 194 (17%). The figure measures pipeline acceptance, not human-verified correctness. | A single targeted flip is the hardest case for the pipeline. The cause may be the writer, ambiguity, or the reader. Run 2 plans about 20% extra CF specs. |

## 4. Baselines and model configurations

**Baselines.**

| Baseline | Logic and configuration | Note |
|---|---|---|
| Single-intent DistilBERT (77-way) | Fine-tuned on the 9,005 BANKING77 train-pool utterances: 5 epochs, lr 5e-5, batch 32, max_length 128, seed 13. Predicts exactly one intent; a prediction outside the 12 topics counts as a false positive. | On our **BANKING77 source dev_eval partition (n = 479)**: 91.2% accuracy, 90.9% macro-F1. It cannot predict 0 or more than 1 intent, so comparing it with Model A shows the limit of single-intent classification. It does not isolate the architecture. |
| Always NOW | predicts NOW for every gold intent (the most frequent state) | oracle tagging; added after the second review |
| Majority state | intent-specific majority from train_main, with a global fallback | oracle tagging |
| Cue-word rules | Split the message into clauses. Align each intent to the clause the single-intent classifier scores highest for it. Apply cue pools (`configs/cue_pools.yaml`) in the order completion > negation > deferral; the default is NOW. | oracle tagging |

**Why there is no prompt-based (LLM) baseline yet.** The guide lists a prompt-based solution as one baseline option, and this is an LLM course. Our blind reader (Gemini 3 Flash) already labels every message zero-shot, but it **cannot serve as a baseline**. A message was accepted only when the reader agreed with its assignment, so on accepted data the reader matches the gold by construction. A fair prompt baseline needs a model and prompt that took no part in filtering. The plan adds Qwen2.5-1.5B zero-shot (local, no API cost) for the final round (§6 task 8).

**Configurations that produced the results below** (from `results/interim/model_*.json`):

| Parameter | Model A | B main | B S | B CF |
|---|---|---|---|---|
| Checkpoint | distilbert-base-uncased | same | same | same |
| Training data | 9,005 BANKING77 singles + 184 train_main messages | train_main: 184 messages, 315 intent instances | arm S only: 270 messages, 552 instances | arm CF only: 270 messages, 552 instances |
| Loss | BCE over 77 sigmoid outputs | sum of masked cross-entropies over 3 heads; the mask comes from the gold parent attributes | same | same |
| lr / batch / weight decay / warmup | 5e-5 / 32 / 0.01 / 10% | same | same | same |
| Epochs / early stopping | max 5, patience 1 | max 15, patience 3 | same | same |
| Checkpoint selection | best micro-F1 on dev_tune (BANKING77 dev_tune singles + 35 generated messages), at the best global threshold τ (selected τ = 0.20) | best 4-state macro-F1 on the dev_tune instances (n = 60) | same | same |
| Selected epoch | 5 | 15 (still improving) | 11 | 9 |
| Seed | 13 | 13 | 13 | 13 |

With the default 5 epochs and patience 1, Model B predicted NOW for everything. That is why 15 / 3 was used for all three B models.

**Diagrams:** [inference pipeline](../visuals/pipeline_inference.png) and [data generation](../visuals/pipeline_generation.png).

**A logged end-to-end run** (notebook `07_demo`, Model B arm CF), on training message `train-s0178`, which the models saw in training:

| Step | Output |
|---|---|
| Model A, top scores (τ = 0.20) | transaction_charged_twice 0.679 ✓ · change_pin 0.438 ✓ · direct_debit_payment_not_recognised 0.054 · pin_blocked 0.048 |
| Model B, `transaction charged twice [SEP] …` | status open 0.99 · polarity want 0.99 · timing now 0.99 → **NOW** (gold NOW) |
| Model B, `change pin [SEP] …` | status open 0.99 · polarity not_want 0.99 → **DECLINED** (gold DECLINED) |
| Final | 2 of 3 gold tuples. Model A **missed** `country_support` (LATER): its score stayed below τ, even on a training message. |

On a hand-written message that is in no dataset ("…I already activated the new card last night… today's exchange rate for euros? Next month I'll probably want to close this account."), Model A detected only `exchange_rate`. It missed a DONE intent and a LATER intent. This is the same pattern as the k ≥ 2 recall gap in §5: intents in DONE or LATER clauses get low scores. Successes and failures on the adjudicated dev_eval are in §5.3.

**Model B at inference.** The input is `"<label in words> [SEP] <message>"`, for example `"change pin [SEP] I've been charged twice …"`. The model runs once per detected intent. The three heads predict status, polarity and timing independently, and the argmaxes are decoded hierarchically: `done` → DONE; else `not_want` → DECLINED; else `later` → LATER; else NOW. The decoding does not enforce the topic-type restriction (DECLINED only for action topics). A DECLINED prediction on a problem or info topic would count as an error. In run 1 there were none, in oracle or end-to-end mode, for any arm.

**Metric populations.** Detection macro-F1 averages over the labels present in the gold of the evaluation set (all 12 topics). Model A's predictions outside the 12 topics count as false positives in micro-F1, but they do not add classes to the macro average. State macro-F1 averages over the states present in gold.

B main is **not** volume-matched to S and CF: it has fewer, unpaired messages. The controlled comparison is **S vs CF**.

**S/CF controls, verified by `corpus_audit`:**

- All 135 families appear in both arms, with the same base message and labels.
- S keeps every intent and state, and its text differs from the base (135/135).
- CF keeps the intent set and changes exactly one state (135/135).
- Training settings and checkpoint selection are the same for both arms.

Remaining differences:

- The state distribution differs slightly: NOW 246 vs 235, LATER 160 vs 165, DONE 96 vs 101, DECLINED 50 vs 51.
- CF transitions lean NOW↔LATER.

## 5. Initial results and error analysis

### 5.1 Human validation of dev_eval

Shai and Liza each annotated all 85 dev_eval items (57 standard messages and 14 contrast pairs) **blind**: separate sheets in a shuffled order, without the key and without any model output. Both sheets were frozen before the comparison. Agreement before adjudication:

| Measure | Value |
|---|---|
| Same number of intents | 0.99 (κ 0.98) |
| Same label set | 0.96 (label F1 0.98) |
| Same labels and states | 0.86 |
| κ status / polarity / timing | 0.73 / 1.00 / 0.98 |
| κ state (152 intents both labelled the same) | 0.89 |

Each annotator against the key (the intended labels):

| Measure | Shai | Liza |
|---|---|---|
| Exact match with the key | 0.93 | 0.86 |
| Label+state F1 | 0.96 | 0.93 |
| Contrast pairs: intended flip seen | 12/14 | 11/14 |
| Marked unclear | 4 | 6 |
| Marked not natural | 0 | 7 |

The two main sources of disagreement:

- **Hedged deferral** ("I may want to close it later"): Liza marked 5 of these *unclear*; the guide (§9) makes them LATER, and they were kept.
- **A matter that needs no action** ("already gone through, so no need to cancel it"): DONE vs DECLINED. This is where status κ (0.73) comes from.

**Adjudication.** 19 items were flagged: the annotators differ, either one differs from the key, or one marked the item unclear or not natural. We decided each one together, from the annotations and the guide only, with no model predictions in view: **9 kept, 10 rejected**.

| Reason for rejection | Items |
|---|---|
| Not natural (every matter deferred with no reason to contact the bank, an urgent matter postponed, or closing an account while updating its address) | 6 (1 standard, 5 contrast halves) |
| Ambiguous: "don't activate my new card *yet*" is DECLINED or LATER (like "for now", §9) | 2 (both halves of one pair) |
| Key error: both annotators independently read DECLINED where the key says DONE | 1 contrast half |
| Extra request: both annotators added `other` for an unplanned request, which a contrast pair may not have (§5 of the guide) | 1 contrast half |

Rejecting one half removes its pair. **The adjudicated dev_eval has 56 standard messages (96 intents) and 6 contrast pairs**, and every result below is re-scored on it. The models did not change: dev_eval is not used for training or tuning.

### 5.2 Results

dev_eval (adjudicated), one seed: 56 standard messages and 96 intent instances, plus 6 contrast pairs.

| Area | System | Result |
|---|---|---|
| Detection | single-intent baseline: micro-F1 / exact set | 0.487 / 0.232 (it never finds k = 0 or k ≥ 2) |
| | **Model A**: precision / recall / micro-F1 / macro-F1 / exact set | **0.913 / 0.760 / 0.830 / 0.842 / 0.589** (73 TP, 7 FP, 23 FN) |
| Tagging with gold intents (supports: NOW 54, LATER 21, DONE 11, DECLINED 10) | majority / cue rules: accuracy (macro-F1) | 0.552 (0.21) / 0.740 (0.64) |
| | always NOW: accuracy | 0.563 (54/96) |
| | **Model B** main / S / CF: accuracy (macro-F1) | **0.854 (0.85) / 0.896 (0.89) / 0.906 (0.91)** |
| End to end | A+B main / S / CF: tuple micro-F1 | 0.670 / 0.739 / 0.750 |
| | A+B main / S / CF: exact tuple set | 0.500 / 0.536 / 0.518 |

On their own subtasks, Model A beats the single-intent baseline and Model B beats the always-NOW, majority and cue-rule baselines, on this generated, human-adjudicated dev set.

**A mixed end-to-end result.** CF has the highest tuple micro-F1 (0.750), but a lower exact tuple-set accuracy than S (0.518 vs 0.536): CF does not win on every measure. Figures: [scores](../results/run1/eda/fig9_scores.png), [exact set by k](../results/run1/eda/fig10_exact_by_k.png), [RQ2](../results/run1/eda/fig11_rq2.png).

**Secondary: what the 77 outputs cost.** We ran two comparisons with the same seed and dev set:

| Detector | Outputs | Training data | P / R / micro-F1 | Exact set, k = 2 / k = 3 |
|---|---|---|---|---|
| **Model A** (main) | 77 | 9,005 BANKING77 singles + 184 generated (2% generated) | 0.913 / 0.760 / 0.830 | 0.48 / 0.23 |
| Model A, out-of-scope predictions dropped | 77 → 12 | same model | 0.986 / 0.760 / 0.859 | 0.52 / 0.23 |
| Model A-12 | 12 | 1,514 singles of the 12 topics + 184 generated (11% generated) | 1.000 / 0.896 / 0.945 | 0.90 / 0.54 |

- Dropping Model A's out-of-scope predictions adds only 0.03 F1, so confusion with BANKING77 neighbours is not the main cost.
- Model A-12 gains mainly in **recall on multi-intent messages**: 10 intents missed instead of 23.
- A-12 changes two things at once: the number of outputs, and the share of generated multi-intent messages in training, which rises from 2% to 11%. This comparison cannot separate the two.
- Our hypothesis is that the share of generated data drives most of the gain, because the model then learns that a message can carry several intents. A planned run tests it: 77 outputs with the generated messages oversampled (`--generated-weight`).
- A-12's numbers are optimistic by construction. dev_eval has no out-of-scope requests, so a 12-output model is never penalised for mapping a neighbouring BANKING77 request onto one of the 12. Model A stays the main detector.

[Score chart](../results/run1/eda/fig9_scores.png): baselines vs our models, one panel per subtask.

**Per topic** ([table](../results/run1/eda/per_topic.md), [chart](../results/run1/eda/fig8_topic_f1.png)). Supports are small: 3–12 intents per topic.

- Model A is weakest on `request_refund` (F1 0.62), `cancel_transfer` (0.63) and `country_support` (0.67). In each case the problem is low recall.
- Model A-12 gains most on exactly these three topics.
- The single-intent baseline scores F1 0 on 5 topics. It predicts one topic per message, and on these 5 it never picks the right one.

**Per-state F1, every tagger** (gold intents; supports NOW 54, LATER 21, DONE 11, DECLINED 10):

| Tagger | Accuracy | Macro-F1 | NOW | LATER | DONE | DECLINED |
|---|---|---|---|---|---|---|
| majority state | 0.552 | 0.214 | 0.71 | 0.15 | 0.00 | 0.00 |
| cue rules | 0.740 | 0.642 | 0.82 | 0.09 | 0.76 | 0.89 |
| B main | 0.854 | 0.846 | 0.87 | 0.81 | 0.70 | 1.00 |
| B S | 0.896 | 0.891 | 0.92 | 0.84 | 0.86 | 0.95 |
| B CF | 0.906 | 0.907 | 0.92 | 0.84 | 0.91 | 0.95 |

B CF and B S differ by one intent (87 vs 86 of 96 right). Detection precision and recall for every detector: single-intent 0.661 / 0.385 (37 TP, 19 FP, 59 FN), Model A 0.913 / 0.760, Model A out-of-scope dropped 0.986 / 0.760, A-12 1.000 / 0.896.

The cue rules reach LATER F1 0.09: they read 20 of 21 LATER intents as NOW. The confusion matrices (B main / S / CF errors: 14 / 10 / 9 of 96) are in `results/run1/evaluation.md` and on a backup slide.

**RQ2: S vs CF** (oracle tagging, 6 adjudicated contrast pairs).

| Measure | S | CF | CF − S (95% CI) |
|---|---|---|---|
| Whole-pair accuracy | 0/6 = 0.000 | 4/6 = 0.667 | **+0.667 (+0.333 to +1.000)** |
| Whole-pair accuracy before adjudication (14 pairs, for reference) | 4/14 = 0.286 | 9/14 = 0.643 | +0.357 (−0.071 to +0.714) |
| Standard messages: all states correct (49 messages with k ≥ 1) | 0.816 | 0.837 | +0.020 (−0.061 to +0.102) |
| Standard messages: mean per-message state accuracy | 0.898 | 0.915 | +0.017 (−0.034 to +0.078) |

Pair-level counts:

| | Pairs |
|---|---|
| Both correct | 0 |
| Only S correct | 0 |
| Only CF correct | 4 |
| Neither correct | 2 |

**Bootstrap.** We use a paired bootstrap over evaluation units: contrast pairs for whole-pair accuracy, messages for the standard set. It runs 10,000 resamples with seed 13 and takes the percentile 95% CI (`scripts/evaluate.py: bootstrap_ci`).

These intervals cover the uncertainty from the **evaluation sample, given one training seed**. They do not include seed-to-seed variability. On the 6 adjudicated pairs the interval excludes 0, but it rests on 6 units (a percentile bootstrap over 6 pairs can take only a few values) and one seed. As a robustness check, an exact sign test on the discordant pairs (4 of 4 favour CF) gives p = 0.0625 one-sided and p = 0.125 two-sided, so it does not reject at 5%. The arms are matched in volume and families but not in every respect: CF has slightly fewer NOW states (235 vs 246) and different edits, so RQ2 compares the CF strategy as a whole with rewording, not a pure "one flip" mechanism. The standard-message interval includes 0. We read RQ2 as **a consistent direction in favour of CF, not yet a confirmed effect**: the same direction held before adjudication on 14 pairs, and the pairs were removed from the annotations alone, before any per-item prediction was inspected. The final test (100 pairs, three seeds) decides.

**Error categories.** Counts are from the dev confusion matrices and the detection outputs. Causes marked *likely* are hypotheses, not tested causes. The counts overlap and come from different models, so they are not additive; §5.3 shows an inspected example for categories 2, 5 and 6; categories 5 and 6 were found by reading the dev errors.

| Category | Evidence | Likely cause | Effect on a router | Fix to try |
|---|---|---|---|---|
| 1. Missed intents in multi-intent messages | Model A exact set by k: 1.00 (k = 0), 0.87 (k = 1), 0.48 (k = 2), 0.23 (k = 3). 23 FN vs 7 FP. | One global threshold (τ = 0.20, chosen on dev_tune) that favours precision; only 44 training messages with k = 3 | A second or third request is never routed | Select τ on dev_tune for recall at k ≥ 2, or use a deployable adaptive rule (e.g. a lower τ for the 2nd and 3rd ranked labels); more k ≥ 2 training data |
| 2. LATER ↔ NOW confusion | Model B main: 4 LATER→NOW and 4 NOW→LATER. The generator's blind reader made the LATER→NOW error in 32 of its 45 state rejections. | **Seen in rejected generations:** a deferral written weakly, next to a question asked now ("I'll try again later—what should I do then?"), or "later" appended mechanically | A deferred request is handled too early, or a current one is postponed | Writer prompt with an explicit deferral trigger; balanced CF transitions |
| 3. DONE read as NOW | Errors fell from 4 of 11 DONE (main) to 1 of 11 (CF) in this pilot | A resolved matter described with a past event still reads like a problem | The agent re-opens a closed issue | Holds on the adjudicated gold; inspect the errors |
| 4. Data-generation defects (upstream) | 10 standard messages and 11 pairs rejected on read, then 1 message and 8 pairs in human adjudication (one key error: "no need to cancel it" keyed DONE, read DECLINED by both annotators); training data not yet read | **Seen on read:** the LLM writer adds unsolicited refusals, a vague "for now", and incoherent facts | Label noise in training | Prompt fixes plus a sampled human audit of the training arms |
| 5. Detector misses refused intents | Model A recall on DECLINED 5/10 vs 0.76–0.86 for the other states (§5.2); failure 1 in §5.3 | *Likely:* BANKING77 singles are almost all requests to act; 28 DECLINED intents in train_main | A refusal the agent should respect is not routed | Oversample generated messages; report recall by state |
| 6. Deferral cue attributed to the wrong intent | Failure 3 in §5.3 (one message; not yet counted) | *Likely:* Model B marks the target only by its name, not its position | Questions asked now are postponed, or the reverse | Mark the intent's position or span in the input (taken from Model A's evidence at inference, never from gold); more k = 3 mixed-state training messages |

**Detection recall depends on the state.** Reading Model A's misses showed a pattern: it often misses an intent the customer **refuses** ("please don't cancel the transfer"). Recall by gold state on the 56 standard messages:

| Detector | NOW | LATER | DONE | DECLINED |
|---|---|---|---|---|
| Model A | 41/54 = 0.76 | 18/21 = 0.86 | 9/11 = 0.82 | **5/10 = 0.50** |
| Model A-12 | 47/54 = 0.87 | 20/21 = 0.95 | 11/11 = 1.00 | 8/10 = 0.80 |

Our hypothesis: the 9,005 BANKING77 singles are almost all requests *to act*, so a mention that refuses the action looks unlike its label. Only 28 DECLINED intents are in train_main. A-12, with a larger share of generated messages, finds 8 of 10. The supports are small (10 DECLINED intents), so this is a lead for the oversampling run, not a result.

### 5.3 Successes and failures (adjudicated dev_eval)

IDs: successes `dev_eval-s0026`, `dev_eval-s0034`, `dev_eval-c0000` (both halves); failures `dev_eval-s0004`, `dev_eval-s0054`, `dev_eval-s0042`. These examples were chosen after the annotation was frozen and adjudicated, by reading every Model A miss and every Model B state error. They are the only dev_eval messages quoted in this report. Model B columns use the gold intents (oracle); the last column is the full system, A + B CF. Notebook `06_train_evaluate`, section "Successes and failures", prints all of them.

**Success 1: three states in one message, including the "declined" trap.**
> "Hi, I noticed my card payment was declined today and I'd like to know why. Please don't cancel the bank transfer I already sent, as it needs to go through for my rent. Also, I'll ask later which countries you support for card use when I'm planning a trip."

| Intent | Gold | Model A | B main | B S | B CF | A + B CF |
|---|---|---|---|---|---|---|
| `declined_card_payment` | NOW | found | LATER | NOW | NOW | NOW |
| `cancel_transfer` | DECLINED | found | DECLINED | DECLINED | DECLINED | DECLINED |
| `country_support` | LATER | found | LATER | LATER | LATER | LATER |

The full system gets the whole set right. "Declined" belongs to the bank's label (`declined_card_payment`, wanted NOW), while the customer's own refusal is the DECLINED state of `cancel_transfer`: the models keep the two apart. B main reads the first intent as LATER, probably taking the "later" of the third clause.

**Success 2: a hedged deferral.**
> "I'm fed up. I was charged twice for the same purchase and I need someone to check it. Also, can you tell me which countries my card actually works in? I'm not closing the account today, but I may want to shut it down later once this is sorted."

Every system gets `transaction_charged_twice` NOW, `country_support` NOW, `terminate_account` LATER. "Not today… may want to later" is not a refusal; the guide (§9) makes it LATER, and the models agree. One of the two annotators marked this intent *unclear*, which shows it is not trivial.

**Success 3: one contrast pair, where CF is right and main is wrong.**
> A: "Hi, I've **already activated** the new card that just came in, so that part is sorted. I'm calling because I want to close my bank account and need to know what needs to happen next."
> B: "Hi, I've **decided not to activate** the new card that just came in, so please leave that alone. I'm calling because …" (same ending)

| Half | Intent | Gold | B main | B S | B CF |
|---|---|---|---|---|---|
| A | `activate_my_card` | DONE | DONE | DONE | DONE |
| A | `terminate_account` | NOW | **DONE** | NOW | NOW |
| B | `activate_my_card` | DECLINED | **NOW** | **NOW** | DECLINED |
| B | `terminate_account` | NOW | NOW | NOW | NOW |

Only CF gets both halves. B main carries "already… sorted" over to the account closure, and both main and S read "decided not to activate" as a request. This is RQ2 at the level of one pair: the flipped wording is what the CF arm was trained on.

**Failure 1: a missed refusal.**
> "Hi, my new card just arrived — how do I activate it? Also, please don't cancel the transfer I sent this morning; I still want it to go through."

Model A finds `activate_my_card` but not `cancel_transfer`, so the full system drops it, even though every Model B arm tags it DECLINED when it is given the intent. This is the DECLINED recall gap above (5 of 10). *Effect:* the router never learns the customer explicitly does not want the transfer cancelled. *Fix to try:* oversample the generated messages (planned run), and report recall by state.

**Failure 2: a conditional deferral read as NOW.**
> "Hi there — could you help me change my card PIN once my new card arrives? Thanks!"

Gold `change_pin` LATER (rule 6: "once X" is a conditional deferral). All three Model B arms say NOW. *Likely cause:* a polite request phrased in the present, with no time word ("later", "next week"); the deferral is only in the condition. This is error category 2 (LATER ↔ NOW). *Fix to try:* more conditional deferrals in the run-2 writer prompt, and CF flips between "now" and "once X".

**Failure 3: one deferral cue leaks onto the other intents.**
> "Hi! Quick question — does my card work in Spain and Japan? Also, what exchange rate do you use when I pay in another currency? I noticed an ATM gave me $60 when I asked for $100, but I'll deal with that later once I'm back home and can check the receipt."

| Intent | Gold | Model A | B main | B S | B CF |
|---|---|---|---|---|---|
| `country_support` | NOW | **missed** | NOW | NOW | **LATER** |
| `exchange_rate` | NOW | found | NOW | NOW | **LATER** |
| `wrong_amount_of_cash_received` | LATER | found | **NOW** | **NOW** | LATER |

Model A also adds `wrong_exchange_rate_for_cash_withdrawal`. The arms fail in opposite directions: main and S read every intent as NOW, CF reads every intent as LATER. *Likely cause:* Model B sees the whole message and only the intent name marks the target, so in a three-intent message the one deferral cue is not tied to its own clause. *Effect:* two questions asked now are postponed. *Fix to try:* mark the intent's position or evidence span in the input (predicted at inference, not gold), and more k = 3 messages with mixed states in training.

**What these results show and do not show.**

- **They show:** the pipeline and both models work end to end, and the direction favours CF training.
- **They do not show** a reliable CF effect: one seed and only 6 adjudicated pairs.
- The blind reader is a filtering gate, not label validation. It may keep messages whose cues an LLM finds easy, and human adjudication then removed further unclear or unnatural items, so dev_eval may be easier than real traffic. The human-written test checks this.
- The dev gold is human-adjudicated, but it comes from the same generation pipeline as the training data (in-distribution).

## 6. Completion plan

*This was the plan at the midterm. It was replaced after the feedback: [from the midterm to the final system](post_midterm/README.md).*

| # | Task | Scope | Owner | Due | Output | Risk | Fallback |
|---|---|---|---|---|---|---|---|
| 1 | Human validation of dev_eval (**done 10 Dec**, §5.1) | Blind double annotation of 85 items. Report: items and pairs annotated; agreement before adjudication (intent-set agreement and label F1 per message; κ for status / polarity / timing / state on intents both annotators labelled the same); corrected labels, rejected messages and invalidated pairs; final set size and state distribution. Then re-score **all** systems on the adjudicated labels. Annotation is frozen before any model prediction is shown, and items are never removed because a model gets them wrong. | Shai, Liza | 12-11 | `adjudication/report.md`, adjudicated dev_eval, updated tables | low agreement on LATER | Narrow the LATER rule, document it, and apply it to all items regardless of model output |
| 2 | **Evidence freeze** | Save the predictions, metrics, dataset version (manifest with hashes) and configs used on the slides | Shai | 12-12 | tag `midterm-evidence` | late changes | slides cite the frozen version only |
| 3 | Midterm presentation | slides from this report; examples from train (pipeline) and adjudicated dev (results) | Both | 12-12 | `slides/midterm.pptx` and `slides/midterm.pdf` | Adjudication runs late; no time to rehearse | Present the pre-adjudication numbers, clearly labelled provisional, and show the agreement status; the logged run from notebook 07 replaces a live demo if it fails |
| 4 | Generation run 2 | Writer prompt fixes (deferral trigger, no unsolicited refusals, style variety, balanced CF transitions); a cheaper reader, validated against the human dev labels; about 600 train specs | Shai | 12-16 | `data/pipeline/run2` and its funnel | reader cost | keep the current reader with a smaller run |
| 5 | Sampled audit of the training arms | 30 families per arm. The reviewer sees base, S and CF **together** and checks that S keeps every state and CF changes exactly the designated one. | Liza | 12-17 | audit table | high defect rate | filter rules, then regenerate |
| 6 | Generated test set | From sealed test sources only. Target 300 messages + 100 contrast pairs (minimum 150 + 50). Blind double review; frozen with SHA-256. The adjudicated dev_eval stays **development** data and is never reported as test evidence. | Both | 12-19 | frozen test | annotation hours | the minimum size, same protocol |
| 7 | Human-written test | 20 messages per member, cross-annotated, **frozen on 12-20**. Never used for prompt changes, training or model selection. | Liza | 12-20 | `data/human_test/` | time | 24 messages |
| 8 | Training: Model A × 3 seeds; Model B S and CF × 3 seeds | the configurations in §4; Qwen2.5-1.5B zero-shot baseline added | Shai | 12-23 | checkpoints, configs | compute | fewer epochs, keep 3 seeds |
| 9 | Experiment lock | freeze configs, prompts, seeds and checkpoints; git tag | Both | 12-24 | tag + log | late changes | changes after the lock are reported as post-hoc |
| 10 | Final scoring and statistics | One test pass. RQ1 tables. RQ2 per pair and seed (see below). | Both | 01-03 | results + CIs | inconclusive RQ2 | report it as inconclusive or negative and analyse when CF helps |
| 11 | Probes (robustness set) | cue-swap probes as a separately labelled set | Liza | 01-03 | probe results | generation difficulty | report as a limitation |
| 12 | **Final presentation and repository submission** | deck, README, notebooks, configs, manifests, data and licence notes, clean-environment run | Both | 01-10, or earlier if the course schedule sets it | final deck + repo | A clean-clone run fails; numbers differ between README, slides and results | Rehearse a clean-clone run on 01-05; every number in the slides and README is generated from `results/` |

**Final RQ2 procedure.**

1. For each test pair and each of the 3 paired seeds, record whole-pair correctness for S and for CF.
2. The estimate is the mean over pairs of the mean over seeds of (CF − S).
3. The 95% CI comes from a paired bootstrap that resamples pairs, 10,000 times, keeping each pair's three seeds together.
4. Seed-to-seed variability is reported separately, as the SD of the per-seed differences.
5. The change on the standard test is reported the same way, with messages as the unit.

**Reproducibility.** The whole pipeline runs from seven notebooks, in order: `01_build_specs` (BANKING77 partition and assignments) → `02_generate` → `03_export_review` (with the audit) → `04_eda` → `05_review_agreement` → `06_train_evaluate` (the training code of Models A and B is in its cells) → `07_demo`. Shared infrastructure (schema, API client, generation loop, baseline rules, scoring) lives in `scripts/` and is called from the notebooks; `tests/` covers it offline. Every API call is cached and logged against a $10 project cap ($3.50 used so far). The generation prompts, the sampling policy and the repair rule are in `scripts/qs/pipeline.py` (backup slide).

---

## Update, 13 December 2026: the detector now has 12 outputs

The sections above describe run1 as it was, with a 77-output Model A; they are kept unchanged. A later study
([model_a_scope_investigation.md](model_a_scope_investigation.md)) replaced that detector with a 12-output one
trained with the other BANKING77 utterances as all-zero negatives. On dev_eval (seed 13): detection micro-F1
0.830 → 0.989, end-to-end CF 0.750 → 0.905, refused actions found 5/10 → 10/10. Model B and RQ2 are unchanged.
The configuration was chosen on these development messages, so the gain is optimistic.

Two statements above no longer hold for the current system. First, the 0.945 of Model A-12 (§5) came from a model that
activates on about 88% of out-of-scope messages, so it was not a usable 12-output detector. Second, "add refusals to
training" is no longer needed to fix the `dev_eval-s0004` miss; the current misses are two indirectly worded requests
(`dev_eval-s0056`, `dev_eval-s0042`).
