# Generation v2: data formats (records, sheets, audit files)

Shared by `scripts/generate_v2.py` (production generator), `scripts/pilot_evaluate.py` (task-3 closure) and
`scripts/audit_v2.py` (plan §3.4 audits). All JSONL is UTF-8, one object per line.

## Record (`data/generated/v2/<pool>/records.jsonl`; pilot: `data/generated/pilot/records_final.jsonl`)

```json
{"record_id": "dev_eval-s0001", "pool": "dev_eval", "generator": "llama33_70b",
 "spec_id": "dev_eval-s0001", "group_id": null | "dev_eval-c0001" | "arms-g0001",
 "mode": "GENERATE | GENERATE_ZERO_GENERIC | GENERATE_ZERO_HARD | REWORD_EDIT | CONTRAST_EDIT | PROBE_EDIT",
 "role": "standard | zero | base | S | CF | probe",
 "message": "...",
 "intents": [{"label": "...", "state": "DONE|DECLINED|NOW|LATER", "evidence_span": "..."}],
 "expected": [{"label": "...", "state": "...", "now_implicit": false, "paraphrase": false, "controlled_cue": null}],
 "target_label": null | "...", "old_state": null | "...", "new_state": null | "...", "probe_cue": null | "...",
 "source_ids": ["..."], "attempts": 1, "model": "...", "provider": "...", "prompt_sha256": "...",
 "verifier_diagnostic": null | {"intents": [...], "ok": true}}
```

The pilot records use `assignment` instead of `spec_id`, and `group_base` (the record_id of the base) instead of
`group_id`. Their pilot roles are `base` and the mode name (`REWORD_EDIT`, `CONTRAST_EDIT`, `PROBE_EDIT`).

The gold labels of a record are `expected` (label, state). The `intents` field is the generator's own
self-annotation; by `spec_match` it equals `expected` in (label, state).

**Matched group:**
- **pilot:** a base and its REWORD (S), CONTRAST (CF) and PROBE edits;
- **arms:** a shared base and its S (REWORD) and CF (CONTRAST) versions;
- **dev/test pairs:** a base and its CONTRAST;
- **probes:** an original standard message and its PROBE edit.

## Blind annotation sheet (existing format; pilot sheets in `reports/task3/pilot/annotation_<who>.csv`)

`item_no, message, n_intents, i{1,2,3}_{description,label,status,polarity,timing,evidence_span}, naturalness, minutes_spent, notes`

- `n_intents` ∈ {0,1,2,3,unclear};
- `status` ∈ {done, open};
- `polarity` ∈ {want, not_want, N/A};
- `timing` ∈ {now, later, N/A};
- `naturalness` ∈ {ok, not ok}.

The key file (local) is `annotation_key.csv`, with columns `annotator,item_no,record_id`.

**State mapping:**

| State | status | polarity | timing |
| --- | --- | --- | --- |
| DONE | done | N/A | N/A |
| DECLINED | open | not_want | N/A |
| NOW | open | want | now |
| LATER | open | want | later |

(See `scripts/qs/schema.py`, `STATE_TO_ATTRS` / `decode_state`.)
