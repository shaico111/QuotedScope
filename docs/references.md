# References

## Core papers (compared in the report, §2)

| Reference | Link |
| --- | --- |
| Casanueva, Temčinas, Gerz, Henderson, Vulić. *Efficient Intent Detection with Dual Sentence Encoders.* NLP4ConvAI @ ACL 2020 (introduces BANKING77) | [arXiv:2003.04807](https://arxiv.org/abs/2003.04807) |
| Qin, Xu, Che, Liu. *AGIF: An Adaptive Graph-Interactive Framework for Joint Multiple Intent Detection and Slot Filling.* Findings of EMNLP 2020 | [arXiv:2004.10087](https://arxiv.org/abs/2004.10087) |
| Casanueva, Vulić, Spithourakis, Budzianowski. *NLU++: A Multi-Label, Slot-Rich, Generalisable Dataset for Natural Language Understanding in Task-Oriented Dialogue.* Findings of NAACL 2022 | [2022.findings-naacl.154](https://aclanthology.org/2022.findings-naacl.154/) |
| Gardner et al. *Evaluating Models' Local Decision Boundaries via Contrast Sets.* Findings of EMNLP 2020 | [2020.findings-emnlp.117](https://aclanthology.org/2020.findings-emnlp.117/) |
| Kaushik, Hovy, Lipton. *Learning the Difference that Makes a Difference with Counterfactually-Augmented Data.* ICLR 2020 | [arXiv:1909.12434](https://arxiv.org/abs/1909.12434) |
| Joshi, He. *An Investigation of the (In)effectiveness of Counterfactually Augmented Data.* ACL 2022 | [arXiv:2107.00753](https://arxiv.org/abs/2107.00753) |
| Mannekote, Nam, Li, Boyer, Dorr. *Making Task-Oriented Dialogue Datasets More Natural by Synthetically Generating Indirect User Requests.* COLING 2025 | [2025.coling-main.696](https://aclanthology.org/2025.coling-main.696/) |

## Supporting papers

| Reference | Link |
| --- | --- |
| Ying, Thomas. *Label Errors in BANKING77.* Insights from Negative Results in NLP, 2022 | [2022.insights-1.19](https://aclanthology.org/2022.insights-1.19/) |
| Kim, Yang, Kim, Lee. *Efficient Dialogue State Tracking by Selectively Overwriting Memory.* ACL 2020 | [arXiv:1911.03906](https://arxiv.org/abs/1911.03906) |
| Ribeiro, Wu, Guestrin, Singh. *Beyond Accuracy: Behavioral Testing of NLP Models with CheckList.* ACL 2020 | [arXiv:2005.04118](https://arxiv.org/abs/2005.04118) |
| Elazar et al. *Measuring and Improving Attentiveness to Partial Inputs with Counterfactuals.* Findings of EMNLP 2024 | [arXiv:2311.09605](https://arxiv.org/abs/2311.09605) |
| Qiu et al. *PairCFR: Enhancing Model Training on Paired Counterfactually Augmented Data through Contrastive Learning.* ACL 2024 | [arXiv:2406.06633](https://arxiv.org/abs/2406.06633) |
| Chung, Kamar, Amershi. *Increasing Diversity While Maintaining Accuracy: Text Data Generation with Large Language Models and Human Interventions.* ACL 2023 | [arXiv:2306.04140](https://arxiv.org/abs/2306.04140) |
| Goel et al. *PRESTO: A Multilingual Dataset for Parsing Realistic Task-Oriented Dialogs.* EMNLP 2023 | [2023.emnlp-main.667](https://aclanthology.org/2023.emnlp-main.667/) |
| Chen, Chen, Yang, Lin, Yu. *Action-Based Conversations Dataset (ABCD).* NAACL 2021 | [arXiv:2104.00783](https://arxiv.org/abs/2104.00783) |
| Arora, Jain, Chaturvedi, Modi. *HINT3: Raising the Bar for Intent Detection in the Wild.* Insights @ EMNLP 2020 | [arXiv:2009.13833](https://arxiv.org/abs/2009.13833) |
| Zhang et al. *Are Pretrained Transformers Robust in Intent Classification? A Missing Ingredient in Evaluation of Out-of-Scope Intent Detection.* NLP4ConvAI @ ACL 2022 | [arXiv:2106.04564](https://arxiv.org/abs/2106.04564) |
| Tack, Laban, Neville. *LLMs Get Lost in Evolving User Intent.* arXiv preprint, 2026 | [arXiv:2607.20734](https://arxiv.org/abs/2607.20734) |
| Dror, Baumer, Shlomov, Reichart. *The Hitchhiker's Guide to Testing Statistical Significance in Natural Language Processing.* ACL 2018 | [P18-1128](https://aclanthology.org/P18-1128/) |

## Background for the task

| Reference | Link |
| --- | --- |
| Schmitt et al. *Joint Aspect and Polarity Classification for Aspect-based Sentiment Analysis with End-to-End Neural Networks.* EMNLP 2018 | [arXiv:1808.09238](https://arxiv.org/abs/1808.09238) |
| Lampert, Dale, Paris. *Detecting Emails Containing Requests for Action.* NAACL 2010 | [N10-1142](https://aclanthology.org/N10-1142/) |
| Zamula, Loskutov. *LLM-Based Intent Classification in Corporate Email Communications.* 2026 | [injoit.ru](https://injoit.ru/index.php/j1/article/view/2576/0) |

## Prior course project

Context only. It is a student project, not a peer-reviewed paper.

| Reference | Link |
| --- | --- |
| Bolshinsky, Kupiec, Sasson, Margaliot. *QuickAssist: Intent-Aware Chatbot for Customer Support.* NLP course project, Holon Institute of Technology | [README](https://github.com/shaniKupiec/QuickAssist/blob/23ddf17e0d7708c3667f32031d230a831fe0247d/README.md) |

QuickAssist writes replies to customers and compares models with and without the customer's intent. QuotedScope does not write replies: it finds every intent in a message and its state. The tasks and the measures differ, so the numbers cannot be compared.

## Data and models

| Item | Licence | Link |
| --- | --- | --- |
| BANKING77 (`PolyAI/banking77`): 10,003 train / 3,080 test, 77 intents | CC-BY-4.0 | [dataset card](https://huggingface.co/datasets/PolyAI/banking77) |
| `distilbert-base-uncased` (all our trained neural models) | Apache-2.0 | [model card](https://huggingface.co/distilbert/distilbert-base-uncased) |
| `Qwen/Qwen2.5-1.5B-Instruct` (baseline, not trained by us) | Apache-2.0 | [model card](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) |
| `openai/gpt-5.4-mini` (writer), `google/gemini-3-flash-preview` (blind reader), `anthropic/claude-haiku-5.5` (baseline), via OpenRouter | provider terms | [OpenRouter](https://openrouter.ai/) |

All generated messages are synthetic and labelled as AI-generated.

## Used for the detector study (December 2026)

- Zhang et al., 2022. In-domain out-of-scope intent detection (BANKING77 split). arXiv:2106.04564.
- Larson et al., 2019. An evaluation dataset for intent classification and out-of-scope prediction. ACL Anthology D19-1131.
- Buda et al., 2018. A systematic study of the class imbalance problem in convolutional neural networks. arXiv:1710.05381 (abstract read).
- Lipton et al., 2014. Thresholding classifiers to maximize F1 score. arXiv:1402.1892 (abstract read).

Notes on what each was used for: [results/model_a_scope/LITERATURE.md](../results/model_a_scope/LITERATURE.md).
