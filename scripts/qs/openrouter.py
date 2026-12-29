"""OpenRouter client for QuotedScope generation.

Guarantees enforced here, for every request:
- the provider/model come from the caller: the current pipeline (scripts/qs/pipeline.py, WRITER and READER)
  passes GPT-5.4 Mini on openai/flex and Gemini 3 Flash on google-vertex, no fallbacks, parameters required;
  the defaults below (Llama 3.1 8B on a pinned bf16 provider) are only used by the earlier task-3 pilot scripts;
- a reproducible 31-bit seed per (record_id, attempt), logged;
- a pre-request budget check against the $15 cap using the cumulative cost in the
  API ledger (retries and rejected attempts included); stop at 95% ($14.25) for review;
- every call (success or failure) is appended to the ledger with tokens, cost,
  provider actually used, generation id and finish reason.

The API key comes from the OPENROUTER_API_KEY environment variable, else from the git-ignored `.env`
(copy `.env.example`).
"""
from __future__ import annotations

import hashlib
import threading
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / "data" / "api_ledger.jsonl"
ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"
MODEL = "meta-llama/llama-3.1-8b-instruct"
PROVIDER = {
    "order": ["coreweave/bf16"],
    "only": ["coreweave"],
    "quantizations": ["bf16"],
    "allow_fallbacks": False,
    "require_parameters": True,
    "data_collection": "deny",  # served by coreweave/bf16 (task 3 smoke test, 2026-12-05)
}
PRICE_PER_TOKEN = {"prompt": 0.22e-6, "completion": 0.22e-6}  # coreweave/bf16, checked 2026-12-05
PAID_API_FLAG = "QS_ALLOW_PAID_API"
BUDGET_CAP_USD = 15.0         # raised from $10 by Shai on 2026-12-24
REVIEW_AT_FRACTION = 0.95     # stop at $14.25
DEFAULTS = {"temperature": 0.8, "top_p": 0.95, "max_tokens": 400}


class BudgetError(RuntimeError):
    pass


def api_key() -> str:
    """OPENROUTER_API_KEY from the process environment, else from the git-ignored .env (see .env.example)."""
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if key:
        return key
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            if line.startswith("OPENROUTER_API_KEY="):
                key = line.split("=", 1)[1].strip()
                if key:
                    return key
    raise RuntimeError("OPENROUTER_API_KEY not set: copy .env.example to .env and add your own key, "
                       "or set the environment variable.")


def seed_for(record_id: str, attempt: int) -> int:
    """First 4 bytes of SHA-256("record_id:attempt"), big-endian, masked to 31 bits."""
    digest = hashlib.sha256(f"{record_id}:{attempt}".encode("utf-8")).digest()
    return int.from_bytes(digest[:4], "big") & 0x7FFFFFFF


_LEDGER_LOCK = threading.Lock()
_SPENT_CACHE: list[float] = []      # [total] once read; then updated in memory on every append (thread-safe)


def _ledger_spent_from_disk() -> float:
    if not LEDGER.exists():
        return 0.0
    total = 0.0
    for line in LEDGER.read_text(encoding="utf-8").splitlines():
        if line.strip():
            total += float(json.loads(line).get("cost_usd") or 0.0)
    return total


def ledger_spent() -> float:
    """Cumulative logged cost: read from disk once per process, then kept in memory (the ledger is append-only)."""
    with _LEDGER_LOCK:
        if not _SPENT_CACHE:
            _SPENT_CACHE.append(_ledger_spent_from_disk())
        return _SPENT_CACHE[0]


