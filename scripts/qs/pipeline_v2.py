r"""Generation with the seven states of labels_v2 (run2). Same loop as pipeline.py, which stays as it was for run1:

    spec -> WRITE -> local checks -> BLIND READ -> compare -> accepted | one repair | rejected

What is new (requirement numbers: docs/post_midterm/03_data_plan.md):
- the writer gets descriptions, never state names (D1); the reader gets the guide's rules and returns polarity, time and
  completion separately, and code maps them to a state (D2, D3);
- sampled attributes for deferral, refusal, trigger, directness, opening and the link between matters (D4-D8, D13, D16);
- specs are drawn against quotas over intent x state cells, topic pairs and transitions (D9, D11, D15).
Reused from pipeline.py: models, prices, sources, call cache, run cap, funnel and export.
"""
from __future__ import annotations

import hashlib
import json
import random
import re
import unicodedata
import zlib
from collections import Counter
from itertools import combinations
from pathlib import Path

from scripts.qs import pipeline as v1
from scripts.qs.labels_v2 import (ACTION, ALLOWED, CLOSED, COMPLETION, OUTSIDE, POLARITY, QUIET, STATES, TIME,
                                  TRANSITIONS, TYPE_OF, UNCLEAR, state_of)

# --------------------------------------------------------------------------------------------------
# Specs
# --------------------------------------------------------------------------------------------------
# Relative target of one intent x state cell. New states get more because run1 has none of them.
CELL_WEIGHT = {"ACTIVE": 2.0, "DEFERRED": 1.0, "FULFILLED": 1.0, "UNWANTED": 1.0,
               "CONTESTED": 2.0, "REFUSED_CLOSED": 2.0, "REVERSAL": 2.0}
DEFERRAL = {
    "date": "names a later day or date for it",
    "condition": "wants it once something outside the bank has happened",
    "after_step": "wants it after another step the customer still has to take",
    "vague": "says they will come back to it later, without a date",
}
REFUSAL = {
    "said_no": "someone at the bank said no",
    "impossible": "the bank told the customer that it cannot be done",
    "after_review": "the bank looked into it and rejected the request or claim",
    "rule": "the bank refused because of a rule, deadline or missing document that makes sense for this matter",
}
PROTEST = {
    "disagrees": "The customer thinks the refusal is wrong and wants it done",
    "new_facts": "The customer has new information or a document and wants the refusal reconsidered",
    "obstacle_gone": "The reason for the refusal no longer applies: the message names that reason and what has changed, and the customer asks again",
    "someone_else": "The customer does not accept the answer and wants someone else at the bank to look at it",
}
GIVE_UP = {
    "accepts": "The customer understands the reason and leaves it at that",
    "other_way": "The customer has found another way and wants nothing more done about it",
    "effort": "The customer does not agree but it is not worth more effort, so nothing more should be done about it",
    "no_need": "The customer no longer needs it, so nothing more should be done about it",
}
FINISHED = {
    "thanks": "The customer thanks the bank for it",
    "contrast": "The customer mentions it only to separate it from what is still open",
    "checked": "The customer has seen the result and is satisfied",
}
WHY_UNDO = {
    "mistake": "making the change was a mistake",
    "changed": "the customer's situation has changed since",
    "result": "the customer is unhappy with the result",
}
TRIGGER = {
    "earlier_request": "the customer asked for it or considered it earlier and has changed their mind",
    "bank_offer": "the bank offered it, announced it or asked about it",
    "similar_action": "a related action is being taken and this one must not happen with it",
    "worry": "something the customer saw makes them worry that it might happen",
}
OPENING = {"greeting": "Open with a short greeting.",
           "direct": "Start straight with the point, without a greeting.",
           "context": "Start with a bit of context, without a greeting."}
OPENING_WEIGHT = {"greeting": 0.3, "direct": 0.35, "context": 0.35}
LINK = {"situation": "All matters come from one everyday situation that you choose, for example a trip, a new card or "
                     "moving home.",
        "main": "One matter is the reason for writing and gets most of the words. The others are short additions that "
                "come up naturally."}
ZERO = {"small talk or a friendly remark unrelated to any banking request": 0.2,
        "a thank-you or acknowledgment with no new request": 0.3,
        "a greeting or a check that the line or chat works": 0.2,
        "a remark about the bank or the customer's own banking that asks for nothing and reports no problem": 0.3}


def _pick(options: dict, rng: random.Random):
    return rng.choices(list(options), weights=list(options.values()))[0]


def _detail(state: str, rng: random.Random) -> dict:
    if state == "DEFERRED":
        return {"deferral": rng.choice(list(DEFERRAL))}
    if state in ("CONTESTED", "REFUSED_CLOSED"):
        end = {"protest": rng.choice(list(PROTEST))} if state == "CONTESTED" else {"give_up": rng.choice(list(GIVE_UP))}
        return {"refusal": rng.choice(list(REFUSAL)), **end}
    if state == "FULFILLED":
        return {"finished": rng.choice(list(FINISHED))}
    if state == "REVERSAL":
        return {"why": rng.choice(list(WHY_UNDO))}
    if state == "UNWANTED":
        return {"trigger": rng.choice(list(TRIGGER)), "for_now": rng.random() < 0.15}
    return {}


def has_reason(states: list[str]) -> bool:
    """D11: something in the message explains why the customer writes at all."""
    return not states or any(s not in CLOSED for s in states)


