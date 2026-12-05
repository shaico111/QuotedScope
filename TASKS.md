# QuotedScope - Dated Tasks

Updated 2026-12-05 for plan v4.13. Dates are internal targets in Asia/Jerusalem. Full scope, outputs, risks and fallbacks for every task: [MIDTERM_PLAN.md §6](MIDTERM_PLAN.md#6-completion-plan). Owners are proposed; the team confirms them.

**Interim presentation: 2026-12-13 · Final deck: 2027-01-07 · Repository ready: 2027-01-17.**

| Task | Owner | Due | Depends on | Status |
| --- | --- | --- | --- | --- |
| 1 — Provisional design (annotation guide, prompt, configs, cue pools, references, feedback log, docs update) | Both | 12-06 | — | ✅ done 12-05 |
| 2 — Source partitioning + leakage audit | Shai | 12-07 | — | ⏳ |
| 3 — OpenRouter smoke test + cue reservation + 20-message timing batch + size decision (`docs/sizes.md`) | Both | 12-07 | 1, 2 | ⏳ |
| 1b — Design lock | Both | 12-08 | 1, 3 | ⏳ |
| 4 — Dev tuning + evaluation sets (frozen) | Both | 12-09 | 1b, 2, 3 | ⏳ |
| 5 — Main pilot training data | Liza | 12-09 | 1b, 2 | ⏳ |
| 8a — Length + quality EDA, lock max_length | Liza | 12-09 | 2, 4, 5 | ⏳ |
| 6a — Baselines on the frozen dev set | Shai | 12-10 | 2, 4, 8a | ⏳ |
| 6b — Model A + Model B main | Shai | 12-10 / 12-11 | 4, 5, 8a | ⏳ |
| 7 — Matched pilot S-small vs CF-small (optional) | Liza / Shai | 12-11 | 1b, 2, 6b | ⏳ |
| 6c — Model A fallback milestone (only if 6b slips) | Shai | 12-16 | 5, 8a | — |
| 8b — Decision EDA | Liza | 12-10 | 4, 5 | ⏳ |
| 9 — Error analysis | Liza | 12-11 | 6a, 6b | ⏳ |
| 10 — Evidence freeze + interim deck | Both | 12-12 / 12-13 | 6a, 6b, 8a, 8b, 9 | ⏳ |
| 11 — Generated test set (frozen + SHA-256) | Both | 12-18 | 1b, 2, 3 | 🔜 |
| 12 — Full S and CF arms + Model A negatives | Shai | 12-20 | 5, 11 | 🔜 |
| 13 — Human-written test | Liza | 12-20 | 1b, 2 | 🔜 |
| 14a — Training runs (3 seeds) | Shai | 12-24 | 12 | 🔜 |
| L — Experiment lock (git tag `exp-lock`) | Both | 12-24 | 11, 13, 14a | 🔜 |
| 14b — Final test scoring | Shai + Liza | 12-27 | L | 🔜 |
| 16 — Statistics + error analysis | Both | 01-03 | 14b | 🔜 |
| 17 — Final presentation and repository submission | Both | 01-07 / 01-17 | 16 | 🔜 |

Cut order if time slips: task 7 → Qwen baselines → 4-way single-head ablation. Never cut: frozen tests, experiment lock, Models A and B, end-to-end evaluation, the final S vs CF comparison, reproducibility.

## Task 1 outputs (2026-12-05)

- [docs/annotation_guide.md](docs/annotation_guide.md) — provisional rules and open questions for task 1b
- [prompts/generate_v1.txt](prompts/generate_v1.txt), [configs/generation.yaml](configs/generation.yaml), [configs/cue_pools.yaml](configs/cue_pools.yaml) — provisional
- [docs/references.md](docs/references.md) — 21 references checked; 2 venues still to confirm (Mannekote, PRESTO)
- [docs/feedback_log.md](docs/feedback_log.md) — lecturer feedback F1–F8 and reviewer-bot rounds
- README, WORK_PLAN and TASKS updated to the current plan version
- Follow-up (2026-12-05): references re-checked (Zamula & Loskutov verified from the PDF); compute decision recorded (OpenRouter for generation, RTX 4080 for everything else); per-attempt seeds and a spec-match check added to the generation config
