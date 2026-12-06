"""Offline tests for scripts/pilot_evaluate.py and scripts/audit_v2.py (synthetic fixtures only; no real data, no API).

Run:  .venv/Scripts/python tests/test_eval_audit.py      (plain asserts; prints PASS/FAIL per test, exits 1 on failure)
"""
import csv
import json
import sys
import tempfile
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import audit_v2 as av  # noqa: E402
from scripts import pilot_evaluate as pe  # noqa: E402


def wjsonl(p, rows):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")


# ---------------------------------------------------------------- statistics
def test_kappa():
    assert pe.cohen_kappa(list("abab"), list("abab")) == 1.0
    assert abs(pe.cohen_kappa(list("yynn"), list("ynnn")) - 0.5) < 1e-9     # po .75, pe .5 -> .5
    assert pe.cohen_kappa(["a"] * 3, ["a"] * 3) == 1.0                       # single shared category


def test_wilson_and_rule():
    assert abs(pe.wilson_lb(30, 30) - 0.886) < 0.001
    assert abs(pe.wilson_lb(58, 60) - 0.886) < 0.002
    assert av.decide(30, 30)["pass"] and av.decide(58, 60)["pass"]
    d = av.decide(57, 60)                                                    # observed .95 but LB < .88 -> FAIL
    assert not d["pass"] and d["wilson_lb"] < 0.88
    assert not av.decide(56, 60)["pass"] and not av.decide(29, 30)["pass"]


# ---------------------------------------------------------------- eligibility
def synth_generator(gen="g", bad_msgs=(), bad_rel=(), topic=()):
    """26 records: 6 bases (k=1) + generic + hard + 6 each S/CF/probe. Returns (recs, msg, groups)."""
    recs, groups = [], []
    for i in range(6):
        b = f"{gen}:{i}:base"
        recs.append({"record_id": b, "generator": gen, "role": "base", "mode": "GENERATE", "message": "m",
                     "expected": [{"label": "l", "state": "NOW"}]})
        for mode, kind, new in (("REWORD_EDIT", "S", "NOW"), ("CONTRAST_EDIT", "CF", "DONE"), ("PROBE_EDIT", "probe", "NOW")):
            rid = f"{gen}:{i}:{kind}"
            recs.append({"record_id": rid, "generator": gen, "role": mode, "mode": mode, "message": "m",
                         "expected": [{"label": "l", "state": new}]})
            groups.append({"kind": kind, "base": b, "second": rid, "holds": (i, kind) not in bad_rel})
    for k, mode in enumerate(("GENERATE_ZERO_GENERIC", "GENERATE_ZERO_HARD")):
        recs.append({"record_id": f"{gen}:z{k}", "generator": gen, "role": "base", "mode": mode, "message": "m", "expected": []})
    msg = {r["record_id"]: {"valid": r["record_id"] not in bad_msgs, "topic": "extra" if r["record_id"] in topic else "none",
                            "state_error": False} for r in recs}
    return recs, msg, groups


def elig(**kw):
    recs, msg, groups = synth_generator(**kw)
    m = pe.generator_metrics(recs, msg, groups)
    return m, pe.check_eligibility(m)


def test_eligibility_boundaries():
    m, c = elig()
    assert (m["groups_total"], m["triples_valid"], m["probes_valid"], m["base_valid"]) == (18, 6, 6, 8) and c["eligible"]
    m, c = elig(bad_rel={(0, "S"), (1, "probe")})                            # 16/18, triples 5, probes 5
    assert m["groups_valid"] == 16 and m["triples_valid"] == 5 and m["probes_valid"] == 5 and c["eligible"]
    m, c = elig(bad_rel={(0, "S"), (1, "probe"), (2, "CF")})                 # 15/18, triples 4
    assert m["groups_valid"] == 15 and m["triples_valid"] == 4 and not c["all_groups"] and not c["triples"] and not c["eligible"]
    m, c = elig(bad_rel={(0, "probe"), (1, "probe")})                        # probes 4/6
    assert m["probes_valid"] == 4 and not c["probes"] and c["triples"]
    m, c = elig(bad_msgs={"g:z0"})                                           # base 7/8 ok, generic 0/1
    assert m["base_valid"] == 7 and m["base_generic_valid"] == 0 and m["base_hard_valid"] == 1 and c["base"]
    m, c = elig(bad_msgs={"g:z0", "g:z1"})                                   # base 6/8 fails
    assert m["base_valid"] == 6 and not c["base"]
    m, c = elig(topic={"g:0:S"})
    assert m["topic_errors"] == 1 and c["topic_errors"]
    m, c = elig(topic={"g:0:S", "g:1:S"})
    assert m["topic_errors"] == 2 and not c["topic_errors"]