def contradicts(pairs: list[tuple[str, str]]) -> bool:
    """Wanting the account closed while asking for something that only makes sense if it stays open."""
    wanted = {lab for lab, st in pairs if st in ("ACTIVE", "DEFERRED", "CONTESTED")}
    return "terminate_account" in wanted and bool(wanted & {"activate_my_card", "change_pin", "top_up_limits"})


def _base_ok(pairs: list[tuple[str, str]]) -> bool:
    states = [s for _, s in pairs]
    quiet = sum(s in QUIET for s in states)
    return has_reason(states) and not contradicts(pairs) and quiet <= (2 if len(states) == 3 else 1)      # D11, D15


def _neighbours(label: str, state: str) -> list[tuple[int, str]]:
    """(transition index, new state) for every allowed one-state edit."""
    out = []
    for i, (a, b) in enumerate(TRANSITIONS):
        if state in (a, b):
            new = b if state == a else a
            if new in ALLOWED[TYPE_OF[label]]:
                out.append((i, new))
    return out


def build_specs(pool: str, n: int, seed: int, sources, n_pairs: int = 0, families: int = 0,
                prefix: str = "r2", spread: bool = False) -> list[dict]:
    """n standard specs with k by v1.K_SHARES, then n_pairs contrast pairs. The first `families` standard specs with k >= 1
    also get an S and a CF child. Each draw takes the candidate that best fills the cells and topic pairs still behind quota.
    spread (used for the test): take the least used source of a topic, so that repeats are as few as possible."""
    rng = random.Random(seed)
    by_label = {lab: g["source_id"].tolist() for lab, g in sources[sources["pool"] == pool].groupby("label")}
    text = dict(zip(sources["source_id"], sources["text"]))
    ks = [k for k, share in v1.K_SHARES.items() for _ in range(round(share * n))]
    ks = (ks + [2] * n)[:n]
    rng.shuffle(ks)
    cells, pairs, edges, used = Counter(), Counter(), Counter(), Counter()

    def draw(k: int) -> list[tuple[str, str]]:
        best, best_cost = [], None
        for _ in range(200 if k else 0):
            labels = rng.sample(sorted(TYPE_OF), k)
            cand = [(lab, rng.choice(ALLOWED[TYPE_OF[lab]])) for lab in labels]
            if not _base_ok(cand):
                continue
            cost = (sum((cells[c] + 1) / CELL_WEIGHT[c[1]] for c in cand) / k
                    + 0.5 * sum(pairs[p] for p in combinations(sorted(labels), 2)) + rng.random() * 0.1)
            if best_cost is None or cost < best_cost:
                best, best_cost = cand, cost
        return best

    def one(sid: str, k: int, kind: str, family: bool = False) -> dict:
        intents = []
        for lab, st in draw(k):
            fewest = min(used[s] for s in by_label[lab]) if spread else 0
            ref = rng.choice([s for s in by_label[lab] if used[s] == fewest] if spread else by_label[lab])
            used[ref] += 1
            intents.append({"label": lab, "state": st, "source_id": ref, "source_text": text[ref], **_detail(st, rng)})
            cells[(lab, st)] += 1
        pairs.update(combinations(sorted(x["label"] for x in intents), 2))
        spec = {"spec_id": sid, "pool": pool, "kind": kind, "k": k, "intents": intents,
                "style": rng.choice(v1.STYLES), "tone": rng.choice(v1.TONES), "opening": _pick(OPENING_WEIGHT, rng),
                "directness": "indirect" if k and rng.random() < 0.3 else "direct",
                "link": rng.choice(list(LINK)) if k > 1 else None, "zero_kind": _pick(ZERO, rng) if k == 0 else None}
        if k and (family or kind == "pair"):
            options = []
            for x in intents:
                rest = [(y["label"], y["state"]) for y in intents if y is not x]
                for e, new in _neighbours(x["label"], x["state"]):
                    child = [*rest, (x["label"], new)]
                    if has_reason([st for _, st in child]) and not contradicts(child):
                        options.append((edges[e], rng.random(), e, x, new))
            _, _, e, x, new = min(options, key=lambda o: o[:2])
            edges[e] += 1
            detail = _detail(new, rng)
            if "refusal" in detail and "refusal" in x:
                detail["refusal"] = x["refusal"]                       # same refusal, only the customer's answer changes
            spec["target"] = {"label": x["label"], "old": x["state"], "new": new, **detail}
        return spec

    specs, left = [], families
    for i, k in enumerate(ks):
        specs.append(one(f"{prefix}-{pool}-s{i:04d}", k, "standard", k > 0 and left > 0))
        left -= k > 0
    return specs + [one(f"{prefix}-{pool}-c{i:04d}", rng.choice([1, 2, 2, 3]), "pair") for i in range(n_pairs)]


def gated(specs: list[dict], part: str, approved_by: str) -> list[dict]:
    """The full run needs the approval of both team members after they read the first tenth. The tenth is spread over the
    plan, because the first assignments have an untypical mix of states. Its calls are cached, so the full run reuses them
    as long as the prompts do not change."""
    if part == "tenth":
        return [s for s in specs if s["pool"] == "train"][::10]
    if part != "all":
        raise ValueError(f"unknown part {part!r}")
    if not all(name in approved_by for name in ("Shai", "Liza")):
        raise PermissionError("the full run waits until Shai and Liza have approved the first tenth")
    return specs


