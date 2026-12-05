"""QuotedScope task 3 — OpenRouter smoke test (plan §3.3, checks 1–4).

(1) endpoint metadata: reports/task3/openrouter_endpoints_2026-12-05.json (saved before this run)
(2) 20 requests with different seeds: provider pin holds, response passes the JSON schema
(3) repeatability: the same request with the same seed 3 times -> identical-output rate
    (acceptance of `seed` is NOT taken as proof of determinism)
(4) tokens and cost per call -> cost forecast for the whole project
(+) one request with provider.data_collection = "deny" to see whether the pinned endpoint serves it

Run:  .venv/Scripts/python scripts/task3_smoke_test.py      (costs well under $0.01)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs.openrouter import chat, ledger_spent, PRICE_PER_TOKEN  # noqa: E402

SCHEMA = {
    "type": "json_schema",
    "json_schema": {"name": "smoke_message", "strict": True, "schema": {
        "type": "object", "additionalProperties": False, "required": ["message", "intents"],
        "properties": {
            "message": {"type": "string"},
            "intents": {"type": "array", "maxItems": 3, "items": {
                "type": "object", "additionalProperties": False,
                "required": ["label", "state", "evidence_span"],
                "properties": {"label": {"type": "string", "enum": ["change_pin", "activate_my_card"]},
                               "state": {"type": "string", "enum": ["DONE", "DECLINED", "NOW", "LATER"]},
                               "evidence_span": {"type": "string"}}}}}}}}

MESSAGES = [
    {"role": "system", "content": "You write realistic messages from bank customers to a bank's support team. "
                                  "Return only valid JSON matching the schema."},
    {"role": "user", "content": "Write ONE chat message (30-60 words, polite) in which the customer says they "
                                "ALREADY activated their card (activate_my_card, state DONE) and wants to change "
                                "their PIN now (change_pin, state NOW). Return the message and both intents with "
                                "an evidence_span that is an exact substring of the message."},
]
EXPECTED = {("activate_my_card", "DONE"), ("change_pin", "NOW")}
# total generated messages at base sizes incl. the optional pilot (task 3 forecast basis, plan §3.4)
BASE_MESSAGES = 7050


def check(res) -> dict:
    out = {"api_ok": res.ok, "not_truncated": res.finish_reason != "length",
           "provider_pinned": "coreweave" in (res.provider or "").lower(),
           "json_schema": False, "spec_match": False, "spans_verbatim": False}
    try:
        d = json.loads(res.content or "")
        out["json_schema"] = isinstance(d.get("message"), str) and isinstance(d.get("intents"), list)
        pairs = {(i["label"], i["state"]) for i in d["intents"]}
        out["spec_match"] = pairs == EXPECTED and len(d["intents"]) == 2
        out["spans_verbatim"] = all(i["evidence_span"] and i["evidence_span"] in d["message"] for i in d["intents"])
    except Exception:
        pass
    return out


def main() -> None:
    spent0 = ledger_spent()
    rows = []
    for n in range(1, 21):
        r = chat(MESSAGES, record_id=f"smoke-{n:02d}", attempt=1, purpose="task3_smoke", response_format=SCHEMA)
        rows.append({"id": f"smoke-{n:02d}", "seed": r.seed, "provider": r.provider, "finish": r.finish_reason,
                     "in": r.input_tokens, "out": r.output_tokens, "cost": r.cost_usd, "error": r.error,
                     "checks": check(r), "content": r.content})
    rep = []
    for n in range(3):
        r = chat(MESSAGES, record_id="smoke-repeat", attempt=1, purpose="task3_smoke_repeat",
                 response_format=SCHEMA, seed=123456789)
        rep.append(r.content)
    deny = chat(MESSAGES, record_id="smoke-deny", attempt=1, purpose="task3_smoke_data_collection_deny",
                response_format=SCHEMA, extra_provider={"data_collection": "deny"})

    n_ok = {k: sum(r["checks"][k] for r in rows) for k in rows[0]["checks"]}
    costs = [r["cost"] for r in rows if r["cost"]]
    mean_cost = sum(costs) / len(costs) if costs else float("nan")
    mean_in = sum(r["in"] for r in rows) / len(rows)
    mean_out = sum(r["out"] for r in rows) / len(rows)
    identical = len(set(rep)) == 1
    # forecast: the real prompt is longer than this smoke prompt; scale input tokens to ~900
    per_call_real = 900 * PRICE_PER_TOKEN["prompt"] + 300 * PRICE_PER_TOKEN["completion"]
    forecast = {acc: round(BASE_MESSAGES / acc * per_call_real, 2) for acc in (0.9, 0.7, 0.5, 0.3)}

    result = {"calls": len(rows) + 4, "checks_passed_of_20": n_ok, "providers": sorted({r["provider"] or "None" for r in rows}),
              "mean_input_tokens": mean_in, "mean_output_tokens": mean_out, "mean_cost_usd": mean_cost,
              "repeatability_same_seed_identical": identical, "repeat_distinct_outputs": len(set(rep)),
              "data_collection_deny": {"ok": deny.ok, "provider": deny.provider, "error": deny.error},
              "smoke_spend_usd": round(ledger_spent() - spent0, 6),
              "forecast_usd_by_acceptance_rate": forecast}
    out = ROOT / "reports" / "task3"
    out.mkdir(parents=True, exist_ok=True)
    (out / "smoke_test_raw.json").write_text(json.dumps({"summary": result, "calls": rows, "repeat_outputs": rep},
                                                        indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    sys.exit(main())
