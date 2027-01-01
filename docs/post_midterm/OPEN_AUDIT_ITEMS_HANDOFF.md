# QuotedScope: four remaining release items and experiment readiness
**Prepared 1 January 2027 | English | Proposed handoff for team review; no repository change**

## Decision summary
| Item | Observed result | Next owner action |
|---|---|---|
| External-writer slide | Missing from the 22-slide PPTX at the pinned final post-midterm revision (17 main + 5 backup). Slide 13 covers the two project authors only. The README already describes the later outside-writer experiments correctly. | Team: add one compact English results/limitations panel or an additional backup slide, then regenerate both PPTX and PDF together. |
| QuickAssist | Missing from `docs/references.md` in main, post-midterm, liza-final-fixes, collection/outside-writers, collection/round3-kits, analysis/intent-wording and deck-options. Verified the actual course project's primary README and runner. | Team: insert the copy-ready paragraph and citation below, not a new literature review. |
| Runnable README example | **Already exists** on post-midterm and the other final branches. The public saved-output replay actually ran successfully in a local read-only checkout using unchanged locked files. Main remains old. | Do not rewrite the demo. Optional small fenced command/output for visibility; publish agreed final candidate only after both owners sign off. |
| Review of 15 + 26 | 41 source groups, 50 text variants (16+34). All 145 evidence spans exact; all populated in-scope keys legally encoded. Single-session source-only AI read flagged 13 messages for adjudication; it is not the two-session blinded evaluation or human gold. | The project authors: resolve disputed items independently before comparing notes. Preserve nulls and separate edits from originals. |
| People versus AI | Reported planned, not verified as executed; current matching inputs and independent human holdout are incomplete. | Freeze a manifest and same-situation controls. Do not start the paid generation/training run while holdout labels or grouping are unresolved. |