def child_intents(spec: dict) -> list[dict]:
    """The spec's intents with the target state applied (CF child)."""
    t = spec["target"]
    detail = {k: v for k, v in t.items() if k not in ("label", "old", "new")}
    return [{"label": x["label"], "state": t["new"], **detail} if x["label"] == t["label"] else x
            for x in spec["intents"]]


# --------------------------------------------------------------------------------------------------
# Writer prompts
# --------------------------------------------------------------------------------------------------
UNDO = {
    "activate_my_card": "the new card was activated, and the customer wants it to be inactive",
    "change_pin": "the PIN was changed, and the customer wants the old PIN restored",
    "cancel_transfer": "the bank cancelled the transfer as asked, and the customer now wants it to go through after all",
    "request_refund": "the refund was paid, but the customer was not entitled to it (for example the shop sent a "
                      "replacement, or the refund came twice) and wants the bank to take it back",
    "terminate_account": "the account was closed, so nothing can be paid into or from it at the moment, and the customer wants it reopened",
    "edit_personal_details": "the detail was changed, and the customer wants the earlier one restored",
}
REFUSED_PROBLEM = {
    "declined_card_payment": "the bank refused to look into the declined payment or to change anything about it (the "
                             "declined payment itself is not the refusal)",
    "transaction_charged_twice": "the bank refused to correct the double charge",
    "wrong_amount_of_cash_received": "the bank refused to correct the wrong cash amount",
}


WRITER_ACTION = {**ACTION, "edit_personal_details": "change one personal detail, such as the surname, address or phone number"}


# What the text itself must show, so that the topic does not have to be guessed.
FACTS = {
    "declined_card_payment": "that a card payment was attempted and did not go through",
    "transaction_charged_twice": "that one purchase was charged two times",
    "wrong_amount_of_cash_received": "that a cash machine paid out a different amount than requested",
    "exchange_rate": "that the question is which exchange rate the bank uses",
    "top_up_limits": "that the question is how much or how often the account can be topped up, not just something about topping up",
    "country_support": "that the question is in which countries the bank or card works",
}


def describe(x: dict) -> str:
    """What the writer is told about one matter. No state names, so that they cannot leak into the text."""
    facts = FACTS.get(x["label"])
    how = f". Say this {_way(x)}" if x["state"] in WAYS and x["state"] != "REFUSED_CLOSED" and not x.get("no_hint") else ""
    if x["state"] in AVOID and x.get("finished") != "thanks":
        how += f"; avoid {AVOID[x['state']]}"
    return _situation(x) + how + (f". The text itself must show {facts}, in the customer's own words, without inventing a second "
                            "incident to explain it, also when the matter is already settled" if facts else "")


# One wording would become a cue for the state: with a single instruction, 23 of 23 dropped refusals said "I'm leaving that
# there", and 9 of 9 reversals said "again" or "back". So every matter gets its own way to say the telling part. The hints
# mostly describe a way instead of quoting one, because the writer copies quoted words.
WAYS = {
    "REFUSED_CLOSED": (
        "as something like \"I won't take it any further\"", 'as something like "fair enough, I accept that"',
        'as something like "I\'ll leave it"', 'as something like "it isn\'t worth arguing about"',
        'as something like "I can live with that"', 'as something like "I\'ve made my peace with that"',
        'as something like "I\'ve stopped asking for it"', 'as something like "no need to look at it again"'),
    "CONTESTED": (
        "as a plain request to get it done after all, without asking for a review",
        "as a question whether the bank would change its answer", "as a statement that the customer does not accept the answer",
        "as a request that a manager or a colleague decides", "by asking the bank to put this right",
        "by saying what the customer expects to happen now", "by saying that the customer insists on it",
        "as a wish to appeal or to file an objection"),
    "FULFILLED": (
        "by naming the result the customer can see", "by saying when or how the bank did it", "with a short word of praise",
        "by saying that it works or is clear now", "as a half sentence on the way to something else",
        "by saying that the customer needs nothing more on it", "by confirming that it arrived or went through",
        "by saying what the customer could do thanks to it"),
    "REVERSAL": (
        "by asking to undo it", "by naming the earlier situation the customer wants to have", "by asking to cancel that change",
        "by saying that it should not have been done and must be put right", "by asking whether it can still be reversed",
        "by saying how things should be from now on", "by asking to return to how it was", "by saying that the change must not stand"),
    "DEFERRED": tuple(f'using the word "{w}" if a time or step has to be linked' for w in (
        "after", "once", "when", "as soon as", "later", "from ... on", "first", "not before")),
}
AVOID = {"CONTESTED": '"look at it again", "review it again" or "someone else"', "FULFILLED": '"sorted" and "thanks for"',
         "REVERSAL": '"changed my mind"; use "again" or "back" only if the sentence needs it'}


def _way(x: dict) -> str:
    """The same matter always gets the same way; its rewording (S) gets the next one."""
    key = f"{x['label']}|{x.get('source_id')}|{x.get('give_up')}" if x["state"] == "REFUSED_CLOSED" else \
        f"{x['label']}|{x['state']}|{x.get('source_id')}|{x.get('protest') or x.get('finished') or x.get('why') or x.get('deferral')}"
    ways = WAYS[x["state"]]
    way = ways[(zlib.crc32(key.encode()) + x.get("reworded", 0)) % len(ways)]
    if TYPE_OF[x["label"]] == "problem" and way.endswith("is clear now"):
        return "by saying that the bank corrected it"                       # "that's clear now" does not say it was solved
    return way


