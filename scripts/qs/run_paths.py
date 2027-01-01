"""Local reruns stay separate from the published run and its checkpoints."""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path


def _id(variable: str) -> str:
    value = os.environ.get(variable, "trial-01")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", value):
        raise ValueError(f"Use a short name with letters, digits, _ or - for {variable}.")
    return value


def _fresh(path: Path, variable: str) -> Path:
    try:
        path.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:
        raise FileExistsError(f"{path} already exists. Choose a new {variable}.") from exc
    return path


def repeat_path(root: Path, stage: str) -> Path:
    if stage not in ("development", "final"):
        raise ValueError(f"Unknown training stage {stage!r}")
    return root / "models" / "repeats" / _id("QS_TRAIN_ID") / stage


def new_repeat(root: Path, stage: str) -> Path:
    return _fresh(repeat_path(root, stage), "QS_TRAIN_ID")


def generation_path(out: Path) -> Path:
    return out / ("generation-" + _id("QS_GENERATION_ID"))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _signature(path: Path) -> dict:
    # A sample reviewed under different prompts or checks cannot authorize a full run.
    files = ["pipeline.py", "pipeline_v2.py", "labels_v2.py", "openrouter.py", "review_notes.json"]
    return {"specs.json": sha256(path / "specs.json"),
            **{name: sha256(Path(__file__).with_name(name)) for name in files}}


def save_plan(out: Path, specs: list[dict]) -> Path:
    path = _fresh(generation_path(out), "QS_GENERATION_ID")
    (path / "specs.json").write_text(json.dumps(specs, indent=1), encoding="utf-8")
    (path / "plan.json").write_text(json.dumps(_signature(path), indent=1), encoding="utf-8")
    return path


def _complete(row: dict) -> bool:
    base = (row.get("base") or {}).get("status")
    if "stopped" in row or base not in ("accepted", "rejected"):
        return False
    if base == "rejected" or "target" not in row["spec"]:
        return True
    children = ("CF",) if row["spec"]["kind"] == "pair" else ("S", "CF")
    return all((row.get(child) or {}).get("status") in ("accepted", "rejected") for child in children)


def checked_specs(out: Path, part: str, approved_by: str) -> list[dict]:
    """Check the exact plan and completed sample before the paid cell can run."""
    from scripts.qs.pipeline_v2 import gated

    path = generation_path(out)
    if path.is_symlink() or not (path / "plan.json").is_file():
        raise ValueError("Build a fresh plan in notebook 01 with the same QS_GENERATION_ID.")
    if json.loads((path / "plan.json").read_text(encoding="utf-8")) != _signature(path):
        raise ValueError("Plan or generation code changed. Use a new QS_GENERATION_ID in notebook 01.")
    specs = json.loads((path / "specs.json").read_text(encoding="utf-8"))
    sample = gated(specs, "tenth", "")
    selected = gated(specs, part, approved_by)
    previous = path / "results.jsonl"
    rows = [json.loads(line) for line in previous.read_text(encoding="utf-8").splitlines()] if previous.exists() else []
    seen = [r["spec"] for r in rows]
    if rows and seen != sample and seen != specs:
        raise ValueError("Existing results belong to another plan.")
    if part == "tenth":
        if rows and seen != sample:
            raise FileExistsError("The full run has started. A sample would overwrite it.")
    else:
        if approved_by != "Shai and Liza":
            raise PermissionError("Record both authors' approval after reading the sample.")
        reviewed = [r for r in rows if r["spec"] in sample]
        if not sample or [r["spec"] for r in reviewed] != sample or not all(map(_complete, reviewed)):
            raise PermissionError("Complete the train sample in this run and review it first.")
        if not any(r["base"]["status"] == "accepted" for r in reviewed):
            raise PermissionError("No sample messages were accepted. Review API errors and start a fresh plan.")
    if seen == selected and not any("stopped" in r for r in rows):
        raise FileExistsError(f"{part} already finished. Read {previous} or use a new QS_GENERATION_ID.")
    return selected