def _append_ledger(entry: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with _LEDGER_LOCK:                  # one writer at a time (generation runs use worker threads)
        with open(LEDGER, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        if _SPENT_CACHE:
            _SPENT_CACHE[0] += float(entry.get("cost_usd") or 0.0)


@dataclass
class Result:
    ok: bool
    content: str | None
    finish_reason: str | None
    provider: str | None
    generation_id: str | None
    input_tokens: int
    output_tokens: int
    cost_usd: float
    seed: int
    error: str | None = None
    raw: dict = field(default_factory=dict)


def chat(messages: list[dict], *, record_id: str, attempt: int, purpose: str,
         response_format: dict | None = None, seed: int | None = None,
         extra_provider: dict | None = None, model: str | None = None, provider: dict | None = None,
         price: dict | None = None, retry_transient: bool = True, **params) -> Result:
    """One chat completion with all project guarantees. `seed` overrides seed_for() (repeatability tests only).
    `model` / `provider` / `price` replace the generator defaults (used by the label-support verifier, qs/verifier.py);
    the budget cap and the ledger are shared."""
    if os.environ.get(PAID_API_FLAG) != "1":     # opt-in: cached pipeline replays never reach this function
        raise BudgetError(f"paid API calls are disabled; set {PAID_API_FLAG}=1 to allow them")
    s = seed_for(record_id, attempt) if seed is None else seed
    model = model or MODEL
    price = price or PRICE_PER_TOKEN
    decoding = {key: value for key, value in {**DEFAULTS, **params}.items() if value is not None}
    body = {"model": model, "messages": messages, "seed": s, **decoding,
            "provider": provider or {**PROVIDER, **(extra_provider or {})}, "usage": {"include": True}}
    if response_format is not None:
        body["response_format"] = response_format

    # pre-request budget check (prompt length estimated as chars/3, a generous upper bound)
    est_prompt = sum(len(m["content"]) for m in messages) / 3
    max_next = est_prompt * price["prompt"] + body["max_tokens"] * price["completion"]
    spent = ledger_spent()
    if spent + max_next > BUDGET_CAP_USD:
        raise BudgetError(f"budget cap ${BUDGET_CAP_USD} would be exceeded (spent ${spent:.4f})")
    if spent >= REVIEW_AT_FRACTION * BUDGET_CAP_USD:
        raise BudgetError(f"spent ${spent:.4f} >= {REVIEW_AT_FRACTION:.0%} of the cap: stop and review")

    req = urllib.request.Request(ENDPOINT, data=json.dumps(body).encode("utf-8"), method="POST",
                                 headers={"Authorization": f"Bearer {api_key()}",
                                          "Content-Type": "application/json",
                                          "X-Title": "QuotedScope course project"})
    raw, err = {}, None
    for backoff in ((0, 2, 5, 15) if retry_transient else (0,)):  # temporary errors: retry the SAME endpoint
        if backoff:
            time.sleep(backoff)
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = json.loads(r.read().decode("utf-8"))
            err = raw.get("error", {}).get("message") if isinstance(raw.get("error"), dict) else None
            break
        except urllib.error.HTTPError as e:
            err = f"HTTP {e.code}: {e.read().decode('utf-8', 'replace')[:300]}"
            if e.code not in (408, 429, 500, 502, 503, 504):
                break
        except (urllib.error.URLError, TimeoutError) as e:
            err = f"network: {e}"

    choice = (raw.get("choices") or [{}])[0]
    usage = raw.get("usage") or {}
    res = Result(
        ok=err is None and bool(choice),
        content=(choice.get("message") or {}).get("content"),
        finish_reason=choice.get("finish_reason"),
        provider=raw.get("provider"),
        generation_id=raw.get("id"),
        input_tokens=int(usage.get("prompt_tokens") or 0),
        output_tokens=int(usage.get("completion_tokens") or 0),
        cost_usd=float(usage.get("cost") or 0.0),
        seed=s, error=err, raw=raw,
    )
    _append_ledger({
        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "purpose": purpose, "record_id": record_id, "attempt": attempt, "seed_sent": s,
        "model": model, "provider_requested": body["provider"], "provider_used": res.provider,
        "generation_id": res.generation_id, "finish_reason": res.finish_reason,
        "input_tokens": res.input_tokens, "output_tokens": res.output_tokens,
        "cost_usd": res.cost_usd, "ok": res.ok, "error": res.error,
        "params": decoding,
    })
    return res
