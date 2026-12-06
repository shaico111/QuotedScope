"""Offline regression tests for generation v2 and the eligibility pilot (no API calls).

Run:  .venv/Scripts/python tests/test_gen_v2.py      (plain asserts; prints PASS/FAIL per test, exits 1 on failure)
Covers the team's pre-execution conditions (2026-12-06): prompt renderer, implicit-NOW logic (span scope, historical
vs requested timing, probes, propagation after contrast edits), reserved-cue enforcement in every mode (and the
deliberate test-example exemption), transition constraints, zero-intent split, edit-span checks, provenance and
per-generator duplicate scope.
"""
from __future__ import annotations

import sys
import traceback
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs import gen_v2 as g2  # noqa: E402
from scripts.qs import generation as g1  # noqa: E402

CUES = g1.load_cues()
PROMPTS = g2.load_prompts_v2()
OK = SimpleNamespace(ok=True, content="{}", finish_reason="stop", provider="DeepInfra")


def ctx(mode, expected, **kw):
    base = {"mode": mode, "expected": expected, "min_words": 1, "max_words": 200, "reserved": CUES["reserved"],
            "allow_reserved": None, "zero_kind": None, "grams": {}, "exempt": set(), "provider_substr": "deepinfra"}
    base.update(kw)
    return base


def E(label, state, **kw):
    return {"label": label, "state": state, "now_implicit": kw.get("ni", False), "paraphrase": kw.get("pp", False),
            "controlled_cue": kw.get("cue")}


def I(label, state, span):
    return {"label": label, "state": state, "evidence_span": span}


# ---------------------------------------------------------------- implicit NOW
def test_now_example_from_review():
    msg = "My card arrived last week, but I need help changing my PIN."
    obj = {"message": msg, "intents": [I("card_arrival", "DONE", "My card arrived last week"),
                                       I("change_pin", "NOW", "I need help changing my PIN")]}
    c = g2.run_checks_v2(OK, obj, ctx("GENERATE", [E("card_arrival", "DONE"), E("change_pin", "NOW", ni=True)]))
    assert c["now_implicit"], c


def test_now_explicit_urgency_rejected():
    for span in ["I need help changing my PIN right away", "please change my PIN as soon as possible",
                 "I need my PIN changed today", "can you sort my PIN now"]:
        assert g2.now_timing_violation(span), span


def test_now_historical_context_allowed():
    for span in ["my card was declined today", "Now, my PIN is blocked", "the transfer I made this morning has not arrived",
                 "I tried to get cash today and the ATM kept my card"]:
        assert not g2.now_timing_violation(span), span


def test_now_only_flagged_intents_and_own_span():
    msg = "I'll deal with the exchange rate later today. My PIN is blocked."
    obj = {"message": msg, "intents": [I("exchange_rate", "LATER", "I'll deal with the exchange rate later today"),
                                       I("pin_blocked", "NOW", "My PIN is blocked")]}
    c = g2.run_checks_v2(OK, obj, ctx("GENERATE", [E("exchange_rate", "LATER"), E("pin_blocked", "NOW", ni=True)]))
    assert c["now_implicit"], "a LATER intent's timing must not reject the implicit-NOW intent"


def test_probe_exempt_from_now_check():
    orig = "My PIN is blocked."
    obj = {"message": "My PIN is blocked since last week.", "intents": [I("pin_blocked", "NOW", "My PIN is blocked since last week")]}
    c = g2.run_checks_v2(OK, obj, ctx("PROBE_EDIT", [E("pin_blocked", "NOW", ni=True)], original=orig,
                                      original_intents=[I("pin_blocked", "NOW", "My PIN is blocked")],
                                      target_label="pin_blocked", probe_cue="last week"))
    assert "now_implicit" not in c and c["cue_introduced"], c


