"""QuotedScope generation v2 (prompt prompts/generate_v2.txt): renderer, deterministic checks, flag propagation.

Approved for the eligibility pilot (reports/task3/final_generation_protocol_proposal.md + the team's final review,
2026-12-06). Differences from v1 (scripts/qs/generation.py), which stays untouched for the record:
- no cue suggestions in GENERATE / REWORD_EDIT / CONTRAST_EDIT; states are given by meaning
  (DECLINED names the refusable action from configs/refusable_actions.yaml; DONE needs a reason to mention it;
  LATER says what is postponed and why; NOW may be implicit);
- two topic references per intent (two source utterances of the label, same pool), framed as references only;
- controlled cues are an explicit, separate mechanism: an intent may carry `controlled_cue` (an exact phrase that must
  appear in that intent's evidence span). Used for controlled temporal-cue coverage and for reserved-cue TEST examples;
- implicit NOW is a per-intent flag, checked only inside that intent's evidence span, and only against explicit
  urgency or REQUESTED timing (historical context such as "declined today" or "last week" is allowed);
- PROBE_EDIT outputs are exempt from the implicit-NOW check (the misleading cue is deliberate);
- reserved test cues are forbidden in every train/dev mode (incl. zero-intent and probes) unless the record is a
  deliberate reserved-cue test example (`allow_reserved` = that exact phrase);
- separate zero-intent prompts for generic negatives and banking hard negatives (plan §3.3);
- edits must keep the non-target evidence spans verbatim (a TEXTUAL proxy only; humans validate semantics) and give a
  new evidence span for the target.
None of these checks establishes semantic correctness; human validation does (plan §3.4).
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from scripts.qs.generation import (LENGTH_BY_K, REFUSABLE, ZERO_EXAMPLES, GEN_EXAMPLES, _unit, label_named,
                                   label_words, load_label_types, ngrams, jaccard, norm_text)
from scripts.qs.probe_timing import has_time_anchor

ROOT = Path(__file__).resolve().parents[2]
PROMPT_PATH = ROOT / "prompts" / "generate_v2.txt"
SCREENING_PROMPT_PATH = ROOT / "prompts" / "generate_v2_1.txt"
PROMPT_ID = "generate_v2"
SCREENING_PROMPT_ID = "generate_v2.1"
STATES = ["DONE", "DECLINED", "NOW", "LATER"]
P_NOW_IMPLICIT = 0.6
P_PARAPHRASE = 0.5

# ---------------------------------------------------------------- prompt
def prompt_sha256(path: Path = PROMPT_PATH) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_prompts_v2(path: Path = PROMPT_PATH) -> dict:
    raw = path.read_text(encoding="utf-8")
    sections = re.split(r"^={5,}\s*$", raw, flags=re.M)
    clean = lambda b: "\n".join(l.rstrip() for l in b.splitlines() if not l.lstrip().startswith("#")).strip()  # noqa: E731
    out = {"system": clean(sections[0].split("SYSTEM:", 1)[1])}
    for sec in sections[1:]:
        m = re.match(r"\s*USER \S+ MODE: (\w+)[^\n]*\n", sec)
        if m:
            out[m.group(1)] = clean(sec[m.end():])
    for mode in ("GENERATE", "GENERATE_ZERO_GENERIC", "GENERATE_ZERO_HARD", "REWORD_EDIT", "CONTRAST_EDIT", "PROBE_EDIT"):
        assert mode in out, f"mode {mode} missing from {path.name}"
    return out


def _fill(template: str, fills: dict) -> str:
    missing = set(re.findall(r"\{(\w+)\}", template)) - set(fills)
    assert not missing, f"unfilled placeholders: {missing}"
    return re.sub(r"\{(\w+)\}", lambda m: str(fills[m.group(1)]), template)


# v2 zero-intent examples, hand-written (Claude). The v1 examples did not respect the generic / hard-negative split
# (the v1 call opening mentions an account and a card; "thanks for sorting it out" implies a resolved matter).
ZERO_GENERIC_EXAMPLES = ["Hi, sorry, can you hear me? The line went quiet for a second.",
                         "That's everything from me, thanks for your patience. Have a good evening."]
ZERO_HARD_EXAMPLES = ["Got your letter about the new app layout, it looks much cleaner than before.",
                      "I've had my current account with you since I was a student and mostly use the app these days."]
assert ZERO_EXAMPLES  # v1 examples stay in prompts/examples_v1.txt for the record
ZERO_SITUATIONS_V2 = {
    "generic": ["the customer opens a phone call and has not yet said why they are calling",
                "the customer wraps up the call politely; nothing else is needed"],
    "hard_negative": ["the customer acknowledges a message or letter from the bank about a product they use",
                      "the customer mentions, as background, a banking product or service they use"]}


def state_meaning(label: str, state: str) -> str:
    if state == "DONE":
        return "already resolved; give the customer a plausible reason to mention it, and ask nothing more about it"
    if state == "DECLINED":
        assert label in REFUSABLE, f"DECLINED is only valid for action labels with a refusable action: {label}"
        return f"the customer firmly refuses this action: {REFUSABLE[label]}"
    if state == "NOW":
        return "the customer wants it dealt with in this contact (timing explicit or simply implied by asking)"
    return "the customer wants it dealt with later; make clear what is postponed and give a natural reason or condition"


def intent_block(n: int, x: dict) -> str:
    refs = " / ".join(f'"{r["source_text"]}"' for r in x["refs"])
    lines = [f"{n}. Topic: {x['label']}. Topic references (they only show what the topic is about): {refs}",
             f"   State: {x['state']} - {state_meaning(x['label'], x['state'])}."]
    if x["state"] == "NOW" and x.get("now_implicit"):
        lines.append("   Do not express any timing or urgency for this matter.")
    if x.get("paraphrase") and len(label_words(x["label"])) >= 2:
        lines.append(f'   Describe it in your own words; do not write "{" ".join(label_words(x["label"]))}" as one phrase.')
    if x.get("controlled_cue"):
        lines.append(f'   Use the exact phrase "{x["controlled_cue"]}" naturally for this matter.')
    return "\n".join(lines)


def pick(pool: list[str], key: str, n: int = 2) -> list[str]:
    i = int(_unit(f"{key}:ex") * len(pool))
    out = [pool[i]]
    if n > 1 and len(pool) > 1:
        j = (i + 1 + int(_unit(f"{key}:ex2") * (len(pool) - 1))) % len(pool)
        out.append(pool[j])
    return out


def forbidden_for(cues: dict, allow_reserved: str | None = None) -> str:
    return ", ".join(p for p in cues["reserved"] if p != allow_reserved) or "none"


def render_base(a: dict, prompts: dict, cues: dict) -> list[dict]:
    """GENERATE (k >= 1) or GENERATE_ZERO_GENERIC / _HARD (k = 0) for an assignment."""
    lo, hi = LENGTH_BY_K[a["k"]]
    allow = next((x.get("controlled_cue") for x in a["intents"] if x.get("controlled_cue") in cues["reserved"]), None)
    common = {"style": a["style"], "tone": a["tone"], "min_words": lo, "max_words": hi,
              "forbidden_cues": forbidden_for(cues, allow)}
    if a["k"] == 0:
        mode = "GENERATE_ZERO_GENERIC" if a["zero_kind"] == "generic" else "GENERATE_ZERO_HARD"
        exs = ZERO_GENERIC_EXAMPLES if a["zero_kind"] == "generic" else ZERO_HARD_EXAMPLES
        sit = ZERO_SITUATIONS_V2[a["zero_kind"]][int(_unit(f'{a["id"]}:zero') * len(ZERO_SITUATIONS_V2[a["zero_kind"]]))]
        user = _fill(prompts[mode], {**common, "zero_situation": sit,
                                     "examples": "\n".join(f'- "{e}"' for e in exs)})
    else:
        mode = "GENERATE"
        user = _fill(prompts[mode], {**common, "examples": "\n".join(f'- "{e}"' for e in pick(GEN_EXAMPLES, a["id"])),
                                     "k_words": {1: "ONE", 2: "TWO", 3: "THREE"}[a["k"]],
                                     "intent_list": "\n".join(intent_block(n, x) for n, x in enumerate(a["intents"], 1))})
    return [{"role": "system", "content": prompts["system"]}, {"role": "user", "content": user}]


def labels_text(intents: list[dict]) -> str:
    return "[" + ", ".join(f'{x["label"]}: {x["state"]}' for x in intents) + "]"


def render_edit(mode: str, a: dict, base_msg: str, base_intents: list[dict], prompts: dict, cues: dict) -> list[dict]:
    t = a["target"]
    k = len(base_intents)
    fills = {"original_message": base_msg, "original_labels": labels_text(base_intents),
             "target_label": t["label"], "k_words": {1: "ONE", 2: "TWO", 3: "THREE"}[k],
             "forbidden_cues": forbidden_for(cues)}
    if mode == "REWORD_EDIT":
        fills["target_state"] = next(x["state"] for x in base_intents if x["label"] == t["label"])
    elif mode == "CONTRAST_EDIT":
        fills["new_state"] = t["contrast_new_state"]
        fills["new_state_meaning"] = state_meaning(t["label"], t["contrast_new_state"]).capitalize() + "."
        x_new = {"label": t["label"], "state": t["contrast_new_state"],
                 "now_implicit": t.get("contrast_now_implicit", False)}
        if x_new["state"] == "NOW" and x_new["now_implicit"]:
            fills["new_state_meaning"] += " Do not express any timing or urgency for this matter."
    elif mode == "PROBE_EDIT":
        fills = {"original_message": base_msg, "original_labels": labels_text(base_intents),
                 "target_label": t["label"], "misleading_cue": t["probe_cue_used"]}
    if mode == "PROBE_EDIT" and "{probe_placement}" in prompts[mode]:
        fills["probe_placement"] = t["probe_placement"]
    user = _fill(prompts[mode], fills)
    return [{"role": "system", "content": prompts["system"]}, {"role": "user", "content": user}]


# ---------------------------------------------------------------- transitions and flags
_, COMPAT = load_label_types()


def valid_transition(label: str, old: str, new: str) -> bool:
    """A contrast transition must change the state and land in a state the label's type allows (DECLINED: action only)."""
    return new != old and new in COMPAT[label] and (new != "DECLINED" or label in REFUSABLE)


