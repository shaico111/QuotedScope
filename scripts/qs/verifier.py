"""Label-support verifier (task 3, after annotation round 1).

Problem: the generator labels its own text, so `spec_match` passes even when the text is about a different topic
(round 1: a SWIFT-transfer sentence labelled top_up_by_bank_transfer_charge). Fix: a stronger model, from a different
model size than the generator and NOT one of our baselines, annotates the message blind (message + 77 label names
only) and the message is accepted only if the verifier's multiset of LABELS equals the spec's.

States are deliberately NOT part of the filter: rejecting every message whose cue a strong model misreads would
remove the hard, implicit cases the project studies. The verifier's states are stored with the record and
disagreements are flagged for human review.

Model: meta-llama/llama-3.3-70b-instruct via OpenRouter, pinned to DeepInfra fp8 (strict JSON schema, seed, no data
collection). CoreWeave fp16 also serves it but at about 7x the price, which would use up the $10 cap across all pools.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from scripts.qs.openrouter import chat

ROOT = Path(__file__).resolve().parents[2]
PROMPT_ID = "verify_v1"
VERIFIER_MODEL = "meta-llama/llama-3.3-70b-instruct"
VERIFIER_PROVIDER = {"order": ["deepinfra"], "only": ["deepinfra"], "quantizations": ["fp8"],
                     "allow_fallbacks": False, "require_parameters": True, "data_collection": "deny"}
VERIFIER_PRICE = {"prompt": 0.10e-6, "completion": 0.32e-6}       # deepinfra/fp8, checked 2026-12-05
VERIFIER_PARAMS = {"temperature": 0.0, "top_p": 1.0, "max_tokens": 400}
STATES = ["DONE", "DECLINED", "NOW", "LATER"]


def load_prompt() -> tuple[str, str]:
    raw = (ROOT / "prompts" / "verify_v1.txt").read_text(encoding="utf-8")
    sections = re.split(r"^={5,}\s*$", raw, flags=re.M)

    def clean(block: str) -> str:
        return "\n".join(l.rstrip() for l in block.splitlines() if not l.lstrip().startswith("#")).strip()

    return clean(sections[0].split("SYSTEM:", 1)[1]), clean(sections[1].split("USER:", 1)[1])


def schema(names: list[str]) -> dict:
    item = {"type": "object", "additionalProperties": False, "required": ["label", "state", "evidence_span"],
            "properties": {"label": {"type": "string", "enum": names}, "state": {"type": "string", "enum": STATES},
                           "evidence_span": {"type": "string"}}}
    return {"type": "json_schema", "json_schema": {"name": "quotedscope_verify", "strict": True, "schema": {
        "type": "object", "additionalProperties": False, "required": ["intents"],
        "properties": {"intents": {"type": "array", "maxItems": 3, "items": item}}}}}


class Verifier:
    def __init__(self, names: list[str]):
        self.names, self.nameset = names, set(names)
        self.system, self.user = load_prompt()
        self.fmt = schema(names)

    def __call__(self, message: str, *, record_id: str, attempt: int, purpose: str) -> dict:
        """{'ok': bool (call + parse succeeded), 'intents': [...], 'cost_usd', 'provider', 'error'}"""
        user = self.user.replace("{label_list}", ", ".join(self.names)).replace("{message}", message)
        res = chat([{"role": "system", "content": self.system}, {"role": "user", "content": user}],
                   record_id=f"verify:{record_id}", attempt=attempt, purpose=f"verify_{purpose}",
                   response_format=self.fmt, model=VERIFIER_MODEL, provider=VERIFIER_PROVIDER,
                   price=VERIFIER_PRICE, **VERIFIER_PARAMS)
        intents = None
        if res.ok and res.content:
            try:
                obj = json.loads(res.content)
                intents = [x for x in obj["intents"] if x["label"] in self.nameset and x["state"] in STATES]
            except (json.JSONDecodeError, KeyError, TypeError):
                intents = None
        return {"ok": intents is not None, "intents": intents or [], "cost_usd": res.cost_usd,
                "provider": res.provider, "error": res.error, "prompt_id": PROMPT_ID, "model": VERIFIER_MODEL}


def load_families() -> dict[str, set[str]]:
    """label -> set of labels confusable with it (configs/label_families.yaml; the team decided on 2026-12-06 that
    a same-family match passes with a flag)."""
    import yaml
    fams = yaml.safe_load((ROOT / "configs" / "label_families.yaml").read_text(encoding="utf-8"))["families"]
    out: dict[str, set[str]] = {}
    for members in fams.values():
        for m in members:
            out.setdefault(m, set()).update(set(members) - {m})
    return out


FAMILIES = load_families()


def match_labels(expected_labels: list[str], verdict: dict) -> dict[str, str] | None:
    """One-to-one pairing spec label -> verifier label (same label first, else same family), covering ALL distinct
    verifier labels; None if impossible. Spec labels are distinct inside a message; the verifier sometimes lists one
    request twice (e.g. once per sentence), so its labels are compared as a set."""
    from itertools import permutations
    if not verdict["ok"]:
        return None
    ver = sorted({x["label"] for x in verdict["intents"]})
    exp = list(dict.fromkeys(expected_labels))
    if len(ver) != len(exp):
        return None
    best = None
    for perm in permutations(ver):
        if all(v == e or v in FAMILIES.get(e, ()) for e, v in zip(exp, perm)):
            pairing = dict(zip(exp, perm))
            exact = sum(e == v for e, v in pairing.items())
            if best is None or exact > best[0]:
                best = (exact, pairing)
    return best[1] if best else None


def label_supported(expected_labels: list[str], verdict: dict) -> bool:
    """Hard filter: every spec label pairs one-to-one with a verifier label, exactly or within a family."""
    return match_labels(expected_labels, verdict) is not None


def state_flags(expected: list[tuple[str, str]], verdict: dict) -> list[str]:
    """Human-review flags (never used to reject): family matches (gold label to confirm) and labels whose verifier
    state differs from the spec."""
    pairing = match_labels([l for l, _ in expected], verdict) or {}
    vs = {x["label"]: x["state"] for x in verdict["intents"]}
    flags = [f"family_match: spec {l} / verifier {v}" for l, v in pairing.items() if v != l]
    flags += [f"state: {l}: spec {s} / verifier {vs[pairing[l]]}"
              for l, s in expected if l in pairing and vs.get(pairing[l]) not in (None, s)]
    return flags