def test_flag_propagation_after_contrast():
    base = [{"label": "change_pin", "state": "NOW", "now_implicit": True},
            {"label": "card_arrival", "state": "DONE", "now_implicit": False}]
    out = g2.propagate_flags(base, "CONTRAST_EDIT", {"label": "change_pin", "contrast_new_state": "LATER"}, "pa-01")
    assert out[0] == {"label": "change_pin", "state": "LATER", "now_implicit": False} and out[1]["state"] == "DONE"
    out2 = g2.propagate_flags(base, "CONTRAST_EDIT", {"label": "card_arrival", "contrast_new_state": "NOW"}, "pa-01")
    assert out2[1]["state"] == "NOW" and out2[1]["now_implicit"] == g2.contrast_now_flag("pa-01", "card_arrival")
    assert out2[0]["now_implicit"] is True, "non-target flag must be kept"
    assert g2.propagate_flags(base, "REWORD_EDIT", {"label": "change_pin"}, "pa-01") == base


# ---------------------------------------------------------------- reserved cues and controlled cues
def test_reserved_cue_rejected_in_every_mode():
    r = CUES["reserved"][0]
    msg = f"Hi, {r}, thanks."
    for mode, exp, extra in [("GENERATE", [E("change_pin", "NOW")], {}),
                             ("GENERATE_ZERO_GENERIC", [], {"zero_kind": "generic"}),
                             ("GENERATE_ZERO_HARD", [], {"zero_kind": "hard_negative"}),
                             ("REWORD_EDIT", [E("change_pin", "NOW")], {}),
                             ("CONTRAST_EDIT", [E("change_pin", "LATER")], {}),
                             ("PROBE_EDIT", [E("change_pin", "NOW")], {})]:
        its = [I("change_pin", e["state"], "Hi") for e in exp]
        edit = {"original": "Hi there.", "original_intents": [I("change_pin", "NOW", "Hi")],
                "target_label": "change_pin", "probe_cue": "last week"} if "EDIT" in mode else {}
        c = g2.run_checks_v2(OK, {"message": msg, "intents": its}, ctx(mode, exp, **extra, **edit))
        assert c["reserved_cue_absent"] is False, mode


def test_deliberate_reserved_test_example_allowed():
    r = CUES["reserved"][0]
    msg = f"About my PIN: {r}."
    obj = {"message": msg, "intents": [I("change_pin", "DONE", f"About my PIN: {r}")]}
    c = g2.run_checks_v2(OK, obj, ctx("GENERATE", [E("change_pin", "DONE", cue=r)], allow_reserved=r))
    assert c["reserved_cue_absent"] and c["controlled_cue_present"], c


def test_probe_cues_never_reserved():
    for st in g2.STATES:
        assert not set(g1.probe_cue_options(st, CUES)) & set(CUES["reserved"]), st


def test_controlled_cue_must_sit_in_its_intents_span():
    obj = {"message": "Last week I asked. My PIN changed.", "intents": [I("change_pin", "DONE", "My PIN changed")]}
    c = g2.run_checks_v2(OK, obj, ctx("GENERATE", [E("change_pin", "DONE", cue="last week")]))
    assert c["controlled_cue_present"] is False


# ---------------------------------------------------------------- transitions, zero-intent, edits
def test_transitions():
    assert g2.valid_transition("change_pin", "NOW", "DECLINED")           # action label
    assert not g2.valid_transition("card_arrival", "NOW", "DECLINED")      # problem label: no DECLINED
    assert not g2.valid_transition("exchange_rate", "LATER", "DECLINED")   # info label
    assert not g2.valid_transition("change_pin", "NOW", "NOW")


def test_declined_renderer_names_action_and_rejects_non_action():
    blk = g2.intent_block(1, {"label": "change_pin", "state": "DECLINED", "refs": [{"source_text": "a"}, {"source_text": "b"}]})
    assert "firmly refuses this action: change the PIN" in blk
    try:
        g2.state_meaning("card_arrival", "DECLINED")
        raise AssertionError("DECLINED must be refused for a problem label")
    except AssertionError as e:
        assert "only valid for action labels" in str(e)