def _situation(x: dict) -> str:
    lab, st, kind = x["label"], x["state"], TYPE_OF[x["label"]]
    act = WRITER_ACTION[lab]
    if st == "ACTIVE":
        return {"action": f"the customer wants the bank to {act}, and it has not been done yet",
                "problem": f"the problem is unsolved and the customer wants the bank to {act}",
                "info": f"the customer wants the bank to {act}"}[kind]
    if st == "DEFERRED":
        return (f"the customer will want the bank to {act}, but explicitly not now: the customer {DEFERRAL[x['deferral']]}. "
                "The matter itself is postponed; it is not a question asked now about the future")
    if st == "FULFILLED":
        did = {"action": "done it", "problem": "solved it", "info": "answered"}[kind]
        return f"the customer had wanted the bank to {act}; the bank has {did} and nothing more is needed. {FINISHED[x['finished']]}"
    if st in ("CONTESTED", "REFUSED_CLOSED"):
        no = REFUSED_PROBLEM.get(lab, f"the bank refused to {act}")
        end = PROTEST[x["protest"]] if st == "CONTESTED" else GIVE_UP[x["give_up"]]
        drop = "" if st == "CONTESTED" else (
            ". The message must say both things about this matter: that the bank said no, "
            f"and that the customer gives up on it. Giving up is said {_way(x)}, not with another set phrase")
        return (f"{no}: {REFUSAL[x['refusal']]}. The message says that it was the bank who refused, not only that it did not "
                f"work. {end}{drop}")
    if st == "UNWANTED":
        soft = ('The customer may say "for now", "at the moment" or "not yet", but does not ask for it at a later time'
                if x["for_now"] else 'Do not write "for now", "at the moment" or "not yet"')
        keep = (". The customer is content without the money and says why; they do not dispute the payment"
                if lab == "request_refund" else "")
        return (f"the customer does not want the bank to {act}, and it has not been done. It comes up because "
                f"{TRIGGER[x['trigger']]}; the message makes this clear. {soft}{keep}")
    return UNDO[lab] + ("" if lab == "request_refund" else f". Reason: {WHY_UNDO[x['why']]}") + (
        ". The message says that this has already happened; that the customer once asked for it is not enough")    # REVERSAL


def _matters(intents: list[dict], with_source: bool = True) -> str:
    out = []
    for n, x in enumerate(intents, 1):
        line = f"{n}. `{x['label']}`: {describe(x)}."
        if with_source and x.get("source_text"):
            line += f' A real customer on this topic (topic only; do not copy its wording): "{x["source_text"]}"'
        out.append(line)
    return "\n".join(out)


RULES = ("Rules:\n"
         "- Write as this customer would really write. Every matter needs a believable reason to be in the message.\n"
         "- Raise exactly the listed matters. No other request, question, complaint or problem for the bank.\n"
         "- The reader must be able to tell from the text alone what the customer wants, when, and what the bank has "
         "already done or refused. Say it the way people do, not as a status report, and vary the wording.\n"
         "- The descriptions are notes for you. Do not repeat their phrases; give the concrete detail instead (which "
         "document, what went wrong, what changed). Do not mention things that did not happen, such as a refusal nobody gave.\n"
         "- The facts must fit together: times, reasons and the other matters must not contradict each other.\n"
         "- Do not call a matter the only, last or one thing the customer needs, and do not count the matters.\n"
         '- Do not add "now", "still" or "at the moment" to a request just to show that it is current. No urgency words '
         "unless the situation needs them.\n"
         "- Do not use the topic names as set phrases.\n"
         "- Do not mention being on a call or in a chat. 8 to 80 words.")
FORMAT = ('Return JSON: {"outcome": "ok" or "infeasible", "message": "...", "intents": [{"label": "...", "evidence": '
          '"exact contiguous quote from the message"}], "reason": "..."}. List exactly the assigned matters (an empty '
          "list for none). The quote must show what the customer wants and, if the bank refused or finished something, "
          'the words that say so; it may span sentences. Use "infeasible" with a short reason if no real customer would '
          "write this.")


def _wrap(task: str) -> list[dict]:
    return [{"role": "system", "content": v1.WRITER_SYSTEM},
            {"role": "user", "content": f"{task}\n\n{RULES}\n\n{FORMAT}"}]


def writer_prompt(spec: dict) -> list[dict]:
    head = f"Write one {spec['style']} to the bank in a {spec['tone']} tone. {OPENING[spec['opening']]}"
    if spec["k"] == 0:
        return _wrap(f"{head}\nIt contains NO banking request, question or problem: {spec['zero_kind']}.")
    if spec["directness"] == "indirect":
        head += (" The customer is indirect: they describe their situation and what they need instead of giving "
                 "instructions, but their wish is still clear.")
    if spec["link"]:
        head += " " + LINK[spec["link"]]
    return _wrap(f"{head}\nThe message raises these matters, in any natural order:\n{_matters(spec['intents'])}")


def _copy_rule(keep: list[str]) -> str:
    return ("\n\nThese parts are not about the changed matter. Copy each of them word for word into the new message:\n"
            + "\n".join(f'- "{x}"' for x in keep)) if keep else ""