Repository snapshot: `post-midterm` was identical to [658576fd1dd00e07119cb792dcc628f7d2f7151d](https://github.com/shaico111/QuotedScope/commit/658576fd1dd00e07119cb792dcc628f7d2f7151d) when checked; main [2c3633523b1c1c0ba26ce49438ddb2a3d82062ad](https://github.com/shaico111/QuotedScope/commit/2c3633523b1c1c0ba26ce49438ddb2a3d82062ad) is 82 commits behind. The collection and intent-wording branches include distinct follow-up materials. No merge is implied. This handoff changes no code, labels, data or slides and contains no participant messages, private journals, identity keys or contact details.

## 1. Slide: outside authors and follow-up training
### Copy-ready slide (one panel, not a dense new presentation)
**Outside writers expose the generalization gap**

- **142** scenario-based first replies from **18 other writers**; **127** scored.
- Joint CF, exploratory tuple F1: **0.379** original | **0.558** + outside-writer responses | **0.375** + rewordings of existing synthetic training messages.
- The result is promising, not a confirmed human-gold improvement.

**Footer:** AI-written reference labels; 89/127 English inputs translated by AI; six held-out writer groups; five seeds; scenarios and label mixtures differ. No real bank-customer validation.

**Speaker note (20–30 seconds):** Adding roughly 100 responses from other writers improved the exploratory result (+0.179 tuple F1, reported 95% interval [+0.147,+0.224]); adding the same number of rewordings did not. These are not new final-test scores. The writers followed fictional situations, most messages were translated, AI labels were used for both training and scoring, and the added data differed in scenario and label distributions. Our next check uses independent human labels and previously unseen writers and scenario families. We cannot infer that human wording alone caused the improvement.

**Design placement:** insert after current slide 13 if time permits, or use a backup panel and add one outside-writer sentence to the conclusion. The current deck already explains the 24 author-written test messages on slide 13 (0.95 to 0.53); those are a different, locked test. Do not replace the 24-author comparison with 127 outside replies or label the latter real customer records. Avoid calling 0.558 a checkpoint; 30 models in condition B across groups/seeds, with no weights saved. If adding an 18th main slide, update counters and confirm the course's 15-minute cap; keep existing design language and export both files.

Sources: [Outside writer evaluation](https://github.com/shaico111/QuotedScope/blob/658576fd1dd00e07119cb792dcc628f7d2f7151d/docs/post_midterm/23_outside_writers.md) and [outside writer training](https://github.com/shaico111/QuotedScope/blob/658576fd1dd00e07119cb792dcc628f7d2f7151d/docs/post_midterm/24_outside_training.md). Actual pinned `slides/final.pptx` inspected by extracting slide XML from a checkout at the matching Git revision; slide 13 is author-written, slide 17 lists future collection, no outside-writer slide appears.

**Acceptance:** slide contains 142/127/18 with correct population; B–A interval and AI-label qualification appear together; matching slide count/PPTX/PDF; final README links selected final deck, not outdated main. No changes to frozen results.

## 2. QuickAssist: missing related local project
Insert this row under a new **Prior course project (context, not peer-reviewed evidence)** heading in `docs/references.md`:

| Reference | Link |
|---|---|
| Bolshinsky, Inbal; Kupiec, Shani; Sasson, Almog; Margaliot, Nadav. *QuickAssist: Intent-Aware Chatbot for Customer Support*. HIT NLP course project (2025), GitHub repository. | [Pinned repository README](https://github.com/shaniKupiec/QuickAssist/blob/23ddf17e0d7708c3667f32031d230a831fe0247d/README.md); [experiment runner](https://github.com/shaniKupiec/QuickAssist/blob/23ddf17e0d7708c3667f32031d230a831fe0247d/Final_PPT/components/experiment_runner.py) |

Copy for the related-work text or a short slide-4 footnote:

> QuickAssist compares direct customer-support response generation with two-stage generation conditioned on ground-truth or predicted intent. It reports better response metrics for its fine-tuned two-stage configuration. We reuse the useful distinction between given and predicted intents in our diagnostics, but QuotedScope predicts multiple intent–state tuples rather than generating customer-support responses. The tasks and metrics are different, so this is context, not a numerical comparison.

The primary project README identifies the four authors, HIT NLP course, BERT/T5 single-step and two-step configurations, automatic and LLM-assisted response metrics. The pinned runner confirms explicit ground-truth vs predicted intents. The prior course audit places it in Spring 2025; if the final bibliography must avoid relying on the gallery date, omit the year rather than invent a publication year. Do not cite it as a peer-reviewed publication, report its grade, or claim QuotedScope outperforms it.

**Acceptance:** exact link works, title/authors match the project, explicitly distinguish the tasks and evaluation. No claims about grades or comparable performance.

## 3. README: actual runnable example already present
The pinned README has `Run it → Replay a saved example` with `python -m scripts.show_example`. It separates saved-output replay from inference with a trained checkpoint. The `scripts/show_example.py` script verifies SHA-256 of archived gold and predictions, uses stdlib, and accepts a record ID; default is `r2-test-c0001`. This is already functional in the final branch. Main's old README has no such command.

**Optional minimal readability patch**: place below the existing explanation (do not remove the setup/limitations):

```sh
# From the repository root; Python 3.12, no model or API key needed
python -m scripts.show_example r2-test-c0001
```

Representative output, abridged from this audit's successful execution:
```text
Replay of saved end-to-end predictions. No new inference.
r2-test-c0001
Reference    top_up_limits = ACTIVE
r2-test-c0001:CF
Reference    top_up_limits = DEFERRED

att | S    0/5 correct (both messages)
att | CF   5/5 correct (both messages)
pipeline | CF    4/5 correct (both messages)
haiku zero-shot | -    1/1 correct (both messages)
```

Actual smoke test: in a local read-only checkout the Git diff between current local working revision and pinned 658576f was empty for the replay script, frozen messages/predictions and final PPTX. Ran `PYTHONDONTWRITEBYTECODE=1 python3 -B -m scripts.show_example` and `PYTHONDONTWRITEBYTECODE=1 python3 -B -m scripts.show_example own-liza-12`, exit 0 both; default pair as above, author example Joint CF 5/5 whole-message. No new inference, training, downloads or package installation. Replay itself checks the saved fingerprints. Preserve existing CPU verification steps too.

Do not imply the replay accepts arbitrary text. Existing new-message workflow is `python -m scripts.predict --model models/repeats/trial-01/final/att_CF_13 "Please cancel my transfer."`, and requires the team's trained checkpoint; weights were not retained publicly. A fresh evaluator cannot run arbitrary inference from the public repo alone. Explain the distinction instead of inventing saved weights.

Source: [README](https://github.com/shaico111/QuotedScope/blob/658576fd1dd00e07119cb792dcc628f7d2f7151d/README.md#run-it), [show_example.py](https://github.com/shaico111/QuotedScope/blob/658576fd1dd00e07119cb792dcc628f7d2f7151d/scripts/show_example.py), [reproduction limits](https://github.com/shaico111/QuotedScope/blob/658576fd1dd00e07119cb792dcc628f7d2f7151d/docs/post_midterm/21_reproducibility.md).

**Acceptance:** a clean final checkout runs the exact replay command offline and reports the same counts. Arbitrary inference only when an identified checkpoint exists. No private credentials or regenerated results.

## 4. Review of the 15 + 26 materials
Read only the public anonymized files; current branch versions match the [pinned collection commit](https://github.com/shaico111/QuotedScope/tree/9aabbe290a93d84f00d59bc3d8c25d308af8af61/data/collection/outside). Original participant wording is not copied into this report. Existing messages and labels remain untouched.

### Structural verification, completed
| Check | reviewed_15 | reviewed_26 |
|---|---:|---:|
| Source groups | 15 | 26 |
| Unique text IDs, variants | 16 | 34 |
| Language distribution HE / RU / EN | 8 / 6 / 2 | 21 / 2 / 11 |
| Original/provenance composition | 13 editorial adaptations; 1 writer revision; 1 writer follow-up; 1 combined writer-fragment text | 26 deidentified first replies (18 after handoff + 8 QS-21); 8 editorial versions |
| Blind file records have only message ID, language, text | 16/16 | 34/34 |
| Blind text exactly equals its matching keyed variant | 16/16 | 34/34 |
| Verbatim evidence spans present in source text | 46/46 | 99/99 |
| Populated in-scope key consistent with suggested labels and legal tuple domains, no duplicate intent or >3 in-scope topics | 16/16 | 31/31 non-null |
| Null target | 0 | 3 |
| Empty in-scope list | 1 (other only) | 0 |
| Exact duplicate text within packet | 0 | 0 |
| Paired versions separated across the documented 17+17 review sets | N/A | 8/8 |
| English draft present | 16/16 | 34/34 |

This verifies format, not correct intent, permission, naturalness, translator equivalence, or generalization. Null is not an empty intent list. Exact textual evidence is not proof it supports the selected state. The 41 source groups are not 41 eligible independent test samples: many texts are editorial adaptations, source families and authors overlap, and 15 arose from the earlier rejected set.

Blob SHAs at current branch and pinned revision were identical:
- `data/collection/outside/reviewed_15/messages.jsonl`: `455dab8213b3e9790d3a1930f32fd28001802d06`
- `data/collection/outside/reviewed_15/reviewed_15.json`: `be534f73fc63f3c0639a1cca6ba2b22d48e872e7`
- `data/collection/outside/reviewed_26/messages.jsonl`: `d23fd11d244316914d3ef57d41222c087dbd2fde`
- `data/collection/outside/reviewed_26/reviewed_26.json`: `d0800179c4806c70bf93c9f1694a5b54a6567600`

### Source-only semantic check, completed but provisional
I read the 50 published source texts in their source language and recorded my suggested in-scope decisions before opening `reviewed_15.json` or `reviewed_26.json`. I then compared those decisions against the proposed keys and inspected all English drafts. This is a single AI reviewer, **not** two fresh isolated sessions: both related versions appeared in this review, and the README summaries had already supplied context. It is not a formal agreement statistic, no human gold was established, and no independent test result is claimed. There are **23 non-English variants** (21 HE + 2 RU); reviewed_15 has **14** non-English variants. Thirty-seven translated variants total; 13 English originals/variants remain as English. High-level translated meaning generally matches the displayed source; disputed semantic decisions are not solved by fluent translation. Exact token limits are pending.

13 ID-level cases are marked for discussion (5 in first packet, 8 in second), including the 3 existing null targets. The remaining 37 are consistent under this limited in-scope reading; this is not human agreement or formal inter-annotator reliability. Other requests and boundaries can still be reviewed. The proposed keys are left unchanged.

### 4.1 reviewed_15 (16 variants, 15 source groups)
| Review ID | Current proposed in-scope key | AI screening status | Reason or caveat |
|---|---|---|---|
| review-001 | empty (other only) | Consistent | Source-only read supports the proposed in-scope tuple. |
| review-002 | terminate_account: UNWANTED; cancel_transfer: REVERSAL | ADJUDICATE | Closure execution is not stated. UNWANTED is reasonable if still open; hold if closure had already happened. REVERSAL for cancelled transfer is clear. |
| review-003 | edit_personal_details: CONTESTED | ADJUDICATE | CONTESTED is clear. Decide whether the conditional callback is a separate other request or a contact preference in the same matter. |
| review-004 | terminate_account: UNWANTED | Consistent | Source-only read supports the proposed in-scope tuple. |
| review-005 | wrong_amount_of_cash_received: FULFILLED | Consistent | Source-only read supports the proposed in-scope tuple. |
| review-006 | change_pin: FULFILLED; cancel_transfer: REFUSED_CLOSED | Consistent | Source-only read supports the proposed in-scope tuple. |
| review-007 | wrong_amount_of_cash_received: CONTESTED; request_refund: FULFILLED; change_pin: DEFERRED | ADJUDICATE | ATM refusal and settled book refund clear. PIN deferral depends on the Sunday reference. Camera footage/documentation may be integral to investigating the ATM, or a separate other request that exceeds three matters. Combined/editorial response, not independent evidence. |
| review-008 | transaction_charged_twice: CONTESTED; terminate_account: REFUSED_CLOSED; cancel_transfer: REVERSAL | Consistent | Source-only read supports the proposed in-scope tuple. |
| review-009 | request_refund: REVERSAL; country_support: ACTIVE | ADJUDICATE | Refund REVERSAL clear. Bank availability/support/branch in another country may be out of scope rather than a card country-support query; rule 1 and the precise topic definition need agreement. |
| review-010 | request_refund: UNWANTED | ADJUDICATE | UNWANTED is supported by rule 8 when bank refund is never performed and no longer needed; FULFILLED is tempting under the independently settled matter rule. Resolve explicitly, not by copying the scenario. |
| review-011 | country_support: DEFERRED; cancel_transfer: FULFILLED; wrong_amount_of_cash_received: REFUSED_CLOSED | Consistent | Source-only read supports the proposed in-scope tuple. |
| review-012 | top_up_limits: FULFILLED | Consistent | Source-only read supports the proposed in-scope tuple. |
| review-013 | cancel_transfer: UNWANTED; exchange_rate: FULFILLED | Consistent | Source-only read supports the proposed in-scope tuple. |
| review-014 | change_pin: REVERSAL; declined_card_payment: REFUSED_CLOSED | Consistent | Source-only read supports the proposed in-scope tuple. |
| review-015 | wrong_amount_of_cash_received: REFUSED_CLOSED; edit_personal_details: CONTESTED | Consistent | Source-only read supports the proposed in-scope tuple. |
| review-016 | declined_card_payment: REFUSED_CLOSED; edit_personal_details: DEFERRED | Consistent | Source-only read supports the proposed in-scope tuple. |

### 4.2 reviewed_26 (34 variants, 26 source groups)
| Review ID | Current proposed in-scope key | AI screening status | Reason or caveat |
|---|---|---|---|
| r26-001 | declined_card_payment: ACTIVE | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-002 | change_pin: UNWANTED; activate_my_card: FULFILLED; wrong_amount_of_cash_received: FULFILLED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-003 | exchange_rate: ACTIVE | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-004 | country_support: DEFERRED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-005 | request_refund: CONTESTED; transaction_charged_twice: REFUSED_CLOSED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-006 | edit_personal_details: REFUSED_CLOSED; exchange_rate: ACTIVE; activate_my_card: ACTIVE | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-007 | null (withhold) | ADJUDICATE | Existing null target is appropriate. Double reimbursements are not unambiguously double charges and rejection is not stated; retain ambiguity. |
| r26-008 | exchange_rate: ACTIVE | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-009 | terminate_account: UNWANTED | ADJUDICATE | Explicitly keep an account active, but no closure proposal stated; UNWANTED plausible. Confirm whether this is sufficiently raised under rule 1. |
| r26-010 | cancel_transfer: CONTESTED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-011 | transaction_charged_twice: DEFERRED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-012 | change_pin: UNWANTED; wrong_amount_of_cash_received: ACTIVE | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-013 | edit_personal_details: UNWANTED; cancel_transfer: CONTESTED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-014 | wrong_amount_of_cash_received: ACTIVE; terminate_account: REVERSAL | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-015 | null (withhold) | ADJUDICATE | Existing null target is appropriate. Generic loading-account answer does not establish amount/frequency limits. Cancel reversal and activation contest are clear. |
| r26-016 | top_up_limits: DEFERRED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-017 | top_up_limits: DEFERRED; change_pin: REVERSAL | ADJUDICATE | The email explanation was insufficient and the phone contact is requested tomorrow. DEFERRED is plausible for the limit answer; clarify whether contact is a separate other request, and whether the answer is currently wanted versus explicitly scheduled. PIN REVERSAL clear. |
| r26-018 | request_refund: UNWANTED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-019 | activate_my_card: ACTIVE | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-020 | null (withhold) | ADJUDICATE | Existing null target is appropriate. Conditional 'would refuse' may imply an actual refusal, but does not settle it. ACTIVE vs CONTESTED unresolved; the cancellation request itself is clear. |
| r26-021 | top_up_limits: FULFILLED; cancel_transfer: REVERSAL; activate_my_card: CONTESTED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-022 | edit_personal_details: REVERSAL; activate_my_card: UNWANTED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-023 | terminate_account: REVERSAL; edit_personal_details: DEFERRED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-024 | country_support: ACTIVE | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-025 | change_pin: UNWANTED; activate_my_card: FULFILLED; wrong_amount_of_cash_received: REFUSED_CLOSED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-026 | transaction_charged_twice: DEFERRED | ADJUDICATE | DEFERRED plausible if future card-company action is requested of the bank; could instead describe the customer's own plan and present wish. Do not infer action recipient. |
| r26-027 | edit_personal_details: FULFILLED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-028 | wrong_amount_of_cash_received: ACTIVE; terminate_account: REVERSAL | ADJUDICATE | Priority discrepancy. Original says closure was requested and asks if it can be reopened, but completion is not established explicitly; edited r26-014 adds the completed closure. Original REVERSAL remains plausible but should be reviewed; do not force done. |
| r26-029 | activate_my_card: ACTIVE; edit_personal_details: REFUSED_CLOSED; exchange_rate: FULFILLED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-030 | activate_my_card: UNWANTED | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-031 | country_support: FULFILLED; exchange_rate: ACTIVE | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-032 | declined_card_payment: CONTESTED; country_support: ACTIVE | Consistent | Source-only read supports the proposed in-scope tuple. |
| r26-033 | edit_personal_details: ACTIVE; exchange_rate: ACTIVE; activate_my_card: ACTIVE | ADJUDICATE | Prior refusal involved another requested address value; rule 2 supports new ACTIVE request but rule 11 can make two distinct events unrepresentable. The other two topics are stable. |
| r26-034 | transaction_charged_twice: CONTESTED | Consistent | Source-only read supports the proposed in-scope tuple. |

### 4.3 Eight linked groups, not new independent replies
| First variant / edited version | Group purpose | Observed target change and interpretation |
|---|---|---|
| r26-008 / r26-031 | Editorial completion | Adds explicit country-support answer already received; exchange rate stays ACTIVE. New fact must not be retrofitted to original. |
| r26-020 / r26-010 | Editorial disambiguation | Rephrases ambiguous refusal as explicit past refusal and adds reason; null to cancellation CONTESTED. Original remains ambiguous. |
| r26-002 / r26-025 | Comparison pair | Adds actual refusal of ATM claim: FULFILLED to REFUSED_CLOSED. PIN UNWANTED and activation FULFILLED unchanged. |
| r26-024 / r26-004 | Comparison pair | Changes timing of country-support answer: ACTIVE to DEFERRED. Subscription request remains out of scope. |
| r26-007 / r26-034 | Editorial disambiguation | Explicit double charge and actual bank refusal added; null to double-charge CONTESTED. Do not score original as if edited facts were supplied. |
| r26-015 / r26-021 | Comparison pair | Replaces generic top-up issue with explicit maximum limit; two other topics stable. Original has null target; use qualitative rubric boundary until adjudicated, not forced all-correct matched-pair score. |
| r26-028 / r26-014 | Editorial clarification | Adds explicit completed account closure. Existing proposed REVERSAL on both should be checked because original may lack completion evidence. |
| r26-033 / r26-006 | Comparison pair | New address request vs acceptance of refusal: ACTIVE to REFUSED_CLOSED; exchange and activation unchanged. Rule 2/11 boundary must be adjudicated before scoring. |

For reviewed_15, review-001 and review-012 share a single original: procedure question vs top-up frequency/limits. Preserve both, with the former other-only and the latter FULFILLED. Do not count them twice as separate participants or independent test items.

### 4.4 Human adjudication and tokenization gate
1. The two project authors independently label the originals from the source language, using only `messages.jsonl` and [frozen guide v2](https://github.com/shaico111/QuotedScope/blob/658576fd1dd00e07119cb792dcc628f7d2f7151d/docs/annotation_guide_v2.md), no scenario, editor note, prior predicted label or key. If either has already reviewed a text, record exposure and use a fresh competent reader or acknowledge non-blindness; do not call it blind or independent by default.
2. For the 26 packet, keep the documented 17+17 separate fresh sessions for diagnostic pair checks. For independent human agreement, both should label a predeclared common source-original subset without seeing either previous label. Those are different protocols. Save initial labels and evidence first, then adjudicate disagreement, retain uncertainty and other; record both label-level and whole-message agreement with denominators.
3. A clarification generated by the team is not a participant revision. Keep one source group for each actual reply. English draft must preserve timing, refusal, actor, negation, and relation; bilingual human review is required. The three null targets stay out of scored totals until adjudication; report count and rationale. The reviewed_15 provenance remains as the README states.
4. Token length: local runtime lacked a cached DistilBERT tokenizer/transformers package in inspected project environment, so no verified 128-token count is claimed. The project team should run the exact tokenizer on his authorized local environment with no download, no model inference, and no truncation to identify messages that exceed the model input budget. Run from `collection/outside-writers` or the exact pinned collection checkout (no model weights needed):
```python
from pathlib import Path
import json
from transformers import AutoTokenizer

tok = AutoTokenizer.from_pretrained("distilbert-base-uncased", local_files_only=True)
for n in (15, 26):
    p = Path(f"data/collection/outside/reviewed_{n}/reviewed_{n}.json")
    rows = [v for g in json.loads(p.read_text(encoding="utf-8"))["records"] for v in g["variants"]]
    lengths = [(r["message_id"], len(tok(r["english_draft"], truncation=False,
                       add_special_tokens=True)["input_ids"])) for r in rows]
    print(n, "rows", len(lengths), "over 128", [x for x in lengths if x[1] > 128])
```
If tokenizer is not cached, use the exact pinned training tokenizer locally after authorized setup; do not substitute whitespace word count or drop a critical evidence span. Distinguish truncation review from original-language equivalence. No new models or predictions are needed to complete this gate.

**Acceptance:** provenance and semantic disagreements documented; both initial human sheets retained; token budget verified; no label or translation changed without an explicit versioned decision; no historical locked test replaced.

## 5. Readiness of the reported people-versus-AI experiment
Reported scope from the team's update: same situations, same number of responses per condition (people, GPT, Gemini, Claude), evaluate improvement on new authors, budget up to USD 10; plan ready, run not yet started, needs QS-21 and later. No public implementation/results for this exact four-source matched study were established in inspected branches. `analysis/intent-wording` has a separate TF-IDF wording pilot (recomputed retrospective outputs), and the six-triplet local diagnostics have separate experimental purposes. Do not conflate them with this future source comparison.

### Existing material versus actual independent holdout
- Historical **142** first replies / 127 scored have been read and used for retrospective labels, training and evaluation. They can only be training/development, re-scoring existing predictions, or retrospective diagnostic material for the new comparison. They are not an unseen test.
- The first late batch contains 18 replies from three writers; one writer already occurs in the historical file, another shares situations with the historical writer, and only one group is a newly covered set of situations by a new writer. Thus the 18 are not uniformly independent.
- Eight QS-21 replies appear in reviewed_26, all from one writer; the published README notes pending stable writer code, and the collection status snapshot predates their inclusion. They represent eight responses but **one author cluster**. More replies from the same person cannot establish multiple held-out writer groups. There are three linked editorial versions among the eight QS-21 originals, and none counts as a new human reply.
- Existing QS-21–30 kit files publish situations, not additional observed responses. QS-31–37 were absent in the round3 README's duplicate comparison, and QS-38–52 are 15 kits with 120 planned situations. Receipt and accepted/publication-eligible responses from QS-22+ still must be reconciled by the collection owner. No pending or edited-only text should become a fresh human response. Public status of 160/200 was dated 12:56 Israel time and therefore is not a current response count; use the newly audited publication manifest, not an old headline.
- Revisions, translations, scenario variants, repeated authors and normalized near duplicates must be connected before assigning groups. Classifying QS-21+ as independent by kit number alone is not sufficient.

### Minimal preregistration before any spending
1. **Define the estimand.** Compare A (fixed original Joint CF protocol, reproduced), H/GPT/Gemini/Claude (A + equal accepted count, drawn from identical training situations, intent/state distributions, and matched style/language policy). Historical B/C differed in scenario content and label mix; the new study must remove those particular confounds.
2. **Choose one training and one holdout manifest by group.** Define connected components of writer ID, scenario family, prompt family, all original/edit/translation descendants and near-duplicate edges across kits. Freeze train, dev, and new human holdout before generator responses or model scores. Test families must not appear in any arm; multiple responses from one author are not independent rows. Do not generate variants of held-out prompts for training. Store exact IDs, source provenance, dedup check, label statuses, explicit exclusions and counts.
3. **Obtain human labels independent of predictions.** Two readings under v2 on the fresh holdout; adjudicate disagreements and keep audit trail. Match training labels across groups with a consistent validation process, hide generator identity/scenario keys from reviewer where feasible; measure acceptance rates and use a fixed selection rule instead of choosing the most fluent cases after results.
4. **Match language treatment.** Use same source-language strata in each arm and validate translations (or restrict primary analysis to independently written English, if enough writers, then separate translated subgroup). Shared translation style can create apparent cross-author gain. Naturalness is necessary, but not a substitute for meaning/intent.
5. **Freeze protocol.** Same model architecture, base training set, optimization, 800 steps or predeclared matched exposure rule, fixed seeds [13,21,42,87,100], same development-only threshold policy. Reproduce A because original weights were not saved. Save hashes/checkpoints/tokenizer/configuration for each arm and any new tuning threshold. Do not evaluate the holdout repeatedly.
6. **Primary endpoint and uncertainty.** Exact tuple micro-F1 paired on same held-out group, prespecify H minus a single selected AI comparison or adjust for three comparisons. Report distinct-group bootstrap/intervals, whole-message accuracy, intent recall, state given intent, false ACTIVE on closed or unwanted tasks, extra/missed intent, per-language and per-state denominators. Exploratory analyses explicitly labelled. Do not claim stronger model merely from row counts or newly generated test.
7. **Financial gate.** The USD 10 is a reported cap, not authorization to spend. Price model generation/validation, token budget and retries separately; freeze model identifiers and versions, include failure/acceptance rates, stop before cap, obtain owner's approval where required. No paid runs were performed.

**Go/no-go:** a useful next action is collecting/publishing consent-confirmed anonymized responses and producing a group split manifest with human labels, not launching four new training conditions now. Until a multi-writer, disjoint-scenario holdout and matched accepted training counts exist, a result on one or a handful of author clusters will be at best exploratory. The original 127 are useful for re-scoring archived predictions with human labels (separate question), not a new holdout.

Primary sources: [outside training design and limits](https://github.com/shaico111/QuotedScope/blob/658576fd1dd00e07119cb792dcc628f7d2f7151d/docs/post_midterm/24_outside_training.md), [18 after-handoff provenance](https://github.com/shaico111/QuotedScope/blob/9aabbe290a93d84f00d59bc3d8c25d308af8af61/data/collection/outside/after_handoff/README.md), [reviewed_26 directions](https://github.com/shaico111/QuotedScope/blob/9aabbe290a93d84f00d59bc3d8c25d308af8af61/data/collection/outside/reviewed_26/README.md), [round2 kit structure](https://github.com/shaico111/QuotedScope/blob/collection/outside-writers/data/collection/outside/round2/README.md), [round3 kit structure](https://github.com/shaico111/QuotedScope/blob/collection/round3-kits/data/collection/outside/round3/README.md), [wording study](https://github.com/shaico111/QuotedScope/blob/analysis/intent-wording/experiments/intent_wording/README.md).

## 6. Ready to delegate to the implementation reviewer
- Apply only the slide and QuickAssist text above to the agreed release candidate if both owners approve. The executable replay exists; optional fenced command is documentation-only.
- Do the source-only human review and record the 13 flagged cases; do not relabel to satisfy scenarios or amend historical results. The three null targets remain explicit; no claims that all 50 are scoreable or independent.
- Wait for the separate collection owner's current accepted-response manifest and QS-31–37 comparison. Freeze exact source groups and independent human holdout before the matched people-vs-AI study. No training, spending, merge or publication is part of this draft.

## Appendix A. Saved pre-key semantic screening observations (single AI session)
These entries are provisional source-only observations retained before reading the suggested annotations. They are not human-gold rows, and the textual notes do not imply a score. No original response text is reproduced.

| Review ID | Pre-key screening reading |
|---|---|
| review-001 | other; top-up procedure not limits |
| review-002 | terminate_account:UNWANTED? closure completion unspecified; cancel_transfer:REVERSAL |
| review-003 | edit_personal_details:CONTESTED; other: callback requested only if unresolved |
| review-004 | terminate_account:UNWANTED |
| review-005 | wrong_amount_of_cash_received:FULFILLED |
| review-006 | change_pin:FULFILLED; cancel_transfer:REFUSED_CLOSED |
| review-007 | wrong_amount_of_cash_received:CONTESTED; request_refund:FULFILLED; change_pin:DEFERRED? timing references Sunday at ATM; other: separate documentation; 4 total including other exceeds 0–3; review |
| review-008 | transaction_charged_twice:CONTESTED; terminate_account:REFUSED_CLOSED; cancel_transfer:REVERSAL |
| review-009 | request_refund:REVERSAL; country_support:ACTIVE? availability/response/branch in Portugal, not explicit card usability |
| review-010 | request_refund:FULFILLED? settled via restaurant compensation; UNWANTED plausible if no prior bank request/credit |
| review-011 | country_support:DEFERRED; cancel_transfer:FULFILLED; wrong_amount_of_cash_received:REFUSED_CLOSED |
| review-012 | top_up_limits:FULFILLED |
| review-013 | cancel_transfer:UNWANTED; exchange_rate:FULFILLED |
| review-014 | change_pin:REVERSAL; declined_card_payment:REFUSED_CLOSED |
| review-015 | wrong_amount_of_cash_received:REFUSED_CLOSED; edit_personal_details:CONTESTED; threat to switch banks not request to close account |
| review-016 | declined_card_payment:REFUSED_CLOSED; edit_personal_details:DEFERRED |
| r26-001 | declined_card_payment:ACTIVE |
| r26-002 | change_pin:UNWANTED; activate_my_card:FULFILLED; wrong_amount_of_cash_received:FULFILLED |
| r26-003 | exchange_rate:ACTIVE |
| r26-004 | other:subscription payment; country_support:DEFERRED |
| r26-005 | request_refund:CONTESTED; transaction_charged_twice:REFUSED_CLOSED |
| r26-006 | edit_personal_details:REFUSED_CLOSED; exchange_rate:ACTIVE; activate_my_card:ACTIVE |
| r26-007 | unclear; double reimbursements ambiguous vs double charge, asks reconsider but bank refusal not explicit |
| r26-008 | exchange_rate:ACTIVE |
| r26-009 | terminate_account:UNWANTED? request keep account active implies against closure, no closure explicitly mentioned |
| r26-010 | cancel_transfer:CONTESTED |
| r26-011 | transaction_charged_twice:DEFERRED |
| r26-012 | change_pin:UNWANTED; wrong_amount_of_cash_received:ACTIVE |
| r26-013 | edit_personal_details:UNWANTED; cancel_transfer:CONTESTED |
| r26-014 | wrong_amount_of_cash_received:ACTIVE; terminate_account:REVERSAL |
| r26-015 | top_up_limits:FULFILLED? generic top-up answer not explicitly limits; cancel_transfer:REVERSAL; activate_my_card:CONTESTED |
| r26-016 | top_up_limits:DEFERRED |
| r26-017 | top_up_limits:DEFERRED? callback request tomorrow to explain limit; change_pin:REVERSAL |
| r26-018 | request_refund:UNWANTED |
| r26-019 | activate_my_card:ACTIVE |
| r26-020 | cancel_transfer:ACTIVE? would refuse may be hypothetical; no explicit actual refusal |
| r26-021 | top_up_limits:FULFILLED; cancel_transfer:REVERSAL; activate_my_card:CONTESTED |
| r26-022 | edit_personal_details:REVERSAL; activate_my_card:UNWANTED |
| r26-023 | terminate_account:REVERSAL; edit_personal_details:DEFERRED |
| r26-024 | other:subscription payment; country_support:ACTIVE |
| r26-025 | change_pin:UNWANTED; activate_my_card:FULFILLED; wrong_amount_of_cash_received:REFUSED_CLOSED |
| r26-026 | transaction_charged_twice:DEFERRED? conditional future action, unclear if bank instructed or customer intends |
| r26-027 | edit_personal_details:FULFILLED |
| r26-028 | wrong_amount_of_cash_received:ACTIVE; terminate_account:unclear completion, reopen request implies but does not establish closure |
| r26-029 | activate_my_card:ACTIVE; edit_personal_details:REFUSED_CLOSED; exchange_rate:FULFILLED |
| r26-030 | activate_my_card:UNWANTED; other:cancel/reissue card |
| r26-031 | country_support:FULFILLED; exchange_rate:ACTIVE |
| r26-032 | declined_card_payment:CONTESTED; country_support:ACTIVE |
| r26-033 | edit_personal_details:ACTIVE? new address versus earlier rejected PO box; could be CONTESTED or rule 11 distinct events; exchange_rate:ACTIVE; activate_my_card:ACTIVE |
| r26-034 | transaction_charged_twice:CONTESTED |
