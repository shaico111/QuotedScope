# Research and search record

This is a bounded review of existing data, synthetic generation, controlled edits, and annotation quality. The project uses BANKING77 topic names with a separate QuotedScope state per supported topic. The cited studies did not validate these four states, set a production target, or establish an improvement for QuotedScope.

## Existing data and generation

| Source | Decision for QuotedScope |
| --- | --- |
| Casanueva et al. (2020), BANKING77 | Retain the dataset's exact topic taxonomy and distinguish its existing single-intent annotations from new state judgments. [Paper](https://arxiv.org/abs/2003.04807) |
| Casanueva et al. (2022), NLU++ | Treat expert-labeled banking/hotel data with intent modules and slots as relevant existing work. A direct mapping from that representation to BANKING77 topic–state pairs has not been established. [Paper](https://arxiv.org/abs/2204.13021) |
| Yoon et al. (2024), BlendX | Rule-based and ChatGPT composition already extend BANKING77 to multi-intent text. Check whether combining matters drops, changes, or introduces intents. Generating multi-intent BANKING77 with an LLM is not a novelty claim for this work. [Paper](https://aclanthology.org/2024.lrec-main.218/) |
| Li et al. (2023); Chung et al. (2023); Yu et al. (2023) | Synthetic-data effects varied by task. Track semantic fidelity and meaningful variation separately. Vary a few observable attributes such as order and speech acts without allowing them to determine labels. [Li et al.](https://aclanthology.org/2023.emnlp-main.647/) · [Chung et al.](https://aclanthology.org/2023.acl-long.34/) · [Yu et al.](https://arxiv.org/abs/2306.15895) |

## Edits and review

- A state-changing contrast and a state-preserving cue probe answer different questions. Review each endpoint on its own and audit the relation separately. A curated stress set alone cannot estimate production performance. [Gardner et al., Contrast Sets](https://aclanthology.org/2020.findings-emnlp.117/) · [Ribeiro et al., CheckList](https://arxiv.org/abs/2005.04118)
- Match the source, generation conditions, edit freedom, and quality selection when comparing counterfactual augmentation with a baseline. Preserve a held-out evaluation and report trade-offs. Benefit remains an empirical question. [Kaushik et al.](https://arxiv.org/abs/1909.12434) · [Joshi and He](https://arxiv.org/abs/2107.00753)
- Model reviews are advisory. Track human cardinality, topic-set, and exact topic–state agreement on the independently reviewed subset before discussion. For state-only agreement, disclose which topics matched and the denominator. [Zheng et al.](https://arxiv.org/abs/2306.05685) · [Artstein and Poesio](https://aclanthology.org/J08-4004/)
- Look for existing datasets first. Specify intended attributes, inspect small manual trials before automating, and explain baselines and evidence separately from plans. [Course synthetic-data guide](https://www.apartsin.com/teaching/guides/synthetic-data-generation.html) · [Course midterm guide](https://www.apartsin.com/teaching/guides/midterm-presentation.html)

## Search and practitioner log

The December 6–7, 2026 project search included combinations of banking intent, multi-intent composition, DONE and LATER, negation, deferred or completed actions, counterfactual augmentation, diversity and fidelity, attribute controls, and judge bias. It used ordinary web search and primary publication records. There was no direct Google Scholar or Semantic Scholar session. Relevant methods were inspected where available. No published numerical result was reproduced.

| Channel | Searches and use |
| --- | --- |
| Scientific | Examples of the recorded queries: banking intent status counterfactual dataset, multi-intent DONE LATER dataset, BlendX BANKING77 counterfactual, and NLU++ ontology negate intent modules. Domain filters targeted ACL Anthology and arXiv. |
| Habr | Russian queries covered synthetic generation and classification. A cross-domain overview highlighted duplication and loss of diversity. A separate customer-review case distinguished model-judge misses from false rejections. Neither provides validation for banking states. [Synthetic-generation overview](https://habr.com/ru/companies/sberbank/articles/901222/) · [Model-judge case](https://habr.com/en/articles/1107856/) |
| Codeby | Domain-limited queries included synthetic data, data generation, dataset, datasets, and LLM in Russian and English. A result about synthetic identity fraud was reviewed and excluded as a keyword match. The bounded search did not find an applicable text-generation protocol. [Excluded match](https://codeby.net/threads/aml-i-finansovyi-antifrod-mashinnoye-obucheniye-dlya-vyyavleniya-sinteticheskikh-lichnostei.92487/) |
| Frameworks | The Hugging Face Hub documentation supplied the accessible Distilabel reference for how generation and feedback stages can be organized. No framework migration or label validation followed from it. [Distilabel overview](https://huggingface.co/docs/hub/datasets-distilabel) |

This public summary consolidates the local Step 1 reference and search registers and the Step 3 research and decision notes. The bounded search did not identify a validation study for the exact QuotedScope state ontology. It does not establish that no such earlier work exists.
