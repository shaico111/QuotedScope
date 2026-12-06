# Runbook: task-3 closure → dataset generation → training (execution mode, 2026-12-06)

**Frozen, no further changes unless a defect is blocking:** prompt v2 (`prompts/generate_v2.txt`, SHA-256 in every
manifest), the checks in `scripts/qs/gen_v2.py`, the pilot protocol, the eligibility thresholds, the plan §3.4 quality
gates and the research methodology.

All commands run from the repo root with `.venv/Scripts/python` (Windows). `PYTHONIOENCODING=utf-8` is recommended.

## A. Close task 3 (team, then Claude)

| Step | Who | Command / action | Output |
| --- | --- | --- | --- |
| A1 | Shai, Liza | Annotate `reports/task3/pilot/annotation_<name>.csv` blind, commit it (**frozen**) | 2 × 52 rows |
| A2 | Claude | `scripts/pilot_evaluate.py agreement` (refuses while any row is blank) | `agreement.md` (κ, intent-set agreement, annotation time) |
| A3 | Claude | `scripts/pilot_evaluate.py validation-sheet` (labels revealed only now) | `validation_sheet.csv`, `VALIDATION_README.md`, `validation_timing.csv` |
| A4 | Shai + Liza jointly | Fill the adjudication columns (message validity, topic error, state error, natural; relation holds per group); record the elapsed time and number of people | adjudicated sheet |
| A5 | Claude | `scripts/pilot_evaluate.py eligibility` | `ELIGIBILITY.md`: per-generator thresholds, selection (cheaper eligible), verifier diagnostics |

Selection follows the frozen rule:
- **Both eligible:** the cheaper one per complete valid S/CF triple, within the cap.
- **One eligible:** that one.
- **Neither eligible:** diagnose, then **one** targeted correction. No new comparison.

## B. Generate the datasets (Claude; paid; generator `G` from A5)

Specs for every pool are **already frozen** (`data/generated/v2/<pool>/specs.json`, with their hash in
`manifest.json`).

| Order | Pool | Command | Units | Quality gate before use |
| --- | --- | --- | --- | --- |
| B1 | dev_tune | `scripts/generate_v2.py run --generator G --pool dev_tune --max-usd 0.2` | 60 | single blind review (C1) |
| B2 | dev_eval | `... --pool dev_eval --max-usd 0.3` | 100 + 25 pairs + 20 probes | double blind review + pair/probe validation (C2) |
| B3 | pilot_main | `... --pool pilot_main --max-usd 1.5` | 1,000 | audit of 60 messages (C3) |
| B4 | arms | `... --pool arms --max-usd 4.0` | 1,500 groups (base + S + CF) | audit of 60 groups per arm (C4) |
| B5 | modelA_zero | `... --pool modelA_zero --max-usd 0.4` | 300 | audit of 30 (C5) |

- `--max-usd` is a per-run ceiling. The $10 cumulative cap (ledger) and the OpenRouter key limit apply on top. The
  ceilings above are generous upper bounds; the pilot-based projection is ≈ $0.86 (70B) or ≈ $4.3 (GPT-4.1-mini) for
  all five pools.
- **Resume:** re-run the same command. Finished items are skipped.
- **Progress:** `scripts/generate_v2.py status`.
- **Logs:** `attempts.jsonl` (every call), `records.jsonl` (accepted, appended immediately), `failed.jsonl`
  (items that failed after one whole-group regeneration), and `manifest.json` (runs, spend, results).
- A pool never mixes generators.

## C. Mandatory quality gates (plan §3.4, unchanged)

| Gate | Command | Rule |
| --- | --- | --- |
| C1 dev_tune | `scripts/audit_v2.py review-sheets --pool dev_tune` → single blind review | semantic validity rules of §3.4 |
| C2 dev_eval | `audit_v2.py review-sheets --pool dev_eval` (2 blind sheets) → freeze → `review-validation --pool dev_eval` (labels revealed) → adjudication | both annotations match the intended labels and states, and the message is natural; pairs and probes validated |
| C3 pilot_main | `audit_v2.py sample --pool pilot_main --n 60` → fill → `score` | ≥ 95% observed **and** Wilson 95% lower bound ≥ 88% |
| C4 arms | `sample --pool arms --arm S --groups 60` and `--arm CF` → `score` | same, per arm, complete matched groups |
| C5 zero | `sample --pool modelA_zero --n 30` → `score` | same (30/30 needed) |

**An audit fails:** `score` writes the invalid ids. The failing style is fixed only if the failure is systematic
(plan §3.4). Then run `generate_v2.py regenerate --pool <pool> --ids <invalid.json>` and re-audit. Retired records are
kept in `retired.jsonl`.

## D. Export and train

1. `scripts/export_v2.py --accepted dev_eval=<accepted ids json> dev_tune=<accepted ids json>`
   - Writes `data/datasets/`:
     - `pilot_main.jsonl`, `arm_S.jsonl`, `arm_CF.jsonl`;
     - `modelA_final.jsonl` (2,700 S-arm messages with requests + 300 zero-request);
     - `dev_tune.jsonl`, `dev_eval.jsonl`.
   - Arms groups are exported only when complete, and S and CF share identical bases.
2. Train with the existing trainers:
   - Model A: `train_model_a.py --train-records ...`;
   - Model B: `train_model_b.py --arm S|CF --train-records ...`.

   Then `baselines.py` and `evaluate.py`. The test pool is generated only after the experiment lock.

## E. Blocking vs optional (what can still stop execution)

**Blocking.** Execution stops and the minimum fix is applied only for:
- a generator failing eligibility;
- a failed §3.4 gate;
- a check defect that rejects valid outputs systematically, or accepts invalid ones systematically (as in the pilot);
- the budget ceiling;
- a provider outage.

For an outage the policy is plan §3.3: no generator mixing within a pool; the pool is regenerated whole.

**Optional, deferred, not done now:**
- verifier prompt improvements;
- topic definitions for the 77 labels;
- further prompt tuning;
- a stylistic analysis of generator output beyond the plan's EDA;
- the 8B local-fallback benchmark (only if the API becomes unavailable).

**Tests** (offline, no API):
- `tests/test_gen_v2.py` — checks, 22 tests;
- `tests/test_generate_v2.py` — orchestration and export, 7 tests;
- `tests/test_eval_audit.py` — task-3 evaluation and audits, 9 tests.
