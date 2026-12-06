# QuotedScope — References and Verification Log

Task 1 (provisional design), plan v4.9. Checked on 2026-12-05 against arXiv abstract pages, ACL Anthology landing pages and the Hugging Face dataset card. "Verified" means the title, authors, year and venue were confirmed on the linked page. A claim is marked as supported only if it appears in the abstract or on the loaded page.

Status legend: ✅ verified · ⚠️ verified with a correction · ❓ not yet verified

## Core papers (comparison table, plan §2.1)

| # | Reference | Link | Status | Claim used in the plan | Claim check |
| --- | --- | --- | --- | --- | --- |
| 1 | Casanueva, Temčinas, Gerz, Henderson, Vulić. *Efficient Intent Detection with Dual Sentence Encoders.* 2nd Workshop on NLP for ConvAI @ ACL 2020 | [arXiv:2003.04807](https://arxiv.org/abs/2003.04807) | ⚠️ | Introduces BANKING77 (13,083 examples, 77 intents); dual-encoder classifiers vs BERT fine-tuning | Abstract says the dual encoders **outperform** BERT-Large fine-tuning, especially in few-shot settings (10 or 30 examples per intent). Plan wording changed from "competitive" to "outperform". The venue comes from the HF dataset card's BibTeX |
| 2 | Qin, Xu, Che, Liu. *AGIF: An Adaptive Graph-Interactive Framework for Joint Multiple Intent Detection and Slot Filling.* Findings of EMNLP 2020 | [arXiv:2004.10087](https://arxiv.org/abs/2004.10087) | ✅ | Multi-intent detection; MixATIS, MixSNIPS | Abstract mentions "three multi-intent datasets" without naming them. Dataset names to be confirmed in the paper body |
| 3 | Casanueva, Vulić, Spithourakis, Budzianowski. *NLU++: A Multi-Label, Slot-Rich, Generalisable Dataset for Natural Language Understanding in Task-Oriented Dialogue.* Findings of NAACL 2022 | [arXiv:2204.13021](https://arxiv.org/abs/2204.13021) | ✅ | Multi-label intents, BANKING and HOTELS domains | Supported |
| 4 | Gardner et al. (26 authors). *Evaluating Models' Local Decision Boundaries via Contrast Sets.* Findings of EMNLP 2020, pp. 1307–1323 | [2020.findings-emnlp.117](https://aclanthology.org/2020.findings-emnlp.117/) · [arXiv:2004.02709](https://arxiv.org/abs/2004.02709) | ⚠️ | 10 datasets; lower performance on contrast sets | Venue confirmed on ACL Anthology. Abstract: performance is lower by "up to 25% in some cases"; plan wording corrected to match |
| 5 | Kaushik, Hovy, Lipton. *Learning the Difference that Makes a Difference with Counterfactually-Augmented Data.* ICLR 2020 (arXiv 2019) | [arXiv:1909.12434](https://arxiv.org/abs/1909.12434) | ✅ | Sentiment and NLI; combined original and revised data | The abstract names the tasks, not IMDb/SNLI. Dataset names to be confirmed in the paper body |
| 6 | Joshi, He. *An Investigation of the (In)effectiveness of Counterfactually Augmented Data.* ACL 2022 (arXiv 2021) | [arXiv:2107.00753](https://arxiv.org/abs/2107.00753) | ✅ | Narrow edits can suppress other robust features | Supported at the abstract level |

## Supporting papers (plan §2.1 list)

| Reference | Link | Status | Note |
| --- | --- | --- | --- |
| Lampert, Dale, Paris. *Detecting Emails Containing Requests for Action.* NAACL HLT 2010, pp. 984–992 | [N10-1142](https://aclanthology.org/N10-1142/) | ✅ | Verified in the PDF, Table 3: request-classifier accuracy 72.28% without zoning → 83.76% with zoning (stratified 10-fold CV; significant at p = 0.01, two-tailed paired t-test) |
| Ribeiro, Wu, Guestrin, Singh. *Beyond Accuracy: Behavioral Testing of NLP Models with CheckList.* ACL 2020 | [arXiv:2005.04118](https://arxiv.org/abs/2005.04118) | ✅ | — |
| Ying, Thomas. *Label Errors in BANKING77.* Third Workshop on Insights from Negative Results in NLP, 2022, pp. 139–143 | [2022.insights-1.19](https://aclanthology.org/2022.insights-1.19/) | ✅ | Abstract: over 1,400 (14%) of the 10,003 training utterances may be mislabelled. Supported |
| Arora, Jain, Chaturvedi, Modi. *HINT3: Raising the Bar for Intent Detection in the Wild.* Insights workshop @ EMNLP 2020 | [arXiv:2009.13833](https://arxiv.org/abs/2009.13833) | ✅ | — |
| Chung, Kamar, Amershi. *Increasing Diversity While Maintaining Accuracy: Text Data Generation with Large Language Models and Human Interventions.* ACL 2023 | [arXiv:2306.04140](https://arxiv.org/abs/2306.04140) | ✅ | — |
| Zhang et al. *Are Pretrained Transformers Robust in Intent Classification? A Missing Ingredient in Evaluation of Out-of-Scope Intent Detection.* NLP4ConvAI @ ACL 2022 | [arXiv:2106.04564](https://arxiv.org/abs/2106.04564) | ✅ | — |
| Mannekote, Nam, Li, Boyer, Dorr. *Making Task-Oriented Dialogue Datasets More Natural by Synthetically Generating Indirect User Requests.* COLING 2025, pp. 10449–10459 | [2025.coling-main.696](https://aclanthology.org/2025.coling-main.696/) | ✅ | Verified from the published PDF: five authors, pages 10449–10459. Cite this published version. (The 2024 arXiv preprint, [2406.07794](https://arxiv.org/abs/2406.07794), lists a sixth author, Jian Gao; do not mix the two versions) |
| Goel et al. *PRESTO: A Multilingual Dataset for Parsing Realistic Task-Oriented Dialogs.* EMNLP 2023 (main), pp. 10820–10833. DOI 10.18653/v1/2023.emnlp-main.667 | [2023.emnlp-main.667](https://aclanthology.org/2023.emnlp-main.667/) | ✅ | Verified from the published PDF (venue and pages). Over 550K conversations: supported by the abstract |
| Kim, Yang, Kim, Lee. *Efficient Dialogue State Tracking by Selectively Overwriting Memory.* ACL 2020 | [arXiv:1911.03906](https://arxiv.org/abs/1911.03906) | ✅ | 53.01% joint goal accuracy on MultiWOZ 2.1: supported |
| Chen, Chen, Yang, Lin, Yu. *Action-Based Conversations Dataset (ABCD).* NAACL 2021 | [arXiv:2104.00783](https://arxiv.org/abs/2104.00783) | ✅ | Over 10K dialogues, 55 intents: supported |
| Elazar et al. *Measuring and Improving Attentiveness to Partial Inputs with Counterfactuals.* Findings of EMNLP 2024 | [arXiv:2311.09605](https://arxiv.org/abs/2311.09605) | ✅ | — |
| Qiu et al. *PairCFR: Enhancing Model Training on Paired Counterfactually Augmented Data through Contrastive Learning.* ACL 2024 | [arXiv:2406.06633](https://arxiv.org/abs/2406.06633) | ✅ | — |
| Tack, Laban, Neville. *LLMs Get Lost in Evolving User Intent.* arXiv preprint, 2026 | [arXiv:2607.20734](https://arxiv.org/abs/2607.20734) | ✅ | Preprint; cite as such |
| Dror, Baumer, Shlomov, Reichart. *The Hitchhiker's Guide to Testing Statistical Significance in Natural Language Processing.* ACL 2018, pp. 1383–1392 | [P18-1128](https://aclanthology.org/P18-1128/) | ✅ | — |
| Zamula, Loskutov. *LLM-Based Intent Classification in Corporate Email Communications.* International Journal of Open Information Technologies, vol. 14, no. 7, 2026, pp. 140–148 (in Russian, with English abstract) | [injoit.ru article 2576](https://injoit.ru/index.php/j1/article/view/2576/0) | ✅ | Verified from the PDF abstract: 300 genuine customer email replies; quoted original text in **96%** of replies; keyword classifier on raw bodies **F1 0.676** vs respond-to-all **0.667** (statistically indistinguishable); LLM pipeline **0.73**; XLM-RoBERTa fine-tuned on 11k operator decisions **0.78** (McNemar p < 0.01 vs LLM). **Nuance:** both the LLM and the encoder were insensitive to the quoted text (p ≥ 0.75). Task: whether the customer wants to continue the conversation (binary), not banking intents. Use as motivation that surface cues can fool simple methods, not as evidence that learned models fail |

## Dataset and model licences

| Item | Licence | Source | Status |
| --- | --- | --- | --- |
| BANKING77 (`PolyAI/banking77`): 10,003 train / 3,080 test, 77 intents | CC-BY-4.0 | [HF dataset card](https://huggingface.co/datasets/PolyAI/banking77) | ✅ |
| `meta-llama/Llama-3.1-8B-Instruct` (used via OpenRouter, `meta-llama/llama-3.1-8b-instruct`) | Llama 3.1 Community Licence (custom; gated on HF) | [LICENSE](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE) · [AUP](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/USE_POLICY.md) | ✅ read 2026-12-05 (GitHub copies; re-check the live llama.com pages before submission). Key points below |
| `distilbert/distilbert-base-uncased` | Apache-2.0 | [HF model card](https://huggingface.co/distilbert/distilbert-base-uncased) | ✅ |
| `Qwen/Qwen2.5-1.5B-Instruct` | Apache-2.0 | [HF model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) | ✅ |

### Llama 3.1 licence: what applies to QuotedScope

- "Llama Materials" are the model and documentation; **outputs are not** Llama Materials, and the 3.1 licence does not forbid training non-Llama models on outputs.
- §1.b.i: if outputs are used to "create, train, fine tune, or otherwise improve an AI model, which is distributed or made available", the model name must **begin with "Llama"**. Conservative reading: any published classifier checkpoint gets the prefix.
- §1.b.i: when distributing Llama Materials (or a product containing them), include a copy of the licence and display **"Built with Llama"**. We add "Built with Llama" to the README as cheap insurance. The Notice file (§1.b.iii) applies only if Llama weights, code or docs are distributed, which we do not do.
- §2: the 700M-monthly-active-user commercial threshold does not apply.
- Acceptable Use Policy: do not present outputs as human-generated; no sensitive personal data; no impersonation; no fraud, scam or spam content; no unlicensed financial advice.
- Not legal advice. OpenRouter's and the provider's own terms also apply.

## Literature search log (for the qualified novelty claim, plan §2.2)

| Date | Database | Query | Notes |
| --- | --- | --- | --- |
| 2026-12-05 | arXiv, ACL Anthology, HF, publisher PDFs | Titles of the papers above (verification only) | Mannekote (COLING 2025) and PRESTO (EMNLP 2023) confirmed from the official ACL Anthology PDFs supplied by the team; Zamula & Loskutov page range 140–148 confirmed from the publisher PDF. Published versions preferred over arXiv |
| _to fill_ | Google Scholar, ACL Anthology, Semantic Scholar | "multi-intent detection", "multi-label intent", "contrast set", "counterfactual augmentation" + "banking" / "status" | Record hits that label per-intent status, if any |

## Generator terms check (2026-12-06, before the eligibility pilot)

Read on 2026-12-06 (not legal advice; quotes are short excerpts):
- **Llama 3.3 Community License** (GitHub copy, `meta-llama/llama-models`, `models/llama3_3/LICENSE`) and the **Llama 3.3
  Acceptable Use Policy** (reached via the redirect from llama.com).
- **OpenAI:** Services Agreement (effective 2026-01-01), Terms of Use, Usage Policies (effective 2026-11-20) and the
  Sharing & Publication Policy.
- **OpenRouter:** Terms of Service (updated 2026-08-31).

| Question | Llama 3.3 70B | GPT-4.1-mini (OpenAI) |
| --- | --- | --- |
| Who owns outputs | Outputs are not "Llama Materials"; no clause bars training other models on them | Customer "owns all Output" (Services Agreement §4.1) |
| Training a classifier on outputs | Allowed. A **distributed** model trained on outputs must have a name beginning with "Llama" (§1.b.i) | §3.3(e) bars using Output to build competing models, **except** a *Permitted Exception*: classifiers "if these models are not distributed or made commercially available to third parties". Usage Policies (2026-11-20) restrict training substitutes for OpenAI models |
| Publishing the synthetic dataset | No clear licence trigger for outputs alone. AUP 3.e forbids presenting outputs as human-generated | No explicit ban. Do not present outputs as human-written; label them as AI-generated |
| Publishing trained classifier weights | Allowed, with the "Llama…" name, plus "Built with Llama" and a licence copy as the safe choice | **Unclear.** Public weights likely count as "distributed", outside the Permitted Exception |
| OpenRouter | Defers output terms to each model provider's terms (ToS §5.1, §6.1); no extra restriction on training or publication; prompt logging stays off | Same |

**Consequences for the project.**
- The synthetic data are always labelled as AI-generated, naming the generator.
- **If GPT-4.1-mini is selected,** the trained classifier weights should not be published, or only after the team
  accepts the residual risk. Code, the dataset and the results can be published.
- **If Llama 3.3 70B is selected,** the existing Llama compliance steps apply (plan §3.3), with 3.3 in place of 3.1.
- Still to read: OpenRouter's per-model "Model Terms" page.