def contrast_now_flag(assignment_id: str, label: str) -> bool:
    """Implicit-NOW flag for a target that BECOMES NOW in a contrast edit (deterministic, drawn like base flags)."""
    return _unit(f"{assignment_id}:{label}:cf:now") < P_NOW_IMPLICIT


def propagate_flags(base_intents: list[dict], mode: str, target: dict, assignment_id: str) -> list[dict]:
    """Expected intents (label, state, now_implicit) of an edited message.
    REWORD / PROBE: unchanged. CONTRAST: the target takes the new state; leaving NOW drops its flag; becoming NOW draws
    a new flag; non-target intents keep theirs."""
    out = []
    for x in base_intents:
        y = {"label": x["label"], "state": x["state"], "now_implicit": bool(x.get("now_implicit"))}
        if mode == "CONTRAST_EDIT" and x["label"] == target["label"]:
            y["state"] = target["contrast_new_state"]
            y["now_implicit"] = y["state"] == "NOW" and contrast_now_flag(assignment_id, x["label"])
        out.append(y)
    return out


# ---------------------------------------------------------------- checks
URGENCY_RE = re.compile(r"\b(right away|right now|as soon as (?:possible|you can)|asap|immediately|urgent(?:ly)?|"
                        r"straight away|at once|promptly|without delay|quickly|as a matter of urgency)\b", re.I)
