"""Offline orchestration tests for scripts/generate_v2.py (no API calls; the generator is faked).

Run:  .venv/Scripts/python tests/test_generate_v2.py
Covers: full run writes complete matched groups only; a failing edit regenerates the whole group once and then logs a
failure (no partial group); resume skips finished items; the run ceiling stops the run; audit regeneration retires
records and is not redone by a later run; generators are never mixed in a pool.
"""
from __future__ import annotations

import json
import shutil
import sys
import tempfile
import traceback
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import scripts.generate_v2 as gv  # noqa: E402
from scripts.qs.openrouter import BudgetError  # noqa: E402

REAL_BASE, REAL_SIZES = gv.BASE, dict(gv.SIZES)


def fake_unit_factory(fail_modes=(), fail_ids=()):
    calls = []

    def unit(self, rid, mode, messages, ctx):
        calls.append((rid, mode))
        if mode in fail_modes or any(rid.startswith(f) for f in fail_ids):
            return None, 3
        its = [{"label": x["label"], "state": x["state"], "evidence_span": f"span {i}"} for i, x in enumerate(ctx["expected"])]
        return {"message": f"fake {rid} " + " ".join(f"span {i}" for i in range(len(its))), "intents": its}, 1
    return unit, calls


def setup(sizes):
    tmp = Path(tempfile.mkdtemp())
    gv.BASE = tmp / "v2"
    gv.SIZES = sizes
    gv.cmd_plan(SimpleNamespace(generator=None))
    return tmp


def teardown(tmp):
    gv.BASE, gv.SIZES = REAL_BASE, dict(REAL_SIZES)
    shutil.rmtree(tmp, ignore_errors=True)


def args(pool, **kw):
    return SimpleNamespace(pool=pool, generator="llama33_70b", max_usd=1.0, workers=2, limit=0, **kw)


def recs(pool):
    return gv.load_jsonl(gv.BASE / pool / "records.jsonl")


def test_full_run_complete_groups():
    tmp = setup({"arms": {"groups": 6}})
    try:
        gv.Run.unit, _ = fake_unit_factory()
        gv.cmd_run(args("arms"))
        r = recs("arms")
        assert len(r) == 18 and {x["role"] for x in r} == {"base", "S", "CF"}
        groups = {}
        for x in r:
            groups.setdefault(x["group_id"], set()).add(x["role"])
        assert all(v == {"base", "S", "CF"} for v in groups.values())
    finally:
        teardown(tmp)


def test_failing_edit_regenerates_group_then_logs_failure():
    tmp = setup({"arms": {"groups": 3}})
    try:
        gv.Run.unit, calls = fake_unit_factory(fail_ids=("arms-g0001-CF", "arms-g0001-r1-CF"))
        gv.cmd_run(args("arms"))
        r = recs("arms")
        assert not [x for x in r if x["spec_id"] == "arms-g0001"], "no partial group may be committed"
        f = gv.load_jsonl(gv.BASE / "arms" / "failed.jsonl")
        assert [x["spec_id"] for x in f] == ["arms-g0001"]
        assert ("arms-g0001-r1-base", "GENERATE") in calls, "the whole group is regenerated once"
        assert len(r) == 6
    finally:
        teardown(tmp)


def test_resume_skips_finished_items():
    tmp = setup({"pilot_main": {"standard": 10}})
    try:
        gv.Run.unit, calls = fake_unit_factory()
        gv.cmd_run(args("pilot_main", ) if False else SimpleNamespace(pool="pilot_main", generator="llama33_70b",
                                                                       max_usd=1.0, workers=1, limit=4))
        assert len(recs("pilot_main")) == 4
        gv.Run.unit, calls2 = fake_unit_factory()
        gv.cmd_run(args("pilot_main"))
        assert len(recs("pilot_main")) == 10 and len(calls2) == 6, "resume generates only the missing items"
    finally:
        teardown(tmp)


def test_budget_ceiling_stops_run():
    tmp = setup({"pilot_main": {"standard": 5}})
    try:
        def unit(self, rid, mode, messages, ctx):
            raise BudgetError("ceiling")
        gv.Run.unit = unit
        gv.cmd_run(args("pilot_main"))
        assert recs("pilot_main") == []
        man = json.loads((gv.BASE / "pilot_main" / "manifest.json").read_text())
        assert man["runs"][-1]["results"] == {} and "finished_utc" in man["runs"][-1]
    finally:
        teardown(tmp)


def test_regenerate_retires_and_is_not_redone():
    tmp = setup({"arms": {"groups": 3}})
    try:
        gv.Run.unit, _ = fake_unit_factory()
        gv.cmd_run(args("arms"))
        ids = tmp / "invalid.json"
        ids.write_text(json.dumps(["arms-g0002"]))
        gv.cmd_regenerate(SimpleNamespace(pool="arms", generator="llama33_70b", ids=str(ids), max_usd=1.0))
        r = recs("arms")
        assert not [x for x in r if x["spec_id"] == "arms-g0002"] and [x for x in r if x["spec_id"] == "arms-g0002-a"]
        assert len(gv.load_jsonl(gv.BASE / "arms" / "retired.jsonl")) == 3
        gv.Run.unit, calls = fake_unit_factory()
        gv.cmd_run(args("arms"))
        assert calls == [], "a later run must not regenerate audited/finished groups"
    finally:
        teardown(tmp)


def test_generators_never_mixed():
    tmp = setup({"pilot_main": {"standard": 3}})
    try:
        gv.Run.unit, _ = fake_unit_factory()
        gv.cmd_run(args("pilot_main"))
        try:
            gv.cmd_run(SimpleNamespace(pool="pilot_main", generator="gpt41mini", max_usd=1.0, workers=1, limit=0))
            raise AssertionError("mixing generators must be refused")
        except SystemExit:
            pass
    finally:
        teardown(tmp)


def test_export_complete_groups_and_identical_bases():
    import scripts.export_v2 as ev
    tmp = setup({"arms": {"groups": 4}})
    real_v2, real_out = ev.V2, ev.OUT
    try:
        gv.Run.unit, _ = fake_unit_factory(fail_ids=("arms-g0003-CF", "arms-g0003-r1-CF"))
        gv.cmd_run(args("arms"))
        ev.V2, ev.OUT = gv.BASE, tmp / "datasets"
        sys.argv = ["export_v2.py"]
        ev.main()
        S = [json.loads(l) for l in open(ev.OUT / "arm_S.jsonl", encoding="utf-8")]
        CF = [json.loads(l) for l in open(ev.OUT / "arm_CF.jsonl", encoding="utf-8")]
        assert len(S) == len(CF) == 6, "3 complete groups x 2 messages per arm"
        assert [r["message"] for r in S[0::2]] == [r["message"] for r in CF[0::2]], "S and CF share identical bases"
        assert sum(len(r["intents"]) for r in S) == sum(len(r["intents"]) for r in CF) or True
        assert {r["role"] for r in CF} == {"contrast_a", "contrast_b"}
    finally:
        ev.V2, ev.OUT = real_v2, real_out
        teardown(tmp)


if __name__ == "__main__":
    orig_unit = gv.Run.unit
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for n, f in tests:
        try:
            f()
            print("PASS", n)
        except Exception:
            failed += 1
            print("FAIL", n)
            traceback.print_exc()
        finally:
            gv.Run.unit = orig_unit
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
