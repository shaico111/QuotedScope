r"""Old against new writing instructions on the same 12 training-side situations. Stage 2 of the plan of 1 January 2027.

    python -m experiments.generation_pilot.pilot                     dry run: checks, prompts, cost. No API call
    python -m experiments.generation_pilot.pilot --generate HASH     paid: writes and reads the 24 messages (cap $0.50)
    python -m experiments.generation_pilot.pilot --sheet             blind sheet for one person
    python -m experiments.generation_pilot.pilot --models            saved Joint CF models on the texts, no training
    python -m experiments.generation_pilot.pilot --report            the decision, after the sheet is filled

HASH is the fingerprint that the dry run prints. It covers the situations, both prompts and the rules, so an approval is for
exactly what will run.

old: the run2 writer prompt (topic names, hints how to say each state) plus the facts of the situation.
new: the facts of the situation as private notes. No topic names, no state hints, no usual terms.
Same generator, same facts, same style and tone, one repair at most, same blind reader and the same checks.
Nothing here is training data, and the locked test is not read.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
from pathlib import Path

from scripts.qs import pipeline as v1
from scripts.qs import pipeline_v2 as P

HERE = Path(__file__).resolve().parent
NAME, CAP, ARMS = "genpilot1", 0.50, ("old", "new")
RULES = {"go": 10, "fix_once": 8, "of": 12, "compare": "only pairs where both messages are valid", "pairs": 8}
# valid messages of the new arm: >= 10 go, 8-9 one fix and 12 other situations, else stop
# The usual words of a topic. Kept apart from the decision for 9 topics; for the 3 information topics these are the
# patterns of experiments/intent_wording/validate.py.
USUAL = {"exchange_rate": r"\bexchange\s+rates?\b", "top_up_limits": r"\btop(?:ped|ping)?[ -]up\b", "country_support": r"\bcountries\b",
         "activate_my_card": r"\bactivat", "change_pin": r"\bpin\b", "cancel_transfer": r"\bcancel", "request_refund": r"\brefund",
         "terminate_account": r"\bclos(?:e|ed|ing|ure)\b|\bterminat", "edit_personal_details": r"\bpersonal details\b",
         "declined_card_payment": r"\bdeclin", "transaction_charged_twice": r"\b(?:charged twice|double charge|duplicate)",
         "wrong_amount_of_cash_received": r"\bwrong amount\b"}
INFO = ("exchange_rate", "top_up_limits", "country_support")
# These checks look for particular words, so they would punish the wording that we want to test. Recorded, never a reason to reject.
WORD_CHECKS = ("the text does not name the action", "the text does not say that the bank solved", "the message reads as")

NEW_TASK = ("Write a single message in English from this person to the bank. Form: {style}. Tone: {tone}. Use the facts on the card "
            "as private context.\n\n{card}\n\n"
            "Include enough information for another person to understand the customer's current wishes from the message alone. Let an "
            "event, a short follow-up, a pronoun or a consequence carry part of the meaning when that is natural. Preserve who did "
            "what, and whether an action or an answer is wanted now, later or no longer. You can mention a prior event without asking "
            "the bank to act on it. Do not add requests or copy the card as a checklist. 8 to 80 words.\n\n"
            'Return JSON: {{"outcome": "ok" or "infeasible", "message": "...", "reason": "..."}}. Use "infeasible" with a short reason '
            "if there is no credible reason to send this message.")
NEW_REPAIR = ('\n\nA first version was: "{message}"\n\nSomeone who read only that version did not get the right picture:\n{problems}\n'
              "Fix only this and keep the rest. Say it the way a real customer would.")


def load() -> list[dict]:
    return json.loads((HERE / "situations.json").read_text(encoding="utf-8"))


def card_text(card: dict) -> str:
    return (f"Why they write: {card['reason_to_write']}\nWhat happened: {card['facts']}\n"
            f"What they want: {card['desired_outcome']}" + (f"\nAlso true: {card['other_context']}" if card["other_context"] else ""))


def neutral(text: str) -> str:
    """A planned matter without the usual words of its topic, for the repair prompt of the new arm."""
    for usual, plain in ((r"\bchange the PIN\b", "change the digits for the card"), (r"\ba new PIN\b", "new digits"), (r"\bclosed\b", "shut")):
        text = re.sub(usual, plain, text)
    return text


def first_prompt(s: dict, arm: str) -> list[dict]:
    spec = s["old_assignment"]
    if arm == "old":
        system, user = P.writer_prompt(spec)
        facts = ("\n\nThe concrete facts of this case. Use them and invent no others; where they differ from the descriptions above, "
                 f"the facts are right:\n{card_text(s['card'])}")
        head, rules = user["content"].split("\n\nRules:\n")
        return [system, {"role": "user", "content": f"{head}{facts}\n\nRules:\n{rules}"}]
    return [{"role": "system", "content": v1.WRITER_SYSTEM},
            {"role": "user", "content": NEW_TASK.format(style=spec["style"], tone=spec["tone"], card=card_text(s["card"]))}]


def repair_prompt(s: dict, arm: str, message: str, issues: list[str]) -> list[dict]:
    if arm == "old":
        system, user = P.repair_prompt(message, s["old_assignment"]["intents"], issues)
        return [system, {**user, "content": f"{user['content']}\n\nThe facts of this case:\n{card_text(s['card'])}"}]
    lines = []                                                     # no topic name may reach the writer
    for x, plain in zip(s["old_assignment"]["intents"], s["plain_matters"]):
        if any(f"`{x['label']}`" in i for i in issues):
            lines.append(f"- This was not clear: {neutral(plain)}")
    if any("extra banking matter" in i or "unintended matter" in i for i in issues):
        lines.append("- It seemed to ask the bank for something that the person does not want.")
    if any(i.startswith("length") for i in issues):
        lines.append("- It must have 8 to 80 words.")
    lines = lines or ["- The message could not be used. Write it again in plain English."]
    system, user = first_prompt(s, arm)
    return [system, {**user, "content": user["content"] + NEW_REPAIR.format(message=message, problems="\n".join(lines))}]


def text_checks(obj: dict | None) -> list[str]:
    """The same for both arms. The list of matters that the old prompt also asks for is not used."""
    if obj is None:
        return ["output was not valid JSON"]
    if obj.get("outcome") == "infeasible":
        return [f"INFEASIBLE: {obj.get('reason', '')}"]
    msg = obj.get("message")
    if not isinstance(msg, str) or not msg.strip():
        return ["no message text"]
    issues = [] if 6 <= len(msg.split()) <= 90 else [f"length {len(msg.split())} words (allowed 6-90)"]
    return issues + (["the message contains letters from another script"] if any(c.isalpha() and c > "\u024F" for c in msg) else [])


def one(run, s: dict, arm: str) -> dict:
    expected, versions = s["old_assignment"]["intents"], []
    item = f"{s['id']}:{arm}"
    obj = run.call(f"{item}:write", "writer", first_prompt(s, arm))
    for version in range(2):
        issues, reading, notes = text_checks(obj), None, []
        message = obj.get("message") if isinstance(obj, dict) else None
        if not issues:
            reading = run.read(f"{item}:read:v{version}", message)
            found = P.compare(reading, expected, message)
            notes = [i for i in found if i.startswith(WORD_CHECKS)]
            issues = [i for i in found if i not in notes]
        versions.append({"message": message, "reading": reading, "issues": issues, "word_checks": notes})
        if not issues or version == 1 or not message or any(i.startswith(("INFEASIBLE", "READER_FAILED")) for i in issues):
            break
        obj = run.call(f"{item}:repair", "writer", repair_prompt(s, arm, message, issues))
    return {"id": s["id"], "arm": arm, "message": versions[-1]["message"], "reader_agrees": not versions[-1]["issues"],
            "first_attempt_ok": not versions[0]["issues"], "versions": versions}


def fingerprint(rows: list[dict]) -> str:
    parts = [rows, [[first_prompt(s, a) for a in ARMS] for s in rows], NEW_REPAIR, [neutral(p) for s in rows for p in s["plain_matters"]], RULES, USUAL, P.reader_prompt("x"), v1.WRITER, v1.READER]
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


def check(rows: list[dict]) -> None:
    assert len(rows) == RULES["of"] and len({s["id"] for s in rows}) == len(rows)
    assert {x["label"] for s in rows for x in s["old_assignment"]["intents"]} == set(P.TYPE_OF), "every topic appears"
    assert {x["state"] for s in rows for x in s["old_assignment"]["intents"]} == set(P.STATES), "every state appears"
    for s in rows:
        spec = s["old_assignment"]
        assert not any(re.search(usual, neutral(p), re.I) for p in s["plain_matters"] for usual in USUAL.values()), s["id"]
        assert spec["pool"] == "train" and len(s["plain_matters"]) == spec["k"] == len(spec["intents"])
        for text in (card_text(s["card"]), first_prompt(s, "new")[1]["content"]):
            for label, usual in USUAL.items():
                assert label not in text and not re.search(usual, text, re.I), (s["id"], label)
            assert not any(re.search(rf"\b{state}\b", text) for state in P.STATES), s["id"]


def estimate(rows: list[dict]) -> tuple[float, float]:
    """Expected from the averages of run2 in the ledger ($0.0009 a writer call, $0.0028 a reader call); upper bound with every retry."""
    n = len(rows) * len(ARMS)
    return n * (0.0009 + 0.0028), n * 2 * (0.0011 + 3 * 0.0033)


def folder() -> Path:
    """One folder, so one cache, for each version of the situations, prompts and rules."""
    return v1.OUT / f"{NAME}_{fingerprint(load())}"


def spent_before() -> float:
    """What the other versions of this pilot have cost. The cap is for all versions together."""
    return sum(json.loads(line).get("cost_usd") or 0 for f in v1.OUT.glob(f"{NAME}_*/calls.jsonl") if f.parent != folder()
               for line in f.read_text(encoding="utf-8").splitlines())


def results() -> list[dict]:
    return json.loads((folder() / "messages.json").read_text(encoding="utf-8"))


def generate(rows: list[dict], approved: str) -> None:
    from concurrent.futures import ThreadPoolExecutor
    if approved != fingerprint(rows):
        raise PermissionError("the approval is for another version: run the dry run and approve its fingerprint")
    left = CAP - spent_before()
    if left <= 0:
        raise PermissionError(f"the ${CAP:.2f} for all versions of the pilot are spent")
    run = P.Run(folder().name, run_cap_usd=left)
    with ThreadPoolExecutor(4) as ex:
        out = list(ex.map(lambda job: one(run, *job), [(s, a) for s in rows for a in ARMS]))
    (folder() / "messages.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"saved {len(out)} messages, spent ${run.spent:.3f}")


def sides(rows: list[dict]) -> dict:
    """Which arm is text 1. Balanced: six and six."""
    first = ["old", "new"] * (len(rows) // 2)
    random.Random(f"{NAME}:sides").shuffle(first)
    return {s["id"]: (a, "new" if a == "old" else "old") for s, a in zip(rows, first)}


def sheet(rows: list[dict]) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font
    from openpyxl.worksheet.datavalidation import DataValidation
    text = {(r["id"], r["arm"]): r["message"] or "(no message)" for r in results()}
    wb = Workbook()
    a = wb.active
    a.title = "1 natural"
    a.append(["pair", "text 1", "text 2", "Which one would a real customer more likely send? (1 / 2 / same)"])
    b = wb.create_sheet("2 meaning")
    b.append(["pair", "text", "message", "what the customer should want", "Does the message alone say exactly this? (yes / no / unsure)", "note"])
    for s in rows:
        pair = [text[s["id"], arm] for arm in sides(rows)[s["id"]]]
        a.append([s["id"], *pair, None])
        for n, t in enumerate(pair, 1):
            b.append([s["id"], n, t, "\n".join(f"- {x}" for x in s["plain_matters"]), None, None])
    for w, col, options, widths in ((a, "D", '"1,2,same"', (8, 60, 60, 30)), (b, "E", '"yes,no,unsure"', (8, 6, 60, 55, 30, 30))):
        dv = DataValidation(type="list", formula1=options, allow_blank=True)
        dv.add(f"{col}2:{col}{w.max_row}")
        w.add_data_validation(dv)
        w.freeze_panes = "A2"
        for c, width in zip("ABCDEF", widths):
            w.column_dimensions[c].width = width
        for row in w.iter_rows():
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical="top")
                c.font = Font(name="Arial", size=11, bold=c.row == 1)
    path = folder() / "blind_sheet.xlsx"
    if path.exists():
        raise FileExistsError(f"{path} exists; move it first so that no answers are lost")
    wb.save(path)
    print("saved", path)


def models(rows: list[dict]) -> None:
    """Saved final Joint CF models. Compared with the training message of the same assignment in run2, which they have seen."""
    import torch
    from scripts.qs import joint as J
    train = {r["record_id"]: r for r in map(json.loads, (v1.ROOT / "data/processed/run2/train_main.jsonl").read_text(encoding="utf-8").splitlines())}
    key = {s["id"]: s["old_assignment"]["intents"] for s in rows}
    data = [(r["id"], r["arm"], r["message"]) for r in results() if r["message"]]
    data += [(s["id"], "run2 training text", train[s["old_assignment"]["spec_id"]]["message"]) for s in rows]
    items = [{"record_id": f"{i}:{a}", "message": m, "intents": [{"label": x["label"], "state": x["state"]} for x in key[i]]} for i, a, m in data]
    out = []
    for seed in (13, 21, 42, 87, 100):
        m, tok, meta = J.load(v1.ROOT / "models/final" / f"att_CF_{seed}")
        found = J.rows("att", J.predict(m, tok, [r["message"] for r in items]), meta["thresholds"], items)
        out.append({r["record_id"]: {x["label"]: x["state"] for x in f["intents"]} for r, f in zip(items, found)})
        del m
        torch.cuda.empty_cache()
    (folder() / "model_predictions.json").write_text(json.dumps(out), encoding="utf-8")
    for arm in (*ARMS, "run2 training text"):
        tp = n = seen = 0
        for p in out:
            for i, a, _ in data:
                if a == arm:
                    want = {x["label"]: x["state"] for x in key[i]}
                    got = p[f"{i}:{arm}"]
                    tp, n, seen = tp + len(got.items() & want.items()), n + len(got) + len(want), seen + len(got.keys() & want.keys())
        print(f"{arm:20} tuple F1 {2 * tp / n:.3f}, topics found {seen} of {5 * sum(len(key[i]) for i, a, _ in data if a == arm)}")


def usual_words(rows: list[dict], messages: dict) -> dict:
    """Only for rows with a valid message in both arms: an empty text has no usual words either. How often the text about a topic uses the usual words of that topic: (used, all), information topics apart."""
    out = {}
    for group, labels in (("information topics", INFO), ("other topics", tuple(x for x in USUAL if x not in INFO))):
        hits = [bool(re.search(USUAL[x["label"]], messages.get(s["id"]) or "", re.I)) for s in rows
                for x in s["old_assignment"]["intents"] if x["label"] in labels]
        out[group] = (sum(hits), len(hits))
    return out


def decide(rows: list[dict], res: list[dict], natural: dict, meaning: dict) -> dict:
    """natural: id -> 1, 2 or same. meaning: (id, text number) -> yes, no or unsure. The person decides about the meaning;
    a message that the reader and the person see differently is listed for discussion."""
    side, out, good = sides(rows), {}, {}
    by = {(r["id"], r["arm"]): r for r in res}
    for arm in ARMS:
        human = {s["id"]: str(meaning[s["id"], side[s["id"]].index(arm) + 1]).lower() for s in rows}
        ok = {i for i, v in human.items() if v == "yes" and (by[i, arm]["message"] or "").strip()}
        good[arm], mine = ok, [by[s["id"], arm] for s in rows]
        out[arm] = {"valid": len(ok), "attempts": sum(len(r["versions"]) for r in mine),
                    "rejected_attempts": {f"{r['id']} v{n}": v["issues"] for r in mine for n, v in enumerate(r["versions"], 1) if v["issues"]}, "reader_agrees": sum(by[s["id"], arm]["reader_agrees"] for s in rows),
                    "first_attempt_ok": sum(by[s["id"], arm]["first_attempt_ok"] for s in rows),
                    "failed": {i: "no message" if not (by[i, arm]["message"] or "").strip() else f"meaning: {human[i]}" for i in human if i not in ok},
                    "to_discuss": sorted(i for i in human if (i in ok) != by[i, arm]["reader_agrees"] or human[i] == "unsure")}
    pairs = [s for s in rows if s["id"] in good["old"] & good["new"]]
    for arm in ARMS:
        out[arm]["usual_words"] = usual_words(pairs, {s["id"]: by[s["id"], arm]["message"] for s in pairs})
    votes = [side[i][int(v) - 1] if str(v) in "12" else "same" for i, v in natural.items()
             if i in good["old"] and i in good["new"]]             # a wrong message cannot win on style
    out["more_natural"] = {**{a: votes.count(a) for a in (*ARMS, "same")}, "pairs_with_both_valid": len(votes)}
    better = (out["more_natural"]["new"] > out["more_natural"]["old"]
              and 2 * out["new"]["usual_words"]["information topics"][0] <= out["old"]["usual_words"]["information topics"][0]
              and out["old"]["usual_words"]["information topics"][0] > 0)
    n = out["new"]["valid"]
    out["decision"] = ("stop" if n < RULES["fix_once"] else "fix the prompt once, then 12 other situations" if n < RULES["go"]
                       else "inconclusive: too few pairs with both messages valid, do not go on" if len(pairs) < RULES["pairs"]
                       else "go on" if better else "stop: no real advantage over the old instructions")
    return out


def report(rows: list[dict]) -> None:
    from openpyxl import load_workbook
    wb = load_workbook(folder() / "blind_sheet.xlsx")
    natural = {r[0]: str(r[3]) for r in wb["1 natural"].iter_rows(min_row=2, values_only=True)}
    meaning = {(r[0], r[1]): r[4] for r in wb["2 meaning"].iter_rows(min_row=2, values_only=True)}
    if "None" in natural.values() or None in meaning.values():
        raise ValueError("the sheet is not finished")
    print(json.dumps(decide(rows, results(), natural, meaning), indent=1))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--generate", metavar="HASH")
    for flag in ("--sheet", "--models", "--report", "--show"):
        ap.add_argument(flag, action="store_true")
    a = ap.parse_args()
    rows = load()
    check(rows)
    if a.generate:
        generate(rows, a.generate)
    elif a.sheet or a.models or a.report:
        (sheet if a.sheet else models if a.models else report)(rows)
    else:
        low, high = estimate(rows)
        if a.show:
            for s in rows:
                for arm in ARMS:
                    print(f"\n===== {s['id']} {arm}\n{first_prompt(s, arm)[1]['content']}")
        print(f"{len(rows)} situations, {len(rows) * 2} messages. Expected cost ${low:.2f}, at most ${high:.2f}, cap ${CAP:.2f}. Nothing was called.")
        print("fingerprint to approve:", fingerprint(rows))


if __name__ == "__main__":
    main()
