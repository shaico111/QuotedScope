# Generation, transport, and review boundaries

This document records the local English-turn protocol, combining Step 1 contracts, the offline Step 3 bridge, and decisions from the independent pilots. It describes a separate workflow from the historical production runner.

## Design before requesting output

- Give each assignment an ID and a short support scenario, up to three distinct BANKING77 labels, one supported state per label, operational meanings, and the facts the generator must preserve. Verify authenticated same-pool references and use eligible training examples for the independent pilot. A parent or family identifier binds variants before generation.
- Plan distinct requests and their purposes independently of topic count. Include natural action–action and action–information combinations, mixed states, zero or one active matter, and an optional three-NOW turn only if the scenario supports it. Vary openings, speech acts and sentence structure. Keep punctuation diagnostic rather than a quota.
- Refuse an infeasible assignment instead of constructing an incoherent topic or state combination. For DECLINED, specify what the customer was offered and rejected. Use projected actions, dates, and reasons only where they clarify what support is expected to do.

## Response checks

The supplied [effective transport schema](transport.schema.json) is the structural-output schema extracted from the final 20 requests. It is a JSON Schema wrapper with `name`, `strict`, and `schema`, and can be embedded as the `json_schema` value of a compatible request. All 20 saved requests used the same schema. Endpoint acceptance is separate from local validation and should be tested before changing providers.

The local validator also checks conditional semantics that the envelope alone does not express:

- A `candidate` has a message, a list of zero to three distinct label–state pairs, and a null reason. A declared `infeasible_assignment` has a nonempty reason and null message and intents.
- Evidence spans must be exact substrings of the generated text. Compare the machine-reported label/state set with the assignment. Apply the designated character/word and reserved-cue checks in the locked generation configuration.
- Preserve the raw outcome of each authorized request. Keep truncation, empty replies, malformed or schema-invalid outputs, declared infeasibility, and semantic holds distinct. A structurally valid candidate remains pending semantic review.
- Keep expected assignments, source selections, provider traces, and individual assessor responses separate from the blind worksheet. Distinguish planned assignments, paid attempts, structurally usable candidates and human decisions. Report no model review as human gold.

## Matched controls

Freeze a valid base and keep its source and lineage. A REWORD preserves banking facts, label and state. A CONTRAST changes exactly the selected state and preserves other labels/states and non-target facts. A PROBE adds or repositions the selected cue while preserving the banking meanings and all states. Both endpoints need their own blind review, followed by explicit checks of the intended relation and preserved context. A cue's mere presence does not prove the edit is correct.

The archived offline bridge checked exact taxonomy and state mapping, source admission, response structure, lineage and review/export contracts on fixtures. Its 19 passing fixture tests do not establish real annotation independence, accepted synthetic quality, or production integration readiness. [Pinned baseline generation format](https://github.com/shaico111/QuotedScope/blob/3448b3c2147d18c6047da8211ebff62dcb742a58/docs/v2_data_formats.md)