def edit_prompt(base_msg: str, spec: dict, mode: str, intents: list[dict], keep: list[str] = ()) -> list[dict]:
    if mode == "S":
        task = ("Rewrite this customer message with clearly different wording and sentence structure. Keep the same facts "
                "and the same matters, add no fact, and keep what the customer wants, when, and what the bank did.")
    else:
        t = next(x for x in intents if x["label"] == spec["target"]["label"])
        task = (f"Edit this customer message so that only the matter `{t['label']}` changes. In the new version, "
                f"{describe(t)}. Rewrite what is said about that matter, including its reason and background, so that "
                "the new version makes sense on its own. Keep the same people, purchases, amounts and dates unless the change "
                "requires otherwise. " + ("This is the only matter, so you may rewrite the whole message." if len(intents) == 1
                                          else "Copy the sentences about everything else word for word. "
                                          "Nothing of the old situation of the changed matter may remain."))
    return _wrap(f'{task}\n\nOriginal message: "{base_msg}"\n\nThe new message raises exactly these matters:\n'
                 f"{_matters(intents, with_source=False)}{_copy_rule(keep)}")


def repair_prompt(message: str, intents: list[dict], issues: list[str], keep: list[str] = ()) -> list[dict]:
    task = (f"It should raise exactly these matters:\n{_matters(intents, with_source=False)}" if intents else
            "It should contain NO banking request, question or problem.")
    return _wrap(f'Customer message: "{message}"\n\n{task}\n\nProblems found:\n' + "\n".join(f"- {i}" for i in issues)
                 + "\n\nFix only what causes these problems and keep the rest. Make the meaning clear the way a real "
                   "customer would, not with a status phrase." + _copy_rule(keep))


# --------------------------------------------------------------------------------------------------
# Blind reader
# --------------------------------------------------------------------------------------------------
READER_RULES = """For each matter answer three questions:
- polarity: "want" = the customer wants the action, or wanted it in the past; "not_want" = the customer does not want it, or wants it undone.
- time, when the customer wants the bank to act: "now"; "later" = at a later time, step or condition; "past" = nothing is wanted any more.
- completion, what has happened to the named action: "open" = not done, or no answer yet; "refused" = the bank said no; "done".
Use "unclear" for a value the text does not settle.

Rules:
1. A banking word in passing, or background to another request, is not a matter. A matter the customer presents as settled is one. An unsolved problem the customer reports is wanted now. General thanks or praise that names no action from the list is not a matter. One request that the customer changes or corrects is one entry, with the final wish. Only two different events, such as two transfers, get two entries of the same action. Asking for the usual confirmation of a requested action is part of that action, not a matter; a separate document, or chasing a confirmation that never came, is "other".
2. If undoing one thing is a different action on the list, use that action: stopping a sent payment is cancel_transfer, want / now / open. Going back on a change already made under the same action is not_want / now / done (a new PIN put back to the old one, a closed account reopened, a cancelled transfer sent after all). The text must show that the change was made: taking back a request that may not have been carried out is not_want / now / open. This holds whoever made the change, customer or bank, asked for or not: the change itself is done, only its undoing is still open. Correcting a mistake in the new value, or asking for yet another value, is a new request: want / now / open.
3. The current wish counts: "I was going to close it but I'm staying" is not_want / now / open. After a refusal, a customer who accepts it, gives up or no longer needs the action is want / past / refused.
4. A past date is not past time: "I asked on Monday and I'm still waiting" is want / now / open.
5. "refused" needs a stated no from the bank. "We can't" is a no. So is a finished investigation that rejects the claim, even if the customer accepts the reason. If the customer only wanted an answer and got it, it is done. Silence, delay and technical errors are open. So is something the customer finds impossible on their own, such as a missed deadline, when the message does not say that the bank said no. If the customer asks again after a refusal, even with new documents, it is one matter: want / now / refused.
6. In declined_card_payment the declined payment is the problem itself, not a refusal.
7. Not needed and never done is not_want / now / open. Finished, with nothing more needed, is want / past / done.
8. "later" needs a stated later time, step or condition for the action, or "I'll come back to it". But an explicit "don't do it (yet)" wins over a promise to come back: unless the customer asks for the action at that later time, it is not_want / now / open. A question asked now about a future event is now.
9. When "not yet", "for now" or "at the moment" limits the customer's own wish, and the action is not requested for a later time, step or condition, it is not_want / now / open. When the words describe progress ("you haven't changed it yet, please do"), the request is want / now / open."""


def reader_prompt(message: str) -> list[dict]:
    actions = "\n".join(f"- {lab}: {act}" for lab, act in ACTION.items())
    return [{"role": "system", "content": "You analyse messages from bank customers. You return only valid JSON."},
            {"role": "user", "content":
                "Read this customer message to a bank. A matter is an action or answer the customer wants, wanted, or "
                "explicitly does not want from the bank. Find every matter (usually 0 to 3) and name it with the action "
                f'from this list, or "other" for a real matter that is not in the list:\n{actions}\n\n{READER_RULES}\n\n'
                "For each matter also judge the topic: \"stated\" if the words of the message alone show that it is this action; "
                "\"guessed\" if the same words could just as well be about something else. \"You answered my question about "
                "topping up\" does not show that the question was about limits, and \"the card payment I raised earlier\" does "
                "not show that the payment was declined. The words need not name the action.\n\n"
                "Then judge naturalness: would a real customer plausibly send this, with a clear purpose and consistent "
                "facts? Answer pass, questionable (facts that contradict each other, such as \"the only thing I need\" next to a second request or payments running through a closed account, or a wish that makes no sense without an "
                "explanation) or implausible, with a short reason. Do not mark a message down for being unusual, informal "
                "or about something a shop would normally handle.\n\n"
                f'Message: "{message}"\n\n'
                'Return JSON: {"matters": [{"label": "...", "evidence": "exact quote", "topic": "stated|guessed", '
                '"polarity": "want|not_want|unclear", "time": "past|now|later|unclear", '
                '"completion": "refused|open|done|unclear", '
                '"refusal": "exact words that report the bank saying no; empty unless completion is refused", '
                '"refused_by": "bank|other; empty unless completion is refused"}], '
                '"naturalness": "pass|questionable|implausible", "naturalness_reason": "..."}'}]


