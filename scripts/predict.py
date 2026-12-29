"""Read one customer message with a trained joint model and print every matter and its state.

    python -m scripts.predict "Please cancel the transfer I sent this morning."
    python -m scripts.predict --model models/final/att_S_13 "..."

Needs a checkpoint from notebook 19 (checkpoints are not in git).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from scripts.qs.labels_v2 import STATES

ROOT = Path(__file__).resolve().parents[1]


def require_full_state(model_dir: Path) -> None:
    """att0 and att have the same architecture. Only the second trained time and completion."""
    meta = json.loads((model_dir / "joint.json").read_text(encoding="utf-8"))
    if not isinstance(meta, dict):
        raise ValueError("invalid checkpoint metadata")
    if (model_dir.name.lower().startswith("att0") or meta.get("kind") == "att0"
            or meta.get("task", "full_state") != "full_state" or meta.get("lam") == 0):
        raise ValueError("full-state prediction requires trained time and completion heads. Do not use att0.")
    if meta.get("kind") not in ("att", "reg", "cls"):
        raise ValueError("expected an att, cls or reg checkpoint from notebook 19")
    if "lam" in meta:
        lam = meta["lam"]
        if type(lam) not in (int, float) or not 0 < lam < float("inf"):
            raise ValueError("expected a positive loss weight for time and completion")
    elif meta["kind"] == "att" and "task" not in meta:
        # Older checkpoints have no task flag. A folder name alone cannot identify a renamed ablation.
        manifest = ROOT / "results" / "run2" / "final_models.json"
        models = json.loads(manifest.read_text(encoding="utf-8"))["models"]
        with (model_dir / "model.pt").open("rb") as weights:
            digest = hashlib.file_digest(weights, "sha256").hexdigest()[:16]
        if not any(name.startswith("att_") and model["sha256"] == [digest] for name, model in models.items()):
            raise ValueError("unverified legacy attention model. Use a frozen full-state att checkpoint or retrain with notebook 19.")


def read(message: str, model_dir: Path) -> list[dict]:
    require_full_state(model_dir)
    from scripts.qs import joint
    model, tok, meta = joint.load(model_dir)
    out = joint.predict(model, tok, [message], meta["max_length"])
    found = joint.decode(meta["kind"], out, meta["thresholds"])[0]
    return [{"intent": x["label"], "state": x["state"], **dict(zip(("polarity", "time", "completion"), STATES[x["state"]]))}
            for x in found]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("message")
    p.add_argument("--model", type=Path, default=ROOT / "models" / "final" / "att_CF_13")
    a = p.parse_args()
    if not (a.model / "joint.json").exists():
        p.error(f"no checkpoint in {a.model}; train it with notebook 19 and pass its folder with --model")
    try:
        found = read(a.message, a.model)
    except (ValueError, FileNotFoundError) as e:
        p.error(str(e))
    print(json.dumps(found, indent=1))


if __name__ == "__main__":
    main()