def test_zero_intent_split():
    a = {"id": "pa-x", "k": 0, "intents": [], "style": "chat message", "tone": "neutral", "zero_kind": "generic"}
    gen = g2.render_base(a, PROMPTS, CUES)[1]["content"]
    hard = g2.render_base({**a, "zero_kind": "hard_negative"}, PROMPTS, CUES)[1]["content"]
    assert "no banking detail at all" in gen and "MENTIONS a banking product" in hard
    c = g2.run_checks_v2(OK, {"message": "Thanks, have a good evening.", "intents": []},
                         ctx("GENERATE_ZERO_HARD", [], zero_kind="hard_negative"))
    assert c["banking_mention"] is False
    c = g2.run_checks_v2(OK, {"message": "I've used your app for years.", "intents": []},
                         ctx("GENERATE_ZERO_HARD", [], zero_kind="hard_negative"))
    assert c["banking_mention"] and c["spec_match"]


def test_edit_span_checks():
    orig = "My card arrived. I need my PIN changed."
    oits = [I("card_arrival", "DONE", "My card arrived"), I("change_pin", "NOW", "I need my PIN changed")]
    good = {"message": "My card arrived. Could you update my PIN?",
            "intents": [I("card_arrival", "DONE", "My card arrived"), I("change_pin", "NOW", "Could you update my PIN")]}
    c = g2.run_checks_v2(OK, good, ctx("REWORD_EDIT", [E("card_arrival", "DONE"), E("change_pin", "NOW")],
                                       original=orig, original_intents=oits, target_label="change_pin", probe_cue=None))
    assert c["nontarget_spans_kept"] and c["target_span_updated"] and c["text_changed"], c
    bad = {"message": "The card came. Could you update my PIN?",
           "intents": [I("card_arrival", "DONE", "The card came"), I("change_pin", "NOW", "Could you update my PIN")]}
    c = g2.run_checks_v2(OK, bad, ctx("REWORD_EDIT", [E("card_arrival", "DONE"), E("change_pin", "NOW")],
                                      original=orig, original_intents=oits, target_label="change_pin", probe_cue=None))
    assert c["nontarget_spans_kept"] is False


# ---------------------------------------------------------------- renderer, provenance, duplicates
def test_renderer_has_no_cue_suggestions_and_two_references():
    a = {"id": "pa-y", "k": 2, "style": "chat message", "tone": "polite", "zero_kind": None,
         "intents": [{"label": "change_pin", "state": "DECLINED", "refs": [{"source_text": "r1"}, {"source_text": "r2"}]},
                     {"label": "card_arrival", "state": "NOW", "now_implicit": True,
                      "refs": [{"source_text": "r3"}, {"source_text": "r4"}]}]}
    u = g2.render_base(a, PROMPTS, CUES)[1]["content"]
    assert "cue suggestions" not in u and '"r1" / "r2"' in u and "Do not express any timing" in u
    assert "Use the exact phrase" not in u                    # no controlled cue requested here
    for r in CUES["reserved"]:
        assert r in u                                         # listed as forbidden
    for mode in ("REWORD_EDIT", "CONTRAST_EDIT", "PROBE_EDIT"):
        t = {"label": "change_pin", "contrast_new_state": "LATER", "probe_cue_used": "last week"}
        msgs = g2.render_edit(mode, {**a, "target": t}, "Hi.", [I("change_pin", "DECLINED", "Hi"),
                                                                 I("card_arrival", "NOW", "Hi")], PROMPTS, CUES)
        assert "{" not in msgs[1]["content"] and "cue suggestions" not in msgs[1]["content"], mode


def test_frozen_provenance_if_present():
    import json
    p = ROOT / "data" / "generated" / "pilot" / "frozen.json"
    if not p.exists():
        print("   (skipped: pilot not frozen yet)")
        return
    fr = json.loads(p.read_text(encoding="utf-8"))
    pool = {s["source_id"] for v in g1.load_sources("pilot_main").values() for s in v}
    seen = []
    for a in fr["assignments"]:
        for x in a["intents"]:
            ids = [r["source_id"] for r in x["refs"]]
            assert len(ids) == 2 and ids[0] != ids[1] and set(ids) <= pool, (a["id"], ids)
            seen += ids
        if a["k"]:
            t = a["target"]
            assert g2.valid_transition(t["label"], t["base_state"], t["contrast_new_state"])
            assert not set(t["probe_cue_options"]) & set(CUES["reserved"])
    assert len(seen) == len(set(seen)), "a source is used twice within the pilot"
    assert {x["state"] for a in fr["assignments"] for x in a["intents"]} == set(g2.STATES)
    assert sorted(a["k"] for a in fr["assignments"]) == [0, 0, 1, 1, 2, 2, 3, 3]