# --------------------------------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------------------------------
REFUSAL_WORDS = re.compile(
    r"n['’]t\b|\bno\b|\bnot\b|\bcannot\b|\bunable\b|\bimpossible\b|refus|reject|den(?:y|ied)|turn(?:ed|ing)\b.{0,60}\b(?:down|away)|"
    r"declin|against|\b(?:you|bank|branch|agent|team|told|said|decided|found|ruled)\b.{0,60}\b(?:valid|correct)\b|dismiss|\bruled\b|too late|\bnothing\b", re.I)


NEGATION = re.compile(r"n't\b|\b(?:not|no|never|none|nobody|nothing|cannot|without|unless|refus\w*|reject\w*|declin\w*|den(?:y|ied))\b")


# Who refused, or a verb that only fits a decision. "It couldn't be activated" alone may also be a technical failure.
BANK_SAID_NO = re.compile(r"\b(?:you|bank|branch|agent|team|support|someone|they|adviser|advisor|staff|told|said)\b|refus|reject|"
                          r"den(?:y|ied)|turn(?:ed|ing)\b.{0,60}\b(?:down|away)|declin|dismiss|\bruled\b", re.I)


# The reader sometimes quotes the reason ("the invoice had already been paid") instead of the no in the same sentence.
CLEAR_NO = re.compile(r"\brefus|\breject|\bden(?:y|ied)|\bturn(?:ed|ing)\b.{0,60}\b(?:down|away)\b", re.I)


def sentences(text: str) -> list[str]:
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+", text.strip()) if x.strip()]


def _plain(s: str) -> str:
    """Case, punctuation and Unicode form do not matter; every word does."""
    return " " + " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC", s).replace("’", "'").lower())) + " "


def _parts(quote: str) -> list[str]:
    return [p for p in (_plain(q) for q in re.split(r"\.{3}|…", quote)) if p.strip()]


def protected(old: str, reading: dict, target: str) -> list[str]:
    """An edit may change only the target matter. Returns the parts of the message about the other matters, which must stay
    word for word. A sentence that no quote touches ("Please get that sorted anyway.") belongs to the matter before it, or
    to the first matter if it opens the message. In a sentence shared with the target, only the quote of the other matter
    must stay. Limit: a sentence after the target that is silently about another matter is not recognised."""
    quotes = {True: [], False: []}
    for m in reading["matters"]:
        quotes[m.get("label") == target] += [(q.strip(), _plain(q)) for q in re.split(r"\.{3}|…", m["evidence"]) if _plain(q).strip()]
    if not quotes[False]:
        return []
    rows = []
    for sent in sentences(old):
        text = _plain(sent)
        others, mine = ([(q, w) for q, w in quotes[side] if w in text or text in w] for side in (False, True))
        rows.append((sent, text, others, mine))
    keep, owner = [], next((bool(mine) for *_, others, mine in rows if others or mine), True)
    for sent, text, others, mine in rows:
        if others or mine:
            owner = bool(mine)
        if not owner:
            keep.append(sent)
        elif others:
            keep += [q for q, w in others if w in text and not any(w in t or t in w for _, t in mine)]
    return keep


def changed_elsewhere(old: str, new: str, reading: dict, target: str) -> list[str]:
    return [x for x in protected(old, reading, target) if _plain(x) not in _plain(new)]


def _in_text(quote, msg: str) -> bool:
    """Exact quote, except for curly quotes. Parts joined with '...' must appear in order, and the words left out must
    not contain a negation, because leaving one out reverses the meaning."""
    if not isinstance(quote, str):
        return False
    plain = lambda s: s.replace("’", "'").replace("“", '"').replace("”", '"').lower()  # noqa: E731
    text, end = plain(msg), None
    if plain(quote).strip() and plain(quote).strip() in text:
        return True
    parts = [p.strip() for p in re.split(r"\.{3}|…", plain(quote)) if p.strip()]
    for part in parts:
        start = text.find(part, end or 0)
        if start < 0 or (end is not None and NEGATION.search(text[end:start])):
            return False
        end = start + len(part)
    return bool(parts)


def local_checks(obj: dict | None, expected: list[dict], anchors: list[str]) -> list[str]:
    """Deterministic checks of a writer output (empty list = pass)."""
    if obj is None:
        return ["output was not valid JSON"]
    if obj.get("outcome") == "infeasible":
        return [f"INFEASIBLE: {obj.get('reason', '')}"]
    msg = obj.get("message")
    if not isinstance(msg, str) or not msg.strip():
        return ["no message text"]
    issues, state = [], {x["label"]: x["state"] for x in expected}
    listed = [x if isinstance(x, dict) else {} for x in obj.get("intents") or []]
    if Counter(x.get("label") for x in listed) != Counter(list(state)):
        issues.append(f"the listed matters {[x.get('label') for x in listed]} differ from the assignment {list(state)}")
    for x in listed:
        ev = x.get("evidence")
        if not _in_text(ev, msg):
            issues.append(f"evidence for {x.get('label')} is not an exact quote")
        elif state.get(x.get("label")) in ("CONTESTED", "REFUSED_CLOSED") and not REFUSAL_WORDS.search(ev):
            issues.append(f"the quote for `{x['label']}` does not contain the bank's refusal")                    # D10
    if any(c.isalpha() and c > "\u024F" for c in msg):                       # emoji are fine; the language is not checked
        issues.append("the message contains letters from another script")
    words = len(msg.split())
    if not 6 <= words <= 90:
        issues.append(f"length {words} words (allowed 6-90)")
    if any(v1.jaccard(msg, a) >= 0.6 for a in anchors):
        issues.append("too close to a source example")
    return issues


