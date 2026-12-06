"""Coherence / realism judge (task 3, round 2).

Why: the label verifier (qs/verifier.py) checks the TOPIC only, so incoherent messages passed ("my card was declined"
+ "the store confirmed the transaction went through"; "thank you for helping my neighbor"). The judge sees only the
message and answers whether a real customer would plausibly send it. It is told that different requests with different
statuses and timings are normal, so it does not filter out the phenomenon under study.
Same model/endpoint as the verifier (Llama 3.3 70B, DeepInfra fp8, temperature 0); prompt: prompts/judge_v1.txt.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from scripts.qs.openrouter import chat
from scripts.qs.verifier import VERIFIER_MODEL, VERIFIER_PRICE, VERIFIER_PROVIDER

ROOT = Path(__file__).resolve().parents[2]
PROMPT_ID = "judge_v1"
FMT = {"type": "json_schema", "json_schema": {"name": "quotedscope_judge", "strict": True, "schema": {
    "type": "object", "additionalProperties": False, "required": ["problems", "realistic"],
    "properties": {"problems": {"type": "string"}, "realistic": {"type": "boolean"}}}}}


def _load() -> tuple[str, str]:
    raw = (ROOT / "prompts" / "judge_v1.txt").read_text(encoding="utf-8")
    sec = re.split(r"^={5,}\s*$", raw, flags=re.M)
    clean = lambda b: "\n".join(l.rstrip() for l in b.splitlines() if not l.lstrip().startswith("#")).strip()  # noqa: E731
    return clean(sec[0].split("SYSTEM:", 1)[1]), clean(sec[1].split("USER:", 1)[1])


class Judge:
    def __init__(self):
        self.system, self.user = _load()

    def __call__(self, message: str, *, record_id: str, attempt: int, purpose: str) -> dict:
        res = chat([{"role": "system", "content": self.system},
                    {"role": "user", "content": self.user.replace("{message}", message)}],
                   record_id=f"judge:{record_id}", attempt=attempt, purpose=f"judge_{purpose}", response_format=FMT,
                   model=VERIFIER_MODEL, provider=VERIFIER_PROVIDER, price=VERIFIER_PRICE,
                   temperature=0.0, top_p=1.0, max_tokens=200)
        try:
            obj = json.loads(res.content or "")
            ok, realistic, problems = True, bool(obj["realistic"]), str(obj["problems"])
        except (json.JSONDecodeError, KeyError, TypeError):
            ok, realistic, problems = False, False, f"unparseable judge output: {res.error or res.content!r}"[:300]
        return {"ok": ok, "realistic": realistic, "problems": problems, "cost_usd": res.cost_usd,
                "provider": res.provider, "prompt_id": PROMPT_ID, "model": VERIFIER_MODEL}
