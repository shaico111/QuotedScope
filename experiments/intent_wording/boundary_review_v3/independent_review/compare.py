"""Reproduce a development-only comparison with the v3 author review. Run from repository root."""

import hashlib
import json
from collections import Counter
from pathlib import Path

from experiments.synthetic_transfer import smoke
from scripts.qs.labels_v2 import ALLOWED, TYPE_OF

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent
ROOT = SOURCE.parents[1]
GUIDE = ROOT / "docs/annotation_guide_v2.md"
GUIDE_HASH = "120cd53010453de44e4053dbb7f0497336b370b639bf2b2e3aec9154cb563c59"
PACKET_HASH = "028c907183d47c8112eea5ba7c0c58b4d3a84f5d9b2848d6c942e5b368e3434f"


def require(test, message):
    if not test:
        raise ValueError(message)


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def dump_jsonl(rows):
    return "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def baseline():
    require(hashlib.sha256(GUIDE.read_bytes()).hexdigest() == GUIDE_HASH, "Guide has changed")
    cases = smoke.contrast_rows(include_controls=True)
    packet = smoke.blind(cases, 20270101, "contrast")
    payload = "".join(json.dumps(r, ensure_ascii=True) + "\n" for r in packet).encode()
    require(hashlib.sha256(payload).hexdigest() == PACKET_HASH, "Blind texts or IDs have changed")
    lookup = {r["message"]: r["record_id"] for r in packet}
    require(len(lookup) == len(cases) == 58, "Non-unique blind message")
    pairs = json.loads((SOURCE / "intent_contrasts.json").read_text(encoding="utf-8"))["pairs"]
    pairs.append(json.loads((SOURCE / "timing_refund_review.json").read_text(encoding="utf-8"))["contrast"])
    by_target = {pair["target"]: (n, next(iter(pair["keep"]))) for n, pair in enumerate(pairs, 1)}
    result = []
    for n, case in enumerate(cases):
        name = case["record_id"]
        topic = "request_refund" if name.startswith("pottery-") else name.split("-")[0]
        pair, neighbour = by_target[topic]
        keys = [{"labels": r["expected"], "other": r["other"]}
                for r in case.get("candidate_readings", [case])]
        require(len({k["labels"][neighbour] for k in keys}) == 1, "Unstable neighbour")
        require(all(set(k["labels"]) <= {topic, neighbour} for k in keys), "Unexpected key")
        require((case["expected"] is None) == (len(keys) > 1), "Bad ambiguity marker")
        result.append(dict(record_id=lookup[case["message"]], case_id=name, pair=pair,
                           role="member" if n < 24 else "control", message=case["message"],
                           target=topic, neighbour=neighbour, options=keys,
                           withheld=case.get("include_in_scoring") is False))
    return sorted(result, key=lambda row: row["record_id"])


def read_labels(row, message):
    rid = row["record_id"]
    require(row["naturalness"] in ("ok", "not ok"), rid + " invalid naturalness")
    require(type(row["uncertain"]) is bool and isinstance(row["note"], str), rid + " invalid note")
    require(isinstance(row["intents"], list), rid + " invalid intents")
    labels, other = {}, 0
    for item in row["intents"]:
        evidence = item["evidence"]
        require(isinstance(evidence, list) and evidence and
                all(isinstance(s, str) and s.strip() and s in message for s in evidence),
                f"{rid} invalid evidence {evidence!r}")
        label, state = item["label"], item["state"]
        if label == "other":
            require(state is None, rid + " other cannot have a state")
            other += 1
        else:
            require(label not in labels and label in TYPE_OF, rid + " invalid or repeated label")
            require(state in (*ALLOWED[TYPE_OF[label]], "unclear"), rid + " invalid state")
            labels[label] = state
    return labels, other


def compare(plan, reader):
    ids = [r["record_id"] for r in reader]
    require(len(set(ids)) == len(ids) == len(plan), "Check ID counts")
    require(set(ids) == {r["record_id"] for r in plan}, "Unexpected or missing ID")
    by_id = {r["record_id"]: r for r in reader}
    for r in plan:
        item = by_id[r["record_id"]]
        labels, other = read_labels(item, r["message"])
        options = r["options"]
        matches = [k for k in options if k["labels"] == labels]
        same = any(len(k["other"]) == other for k in matches)
        neighbour = r["neighbour"]
        target = r["target"]
        yield dict(**r, reader=item, labels=labels, other_count=other, open_key=len(options) > 1,
                   in_scope_match=bool(matches), including_other=same,
                   target_match=any(k["labels"].get(target) == labels.get(target) for k in options),
                   neighbour_match=labels.get(neighbour) == options[0]["labels"][neighbour],
                   extra_labels=sorted(set(labels) - {neighbour, target}))


def summary(rows):
    return dict(messages=len(rows), topic_states=sum(r["in_scope_match"] for r in rows),
                with_other_count=sum(r["including_other"] for r in rows),
                target=sum(r["target_match"] for r in rows), neighbour=sum(r["neighbour_match"] for r in rows),
                uncertain=sum(r["reader"]["uncertain"] for r in rows),
                not_ok=sum(r["reader"]["naturalness"] == "not ok" for r in rows))


def run():
    plan = read_jsonl(HERE / "author_v3.jsonl")
    require(plan == baseline(), "Author keys changed since the review")
    rows = list(compare(plan, read_jsonl(HERE / "reader.jsonl")))
    require(Counter(r["pair"] for r in rows if r["role"] == "member") ==
            Counter({i: 2 for i in range(1, 13)}), "Invalid pair coverage")
    return rows


if __name__ == "__main__":
    rows = run()
    for name, selection in (
        ("Single proposed key", [r for r in rows if not r["open_key"]]),
        ("Single, no explicit exclusion", [r for r in rows if not r["open_key"] and not r["withheld"]]),
        ("Single, explicitly excluded", [r for r in rows if not r["open_key"] and r["withheld"]]),
        ("Multiple readings, compatibility only", [r for r in rows if r["open_key"]]),
    ):
        print(name, summary(selection))
    print("All rows, neighbour retained", sum(r["neighbour_match"] for r in rows), "of", len(rows))
    same_pairs = []
    for n in range(1, 13):
        first, second = [r for r in rows if r["pair"] == n and r["role"] == "member"]
        if first["labels"].get(first["target"]) == second["labels"].get(second["target"]):
            same_pairs.append(n)
    print("Pairs with equal target readings", same_pairs)
    for r in rows:
        if (r["open_key"] or not r["including_other"] or r["reader"]["uncertain"]
                or r["reader"]["naturalness"] != "ok"):
            print(r["record_id"], r["case_id"], r["labels"], "other", r["other_count"],
                  r["reader"]["naturalness"], r["reader"]["note"])
