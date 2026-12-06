"""Production generation with prompt v2 (task 3 -> datasets). Frozen implementation: scripts/qs/gen_v2.py checks,
prompts/generate_v2.txt, the generator selected by the eligibility pilot (reports/task3/pilot/ELIGIBILITY.md).

Stages (repo root):
  python scripts/generate_v2.py plan    --generator G               # freeze specs for every pool (no API) + cost projection
  python scripts/generate_v2.py run     --generator G --pool P [--max-usd X] [--workers 4] [--limit N]   # PAID, resumable
  python scripts/generate_v2.py status                              # progress, failures, spend per pool
  python scripts/generate_v2.py regenerate --generator G --pool P --ids FILE   # regenerate audit-failed groups (PAID)

Pools (plan §3.1 / §4.1, base sizes; sizes are NOT changed here):
  dev_tune    60 standard (dev-tuning sources)                     -> single blind review
  dev_eval    100 standard + 25 CF pairs + 20 probes (dev-eval sources) -> double blind review + pair/probe validation
  pilot_main  1,000 standard (train sources)                       -> interim Model A / Model B; audit 60 messages
  arms        1,500 matched groups k>=1: base + S (REWORD) + CF (CONTRAST) (train sources) -> audits 60 groups per arm
  modelA_zero 300 zero-intent (150 generic + 150 banking hard negatives, train sources) -> audit 30
  The generated TEST pool is a separate step after the experiment lock (official-test sources, held-out styles,
  reserved-cue examples via the controlled-cue mechanism in gen_v2); it is not run by this script.

Guarantees:
- Specs are frozen per pool before any call (`specs.json`, SHA-256 in `manifest.json`); a run refuses to start if the
  prompt or specs changed.
- Every attempt is appended to `attempts.jsonl` immediately; every accepted record to `records.jsonl`. A crashed or
  stopped run resumes where it stopped (`run` again); finished groups are skipped.
- Up to 3 attempts per message (deterministic checks only; the verifier is not a filter). A matched group whose base
  or edit fails is regenerated ONCE as a whole with a new base (`-r1` ids, `replaces` recorded); a group failing again
  is recorded in `failed.jsonl` (never silently dropped). No partial groups enter records.
- Budget: --max-usd is enforced before every call with an estimated worst case (prompt chars / 3 tokens x price +
  max_tokens x completion price; an estimate, not a guaranteed bound) on top of this run's spend; the global $10 cap
  (scripts/qs/openrouter.py, cumulative ledger) applies as well; the OpenRouter key limit is the hard backstop.
- Duplicates are checked per generator across ALL v2 pools; members of the same matched group are exempt from each
  other (and a probe from its original).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs import generation as g1  # noqa: E402
from scripts.qs import gen_v2 as g2  # noqa: E402
from scripts.qs.openrouter import BudgetError, chat, ledger_spent  # noqa: E402
import scripts.pilot_eligibility as pe  # noqa: E402

BASE = ROOT / "data" / "generated" / "v2"
GENERATORS, DECODING, MAX_ATTEMPTS = pe.GENERATORS, pe.DECODING, 3
SEEDS = {"dev_tune": 5101, "dev_eval": 5102, "pilot_main": 5103, "arms": 5104, "modelA_zero": 5105}
SOURCE_POOL = {"dev_tune": "dev_tune", "dev_eval": "dev_eval", "pilot_main": "pilot_main", "arms": "pilot_main",
               "modelA_zero": "pilot_main"}           # generation.load_sources key -> manifest pool (pilot_main = train)
SIZES = {"dev_tune": {"standard": 60}, "dev_eval": {"standard": 100, "pairs": 25, "probes": 20},
         "pilot_main": {"standard": 1000}, "arms": {"groups": 1500}, "modelA_zero": {"zero": 300}}
CONTROLLED_CUE_SHARE = 0.25         # share of k>=1 specs carrying one controlled temporal cue (plan: shared temporal cues)
CONTROLLED_STATES = ["NOW", "DONE", "LATER"]
LOCK = threading.Lock()


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha_obj(o) -> str:
    return hashlib.sha256(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def load_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()] if p.exists() else []


# ---------------------------------------------------------------- specs
def _intent_extras(spec_id: str, x: dict, S, by_label, rng) -> dict:
    refs = [{"source_id": x["source_id"], "source_text": x["source_text"]}]
    others = [s for s in by_label[x["label"]] if s["source_id"] != x["source_id"]]
    if others:                       # a label with a single source in this pool keeps one reference (logged in specs)
        m = min(S.source_use[s["source_id"]] for s in others)
        cands = [s for s in others if S.source_use[s["source_id"]] == m]
        s2 = cands[int(rng.integers(len(cands)))]
        S.source_use[s2["source_id"]] += 1
        refs.append(dict(s2))
    return {"label": x["label"], "state": x["state"], "refs": refs,
            "now_implicit": x["state"] == "NOW" and g1._unit(f"{spec_id}:{x['label']}:now") < g2.P_NOW_IMPLICIT,
            "paraphrase": g1._unit(f"{spec_id}:{x['label']}:para") < g2.P_PARAPHRASE, "controlled_cue": None}


def _assign_controlled_cues(specs: list[dict], rng) -> None:
    """Controlled temporal-cue coverage (plan §3.3: temporal cues shared across states): a fixed share of k>=1 specs
    gets one non-reserved temporal cue on one intent, cycling cues and states so each cue occurs with >= 2 states."""
    cues = [c for c in g1.load_cues()["pools"]["temporal_shared"] if c not in g1.load_cues()["reserved"]]
    cand = [s for s in specs if s["k"]]
    chosen = [cand[i] for i in sorted(rng.choice(len(cand), int(round(CONTROLLED_CUE_SHARE * len(cand))), replace=False))]
    use: Counter = Counter()
    for j, s in enumerate(chosen):
        cue = cues[j % len(cues)]
        want = CONTROLLED_STATES[(j // len(cues)) % len(CONTROLLED_STATES)]
        opts = [x for x in s["intents"] if x["state"] == want] or [x for x in s["intents"] if x["state"] in CONTROLLED_STATES]
        if opts:
            x = min(opts, key=lambda y: use[(cue, y["state"])])
            x["controlled_cue"] = cue
            use[(cue, x["state"])] += 1


def _spec(spec_id, k, intents, style, tone, zero_kind=None):
    return {"spec_id": spec_id, "k": k, "intents": intents, "style": style, "tone": tone, "zero_kind": zero_kind}


def _choose_target(spec: dict, trans: Counter, rng) -> dict:
    opts = [(x["label"], x["state"], new) for x in spec["intents"] for new in g2.STATES
            if g2.valid_transition(x["label"], x["state"], new)]
    m = min(trans[(o, n)] for _, o, n in opts)
    least = [o for o in opts if trans[(o[1], o[2])] == m]          # least-used transition first (balance)
    lab, old, new = least[int(rng.integers(len(least)))]
    trans[(old, new)] += 1
    return {"label": lab, "base_state": old, "contrast_new_state": new,
            "contrast_now_implicit": new == "NOW" and g2.contrast_now_flag(spec["spec_id"], lab)}


def build_pool_specs(pool: str) -> dict:
    names, compat = g1.load_label_types()
    by_label = g1.load_sources(SOURCE_POOL[pool])
    rng = np.random.default_rng(SEEDS[pool])
    S = g1.Sampler(by_label, compat, rng)
    sz = SIZES[pool]
    out = {"pool": pool, "seed": SEEDS[pool], "standard": [], "groups": [], "pairs": [], "probes": [], "zero": []}

    def standard_like(n, prefix, k_shares):
        counts = g1.largest_remainder(n, k_shares)
        ks = [int(k) for k in rng.permutation([k for k, c in counts.items() for _ in range(c)])]
        flags = g1.action_flags(sum(ks), rng)
        styles, tones = g1.balanced_cycle(n, g1.STYLES, rng), g1.balanced_cycle(n, g1.TONES, rng)
        res, pos, zi = [], 0, 0
        for i, k in enumerate(ks):
            sid = f"{pool}-{prefix}{i + 1:04d}"
            raw = S.intents_label_first(flags[pos:pos + k]) if k else []
            pos += k
            zk = None
            if k == 0:
                zk = ["generic", "hard_negative"][zi % 2]
                zi += 1
            res.append(_spec(sid, k, [_intent_extras(sid, x, S, by_label, rng) for x in raw], styles[i], tones[i], zk))
        return res

    if "standard" in sz:
        out["standard"] = standard_like(sz["standard"], "s", g1.K_SHARES)
    k1 = {k: g1.K_SHARES[k] for k in (1, 2, 3)}
    if "groups" in sz:                                                   # arms: base + S + CF on one target
        trans: Counter = Counter()
        out["groups"] = standard_like(sz["groups"], "g", k1)
        for s in out["groups"]:
            s["target"] = _choose_target(s, trans, rng)
    if "pairs" in sz:
        trans = Counter()
        out["pairs"] = standard_like(sz["pairs"], "c", k1)
        for s in out["pairs"]:
            s["target"] = _choose_target(s, trans, rng)
    if "zero" in sz:
        n = sz["zero"]
        styles, tones = g1.balanced_cycle(n, g1.STYLES, rng), g1.balanced_cycle(n, g1.TONES, rng)
        out["zero"] = [_spec(f"{pool}-z{i + 1:04d}", 0, [], styles[i], tones[i], ["generic", "hard_negative"][i % 2])
                       for i in range(n)]
    _assign_controlled_cues(out["standard"] + out["groups"] + out["pairs"], rng)
    if "probes" in sz:                                                   # originals chosen now, cues at run time
        orig = [s for s in out["standard"] if s["k"]]
        pick = [orig[i] for i in sorted(rng.choice(len(orig), sz["probes"], replace=False))]
        cues = g1.load_cues()
        for j, o in enumerate(pick):
            x = o["intents"][int(rng.integers(o["k"]))]
            opts = g1.probe_cue_options(x["state"], cues)
            r = int(g1._unit(f"{o['spec_id']}:probe") * len(opts))
            out["probes"].append({"spec_id": f"{pool}-p{j + 1:04d}", "original": o["spec_id"],
                                  "target": {"label": x["label"], "base_state": x["state"],
                                             "probe_cue_options": (opts[r:] + opts[:r])[:3]}})
    out["source_reuse"] = dict(Counter(v for v in S.source_use.values() if v > 1))
    return out


# ---------------------------------------------------------------- generation engine
class Run:
    def __init__(self, pool: str, gname: str, max_usd: float):
        self.pool, self.gname, self.gen = pool, gname, GENERATORS[gname]
        self.dir = BASE / pool
        self.prompts, self.cues = g2.load_prompts_v2(), g1.load_cues()
        names, _ = g1.load_label_types()
        self.nameset = set(names)
        self.fmt = {"type": "json_schema", "json_schema": {"name": "quotedscope_message", "strict": True,
                                                           "schema": g1.build_schema(names)}}
        self.max_usd, self.spent = max_usd, 0.0
        self.grams = {}
        for p in BASE.glob("*/records.jsonl"):                          # duplicates across ALL v2 pools
            for r in load_jsonl(p):
                if r["generator"] == gname:
                    self.grams[r["record_id"]] = g1.ngrams(r["message"])
        self.records = {r["record_id"]: r for r in load_jsonl(self.dir / "records.jsonl")}
        self.stop = None

    # -- low level
    def _append(self, name: str, row: dict) -> None:
        with LOCK, open(self.dir / name, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def _check_budget(self, messages) -> None:
        worst = (sum(len(m["content"]) for m in messages) / 3 * self.gen["price"]["prompt"]
                 + DECODING["max_tokens"] * self.gen["price"]["completion"])
        with LOCK:
            if self.spent + worst > self.max_usd:
                raise BudgetError(f"run ceiling: spent ${self.spent:.4f} + worst ${worst:.4f} > ${self.max_usd:.2f}")

    def unit(self, rid: str, mode: str, messages: list[dict], ctx: dict):
        for attempt in range(1, MAX_ATTEMPTS + 1):
            self._check_budget(messages)
            res = chat(messages, record_id=rid, attempt=attempt, purpose=f"v2_{self.pool}_{self.gname}",
                       response_format=self.fmt, model=self.gen["model"], provider=self.gen["provider"],
                       price=self.gen["price"], **DECODING)
            with LOCK:
                self.spent += res.cost_usd
                grams = dict(self.grams)
            obj = g2.parse_output(res.content, self.nameset) if res.ok else None
            checks = g2.run_checks_v2(res, obj, {**ctx, "provider_substr": self.gen["provider_substr"], "grams": grams})
            reason = g2.first_failure(checks)
            self._append("attempts.jsonl", {
                "record_id": rid, "pool": self.pool, "generator": self.gname, "mode": mode, "attempt": attempt,
                "seed": res.seed, "model": self.gen["model"], "provider": res.provider,
                "generation_id": res.generation_id, "prompt_id": g2.PROMPT_ID, "messages": messages,
                "content": res.content, "finish_reason": res.finish_reason, "input_tokens": res.input_tokens,
                "output_tokens": res.output_tokens, "cost_usd": res.cost_usd, "checks": checks,
                "decision": "reject" if reason else "accept", "rejection_reason": reason, "error": res.error,
                "timestamp": now()})
            if not reason:
                with LOCK:
                    self.grams[rid] = g1.ngrams(obj["message"])
                return obj, attempt
        return None, MAX_ATTEMPTS

    def _expected(self, intents):
        return [{"label": x["label"], "state": x["state"], "now_implicit": bool(x.get("now_implicit")),
                 "paraphrase": bool(x.get("paraphrase")), "controlled_cue": x.get("controlled_cue")} for x in intents]

    def _record(self, rid, spec, mode, role, obj, attempts, expected, group_id=None, **extra):
        return {"record_id": rid, "pool": self.pool, "generator": self.gname, "spec_id": spec["spec_id"],
                "group_id": group_id, "mode": mode, "role": role, "message": obj["message"], "intents": obj["intents"],
                "expected": expected, "source_ids": [r["source_id"] for x in spec.get("intents", []) for r in x["refs"]],
                "attempts": attempts, "model": self.gen["model"], "provider": self.gen["provider_substr"],
                "prompt_sha256": g2.prompt_sha256(), **extra}

    def base(self, spec, rid, group_prefix):
        lo, hi = g1.LENGTH_BY_K[spec["k"]]
        a = {**spec, "id": spec["spec_id"]}
        mode = "GENERATE" if spec["k"] else ("GENERATE_ZERO_GENERIC" if spec["zero_kind"] == "generic" else "GENERATE_ZERO_HARD")
        allow = next((x.get("controlled_cue") for x in spec["intents"] if x.get("controlled_cue") in self.cues["reserved"]), None)
        ctx = {"mode": mode, "expected": self._expected(spec["intents"]), "min_words": lo, "max_words": hi,
               "reserved": self.cues["reserved"], "allow_reserved": allow, "zero_kind": spec["zero_kind"],
               "exempt": set(), "group_prefix": group_prefix}
        obj, n = self.unit(rid, mode, g2.render_base(a, self.prompts, self.cues), ctx)
        return (obj, n, mode, ctx["expected"]) if obj else (None, n, mode, None)

    def edit(self, spec, mode, base_rec, rid, group_prefix, cue=None, exempt=()):
        lo, hi = g1.LENGTH_BY_K[spec["k"]]
        t = spec["target"]
        flags = {x["label"]: x for x in spec["intents"]}
        base_int = [{**y, "now_implicit": flags[y["label"]].get("now_implicit", False)} for y in base_rec["intents"]]
        exp = g2.propagate_flags(base_int, mode, t, spec["spec_id"])
        ctx = {"mode": mode, "expected": exp, "min_words": lo, "max_words": hi, "reserved": self.cues["reserved"],
               "allow_reserved": None, "exempt": set(exempt), "group_prefix": group_prefix,
               "original": base_rec["message"], "original_intents": base_rec["intents"], "target_label": t["label"],
               "probe_cue": cue}
        a = {**spec, "id": spec["spec_id"], "target": {**t, "probe_cue_used": cue}}
        msgs = g2.render_edit(mode, a, base_rec["message"], base_rec["intents"], self.prompts, self.cues)
        obj, n = self.unit(rid, mode, msgs, ctx)
        return (obj, n, exp) if obj else (None, n, None)

    # -- items (each item is all-or-nothing; one whole-group regeneration)
    def item(self, kind: str, spec: dict) -> str:
        for rnd in ("", "-r1"):
            sid = spec["spec_id"] + rnd
            if kind in ("standard", "zero"):
                rid = sid
                obj, n, mode, exp = self.base(spec, rid, group_prefix=None)
                if obj:
                    rec = self._record(rid, spec, mode, "zero" if spec["k"] == 0 else "standard", obj, n, exp,
                                       replaces=spec["spec_id"] if rnd else None)
                    self._commit([rec])
                    return "ok"
            else:                                                        # arms group or dev pair
                gid, pre = sid, sid + "-"
                obj, n, mode, exp = self.base(spec, pre + "base", group_prefix=pre)
                if not obj:
                    continue
                recs = [self._record(pre + "base", spec, mode, "base", obj, n, exp, group_id=gid,
                                     replaces=spec["spec_id"] if rnd else None)]
                ok = True
                for emode, role in ([("REWORD_EDIT", "S"), ("CONTRAST_EDIT", "CF")] if kind == "groups"
                                    else [("CONTRAST_EDIT", "CF")]):
                    eo, en, eexp = self.edit(spec, emode, recs[0], f"{pre}{role}", pre)
                    if not eo:
                        ok = False
                        break
                    t = spec["target"]
                    recs.append(self._record(f"{pre}{role}", spec, emode, role, eo, en, eexp, group_id=gid,
                                             target_label=t["label"], old_state=t["base_state"],
                                             new_state=t["contrast_new_state"] if role == "CF" else t["base_state"]))
                if ok:
                    self._commit(recs)
                    return "ok"
            if rnd == "-r1":
                break
        self._append("failed.jsonl", {"spec_id": spec["spec_id"], "kind": kind, "timestamp": now()})
        return "failed"

    def probe(self, spec: dict, originals: dict) -> str:
        o = originals.get(spec["original"])
        if o is None:
            self._append("failed.jsonl", {"spec_id": spec["spec_id"], "kind": "probes", "reason": "original missing"})
            return "failed"
        cue = next((c for c in spec["target"]["probe_cue_options"] if not g2.cue_in(o["message"], c)), None)
        if cue is None:
            self._append("failed.jsonl", {"spec_id": spec["spec_id"], "kind": "probes", "reason": "all cues present"})
            return "failed"
        ospec = {"spec_id": spec["spec_id"], "k": len(o["intents"]), "intents": [
            {**e, "refs": []} for e in o["expected"]], "target": {**spec["target"], "contrast_new_state": None}}
        eo, en, eexp = self.edit(ospec, "PROBE_EDIT", o, spec["spec_id"], spec["spec_id"] + "-", cue=cue,
                                 exempt={o["record_id"]})
        if not eo:
            self._append("failed.jsonl", {"spec_id": spec["spec_id"], "kind": "probes", "reason": "3 attempts failed"})
            return "failed"
        rec = self._record(spec["spec_id"], ospec, "PROBE_EDIT", "probe", eo, en, eexp, group_id=spec["spec_id"],
                           target_label=spec["target"]["label"], probe_cue=cue, original=o["record_id"])
        rec["source_ids"] = o["source_ids"]
        self._commit([rec])
        return "ok"

    def _commit(self, recs: list[dict]) -> None:
        with LOCK:
            with open(self.dir / "records.jsonl", "a", encoding="utf-8", newline="\n") as f:
                for r in recs:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
                    self.records[r["record_id"]] = r


def done_specs(records: dict, failed: list[dict]) -> set[str]:
    """Spec ids already finished: generated (incl. '-r1' replacements and '-a' audit regenerations) or failed."""
    out = {f["spec_id"] for f in failed}
    for r in records.values():
        sid = r["spec_id"]
        out |= {sid, sid.removesuffix("-a"), sid.removesuffix("-r1")}
    return out


# ---------------------------------------------------------------- commands
def cmd_plan(args) -> None:
    BASE.mkdir(parents=True, exist_ok=True)
    proj = {}
    for pool in SIZES:
        d = BASE / pool
        d.mkdir(parents=True, exist_ok=True)
        if (d / "specs.json").exists():
            print(f"{pool}: specs already frozen ({(d / 'manifest.json').name})")
            continue
        specs = build_pool_specs(pool)
        (d / "specs.json").write_text(json.dumps(specs, ensure_ascii=False) + "\n", encoding="utf-8")
        units = (len(specs["standard"]) + len(specs["zero"]) + 3 * len(specs["groups"]) + 2 * len(specs["pairs"])
                 + len(specs["probes"]))
        man = {"pool": pool, "frozen_utc": now(), "specs_sha256": sha_obj(specs), "prompt_sha256": g2.prompt_sha256(),
               "prompt_id": g2.PROMPT_ID, "seed": SEEDS[pool], "units": units, "sizes": SIZES[pool],
               "controlled_cue_share": CONTROLLED_CUE_SHARE, "source_reuse_counts": specs["source_reuse"]}
        (d / "manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
        proj[pool] = units
        print(f"{pool}: {units} units frozen")
    # cost projection from the pilot (measured cost per produced message incl. rejected attempts and recovery)
    pilot = BASE.parent / "pilot"
    if (pilot / "attempts.jsonl").exists():
        A = load_jsonl(pilot / "attempts.jsonl") + load_jsonl(pilot / "attempts_recovery.jsonl")
        for g in GENERATORS:
            c = sum(a["cost_usd"] for a in A if a["generator"] == g)
            per = c / 26
            tot = sum(json.loads((BASE / p / "manifest.json").read_text())["units"] for p in SIZES)
            print(f"projection {g}: ${per:.5f} per produced message x {tot} units = ${per * tot:.2f} "
                  f"(+ whole-group regeneration; pilot-based estimate, not a bound)")
    print(f"project spend so far: ${ledger_spent():.3f} of the $10 cap")


def cmd_run(args) -> None:
    d = BASE / args.pool
    specs = json.loads((d / "specs.json").read_text(encoding="utf-8"))
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    assert man["specs_sha256"] == sha_obj(specs), "specs changed since freezing"
    assert man["prompt_sha256"] == g2.prompt_sha256(), "prompt changed since freezing"
    man.setdefault("runs", []).append({"generator": args.generator, "started_utc": now(), "max_usd": args.max_usd,
                                       "workers": args.workers})
    (d / "manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    R = Run(args.pool, args.generator, args.max_usd)
    if any(r["generator"] != args.generator for r in R.records.values()):
        sys.exit("this pool already has records from another generator; generators are never mixed in a pool")
    failed = load_jsonl(d / "failed.jsonl")
    skip = done_specs(R.records, failed)
    todo = [(k, s) for k in ("standard", "zero", "groups", "pairs") for s in specs[k] if s["spec_id"] not in skip]
    if args.limit:
        todo = todo[:args.limit]
    print(f"{args.pool}: {len(todo)} items to generate ({len(skip)} done/failed), workers={args.workers}")
    res = Counter()
    try:
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = {ex.submit(R.item, k, s): s["spec_id"] for k, s in todo}
            for i, f in enumerate(as_completed(futs), 1):
                try:
                    res[f.result()] += 1
                except BudgetError:
                    ex.shutdown(wait=True, cancel_futures=True)    # stop queued items; running ones finish/fail
                    raise
                if i % 25 == 0 or i == len(futs):
                    print(f"  {i}/{len(futs)} ok={res['ok']} failed={res['failed']} run ${R.spent:.4f} "
                          f"ledger ${ledger_spent():.3f}", flush=True)
        if specs.get("probes") and not args.limit:                        # after the originals exist
            originals = {r["spec_id"]: r for r in R.records.values() if r["role"] == "standard"}
            for s in specs["probes"]:
                if s["spec_id"] not in skip:
                    res[R.probe(s, originals)] += 1
    except BudgetError as e:
        print("STOPPED (budget):", e)
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    man["runs"][-1].update({"finished_utc": now(), "spent_usd": round(R.spent, 5), "results": dict(res)})
    (d / "manifest.json").write_text(json.dumps(man, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({"results": dict(res), "run_spent": round(R.spent, 5), "ledger": round(ledger_spent(), 4)}))


def cmd_status(args) -> None:
    for pool in SIZES:
        d = BASE / pool
        if not (d / "manifest.json").exists():
            print(f"{pool}: not planned")
            continue
        man = json.loads((d / "manifest.json").read_text())
        recs, failed = load_jsonl(d / "records.jsonl"), load_jsonl(d / "failed.jsonl")
        cost = sum(a["cost_usd"] for a in load_jsonl(d / "attempts.jsonl"))
        print(f"{pool}: {len(recs)} records / {man['units']} units, {len(failed)} failed items, spent ${cost:.4f}, "
              f"roles {dict(Counter(r['role'] for r in recs))}")
    print(f"ledger total ${ledger_spent():.3f}")


def cmd_regenerate(args) -> None:
    """Regenerate audit-failed matched groups (plan §3.4: fix the failing style, regenerate its groups, re-audit)."""
    d = BASE / args.pool
    ids = set(json.loads(Path(args.ids).read_text(encoding="utf-8")))
    specs = json.loads((d / "specs.json").read_text(encoding="utf-8"))
    R = Run(args.pool, args.generator, args.max_usd)
    kind = "groups" if args.pool == "arms" else "standard"
    by_id = {s["spec_id"]: s for s in specs[kind]}
    with LOCK:                                   # retire the invalid records (kept in retired.jsonl, never deleted)
        keep = [r for r in load_jsonl(d / "records.jsonl") if (r["group_id"] or r["spec_id"]).removesuffix("-r1") not in ids]
        gone = [r for r in load_jsonl(d / "records.jsonl") if r not in keep]
        with open(d / "retired.jsonl", "a", encoding="utf-8", newline="\n") as f:
            for r in gone:
                f.write(json.dumps({**r, "retired_utc": now(), "reason": f"audit invalid ({args.ids})"}) + "\n")
        with open(d / "records.jsonl", "w", encoding="utf-8", newline="\n") as f:
            for r in keep:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    R.records = {r["record_id"]: r for r in keep}
    out = Counter()
    for sid in sorted(ids):
        spec = {**by_id[sid], "spec_id": sid + "-a"}                   # new ids, same assignment
        out[R.item(kind, spec)] += 1
    print(json.dumps(dict(out)))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan"); p.add_argument("--generator", choices=GENERATORS, required=False)
    p = sub.add_parser("run"); p.add_argument("--generator", choices=GENERATORS, required=True)
    p.add_argument("--pool", choices=SIZES, required=True); p.add_argument("--max-usd", type=float, default=2.0)
    p.add_argument("--workers", type=int, default=4); p.add_argument("--limit", type=int, default=0)
    sub.add_parser("status")
    p = sub.add_parser("regenerate"); p.add_argument("--generator", choices=GENERATORS, required=True)
    p.add_argument("--pool", choices=SIZES, required=True); p.add_argument("--ids", required=True)
    p.add_argument("--max-usd", type=float, default=0.5)
    a = ap.parse_args()
    {"plan": cmd_plan, "run": cmd_run, "status": cmd_status, "regenerate": cmd_regenerate}[a.cmd](a)
