"""The published training and development messages (data/processed/run2/).

    python -m scripts.run2_data restore    puts them where the notebooks look (data/pipeline/run2/); never overwrites a run
    python -m scripts.run2_data publish    exports a local run into a fresh ignored directory

`families.jsonl` has one line per assignment with its accepted messages (base, S, CF). The other files are the datasets
that `pipeline.export` makes from it.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

from scripts.qs import pipeline as P

ROOT = Path(__file__).resolve().parents[1]
PUBLIC, RUN = ROOT / "data" / "processed" / "run2", P.OUT / "run2"
VERSIONS = ("base", "S", "CF")


def compact(r: dict) -> dict | None:
    """Only what export() and the training notebooks read. None if no message of the assignment was accepted."""
    kept = {v: {k: r[v][k] for k in ("message", "expected", "status")} for v in VERSIONS
            if r.get(v) and r[v]["status"] == "accepted"}
    if "stopped" in r or "base" not in kept:
        return None
    target = r["spec"].get("target")
    return {"spec": {**{k: r["spec"][k] for k in ("spec_id", "pool", "kind", "k")},
                     "target": {"label": target["label"]} if target else None}, **kept}


def fold_gold(families: list[dict]) -> list[dict]:
    """The messages of the five folds of notebook 14: every training base, and its edit if there is one."""
    out = []
    for r in families:
        if r["spec"]["pool"] != "train":
            continue
        i, items = r["spec"]["spec_id"], lambda v: [{"label": x["label"], "state": x["state"]} for x in r[v]["expected"]]
        pair = "CF" in r
        out.append({"record_id": i, "message": r["base"]["message"], "intents": items("base"), "group_id": i if pair else None,
                    "role": "contrast_a" if pair else "standard", "changed_label": r["spec"]["target"]["label"] if pair else None})
        if pair:
            out.append({"record_id": f"{i}:CF", "message": r["CF"]["message"], "group_id": i, "role": "contrast_b",
                        "changed_label": r["spec"]["target"]["label"], "intents": items("CF")})
    return out


def read(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")


def publish() -> None:
    families = [c for c in map(compact, read(RUN / "results.jsonl")) if c]
    target = ROOT / "exports" / "run2"
    target.mkdir(parents=True, exist_ok=False)
    write(target / "families.jsonl", families)
    print(json.dumps(P.export(families, target)))
    print(f"Local export under {target}. The published data is unchanged.")


def restore() -> None:
    if RUN.exists() or RUN.is_symlink():
        raise SystemExit(f"{RUN.relative_to(ROOT)} already exists. Nothing was changed.")
    families = read(PUBLIC / "families.jsonl")
    RUN.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=RUN.parent) as parent:
        stage = Path(parent) / "restore"
        write(stage / "results.jsonl", families)
        P.export(families, stage / "datasets")
        held = stage / "training" / "held_predictions.json"
        held.parent.mkdir()
        held.write_text(json.dumps({"gold": fold_gold(families), "predictions": {}}, ensure_ascii=False), encoding="utf-8")
        stage.rename(RUN)
    print(f"{len(families)} assignments restored to {RUN.relative_to(ROOT).as_posix()} (gold only)")


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("action", choices=("restore", "publish"))
    {"restore": restore, "publish": publish}[a.parse_args().action]()
