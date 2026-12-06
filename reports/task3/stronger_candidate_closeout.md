# Task 3 generator eligibility closeout

## Decision

The earlier curated annotation round is closed. The single stronger candidate also fails the frozen gate. No new
reviewer files were issued and no additional generator was evaluated. The candidate used the existing frozen v2.1
assignment manifest, including 24 eligible BANKING77 training references, the same target states, transitions and
cue families, up to three attempts per unit, and the same deterministic and human acceptance rules. The backend and
reasoning allowance were recorded privately. A single fixed clarification echoed existing label, speech-act, timing
and style rules. No message was manually rewritten or normalized after generation.

## Raw generation and preflight

| Run of the same candidate | Raw messages | Calls | Rejections | Generation cost |
| --- | ---: | ---: | --- | ---: |
| Initial response allowance | 22 / 26 | 40 | 12 truncations, 4 length failures, 1 cue failure, 1 paraphrase failure | $0.04519 |
| Larger response allowance | 25 / 26 | 40 | 7 length failures, 6 cue failures, 2 paraphrase failures | $0.04127 |

The initial 12 truncations include two length-stopped responses with empty visible content, logged as `api_ok`
failures. The rerun increased the response allowance to accommodate reasoning tokens. Every slot retained the same
assignment and three-attempt limit. The rerun eliminated truncation, and one probe still exhausted its attempts.
All attempts and response bodies are archived locally. The two runs are engineering diagnostics for one model.

The 25 accepted raw messages were read individually and checked in matched groups. Both independent automated QA
views completed for all 25. The blind view reconstructed the topic, state, intent count and evidence from the text.
The reference-aware view checked the intended topics, speech acts, timing, evidence, naturalness, pair relation and
misleading cue placement. The blind view flagged two topic/count disagreements, three disagreements on the full
topic/state set, and one borderline naturalness rating. The reference-aware view flagged one naturalness failure,
one evidence failure and two evidence spans for review. These are diagnostic flags. Manual preflight confirmed an
unnatural probe opener without a clear referent, a misleading cue attached to a different matter, and a contrast
that both completes and refuses the target action. Six of eight bases and 18 of 25 total messages began with a
greeting. All 25 texts were distinct and ranged from 11 to 65 words. The greeting concentration remains a style
limitation. Independent QA cost $0.03699, for $0.12345 across this candidate’s generation and QA.

## Eligibility upper bound

These are optimistic limits, treating every other output as valid and all remaining ambiguities as favorable.

| Frozen criterion | Best from raw availability | Upper bound after clear preflight defects | Requirement |
| --- | ---: | ---: | ---: |
| Valid bases | 8 | 8 | ≥ 7 / 8 |
| Topic errors | 0 assumed | 0 assumed | ≤ 1 / 26 |
| Complete reword/contrast triples | 6 | 5 | ≥ 5 / 6 |
| Valid probe pairs | 5 | **3** | ≥ 5 / 6 |
| Valid groups | 17 | **14** | ≥ 16 / 18 |

A missing probe and two clearly faulty produced probes make the probe threshold unattainable. The contrast defect
and probe failures also make the all-groups threshold unattainable. The full-size cost is above the remaining
budget before verifier costs, even under the optimistic raw-availability scenario. No threshold was reduced and
no more generation or human rating was requested.

## Scope decision for team and instructor

Proposed minimum interim scope change: use the existing clean BANKING77 single-intent baseline and source-partition
evidence for the midterm, and report this generation gate as a negative feasibility result. Defer mixed-intent
generation-dependent results and the S/CF experiment until a backend meets the same gate. This leaves the research
hypotheses and end design in the plan. It changes what can be delivered at the interim milestone. Any decision to
change the final experiment or to fund another pilot needs separate approval. Making the test smaller cannot repair
the observed cue-attachment and probe validity defects.

The data procedure remains aligned with the [HIT undergraduate LLM syllabus](https://www.apartsin.com/teaching/large-language-model-nlp-undergraduate-syllabus.html) and [Sasha’s synthetic-data guide](https://www.apartsin.com/teaching/guides/synthetic-data-generation.html). The generation design, partitioning and acceptance criteria stayed fixed, so a new bot review was unnecessary for this rerun. The earlier bot reviewed the described methodology. Official instructor approval for a scope change is pending.

See the [size and cost planning sheet](../../docs/sizes.md) and [local benchmark status](local_fallback.md) for the
remaining Task 3 decisions. No production backend or size is locked.
