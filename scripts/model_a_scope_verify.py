"""Verify the historical run1 numbers: (1) re-score the saved prediction files, (2) re-infer from the saved
checkpoints and compare predictions. Nothing historical is written to."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import torch  # noqa: F401
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import evaluate as EV  # noqa: E402
from scripts import model_a_scope as M  # noqa: E402
from scripts.qs import detector as D  # noqa: E402
from scripts.qs.schema import read_jsonl  # noqa: E402

RUN1 = ROOT / "data" / "pipeline" / "run1"


def main():
    gold = read_jsonl(M.DATA / "dev_eval.jsonl")
    std = [r for r in gold if EV.is_standard(r)]
    published = json.loads((ROOT / "results" / "run1" / "evaluation.json").read_text(encoding="utf-8"))
    out = {"dataset_sha256_match": {}, "rescored": {}, "reinferred": {}}
    manifest = json.loads((ROOT / "results" / "run1" / "run_manifest.json").read_text(encoding="utf-8"))
    for f, h in manifest["dataset_sha256"].items():
        out["dataset_sha256_match"][f] = M.sha(M.DATA / f) == h
    files = {"single-intent": "det_single", "ModelA": "det_modelA", "ModelA-masked": "det_modelA_masked",
             "ModelA-12": "det_modelA12"}
    for name, f in files.items():
        m = EV.detection_metrics(std, read_jsonl(RUN1 / "predictions" / f"{f}.jsonl"))
        ref = published["detection"][name]
        out["rescored"][name] = {"micro_f1": round(m["micro_f1"], 4), "published": round(ref["micro_f1"], 4),
                                 "match": m["micro_counts"] == ref["micro_counts"]}
    msgs = [r["message"] for r in gold]
    saved = lambda f: {p["record_id"]: p["labels"] for p in read_jsonl(RUN1 / "predictions" / f"{f}.jsonl")}
    det = {"ModelA": D.Detector(ROOT / "models" / "model_a"), "ModelA-12": D.Detector(ROOT / "models" / "model_a12")}
    preds = {k: dict(zip([r["record_id"] for r in gold], d.labels(msgs))) for k, d in det.items()}
    preds["ModelA-masked"] = {k: [l for l in v if l in D.TOPICS] for k, v in preds["ModelA"].items()}
    si = M.SingleIntentScores(ROOT / "models" / "single_intent")
    preds["single-intent"] = {r["record_id"]: [si.names[int(p.argmax())]] for r, p in zip(gold, si.scores(msgs))}
    for name, f in files.items():
        old = saved(f)
        diff = [k for k in old if old[k] != preds[name][k]]
        out["reinferred"][name] = {"n": len(old), "different_predictions": len(diff), "ids": diff}
    M.PUB.mkdir(parents=True, exist_ok=True)
    (M.PUB / "historical_verification.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