def test_triple_needs_both_relations_and_valid_messages():
    assert elig(bad_rel={(0, "CF")})[0]["triples_valid"] == 5               # S holds, CF fails -> no triple
    assert elig(bad_rel={(0, "S")})[0]["triples_valid"] == 5
    assert elig(bad_msgs={"g:0:base"})[0]["triples_valid"] == 5            # invalid base
    assert elig(bad_msgs={"g:0:CF"})[0]["triples_valid"] == 5              # invalid CF message
    assert elig(bad_msgs={"g:0:probe"})[0]["triples_valid"] == 6           # probe does not affect triples
    assert elig(bad_msgs={"g:0:probe"})[0]["probes_valid"] == 5


def test_projection_and_cost():
    assert abs(pe.projected_cost(0.026, 1.0) - 0.026 / 26 * 6580) < 1e-9
    assert abs(pe.projected_cost(0.026, 0.2) - 0.026 / 26 * 6580 / 0.5) < 1e-9   # floor 0.5


# ---------------------------------------------------------------- sampling and audits
def synth_pool(root, pool, ks, with_groups=False):
    recs, n = [], 0
    for k, cnt in ks.items():
        for _ in range(cnt):
            n += 1
            exp = [{"label": f"l{j}", "state": "NOW"} for j in range(k)]
            if with_groups:
                g = f"arms-g{n:04d}"
                recs += [{"record_id": f"{g}-{role}", "group_id": g, "role": role, "mode": "X", "message": f"{role} {n}",
                          "expected": exp if role != "CF" else [dict(e, state="DONE") for e in exp],
                          "target_label": "l0" if role == "CF" else None, "old_state": "NOW", "new_state": "DONE"}
                         for role in ("base", "S", "CF")]
            else:
                recs.append({"record_id": f"{pool}-{n:04d}", "group_id": None, "role": "standard", "mode": "GENERATE",
                             "message": f"msg {n}", "expected": exp})
    wjsonl(root / "v2" / pool / "records.jsonl", recs)
    return recs


def point_audit(tmp):
    av.V2, av.AUD, av.REV = tmp / "v2", tmp / "audits", tmp / "reviews"


def test_sample_stratified_no_duplicates():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        point_audit(t)
        synth_pool(t, "pilot_main", {1: 50, 2: 100, 3: 50})
        av.cmd_sample("pilot_main", 60, None, None, 7)
        s = json.loads((t / "v2" / "audits" / "pilot_main_sample.json").read_text(encoding="utf-8"))
        ids = [r for it in s["items"] for r in it["record_ids"]]
        assert len(ids) == 60 == len(set(ids))
        recs = {r["record_id"]: len(r["expected"]) for r in pe.read_jsonl(t / "v2" / "pilot_main" / "records.jsonl")}
        counts = {k: sum(recs[i] == k for i in ids) for k in (1, 2, 3)}
        assert counts == {1: 15, 2: 30, 3: 15}, counts
        rows = list(csv.DictReader(open(t / "audits" / "pilot_main_audit.csv", encoding="utf-8-sig")))
        assert len(rows) == 60 and rows[0]["valid"] == "" and "intended" in rows[0]
        try:
            av.cmd_sample("pilot_main", 300, None, None, 7, force=True)
            assert False, "should refuse"
        except SystemExit as e:
            assert "Refusing" in str(e)
        assert av.allocate({1: 7, 2: 3}, 5) == {1: 4, 2: 1} or sum(av.allocate({1: 7, 2: 3}, 5).values()) == 5