def read_state(m: dict) -> str:
    """State of one matter in a blind reading; 'unclear' and 'OUTSIDE' never match an assignment."""
    vals = [str(m.get(d) or UNCLEAR).strip().lower() for d in ("polarity", "time", "completion")]
    if any(v not in (*allowed, UNCLEAR) for v, allowed in zip(vals, (POLARITY, TIME, COMPLETION))):
        return OUTSIDE
    return state_of(m["label"], *vals)


def same_text(a: str, b: str) -> bool:
    """Equal apart from case, spacing, punctuation and Unicode form. Every word counts, so a lost "not" is a difference."""
    return _plain(a) == _plain(b)


def valid_reading(reading: dict | None, message: str) -> bool:
    """A usable answer: known values only, quotes that are really in the message, and a quoted refusal for 'refused'.
    Anything else is a fault of the reader, not of the message, and must never lead to acceptance."""
    if not isinstance(reading, dict) or not isinstance(reading.get("matters"), list):
        return False
    if reading.get("naturalness") not in ("pass", "questionable", "implausible"):
        return False
    for m in reading["matters"]:
        if not isinstance(m, dict) or not _in_text(m.get("evidence"), message):
            return False
        if m.get("label") in TYPE_OF:
            if any(m.get(d) not in (*known, UNCLEAR) for d, known in
                   (("polarity", POLARITY), ("time", TIME), ("completion", COMPLETION))):
                return False
            if m.get("topic") not in ("stated", "guessed"):
                return False
            if m["completion"] == "refused" and (not _in_text(m.get("refusal"), message)
                                                 or m.get("refused_by") not in ("bank", "other")):
                return False
    return True


# The quote must name the thing itself: "you said no to my new card" may be about issuing it, and "that's clear now" does
# not say that a wrong cash amount was corrected or explained.
NAMES_IT = {"activate_my_card": re.compile(r"activ|\bswitch|\bturn(?:ed|ing)?\b.{0,20}\b(?:on|off)\b|unlock|enabl", re.I)}
SOLVED = re.compile(r"fix|sort|correct|solv|settled|refund|credit|return|paid back|repaid|remov|revers|put\b.{0,15}\bright|"
                    r"dealt|taken care|explain|explanation|answer|clarif|help", re.I)


def compare(reading: dict | None, expected: list[dict], message: str = "") -> list[str]:
    """Blind reading against the assignment. With the message, a refusal must also come from the bank in its own sentence. Issues are phrased for the repair (empty list = match)."""
    if reading is None or not isinstance(reading.get("matters"), list):
        return ["READER_FAILED"]
    issues, want, got = [], {x["label"]: x["state"] for x in expected}, {}
    for m in (m for m in reading["matters"] if isinstance(m, dict)):
        lab = m.get("label")
        if lab not in TYPE_OF:
            issues.append(f"the reader found an extra banking matter outside the assignment: \"{m.get('evidence', '')}\"")
        elif lab in got:
            issues.append(f"the reader counted `{lab}` twice")
        else:
            got[lab] = m
    for lab, state in want.items():
        if lab not in got:
            issues.append(f"the reader did not find the matter `{lab}` ({ACTION[lab]})")
        elif read_state(got[lab]) != state:
            read = " / ".join(str(got[lab].get(d)) for d in ("polarity", "time", "completion"))
            issues.append(f"the matter `{lab}` should be {' / '.join(STATES[state])} but was read as {read}")
    for lab, m in got.items():
        if m.get("topic") == "guessed":
            issues.append(f"the text does not show that one matter is `{lab}` ({ACTION[lab]}); the same words could be about something else")
        said = m.get("refusal") or ""
        where = " ".join(x for x in sentences(message) if any(q in _plain(x) or _plain(x) in q for q in _parts(said)))
        if m.get("completion") == "refused" and (m.get("refused_by") != "bank" or not (REFUSAL_WORDS.search(said) or CLEAR_NO.search(where))
                                                 or (message and not BANK_SAID_NO.search(where))):
            issues.append(f"the text does not show that the bank itself refused `{lab}`")
        if lab in want and lab in NAMES_IT and not NAMES_IT[lab].search(m.get("evidence") or ""):
            issues.append(f"the text does not name the action of `{lab}` ({ACTION[lab]}); say it in plain words")
        if want.get(lab) == "FULFILLED" and TYPE_OF[lab] == "problem" and not SOLVED.search(m.get("evidence") or ""):
            issues.append(f"the text does not say that the bank solved `{lab}`; say what the bank did, for example that it corrected the amount")
    issues += [f"the reader found an unintended matter `{lab}` ({ACTION[lab]})" for lab in got if lab not in want]
    if reading.get("naturalness") != "pass":
        issues.append(f"the message reads as {reading.get('naturalness')}: {reading.get('naturalness_reason', '')}")
    return issues


