"""Apply the unchanged Model B checkpoints (main, S, CF) to each detector's intents on dev_eval.

1. Re-predicts the oracle (gold-intent) tags and compares them with the run1 files: RQ2 must be unchanged.
2. For the historical A77 and every seed of the compared detectors, writes end-to-end predictions and scores them.
Model B is not retrained. run1 files are only read.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import torch  # before numpy on Windows
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import evaluate as EV  # noqa: E402
from scripts import model_a_scope as M  # noqa: E402
from scripts import model_a_scope_analyze as AZ  # noqa: E402
from scripts.qs.schema import read_jsonl, write_jsonl  # noqa: E402

ARMS = ("main", "S", "CF")
RUN1 = ROOT / "data" / "pipeline" / "run1" / "predictions"
OUT = M.PRIV / "e2e"


def notebook_model_b() -> dict:
    """TaggerB / predict_model_b exactly as notebook 06 defines them (definitions only, no training)."""
    nb = json.loads((ROOT / "notebooks" / "midterm" / "06_train_evaluate.ipynb").read_text(encoding="utf-8"))
    cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
    from transformers import AutoTokenizer
    ns = {"torch": torch, "np": np, "json": json, "Path": Path, "ROOT": ROOT, "AutoTokenizer": AutoTokenizer,
          "read_jsonl": read_jsonl, "write_jsonl": write_jsonl, "DEVICE": M.DEVICE}
    for marker in ("class TaggerB", "def predict_model_b"):
        exec(compile(next(c for c in cells if marker in c), f"notebook06:{marker}", "exec"), ns)
    return ns


def main(detectors: list[str] | None = None):
    ns = notebook_model_b()
    OUT.mkdir(parents=True, exist_ok=True)
    gold_path = M.DATA / "dev_eval.jsonl"
    gold = read_jsonl(gold_path)
    std = [r for r in gold if EV.is_standard(r)]
    res = json.loads((M.PUB / "results.json").read_text(encoding="utf-8"))
    out = {"oracle_identical_to_run1": {}, "oracle": {}, "e2e": {}}

    for arm in ARMS:
        path = OUT / f"tag_B_{arm}.jsonl"
        ns["predict_model_b"](arm, gold_path, path)
        new, old = read_jsonl(path), read_jsonl(RUN1 / f"tag_B_{arm}.jsonl")
        out["oracle_identical_to_run1"][arm] = new == old
        m = EV.tagging_metrics(std, new)
        out["oracle"][arm] = {"state_accuracy": m["state_accuracy"], "macro_f1": m["state_macro_f1"],
                              **EV.robustness_metrics(gold, new)}

    items = read_jsonl(M.PRIV / "eval_items.jsonl")
    runs = AZ.load_runs(items)
    detectors = detectors or [c for c in ("hist-A77-w1", "hist-A77-w6", "hist-A12-w1", res["selection"]["reference_77"],
                                          res["selection"]["selected"]) if c]
    for cfg in dict.fromkeys(detectors):
        for seed, run in sorted(runs[cfg].items()):
            tau = res["per_seed"][cfg][str(seed)]
            modes = {"task": ("task", tau["task"]["tau"])}
            if run["meta"]["kind"] == "historical" and "raw" in tau:
                modes["historical"] = ("raw" if len(run["names"]) == 77 else "task", tau["raw"]["tau"])
            for mode_name, (mode, t) in modes.items():
                preds = AZ.predictions(run, items, mode, t)
                det = OUT / f"det_{cfg}_s{seed}_{mode_name}.jsonl"
                write_jsonl(det, [{"record_id": r["record_id"], "labels": sorted(preds[r["record_id"]],
                                  key=lambda l: -run["probs"][[i["id"] for i in items].index(r["record_id"])]
                                  [run["names"].index(l)]), "invalid": False} for r in gold])
                for arm in ARMS:
                    path = OUT / f"e2e_{cfg}_s{seed}_{mode_name}_B_{arm}.jsonl"
                    ns["predict_model_b"](arm, gold_path, path, pairs=det)
                    m = EV.e2e_metrics(std, read_jsonl(path))
                    out["e2e"].setdefault(cfg, {}).setdefault(mode_name, {}).setdefault(arm, {})[seed] = {
                        "tuple_micro_f1": m["tuple_micro_f1"], "exact": m["exact_tuple_set"]["correct"],
                        "n": m["exact_tuple_set"]["n"], "counts": m["tuple_counts"]}
    # reproduction check of the published end-to-end numbers (historical A77, seed 13, historical scoring)
    pub = json.loads((ROOT / "results" / "run1" / "evaluation.json").read_text(encoding="utf-8"))["e2e"]
    out["historical_e2e_reproduced"] = {
        arm: abs(out["e2e"]["hist-A77-w1"]["historical"][arm][13]["tuple_micro_f1"] - pub[f"A+B_{arm}"]["tuple_micro_f1"]) < 1e-9
        for arm in ARMS} if "hist-A77-w1" in out["e2e"] else None
    (M.PUB / "e2e.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("oracle_identical_to_run1", "historical_e2e_reproduced")}))


if __name__ == "__main__":
    main(sys.argv[1:] or None)