def test_arm_sample_groups_and_score():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        point_audit(t)
        synth_pool(t, "arms", {1: 40, 2: 40, 3: 20}, with_groups=True)
        av.cmd_sample("arms", None, 60, "CF", 7)
        s = json.loads((t / "v2" / "audits" / "arms_CF_sample.json").read_text(encoding="utf-8"))
        gids = [it["group_id"] for it in s["items"]]
        assert len(gids) == 60 == len(set(gids))
        assert all(it["record_ids"][0].endswith("base") and it["record_ids"][1].endswith("CF") for it in s["items"])
        ks = [sum(1 for _ in range(1))]  # stratum sizes 40/40/20 of 100 -> 24/24/12
        by_k = {}
        for r in pe.read_jsonl(t / "v2" / "arms" / "records.jsonl"):
            if r["role"] == "base":
                by_k[r["group_id"]] = len(r["expected"])
        assert sorted(sum(by_k[g] == k for g in gids) for k in (1, 2, 3)) == [12, 24, 24]
        rows = list(csv.DictReader(open(t / "audits" / "arms_CF_audit.csv", encoding="utf-8-sig")))
        assert "l0: NOW -> DONE" in rows[0]["intended"]
        for i, r in enumerate(rows):                                        # 57/60 valid -> FAIL via Wilson
            r["valid"] = "no" if i < 3 else "yes"
        av.write_csv(t / "audits" / "arms_CF_audit.csv", list(rows[0]), rows)
        av.cmd_score("arms_CF")
        inv = json.loads((t / "v2" / "audits" / "arms_CF_invalid.json").read_text(encoding="utf-8"))
        assert len(inv["invalid_group_ids"]) == 3 and len(inv["invalid_record_ids"]) == 6
        assert "FAIL" in (t / "audits" / "arms_CF_result.md").read_text(encoding="utf-8")
        for r in rows:
            r["valid"] = "yes"
        av.write_csv(t / "audits" / "arms_CF_audit.csv", list(rows[0]), rows)
        av.cmd_score("arms_CF")
        assert "PASS" in (t / "audits" / "arms_CF_result.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------- agreement and validation rows
def test_agreement_and_validation_rows():
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        cols = av.SHEET_COLS
        recs = [{"record_id": f"r{i}", "generator": "secret_gen", "role": "base", "mode": "GENERATE",
                 "message": f"text {i}", "expected": e}
                for i, e in enumerate([[{"label": "a", "state": "NOW"}], [{"label": "b", "state": "DONE"}], []])]
        def sheet(who, flip):
            rows = [{"item_no": i + 1, "message": r["message"], "naturalness": "ok", "minutes_spent": "2"}
                    for i, r in enumerate(recs)]
            rows[0].update(n_intents="1", i1_label="a", i1_status="open", i1_polarity="want", i1_timing="now")
            rows[1].update(n_intents="1", i1_label="b", i1_status="open" if flip else "done",
                           i1_polarity="want" if flip else "N/A", i1_timing="later" if flip else "N/A")
            rows[2].update(n_intents="0")
            av.write_csv(t / f"{who}.csv", cols, rows)
        sheet("shai", False)
        sheet("liza", True)
        av.write_csv(t / "key.csv", ["annotator", "item_no", "record_id"],
                     [{"annotator": w, "item_no": i + 1, "record_id": f"r{i}"} for w in ("shai", "liza") for i in range(3)])
        ann = pe.load_annotations({"shai": t / "shai.csv", "liza": t / "liza.csv"}, t / "key.csv")
        r = pe.agreement(ann)
        assert r["intent_set_exact_agreement"] == 1.0 and r["n_intents"]["kappa"] == 1.0
        assert r["matched_intent_attributes"]["status"]["n"] == 2 and r["matched_intent_attributes"]["status"]["raw_agreement"] == 0.5
        assert r["minutes_spent"]["shai"]["total"] == 6
        rows, key = pe.build_validation(recs, [], ann, seed=21)
        assert sorted(x["row_id"] for x in rows) == ["M1", "M2", "M3"] or sorted(x["row_id"] for x in rows) == ["M01", "M02", "M03"]
        assert "secret_gen" not in json.dumps(rows) and set(key["messages"].values()) == {"r0", "r1", "r2"}
        row_b = next(x for x in rows if x["message"] == "text 1")
        assert row_b["intended"] == "b: DONE" and "liza=no" in row_b["annotators_agree_with_intended"] \
            and "shai=yes" in row_b["annotators_agree_with_intended"] and "b: LATER" in row_b["liza_annotation"]
        assert next(x for x in rows if x["message"] == "text 2")["intended"] == "none (generic negative)"
        # incomplete sheet is refused
        bad = list(csv.DictReader(open(t / "shai.csv", encoding="utf-8-sig")))
        bad[2]["n_intents"] = ""
        av.write_csv(t / "shai.csv", cols, bad)
        try:
            pe.load_annotations({"shai": t / "shai.csv"}, t / "key.csv")
            assert False
        except SystemExit as e:
            assert "incomplete" in str(e)


def test_annotation_comparison_requires_supported_state_and_matching_count():
    row = {"n_intents": "1", "i1_label": "change_pin", "i1_status": "open", "i1_polarity": "want"}
    expected = {"expected": [{"label": "change_pin", "state": "NOW"}]}
    incomplete = pe.parse_row(row)
    assert incomplete["intents"][0]["state"] == "?"
    assert not pe.agrees(incomplete, expected)
    completed = {**row, "i1_timing": "now"}
    assert pe.agrees(pe.parse_row(completed), expected)
    assert not pe.agrees(pe.parse_row({**completed, "n_intents": "2"}), expected)


def test_group_relation_text():
    base = {"expected": [{"label": "a", "state": "NOW"}, {"label": "b", "state": "DONE"}]}
    cf = {"expected": [{"label": "a", "state": "DONE"}, {"label": "b", "state": "DONE"}]}
    assert pe.relation_text("CF", base, cf) == "a: NOW -> DONE, all other intents unchanged"
    assert pe.relation_text("S", base, base) == "all states unchanged"
    assert pe.relation_text("probe", base, {"probe_cue": "today"}, "a").startswith("cue 'today' added to a;")


if __name__ == "__main__":
    failed = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except Exception:
                failed += 1
                print(f"FAIL {name}")
                traceback.print_exc()
    sys.exit(1 if failed else 0)