# Remarks of the people who read the messages. A remark belongs to one exact text, so it changes nothing else.
NOTES_FILE = Path(__file__).with_name("review_notes.json")
DEV_NOTES_FILE = v1.OUT / "review_notes_dev.json"      # git-ignored: remarks quote the message, and dev stays unseen


def review_note(item_id: str, message: str) -> str | None:
    notes = [n for f in (NOTES_FILE, DEV_NOTES_FILE) if f.exists() for n in json.loads(f.read_text(encoding="utf-8"))]
    return next((n["note"] for n in notes if n["item_id"] == item_id and same_text(n["message"], message)), None)


# --------------------------------------------------------------------------------------------------
# Run
# --------------------------------------------------------------------------------------------------
class Run(v1.Run):
    """v1.Run (cache, caps, threads, results.jsonl) with the prompts and checks above."""

    # The reader's hidden reasoning counts as output and sometimes never ends (3 of 43 readings in the first trial, one
    # even at 6,000 tokens), so an unusable reading gets up to two new attempts with other seeds. It is not a content repair.
    READER_CFG = {**v1.READER, "params": {**v1.READER["params"], "max_tokens": 4000}}

    def read(self, op_id: str, message: str) -> dict | None:
        prompt = reader_prompt(message)
        for op in (op_id, f"{op_id}:retry", f"{op_id}:retry2"):
            reading = self.call(op, "reader", prompt)
            if valid_reading(reading, message):
                return reading
        return None

    def call(self, op_id: str, role: str, messages: list[dict]) -> dict | None:
        """The cache key includes the prompt, model and settings, so a changed prompt never returns old text."""
        cfg = v1.WRITER if role == "writer" else self.READER_CFG
        key = json.dumps([messages, cfg["model"], cfg["params"]], sort_keys=True)
        return super().call(f"{op_id}#{hashlib.sha256(key.encode()).hexdigest()[:8]}", role, messages)

    def make_message(self, item_id: str, first_prompt: list[dict], expected: list[dict], anchors: list[str],
                     original: str | None = None, keep: list[str] = ()) -> dict:
        """original: the message that this one rewrites or edits; the new text must differ from it.
        keep: for an edit, the parts about other matters that must stay word for word.
        An accepted text with a remark from the review is written once more with that remark and checked in the same way."""
        trace = self._attempt(item_id, first_prompt, expected, anchors, original, keep)
        for n in range(1, 4):                                       # a rewritten text may get a remark of its own
            note = review_note(item_id, trace["message"]) if trace["status"] == "accepted" else None
            if not note:
                break
            # From the second remark on, the hint how to say it is left out, because it can cause the very problem.
            plain = expected if n == 1 else [{**x, "no_hint": True} for x in expected]
            again = self._attempt(f"{item_id}:review{n if n > 1 else ''}", repair_prompt(trace["message"], plain, [note], keep), plain,
                                  anchors, original, keep)
            trace = {**again, "item_id": item_id, "versions": trace["versions"] + again["versions"], "review_note": note}
        return trace

    def _attempt(self, item_id: str, first_prompt: list[dict], expected: list[dict], anchors: list[str],
                 original: str | None, keep: list[str]) -> dict:
        public = [{"label": x["label"], "state": x["state"]} for x in expected]
        trace = {"item_id": item_id, "expected": public, "versions": []}
        obj = self.call(f"{item_id}:write", "writer", first_prompt)
        for version in range(2):
            issues, reading = local_checks(obj, expected, anchors), None
            if not issues and original and same_text(obj["message"], original):
                issues = ["the new message is the same text as the original; it must be changed as described"]
            if not issues:
                issues = [f'this part is not about the changed matter and must be copied word for word: "{x}"'
                          for x in keep if _plain(x) not in _plain(obj["message"])]
            if not issues:
                reading = self.read(f"{item_id}:read:v{version}", obj["message"])
                issues = compare(reading, expected, obj["message"])
            message = (obj or {}).get("message")
            trace["versions"].append({"message": message, "writer_intents": (obj or {}).get("intents"),
                                      "reading": reading, "issues": issues})
            if not issues:
                trace.update(status="accepted", message=message, repaired=version == 1,
                             flags=v1.label_copy_flags(message, public))
                return trace
            if version == 1 or not message or any(i.startswith(("INFEASIBLE", "READER_FAILED")) for i in issues):
                break
            obj = self.call(f"{item_id}:repair", "writer", repair_prompt(message, expected, issues, keep))
        trace.update(status="rejected", message=None, repaired=len(trace["versions"]) > 1)
        return trace

    def process_spec(self, spec: dict) -> dict:
        out = {"spec": spec, "base": None, "S": None, "CF": None}
        anchors = [x["source_text"] for x in spec["intents"]]
        out["base"] = base = self.make_message(spec["spec_id"], writer_prompt(spec), spec["intents"], anchors)
        if base["status"] != "accepted" or "target" not in spec:
            return out
        for mode in ("CF",) if spec["kind"] == "pair" else ("S", "CF"):
            intents = [{**x, "reworded": 1} for x in spec["intents"]] if mode == "S" else child_intents(spec)
            keep = [] if mode == "S" else protected(base["message"], base["versions"][-1]["reading"], spec["target"]["label"])
            out[mode] = self.make_message(f"{spec['spec_id']}:{mode}", edit_prompt(base["message"], spec, mode, intents, keep),
                                          intents, anchors, base["message"], keep)
        return out