REQUESTED_TIMING_RE = re.compile(
    r"\b(need|want|like|please|can you|could you|help|sort|fix|handle|deal with|look into|process|resolve)\b"
    r"[^.?!]{0,40}?\b(today|now|tonight|this (?:morning|afternoon|evening|week))\b", re.I)
BANKING_VOCAB_RE = re.compile(r"\b(bank|banking|card|account|app|transfer|payment|savings|loan|mortgage|overdraft|"
                              r"statement|cash|atm|deposit|debit|credit|branch|balance|top[- ]?up)\b", re.I)


def now_timing_violation(span: str) -> bool:
    """True if a NOW evidence span contains explicit urgency or REQUESTED timing. Historical context ('declined
    today', 'arrived last week', a sentence-initial discourse 'Now,') is allowed. Textual proxy only."""
    return bool(URGENCY_RE.search(span) or REQUESTED_TIMING_RE.search(span))


def cue_in(text: str, cue: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(cue)}(?!\w)", text, re.I) is not None


def spans_ok(msg: str, intents: list[dict]) -> bool:
    spans = []
    for it in intents:
        s = it.get("evidence_span") or ""
        pos = msg.find(s) if s else -1
        if pos < 0:
            return False
        spans.append((pos, pos + len(s)))
    spans.sort()
    return all(spans[i][1] <= spans[i + 1][0] for i in range(len(spans) - 1))


