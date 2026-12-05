"""Shared data formats and the label schema for QuotedScope (plan §1.1, §4.1–4.4).

DATASET RECORDS (JSONL, one message per line) — used for training, tuning and evaluation pools:
  {"record_id": str, "message": str,
   "intents": [{"label": <BANKING77 label>, "state": "DONE"|"DECLINED"|"NOW"|"LATER"}, ...],   # gold, 0..3
   "group_id": str | null,     # matched group (contrast pair / probe + original / S-CF skeleton)
   "role": str | null,         # "standard" | "contrast_a" | "contrast_b" | "probe_original" | "probe_edit"
   "changed_label": str | null}  # contrast pairs only: the intent whose state differs between a and b
  BANKING77 single utterances are converted to records with one intent and state=None (Model A only).

DETECTION PREDICTIONS (JSONL):   {"record_id", "labels": [label, ...], "invalid": bool}
TAGGING PREDICTIONS (JSONL):     {"record_id", "label", "state": STATE|None, "invalid": bool}
  (one line per (message, gold intent) in the oracle setting, or per predicted intent end-to-end)
END-TO-END PREDICTIONS (JSONL):  {"record_id", "intents": [{"label", "state"}], "invalid": bool}

WINDOWS NOTE: any script that uses torch must `import torch` BEFORE pandas / pyarrow, otherwise
torch's c10.dll fails to initialise (WinError 1114) on the project's machine.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATES = ["DONE", "DECLINED", "NOW", "LATER"]

# state <-> hierarchical attributes (status -> polarity -> timing); None = N/A
STATE_TO_ATTRS = {
    "DONE": {"status": "done", "polarity": None, "timing": None},
    "DECLINED": {"status": "open", "polarity": "not_want", "timing": None},
    "NOW": {"status": "open", "polarity": "want", "timing": "now"},
    "LATER": {"status": "open", "polarity": "want", "timing": "later"},
}
HEADS = {"status": ["done", "open"], "polarity": ["want", "not_want"], "timing": ["now", "later"]}


def decode_state(status: str, polarity: str | None, timing: str | None) -> str:
    """Apply the hierarchy to (possibly unconstrained) head predictions."""
    if status == "done":
        return "DONE"
    if polarity == "not_want":
        return "DECLINED"
    return "LATER" if timing == "later" else "NOW"


def applicable(gold_state: str) -> dict[str, bool]:
    """Which heads apply for a gold state (masks for training and for conditional-head diagnostics)."""
    a = STATE_TO_ATTRS[gold_state]
    return {"status": True, "polarity": a["polarity"] is not None, "timing": a["timing"] is not None}


def label_names() -> list[str]:
    from scripts.task2_partition import label_names as _ln
    return _ln(ROOT / "data" / "raw" / "README.md")


def intent_to_text(label: str) -> str:
    """Model B input prefix: the label in words, e.g. 'declined_card_payment' -> 'declined card payment'."""
    return label.replace("_", " ").replace("?", "").strip().lower()


def read_jsonl(path: str | Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def write_jsonl(path: str | Path, rows: list[dict]) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def records_from_timing_batch(path: str | Path) -> list[dict]:
    """Convert task-3 accepted.jsonl into dataset records (gold = the spec, which spec_match made equal)."""
    out = []
    for r in read_jsonl(path):
        out.append({"record_id": r["record_id"], "message": r["message"],
                    "intents": [{"label": i["label"], "state": i["state"]} for i in r["spec"]["intents"]],
                    "group_id": None, "role": "standard", "changed_label": None})
    return out