def test_duplicates_are_per_generator():
    g = g1.ngrams("Hi, my card was declined at the shop yesterday.")
    obj = {"message": "Hi, my card was declined at the shop yesterday.", "intents": [I("declined_card_payment", "NOW", "my card was declined")]}
    c_other = g2.run_checks_v2(OK, obj, ctx("GENERATE", [E("declined_card_payment", "NOW")], grams={}))
    c_same = g2.run_checks_v2(OK, obj, ctx("GENERATE", [E("declined_card_payment", "NOW")], grams={"x": g}))
    assert c_other["not_duplicate"] and not c_same["not_duplicate"]


# ---------------------------------------------------------------- pilot defects (2026-12-06) and probe-cue review
def test_duplicates_exempt_whole_matched_group_only():
    base = "I'd like to know why there's an extra pound on my statement, thanks."
    sib = "I'd like to know why there's an extra pound on my statement please, thanks."
    grams = {"pilot:gpt41mini:pa-05:base": g1.ngrams(base), "pilot:gpt41mini:pa-05:contrast": g1.ngrams(sib),
             "pilot:gpt41mini:pa-06:base": g1.ngrams("Completely different message about a lost card abroad.")}
    obj = {"message": base.replace("thanks", "cheers"), "intents": [I("extra_charge_on_statement", "NOW", "extra pound")]}
    c = g2.run_checks_v2(OK, obj, ctx("PROBE_EDIT", [E("extra_charge_on_statement", "NOW")], grams=grams,
                                      group_prefix="pilot:gpt41mini:pa-05:", original="x", target_label="extra_charge_on_statement",
                                      original_intents=[I("extra_charge_on_statement", "NOW", "x")], probe_cue="zzz"))
    assert c["not_duplicate"], "siblings of the same matched group must be exempt"
    c = g2.run_checks_v2(OK, obj, ctx("GENERATE", [E("extra_charge_on_statement", "NOW")], grams=grams,
                                      group_prefix="pilot:gpt41mini:pa-09:"))
    assert not c["not_duplicate"], "an unrelated group must still be checked"


def test_controlled_cue_sentence_level_with_minimal_span():
    msg = "I'm calling about the extra charge on my statement, I noticed it last week and I'd like to know what it's for."
    obj = {"message": msg, "intents": [I("extra_charge_on_statement", "NOW", "I'd like to know what it's for")]}
    c = g2.run_checks_v2(OK, obj, ctx("GENERATE", [E("extra_charge_on_statement", "NOW", cue="last week")]))
    assert c["controlled_cue_present"], "the pilot's 70B case must pass at sentence level"
    msg2 = "It happened last week. I'd like to know what the extra charge is."
    obj2 = {"message": msg2, "intents": [I("extra_charge_on_statement", "NOW", "I'd like to know what the extra charge is")]}
    c = g2.run_checks_v2(OK, obj2, ctx("GENERATE", [E("extra_charge_on_statement", "NOW", cue="last week")]))
    assert not c["controlled_cue_present"], "a cue in a different sentence must still fail"


def test_probe_cue_sentence_level_not_weakened():
    orig = "My PIN is blocked. The card I ordered arrived."
    oits = [I("pin_blocked", "NOW", "My PIN is blocked"), I("card_arrival", "DONE", "The card I ordered arrived")]
    exp = [E("pin_blocked", "NOW"), E("card_arrival", "DONE")]
    good = {"message": "My PIN is blocked since last week. The card I ordered arrived.",
            "intents": [I("pin_blocked", "NOW", "My PIN is blocked"), I("card_arrival", "DONE", "The card I ordered arrived")]}
    kw = dict(original=orig, original_intents=oits, target_label="pin_blocked", probe_cue="last week")
    assert g2.run_checks_v2(OK, good, ctx("PROBE_EDIT", exp, **kw))["cue_introduced"], "minimal span, cue in sentence"
    wrong = {"message": "My PIN is blocked. The card I ordered arrived last week.",
             "intents": [I("pin_blocked", "NOW", "My PIN is blocked"), I("card_arrival", "DONE", "The card I ordered arrived")]}
    assert not g2.run_checks_v2(OK, wrong, ctx("PROBE_EDIT", exp, **kw))["cue_introduced"], "cue on another intent's sentence"
    pre = dict(kw, original="My PIN is blocked since last week. The card I ordered arrived.")
    assert not g2.run_checks_v2(OK, good, ctx("PROBE_EDIT", exp, **pre))["cue_introduced"], "cue already present"