def parse_output(content: str | None, names: set[str]) -> dict | None:
    try:
        obj = json.loads(content or "")
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(obj, dict) or set(obj) != {"message", "intents"} or not isinstance(obj["message"], str):
        return None
    if not isinstance(obj["intents"], list) or len(obj["intents"]) > 3:
        return None
    for it in obj["intents"]:
        if not (isinstance(it, dict) and set(it) == {"label", "state", "evidence_span"} and it["label"] in names
                and it["state"] in STATES and isinstance(it["evidence_span"], str)):
            return None
    return obj


def run_checks_v2(res, obj: dict | None, ctx: dict) -> dict:
    """Deterministic checks for one attempt. ctx keys:
      mode, provider_substr, expected (list of {label,state,now_implicit,paraphrase,controlled_cue}),
      min_words, max_words, reserved (list), allow_reserved (str|None), zero_kind (k = 0),
      grams (dict id -> 5-gram set of THIS generator's accepted records), exempt (ids of the same matched group),
      edit-only: original (str), original_intents (list with evidence_span), target_label, probe_cue."""
    c: dict[str, bool] = {}
    c["api_ok"] = bool(res.ok and res.content)
    c["not_truncated"] = c["api_ok"] and res.finish_reason != "length"
    c["provider_pinned"] = ctx["provider_substr"] in (res.provider or "").lower()
    c["json_schema"] = obj is not None
    if obj is None:
        return c
    msg, its = obj["message"], obj["intents"]
    mode = ctx["mode"]
    exp = ctx["expected"]
    c["spec_match"] = Counter((x["label"], x["state"]) for x in its) == Counter((x["label"], x["state"]) for x in exp)
    c["word_count"] = ctx["min_words"] <= len(msg.split()) <= ctx["max_words"]
    c["spans_verbatim"] = spans_ok(msg, its)
    banned = [p for p in ctx["reserved"] if p != ctx.get("allow_reserved")]
    c["reserved_cue_absent"] = not any(cue_in(msg, p) for p in banned)       # every train/dev mode
    g = ngrams(msg)
    grp = ctx.get("group_prefix")          # every member of the same matched group (base + all its edits) is exempt
    c["not_duplicate"] = all(jaccard(g, v) < 0.8 for rid, v in ctx["grams"].items()
                             if rid not in ctx["exempt"] and not (grp and rid.startswith(grp)))
    span_of = {x["label"]: x["evidence_span"] for x in its}
    if mode.startswith("GENERATE_ZERO"):
        if ctx.get("zero_kind") == "hard_negative":
            c["banking_mention"] = bool(BANKING_VOCAB_RE.search(msg))
        return c
    if mode != "PROBE_EDIT":                                                  # probes exempt (deliberate cue)
        c["now_implicit"] = not any(now_timing_violation(span_of.get(x["label"], "")) for x in exp
                                    if x["state"] == "NOW" and x.get("now_implicit"))
    c["declined_final"] = not any(re.search(r"\b(for now|(just |not )?yet|at this time|at the moment|for the time being)\b",
                                            span_of.get(x["label"], ""), re.I) for x in exp if x["state"] == "DECLINED")
    if mode == "GENERATE":
        c["label_paraphrased"] = not any(label_named(x["label"], msg) for x in exp if x.get("paraphrase"))
        # sentence-level (pilot fix 2026-12-06): the prompt asks for the SHORTEST evidence span, so a cue used naturally
        # for the matter can sit just outside it; the cue must be in the sentence that contains the intent's span.
        c["controlled_cue_present"] = all(cue_in(sentence_of(msg, span_of.get(x["label"], "")), x["controlled_cue"])
                                          for x in exp if x.get("controlled_cue"))
        return c
    orig, oits, tl = ctx["original"], ctx["original_intents"], ctx["target_label"]
    c["text_changed"] = norm_text(msg) != norm_text(orig)
    spans_kept = all(x["evidence_span"] in msg for x in oits if x["label"] != tl)
    if mode == "CONTRAST_EDIT" and ctx.get("allow_contrast_repair"):
        c["nontarget_spans_kept_diagnostic"] = spans_kept
    else:
        c["nontarget_spans_kept"] = spans_kept
    old_t = next(x["evidence_span"] for x in oits if x["label"] == tl)
    if mode in ("REWORD_EDIT", "CONTRAST_EDIT"):
        c["target_span_updated"] = bool(span_of.get(tl)) and span_of[tl] != old_t and span_of[tl] in msg
    if mode == "PROBE_EDIT":
        cue = ctx["probe_cue"]
        # The cue must be NEW (absent from the original) and placed in the sentence that contains the target's span
        # (same minimal-span issue as the controlled cue). Sentence level cannot prove the cue attaches to the target
        # when several intents share the sentence: human pair validation decides attachment and label preservation.
        cue_sentence = sentence_of(msg, span_of.get(tl, ""))
        placement = ctx.get("probe_placement")
        if placement == "adjacent":
            cue_sentence = adjacent_insertion(orig, old_t, msg)
        c["cue_introduced"] = (not cue_in(orig, cue)) and cue_in(cue_sentence, cue)
        if placement:
            cue_re = re.compile(rf"(?<!\w){re.escape(cue)}(?!\w)", re.I)
            cue_matches = list(cue_re.finditer(msg))
            original_clear = placement == "adjacent" or not has_time_anchor(sentence_of(orig, old_t))
            c["no_temporal_collision"] = (bool(cue_sentence) and len(cue_matches) == 1 and original_clear
                                          and not has_time_anchor(cue_re.sub(" ", cue_sentence)))
    return c


