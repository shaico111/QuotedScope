# QuotedScope — References and Verification Log

Task 1 (provisional design), plan v4.9. Checked on 2026-12-05 against arXiv abstract pages, ACL Anthology landing pages and the Hugging Face dataset card. "Verified" means the title, authors, year and venue were confirmed on the linked page. A claim is marked as supported only if it appears in the abstract or on the loaded page.

Status legend: ✅ verified · ⚠️ verified with a correction · ❓ not yet verified

## Core papers (comparison table, plan §2.1)

| # | Reference | Link | Status | Claim used in the plan | Claim check |
| --- | --- | --- | --- | --- | --- |
| 1 | Casanueva, Temčinas, Gerz, Henderson, Vulić. *Efficient Intent Detection with Dual Sentence Encoders.* 2nd Workshop on NLP for ConvAI @ ACL 2020 | [arXiv:2003.04807](https://arxiv.org/abs/2003.04807) | ⚠️ | Introduces BANKING77 (13,083 examples, 77 intents); dual-encoder classifiers vs BERT fine-tuning | Abstract says the dual encoders **outperform** BERT-Large fine-tuning, especially in few-shot settings (10 or 30 examples per intent). Plan wording changed from "competitive" to "outperform". The venue comes from the HF dataset card's BibTeX |
| 2 | Qin, Xu, Che, Liu. *AGIF: An Adaptive Graph-Interactive Framework for Joint Multiple Intent Detection and Slot Filling.* Findings of EMNLP 2020 | [arXiv:2004.10087](https://arxiv.org/abs/2004.10087) | ✅ | Multi-intent detection; MixATIS, MixSNIPS | Abstract mentions "three multi-intent datasets" without naming them. Dataset names to be confirmed in the paper body |
| 3 | Casanueva, Vulić, Spithourakis, Budzianowski. *NLU++: A Multi-Label, Slot-Rich, Generalisable Dataset for Natural Language Understanding in Task-Oriented Dialogue.* Findings of NAACL 2022 | [arXiv:2204.13021](https://arxiv.org/abs/2204.13021) | ✅ | Multi-label intents, BANKING and HOTELS domains | Supported |
| 4 | Gardner et al. (26 authors). *Evaluating Models' Local Decision Boundaries via Contrast Sets.* Findings of EMNLP 2020 | [arXiv:2004.02709](https://arxiv.org/abs/2004.02709) | ⚠️ | 10 datasets; lower performance on contrast sets | Abstract: performance is lower by "up to 25% in some cases". Plan now says "in some cases". The Findings venue is not on the arXiv page; confirm on ACL Anthology |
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
| Mannekote, Nam, Li, Gao, Boyer, Dorr. *Making Task-Oriented Dialogue Datasets More Natural by Synthetically Generating Indirect User Requests.* | [arXiv:2406.07794](https://arxiv.org/abs/2406.07794) | ⚠️ | arXiv year is **2024**, not 2025 as in the literature review. Venue and year still to confirm |
| Goel et al. *PRESTO: A Multilingual Dataset for Parsing Realistic Task-Oriented Dialogs.* 2023 | [arXiv:2303.08954](https://arxiv.org/abs/2303.08954) | ✅ | Over 550K conversations: supported. Venue to confirm |
| Kim, Yang, Kim, Lee. *Efficient Dialogue State Tracking by Selectively Overwriting Memory.* ACL 2020 | [arXiv:1911.03906](https://arxiv.org/abs/1911.03906) | ✅ | 53.01% joint goal accuracy on MultiWOZ 2.1: supported |
| Chen, Chen, Yang, Lin, Yu. *Action-Based Conversations Dataset (ABCD).* NAACL 2021 | [arXiv:2104.00783](https://arxiv.org/abs/2104.00783) | ✅ | Over 10K dialogues, 55 intents: supported |
| Elazar et al. *Measuring and Improving Attentiveness to Partial Inputs with Counterfactuals.* Findings of EMNLP 2024 | [arXiv:2311.09605](https://arxiv.org/abs/2311.09605) | ✅ | — |
| Qiu et al. *PairCFR: Enhancing Model Training on Paired Counterfactually Augmented Data through Contrastive Learning.* ACL 2024 | [arXiv:2406.06633](https://arxiv.org/abs/2406.06633) | ✅ | — |
| Tack, Laban, Neville. *LLMs Get Lost in Evolving User Intent.* arXiv preprint, 2026 | [arXiv:2607.20734](https://arxiv.org/abs/2607.20734) | ✅ | Preprint; cite as such |
| Dror, Baumer, Shlomov, Reichart. *The Hitchhiker's Guide to Testing Statistical Significance in Natural Language Processing.* ACL 2018, pp. 1383–1392 | [P18-1128](https://aclanthology.org/P18-1128/) | ✅ | — |
| Zamula, Loskutov. *LLM-Based Intent Classification in Corporate Email Communications.* 2026 | — | ❓ | **Not found** on arXiv (title and author searches returned nothing). The 96% / 0.676 / 0.78 figures are unverified. **Do not use on slides** until the source is located; ask whoever added it to the literature review for the link |

## Dataset and model licences

| Item | Licence | Source | Status |
| --- | --- | --- | --- |
| BANKING77 (`PolyAI/banking77`): 10,003 train / 3,080 test, 77 intents | CC-BY-4.0 | [HF dataset card](https://huggingface.co/datasets/PolyAI/banking77) | ✅ |
| `meta-llama/Llama-3.1-8B-Instruct` | Llama 3.1 Community Licence | HF model card | ❓ check and accept terms when downloading |
| `distilbert-base-uncased` | Apache-2.0 | HF model card | ❓ |
| Qwen2.5-1.5B-Instruct | Qwen licence (as listed on HF) | HF model card | ❓ |

## Literature search log (for the qualified novelty claim, plan §2.2)

| Date | Database | Query | Notes |
| --- | --- | --- | --- |
| 2026-12-05 | arXiv, ACL Anthology | Titles of the papers above (verification only) | Semantic Scholar API returned HTTP 429; retry later |
| _to fill_ | Google Scholar, ACL Anthology, Semantic Scholar | "multi-intent detection", "multi-label intent", "contrast set", "counterfactual augmentation" + "banking" / "status" | Record hits that label per-intent status, if any |