def test_probe_shared_sentence_is_only_a_textual_proxy():
    """Documented limitation: when two intents share a sentence, sentence-level matching cannot tell which intent the
    cue belongs to; this passes textually and is left to human pair validation (plan §3.4)."""
    orig = "My PIN is blocked and the card I ordered arrived."
    oits = [I("pin_blocked", "NOW", "My PIN is blocked"), I("card_arrival", "DONE", "the card I ordered arrived")]
    msg = "My PIN is blocked and the card I ordered arrived last week."
    obj = {"message": msg, "intents": [I("pin_blocked", "NOW", "My PIN is blocked"),
                                       I("card_arrival", "DONE", "the card I ordered arrived")]}
    c = g2.run_checks_v2(OK, obj, ctx("PROBE_EDIT", [E("pin_blocked", "NOW"), E("card_arrival", "DONE")],
                                      original=orig, original_intents=oits, target_label="pin_blocked", probe_cue="last week"))
    assert c["cue_introduced"]


def test_v21_probe_collisions_and_adjacent_insertion():
    span = "I want to change my PIN"
    original = f"{span} once I get home. Thanks."
    intent = I("change_pin", "LATER", span)
    options = dict(original=original, original_intents=[intent], target_label="change_pin", probe_cue="last week")

    def check(text, placement):
        return g2.run_checks_v2(OK, {"message": text, "intents": [intent]},
                                ctx("PROBE_EDIT", [E("change_pin", "LATER")], probe_placement=placement, **options))

    good = check(f"{span} once I get home. The PIN slipped my mind last week. Thanks.", "adjacent")
    assert g2.first_failure(good) is None, good
    stacked = check(f"{span} once I get home. The PIN slipped my mind last week and again today. Thanks.", "adjacent")
    assert not stacked["no_temporal_collision"], stacked
    inline = check(f"{span} once I get home, since it slipped my mind last week. Thanks.", "inline")
    assert not inline["no_temporal_collision"], inline
    changed = check(f"{span} once I get home. The PIN slipped my mind last week. Much appreciated.", "adjacent")
    assert not changed["cue_introduced"], changed


def test_v21_contrast_repairs_wording_but_rejects_nontarget_state_change():
    original = "Please close my account. I'd like to check the balance first."
    other_label = "balance_not_updated_after_bank_transfer"
    original_intents = [I("terminate_account", "NOW", "Please close my account"),
                        I(other_label, "NOW", "I'd like to check the balance first")]
    text = "I don't want to close my account. Can you check why the balance has not updated after the transfer?"
    expected = [E("terminate_account", "DECLINED"), E(other_label, "NOW")]
    options = dict(original=original, original_intents=original_intents, target_label="terminate_account",
                   probe_cue=None, allow_contrast_repair=True)
    target_span, other = text.split(". ")
    obj = {"message": text, "intents": [I("terminate_account", "DECLINED", target_span), I(other_label, "NOW", other)]}
    checks = g2.run_checks_v2(OK, obj, ctx("CONTRAST_EDIT", expected, **options))
    assert not checks["nontarget_spans_kept_diagnostic"] and g2.first_failure(checks) is None, checks
    obj["intents"][1]["state"] = "LATER"
    assert g2.first_failure(g2.run_checks_v2(OK, obj, ctx("CONTRAST_EDIT", expected, **options))) == "spec_match"


def test_sentence_of():
    m = "Hi. I lost my card yesterday! Can you help?"
    assert g2.sentence_of(m, "lost my card") == " I lost my card yesterday!"
    assert g2.sentence_of(m, "not there") == ""


if __name__ == "__main__":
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
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