def sentence_of(msg: str, span: str) -> str:
    """The sentence(s) of `msg` that contain `span` (boundaries: . ! ? or newline). Empty if the span is missing."""
    if not span or span not in msg:
        return ""
    start = msg.find(span)
    end = start + len(span)
    left = max(msg.rfind(ch, 0, start) for ch in ".!?\n") + 1
    rights = [i for i in (msg.find(ch, end) for ch in ".!?\n") if i >= 0]
    right = (min(rights) + 1) if rights else len(msg)
    return msg[left:right]


def adjacent_insertion(original: str, old_span: str, edited: str) -> str:
    """Return the one added sentence if it touches the original target sentence and the rest is intact."""
    target = sentence_of(original, old_span)
    if not target or original.count(target) != 1:
        return ""
    start = original.index(target)
    for cut in (start, start + len(target)):
        prefix, suffix = original[:cut].rstrip(), original[cut:].lstrip()
        end = len(edited) - len(suffix)
        if edited.startswith(prefix) and edited.endswith(suffix) and end > len(prefix):
            added = edited[len(prefix):end]
            boundary_ok = (not prefix or added[0].isspace()) and (not suffix or added[-1].isspace())
            added = added.strip()
            if boundary_ok and re.fullmatch(r"[^.!?\n]+[.!?]", added):
                return added
    return ""


CHECK_ORDER = ["api_ok", "not_truncated", "provider_pinned", "json_schema", "spec_match", "word_count",
               "spans_verbatim", "reserved_cue_absent", "not_duplicate", "banking_mention", "now_implicit",
               "declined_final", "label_paraphrased", "controlled_cue_present", "text_changed",
               "nontarget_spans_kept", "target_span_updated", "cue_introduced", "no_temporal_collision"]


def first_failure(checks: dict) -> str | None:
    return next((n for n in CHECK_ORDER if n in checks and not checks[n]), None)
