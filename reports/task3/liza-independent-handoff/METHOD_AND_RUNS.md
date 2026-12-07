# Method and runs

## Step 1 — contract and relation design

The independent work used four leaf states (`NOW`, `LATER`, `DONE`, `DECLINED`) and exact BANKING77 topic labels with contiguous supporting quotes. The key distinction is the customer's purpose in the current turn. A question asked now about a future event is `NOW`. A clearly separate banking action may be postponed. A failed payment on the bank side does not establish a customer refusal.

The offline contract checks topic/state structure, evidence substrings and relations. It preserves optional diagnostic flags alongside structural outcomes. The standalone review checks purpose and naturalness separately. For matched edits, freeze the exact base, lock required facts and review both individual messages and the requested relation. Keep sibling variants together when assigning splits.

## Step 2 — source preparation

Source selection used pinned BANKING77 records and authenticated training references. Technical eligibility, usefulness for a topic, and the feasibility of assigning a given state were different checks. Source examples anchor banking meaning and help distinguish nearby labels. The generation specification supplies the scenario, actor and customer knowledge.

## Step 3 — experiments

The figures below are observed call counts and logged generation charges. They are separate from proposal targets and final human acceptance.

| Phase | Calls | Billed USD | Purpose and outcome |
|---|---:|---:|---|
| Four-model A/B screening | 16 | 0.01382320 | Llama 3.3 70B Instruct, GPT-5.4 Mini, Mistral Large 4 and Gemini 3.8 Flash. Thirteen returned usable response text for review. Three were technical failures. |
| Zero-topic and three-topic coverage | 4 | 0.00306600 | GPT-5.4 Mini and Gemini 3.8 Flash. Tested recoverability, actor attribution and customer refusal. |
| Three-topic refusal retest | 2 | 0.00079200 | One extra prompt line clarified customer refusal. Reviewers could recover the refusal with a future option still open. |
| Fixed-base editing | 6 | 0.00455325 | Two generators, three edit modes and one shared source. Two outputs lost the confirmed moving-date fact. |
| Live structured-response check | 1 | 0.00210225 | Verified one actual successful response under the local structured-response contract. |
| Original independent pilot | 20 | 0.04101225 | First five plus fifteen additional attempts. Included standalone turns and edited siblings. All twenty passed the wire-format contract. |
| Fresh independent 15 | 15 | 0.03089325 | All structurally valid. One repeated formulation was withheld from the human sheet. Human first pass covered 14 and three model chats covered all 15. |
| Final independent 20 | 20 | 0.04235175 | First four cost 0.00821250, followed by the remaining sixteen under a 0.06 cap. Twenty structurally valid responses. No paid replacement calls. |

The screening and retests supported choosing GPT-5.4 Mini for these pilots. The generation path pinned the OpenAI route and logged actual completion outcomes. External blind reviews for the final 20 used Antigravity and Vibe. No OpenRouter calls were made for that review.

For the final 20, 33 exact topic labels were planned across independent cases, with no exact label reused from the fresh independent 15. The planned topic-count mix was 1/8/8/3 for zero, one, two and three topics. Six of eleven multi-topic cases combine states. In five cases the plan requested two independent support actions. Every response was retained for review. No source row from dev-evaluation or test served as a generation reference.

## Reproducibility boundaries

[Source audit](SOURCE_AUDIT.md) documents the pinned inputs and historical replay scope. The text sheets, protocol and historical screening prompts are included here. Live reruns would require an authorized provider account, frozen assignments, compatible structured output and independent review. The [generation code and provider logs](STEP3_REPRODUCIBILITY.md) preserve the actual submitted JSON and the saved responses. Freeze the independent human worksheets before opening the provider archive. The worksheet row map remains separate.
