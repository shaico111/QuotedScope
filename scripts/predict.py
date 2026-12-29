"""Read one customer message with a trained joint model and print every matter and its state.

    python -m scripts.predict "Please cancel the transfer I sent this morning."
    python -m scripts.predict --model models/final/att_S_13 "..."

Needs a checkpoint from notebook 19 (checkpoints are not in git).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from scripts.qs import joint
from scripts.qs.labels_v2 import STATES

ROOT = Path(__file__).resolve().parents[1]


def read(message: str, model_dir: Path) -> list[dict]:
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
        p.error(f"no checkpoint in {a.model}; train it with notebook 19")
    print(json.dumps(read(a.message, a.model), indent=1))


if __name__ == "__main__":
    main()
