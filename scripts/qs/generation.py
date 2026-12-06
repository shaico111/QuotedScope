"""QuotedScope generation library: specs, prompts, checks, retry loop, outputs and review packages.

Generalised from scripts/task3_timing_batch.py (which stays untouched). Used by scripts/generate_pool.py.

Pools (plan section 3.1):   dev_tune -> sources pool 'dev_tune'; dev_eval -> 'dev_eval'; pilot_main -> 'train'.
Item kinds:
  standard  GENERATE / GENERATE_ZERO            role "standard"
  pair      GENERATE (a) + CONTRAST_EDIT (b)    roles "contrast_a" / "contrast_b"   (dev pools only)
  probe     PROBE_EDIT of an accepted standard  role "probe_edit"                   (dev pools only)

Record ids: <pool>-s0001 | <pool>-c0001a / <pool>-c0001b (group <pool>-c0001) | <pool>-p0001 (group <pool>-pg0001).
A replacement appends "-r1" to every id of the item (records and group), e.g. <pool>-s0001-r1, <pool>-c0001a-r1.
"""
from __future__ import annotations

import csv
import json
import re
import shutil
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from scripts.qs.openrouter import BudgetError, chat, ledger_spent
from scripts.qs.schema import write_jsonl
from scripts.qs.verifier import Verifier, label_supported, state_flags

ROOT = Path(__file__).resolve().parents[2]
STATES = ["DONE", "DECLINED", "NOW", "LATER"]
POOL_SOURCE = {"dev_tune": "dev_tune", "dev_eval": "dev_eval", "pilot_main": "train"}
DEV_POOLS = ("dev_tune", "dev_eval")
DEFAULT_SEED = {"dev_tune": 1101, "dev_eval": 1102, "pilot_main": 1103}
K_SHARES = {0: 0.10, 1: 0.30, 2: 0.35, 3: 0.25}
STYLES = ["phone-call turn", "chat message", "short email"]        # training styles only
TONES = ["neutral", "polite", "frustrated"]
LENGTH_BY_K = {0: (6, 40), 1: (12, 60), 2: (25, 90), 3: (35, 120)}   # words; a GUIDE in the prompt (minimums lowered after the round-2 review: they caused padding)
ZERO_KINDS = {"generic": "generic — greetings, thanks, small talk, or a remark unrelated to banking",
              "hard_negative": "hard_negative — mention a banking product or service only in passing, "
                               "as a neutral fact, with no request"}
STATE_MEANING = {"DONE": "already resolved — say so in your own words",
                 "DECLINED": "a firm refusal: the customer does NOT want this at all (not 'for now' or 'not yet')",
                 "NOW": "the customer wants this handled now",
                 "LATER": "the customer wants this later, after something else or once a condition is met"}
STATE_POOLS = {"DONE": ["completion", "temporal_shared"], "DECLINED": ["negation"],
               "NOW": ["immediacy", "temporal_shared"], "LATER": ["deferral"]}
# Task 3 annotation round 1 (2026-12-05): NOW was almost always marked with an urgency phrase and labels were often
# named with their own words, which makes the task too easy. Each spec now draws (deterministically from its id):
#   now_implicit  - all NOW requests in the message are plain requests with NO timing/urgency words (checked)
#   paraphrase    - per intent: the label's own words must not all appear in the message (checked)
P_NOW_IMPLICIT = 0.6
P_PARAPHRASE = 0.5      # lowered from 0.7 together with the softer phrase-level check (round-2 review)
IMMEDIACY_RE = re.compile(r"\b(right away|right now|as soon as possible|asap|immediately|urgent(ly)?|urgency|now|today|"
                          r"straight away|quickly|at once|promptly|without delay|soonest|this instant)\b", re.I)
NOW_IMPLICIT_MEANING = ("a plain request or problem report; say NOTHING about when — no 'now', 'today', 'right away', "
                        "'as soon as possible', 'urgent', 'quickly' or similar")
TEMPORARY_RE = re.compile(r"\b(for now|(just |not )?yet|at this time|at the moment|right now|for the time being|"
                          r"for the moment|currently)\b", re.I)      # a DECLINED span with these reads as LATER
FILLER_RE = re.compile(r"\bhope you('re| are)\b|\bsalary\b|\bpayday\b|\bpay ?check\b|\bnext pay\b", re.I)  # task-3 round 2 clichés
ANNOUNCE_RE = re.compile(r"\b(a few|a couple of|several) (things|matters|questions|issues)\b", re.I)  # only wrong for k <= 1


def no_filler(msg: str, k: int) -> bool:
    return FILLER_RE.search(msg) is None and (k >= 2 or ANNOUNCE_RE.search(msg) is None)


def declined_final(intents: list[dict]) -> bool:
    return not any(x["state"] == "DECLINED" and TEMPORARY_RE.search(x["evidence_span"]) for x in intents)


LABEL_STOP = {"my", "a", "an", "the", "of", "by", "to", "or", "for", "in", "on", "is", "not", "up", "i", "can", "do",
              "how", "why", "what", "if", "me", "you"}
DONE_PROBE_CUES = ["today", "right away", "as soon as possible"]    # immediacy cues for DONE probes
MAX_ATTEMPTS = 3
PLACEHOLDER = "[ORIGINAL MESSAGE PLACEHOLDER]"
PROMPT_ID = "generate_v1"
CHECK_NAMES = ["api_ok", "not_truncated", "provider_pinned", "json_schema", "spec_match", "word_count",
               "spans_verbatim", "reserved_cue_absent", "not_duplicate", "text_changed", "cue_introduced",
               "now_implicit", "label_paraphrased", "declined_final", "no_filler",
               "label_supported"]   # label_supported: blind 70B verifier (scripts/qs/verifier.py), run last


# ---------------------------------------------------------------- cue explicitness / paraphrase (task 3 round 1)
def _unit(key: str) -> float:
    import hashlib
    return int.from_bytes(hashlib.sha256(key.encode()).digest()[:4], "big") / 2 ** 32


def add_style_flags(spec: dict) -> dict:
    """Deterministic per record id: spec['now_implicit'] and intent['paraphrase'] (see P_NOW_IMPLICIT / P_PARAPHRASE)."""
    spec["now_implicit"] = any(x["state"] == "NOW" for x in spec["intents"]) and \
        _unit(f'{spec["record_id"]}:now') < P_NOW_IMPLICIT
    for n, x in enumerate(spec["intents"], 1):
        x["paraphrase"] = _unit(f'{spec["record_id"]}:{n}:para') < P_PARAPHRASE
    return spec


def label_words(label: str) -> list[str]:
    return [t for t in re.findall(r"[a-z]+", label.lower()) if t not in LABEL_STOP]


def label_named(label: str, text: str) -> bool:
    """True if the label's content words appear as ONE PHRASE, in order, with at most one other word between
    neighbours (prefix match tolerates inflection): 'declined cash withdrawal' matches declined_cash_withdrawal,
    'my cash withdrawal was declined' does not. Softened after the round-2 review: requiring every word to be absent
    anywhere pushed the generator into vague wording ("my digital payment method")."""
    words = label_words(label)
    if len(words) < 2:
        return False
    gap = r"\W+(?:\w+\W+)?"
    pat = r"\b" + gap.join(re.escape(w[:max(4, len(w) - 2)]) + r"\w*" for w in words) + r"\b"
    return re.search(pat, text, re.I) is not None


# ---------------------------------------------------------------- examples and zero-request situations (round-2 review)
def _example_blocks() -> list[str]:
    raw = (ROOT / "prompts" / "examples_v1.txt").read_text(encoding="utf-8")
    blocks = [b.strip() for b in re.split(r"^---\s*$", raw, flags=re.M)[1:]]
    return [b for b in blocks if b and not b.startswith("#")]


_EX = _example_blocks()
GEN_EXAMPLES = _EX[:5] + _EX[9:]        # request-bearing examples
ZERO_EXAMPLES = _EX[5:9]                # no-request turns
ZERO_SITUATIONS = {
    "generic": ["the customer opens a phone call and has not yet said why they are calling "
                "(e.g. still looking for their card or account details)",
                "the customer closes the conversation after their issue was handled; nothing else is needed",
                "the customer acknowledges a message, email or letter from the bank, without asking anything"],
    "hard_negative": ["the customer mentions a banking product or service they use, only as background, "
                      "with no request and no problem",
                      "the customer gives the agent some background about themselves and their account before any "
                      "request (the request itself is NOT part of this turn)"]}


def pick_examples(record_id: str, zero: bool) -> str:
    """Two distinct style examples, chosen deterministically from the record id."""
    pool = ZERO_EXAMPLES if zero else GEN_EXAMPLES
    i = int(_unit(f"{record_id}:ex") * len(pool))
    j = (i + 1 + int(_unit(f"{record_id}:ex2") * (len(pool) - 1))) % len(pool)
    return "\n".join(f'- "{pool[x]}"' for x in (i, j))


def zero_situation(record_id: str, kind: str) -> str:
    opts = ZERO_SITUATIONS[kind]
    return opts[int(_unit(f"{record_id}:zero") * len(opts))]


def load_refusable_actions() -> dict[str, str]:
    """label -> the action a DECLINED customer refuses (configs/refusable_actions.yaml; team review 2026-12-06)."""
    path = ROOT / "configs" / "refusable_actions.yaml"
    return dict(yaml.safe_load(path.read_text(encoding="utf-8"))["actions"]) if path.exists() else {}


REFUSABLE = load_refusable_actions()


def intent_line(n: int, x: dict, record_id: str, now_implicit: bool, cues: dict) -> str:
    """One GENERATE request line (shared by generate_pool and the task-3 timing batch)."""
    line = f'{n}. {x["label"]} — topic example: "{x["source_text"]}" — state: {x["state"]} '
    if x["state"] == "NOW" and now_implicit:
        line += f"({NOW_IMPLICIT_MEANING})"
    else:
        sugg = cue_suggestions(x["state"], record_id, n, cues["allowed"], cues["pools"])
        meaning = STATE_MEANING[x["state"]]
        if x["state"] == "DECLINED" and x["label"] in REFUSABLE:
            meaning = f'the customer firmly refuses exactly this action: {REFUSABLE[x["label"]]}'
        line += f'({meaning}) — cue suggestions: {" / ".join(sugg)}'
    if x.get("paraphrase") and len(label_words(x["label"])) >= 2:
        line += f' — describe the specific situation in the customer\'s own words, clearly enough that a bank agent knows exactly which topic it is; do not write "{" ".join(label_words(x["label"]))}" as one phrase'
    return line


# ---------------------------------------------------------------- config / inputs
def load_label_types() -> tuple[list[str], dict[str, set[str]]]:
    """(label names, label -> set of allowed states) from configs/label_types.yaml."""
    cfg = yaml.safe_load((ROOT / "configs" / "label_types.yaml").read_text(encoding="utf-8"))
    compat = {l: set(cfg["allowed_states"][t]) for l, t in cfg["labels"].items()}
    return sorted(compat), compat


def load_cues() -> dict:
    """{'pools': {...}, 'reserved': [...], 'allowed': [...]} (allowed = every pool phrase except reserved)."""
    cfg = yaml.safe_load((ROOT / "configs" / "cue_pools.yaml").read_text(encoding="utf-8"))
    reserved = list(cfg.get("reserved_test_only") or [])
    pools = {k: list(v) for k, v in cfg.items() if k != "reserved_test_only"}
    allowed = [p for pool in pools.values() for p in pool if p not in reserved]
    return {"pools": pools, "reserved": reserved, "allowed": allowed}


def load_sources(pool: str) -> dict[str, list[dict]]:
    """label -> eligible source rows of the pool's source partition (official train parquet, by official_index)."""
    man = pd.read_csv(ROOT / "data" / "manifests" / "sources.csv")
    man = man[(man["generation_eligible"].astype(str) == "True") & (man["pool"] == POOL_SOURCE[pool])
              & (man["official_split"] == "train")]
    texts = pd.read_parquet(ROOT / "data" / "raw" / "data" / "train-00000-of-00001.parquet")["text"].tolist()
    by_label: dict[str, list[dict]] = {}
    for r in man.sort_values("official_index").itertuples():
        by_label.setdefault(r.label, []).append(
            {"source_id": r.source_id, "source_text": " ".join(texts[r.official_index].split())})
    return by_label


def load_prompts() -> dict:
    """{'system': str, 'GENERATE': str, 'GENERATE_ZERO': str, 'REWORD_EDIT': str, ...} from prompts/generate_v1.txt."""
    raw = (ROOT / "prompts" / "generate_v1.txt").read_text(encoding="utf-8")
    sections = re.split(r"^={5,}\s*$", raw, flags=re.M)

    def clean(block: str) -> str:
        lines = [re.sub(r"\s+#.*$", "", l).rstrip() for l in block.splitlines() if not l.lstrip().startswith("#")]
        return "\n".join(lines).strip()

    out = {"system": clean(sections[0].split("SYSTEM:", 1)[1])}
    for sec in sections[1:]:
        m = re.match(r"\s*USER \S+ MODE: (\w+)[^\n]*\n", sec)
        if m:
            out[m.group(1)] = clean(sec[m.end():])
    for mode in ("GENERATE", "GENERATE_ZERO", "CONTRAST_EDIT", "PROBE_EDIT"):
        assert mode in out, f"mode {mode} missing from prompts/generate_v1.txt"
    return out


def build_schema(names: list[str]) -> dict:
    item = {"type": "object", "additionalProperties": False, "required": ["label", "state", "evidence_span"],
            "properties": {"label": {"type": "string", "enum": names},
                           "state": {"type": "string", "enum": STATES},
                           "evidence_span": {"type": "string"}}}
    return {"type": "object", "additionalProperties": False, "required": ["message", "intents"],
            "properties": {"message": {"type": "string"},
                           "intents": {"type": "array", "maxItems": 3, "items": item}}}


# ---------------------------------------------------------------- spec sampling
def largest_remainder(total: int, shares: dict) -> dict:
    """Integer counts summing to `total`, proportional to shares (largest remainder, ties by key order)."""
    keys = list(shares)
    s = sum(shares.values())
    raw = {k: total * shares[k] / s for k in keys}
    cnt = {k: int(np.floor(raw[k] + 1e-9)) for k in keys}
    for k in sorted(keys, key=lambda k: (-(raw[k] - cnt[k]), keys.index(k)))[: total - sum(cnt.values())]:
        cnt[k] += 1
    return cnt


def balanced_states(total: int, rng) -> list[str]:
    """`total` states, as equal across the four states as possible (extra states picked at random), shuffled."""
    pool = [s for s in STATES for _ in range(total // 4)]
    pool += [STATES[i] for i in rng.choice(4, size=total % 4, replace=False)]
    return [str(x) for x in rng.permutation(pool)]


# Label-first sampling (team decision 2026-12-06, option B). Drawing states first at 25% each made 86% of
# action-label intents DECLINED (only action labels allow it), i.e. the label name alone predicted the state.
# Now each slot gets a label type first (ACTION_SHARE of slots are action labels), then the least-used label of that
# type, then that label's least-used allowed state, so states are balanced WITHIN every label.
# Expected shares: DECLINED = 0.4 x 1/4 = 10%; DONE / NOW / LATER = 30% each.
ACTION_SHARE = 0.40


def action_flags(total: int, rng) -> list[bool]:
    """`total` slot flags, exactly round(ACTION_SHARE x total) of them True (action label), shuffled."""
    n = int(round(ACTION_SHARE * total))
    return [bool(x) for x in rng.permutation([True] * n + [False] * (total - n))]


def balanced_cycle(n: int, options: list[str], rng) -> list[str]:
    """n items drawn uniformly: whole shuffled rounds of `options` (balanced), the last round partial."""
    out: list[str] = []
    while len(out) < n:
        out += [str(x) for x in rng.permutation(options)]
    return out[:n]


class Sampler:
    """Draws labels (distinct inside a message, state-compatible, least used first) and sources (unused first)."""

    def __init__(self, by_label: dict[str, list[dict]], compat: dict[str, set[str]], rng):
        self.by_label, self.compat, self.rng = by_label, compat, rng
        self.names = sorted(l for l in by_label if l in compat)
        self.label_use: Counter = Counter()
        self.source_use: Counter = Counter()
        self.state_use: Counter = Counter()          # (label, state) -> uses; balances states within each label

    def _least_used(self, items: list, use: Counter):
        m = min(use[i] for i in items)
        cands = [i for i in items if use[i] == m]
        return cands[int(self.rng.integers(len(cands)))]

    def _source(self, lab: str) -> dict:
        srcs = self.by_label[lab]
        sid = self._least_used([s["source_id"] for s in srcs], self.source_use)
        self.source_use[sid] += 1
        return next(s for s in srcs if s["source_id"] == sid)

    def intents_label_first(self, flags: list[bool]) -> list[dict]:
        """One intent per slot flag (True = action label): label of that type first, then its least-used state."""
        chosen, out = [], []
        for is_action in flags:
            cands = [l for l in self.names if ("DECLINED" in self.compat[l]) == is_action and l not in chosen]
            lab = self._least_used(cands, self.label_use)
            self.label_use[lab] += 1
            chosen.append(lab)
            allowed = [st for st in STATES if st in self.compat[lab]]
            m = min(self.state_use[(lab, st)] for st in allowed)
            st = str(self.rng.choice([x for x in allowed if self.state_use[(lab, x)] == m]))
            self.state_use[(lab, st)] += 1
            out.append({"label": lab, "state": st, **self._source(lab)})
        return out

    def intents(self, states: list[str], extra: dict[int, set] | None = None) -> list[dict]:
        """One intent per state: {'label','state','source_id','source_text'}. `extra[i]` = further states label i must allow."""
        extra, chosen, out = extra or {}, [], []
        order = sorted(range(len(states)), key=lambda i: (states[i] != "DECLINED", i))   # most restrictive first
        picked: dict[int, str] = {}
        for i in order:
            need = {states[i]} | extra.get(i, set())
            cands = [l for l in self.names if need <= self.compat[l] and l not in chosen]
            lab = self._least_used(cands, self.label_use)
            self.label_use[lab] += 1
            chosen.append(lab)
            picked[i] = lab
        for i, st in enumerate(states):
            lab = picked[i]
            srcs = self.by_label[lab]
            sid = self._least_used([s["source_id"] for s in srcs], self.source_use)
            self.source_use[sid] += 1
            src = next(s for s in srcs if s["source_id"] == sid)
            out.append({"label": lab, "state": st, **src})
        return out


def _spec(record_id: str, group_id, role: str, intents: list[dict], style: str, tone: str, zero_kind=None) -> dict:
    k = len(intents)
    lo, hi = LENGTH_BY_K[k]
    return add_style_flags({"record_id": record_id, "group_id": group_id, "role": role,
                            "mode": "GENERATE" if k else "GENERATE_ZERO", "k": k, "intents": intents, "style": style,
                            "tone": tone, "min_words": lo, "max_words": hi, "zero_kind": zero_kind, "replaces": None})


def build_standard_specs(pool: str, n: int, sampler: Sampler, rng) -> list[dict]:
    counts = largest_remainder(n, K_SHARES)
    ks = [int(k) for k in rng.permutation([k for k, c in counts.items() for _ in range(c)])]
    flags = action_flags(sum(ks), rng)
    styles, tones = balanced_cycle(n, STYLES, rng), balanced_cycle(n, TONES, rng)
    specs, pos, zero_i = [], 0, 0
    for i, k in enumerate(ks):
        fl = flags[pos:pos + k]
        pos += k
        zk = None
        if k == 0:
            zk = ["generic", "hard_negative"][zero_i % 2]
            zero_i += 1
        specs.append(_spec(f"{pool}-s{i + 1:04d}", None, "standard", sampler.intents_label_first(fl), styles[i], tones[i], zk))
    return specs


def _pair_spec(pool: str, n: int, a: dict, target_idx: int, new_state: str, suffix: str = "") -> dict:
    gid = f"{pool}-c{n:04d}{suffix}"
    a = add_style_flags({**a, "record_id": f"{pool}-c{n:04d}a{suffix}", "group_id": gid, "role": "contrast_a",
                         "intents": [dict(x) for x in a["intents"]]})
    t = a["intents"][target_idx]
    edit = {"record_id": f"{pool}-c{n:04d}b{suffix}", "group_id": gid, "role": "contrast_b", "mode": "CONTRAST_EDIT",
            "target_idx": target_idx, "target_label": t["label"], "old_state": t["state"], "new_state": new_state}
    return {"kind": "pair", "n": n, "group_id": gid, "a": a, "edit": edit, "replaces": None}


def build_pair_specs(pool: str, n: int, sampler: Sampler, rng) -> list[dict]:
    shares = {k: K_SHARES[k] for k in (1, 2, 3)}
    counts = largest_remainder(n, shares)
    ks = [int(k) for k in rng.permutation([k for k, c in counts.items() for _ in range(c)])]
    flags = action_flags(sum(ks), rng)
    styles, tones = balanced_cycle(n, STYLES, rng), balanced_cycle(n, TONES, rng)
    trans: Counter = Counter()
    out, pos = [], 0
    for i, k in enumerate(ks):
        a = _spec("x", "x", "contrast_a", sampler.intents_label_first(flags[pos:pos + k]), styles[i], tones[i])
        pos += k
        ti = int(rng.integers(k))
        old, lab = a["intents"][ti]["state"], a["intents"][ti]["label"]
        opts = sorted(sampler.compat[lab] - {old})
        m = min(trans[(old, s)] for s in opts)
        new = str(rng.choice([s for s in opts if trans[(old, s)] == m]))
        trans[(old, new)] += 1
        out.append(_pair_spec(pool, i + 1, a, ti, new))
    return out


def resample_standard(spec: dict, sampler: Sampler) -> dict:
    """Replacement spec: same k, states, style, tone and zero_kind; new labels and sources; new id (-r1)."""
    new = _spec(spec["record_id"] + "-r1", None, "standard", sampler.intents([x["state"] for x in spec["intents"]]),
                spec["style"], spec["tone"], spec["zero_kind"])
    new["replaces"] = spec["record_id"]
    return new


def resample_pair(pair: dict, pool: str, sampler: Sampler) -> dict:
    """Replacement pair: same k, state pattern, style, tone and transition; new labels/sources; ids get '-r1'."""
    a, e = pair["a"], pair["edit"]
    states = [x["state"] for x in a["intents"]]
    na = _spec("x", "x", "contrast_a",
               sampler.intents(states, {e["target_idx"]: {e["new_state"]}}), a["style"], a["tone"])
    new = _pair_spec(pool, pair["n"], na, e["target_idx"], e["new_state"], suffix="-r1")
    new["replaces"] = pair["group_id"]
    return new


def _cue_present(text: str, cue: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(cue)}(?!\w)", text, re.I) is not None


def probe_cue_options(state: str, cues: dict) -> list[str]:
    """Misleading cues for a state: past-time cues for NOW/LATER/DECLINED, immediacy cues for DONE (never reserved)."""
    if state == "DONE":
        base = [c for c in DONE_PROBE_CUES if c in cues["pools"]["immediacy"]]
    else:
        base = list(cues["pools"]["temporal_shared"])
    return [c for c in base if c not in cues["reserved"]]


def build_probe_specs(pool: str, originals: list[dict], q: int, cues: dict, rng, cue_use: Counter | None = None) -> list[dict]:
    """originals: dicts with record_id, message, intents [{label,state}], style, tone. Picks q with k >= 1 (seeded)."""
    cue_use = cue_use if cue_use is not None else Counter()
    pool_o = [o for o in originals if o["intents"]]
    idx = [int(i) for i in rng.permutation(len(pool_o))]
    out = []
    for i in idx:
        if len(out) >= q:
            break
        o = pool_o[i]
        ti = int(rng.integers(len(o["intents"])))
        t = o["intents"][ti]
        opts = [c for c in probe_cue_options(t["state"], cues) if not _cue_present(o["message"], c)]
        if not opts:
            continue
        m = min(cue_use[c] for c in opts)
        cue = str(rng.choice([c for c in opts if cue_use[c] == m]))
        cue_use[cue] += 1
        n = len(out) + 1
        out.append({"kind": "probe", "n": n, "record_id": f"{pool}-p{n:04d}", "group_id": f"{pool}-pg{n:04d}",
                    "role": "probe_edit", "mode": "PROBE_EDIT", "original": o, "target_idx": ti,
                    "target_label": t["label"], "target_state": t["state"], "cue": cue, "replaces": None})
    return out


def resample_probe(probe: dict, cues: dict, rng) -> dict:
    """Replacement probe: same original and intent, a different cue if one exists; ids get '-r1'."""
    o = probe["original"]
    opts = [c for c in probe_cue_options(probe["target_state"], cues)
            if not _cue_present(o["message"], c) and c != probe["cue"]] or [probe["cue"]]
    return {**probe, "record_id": probe["record_id"] + "-r1", "group_id": probe["group_id"] + "-r1",
            "cue": str(rng.choice(opts)), "replaces": probe["record_id"]}


# ---------------------------------------------------------------- prompt rendering
def cue_suggestions(state: str, record_id: str, n: int, allowed: list[str], pools: dict) -> list[str]:
    """Up to 3 allowed cue phrases fitting the state, chosen deterministically per (record, intent)."""
    cands = sorted({p for pool in STATE_POOLS[state] for p in pools[pool] if p in allowed})
    rng = np.random.default_rng(int.from_bytes(f"{record_id}:{n}".encode(), "big") % (2 ** 32))
    return [str(x) for x in rng.choice(cands, size=min(3, len(cands)), replace=False)]


def labels_text(intents: list[dict]) -> str:
    return "[" + ", ".join(f'{x["label"]}: {x["state"]}' for x in intents) + "]"


def _fill(template: str, fills: dict) -> str:
    missing = set(re.findall(r"\{(\w+)\}", template)) - set(fills)
    assert not missing, f"unfilled placeholders: {missing}"
    return re.sub(r"\{(\w+)\}", lambda m: fills[m.group(1)], template)


def _msgs(prompts: dict, user: str) -> list[dict]:
    return [{"role": "system", "content": prompts["system"]}, {"role": "user", "content": user}]


def render_generate(spec: dict, prompts: dict, cues: dict) -> list[dict]:
    if spec["k"]:
        lines = [intent_line(n, x, spec["record_id"], spec.get("now_implicit", False), cues)
                 for n, x in enumerate(spec["intents"], 1)]
    else:
        lines = ["(none)"]
    fills = {"style": spec["style"], "tone": spec["tone"], "min_words": str(spec["min_words"]),
             "max_words": str(spec["max_words"]), "intent_list": "\n".join(lines),
             "k_words": {0: "ZERO", 1: "ONE", 2: "TWO", 3: "THREE"}[spec["k"]],
             "allowed_cues": ", ".join(cues["allowed"]), "forbidden_cues": ", ".join(cues["reserved"]) or "none",
             "zero_intent_kind": zero_situation(spec["record_id"], spec["zero_kind"]) if spec["k"] == 0 else "not applicable",
             "examples": pick_examples(spec["record_id"], spec["k"] == 0)}
    return _msgs(prompts, _fill(prompts[spec["mode"]], fills))


def render_contrast(edit: dict, original_message: str, original_intents: list[dict], k: int, prompts: dict, cues: dict) -> list[dict]:
    lo, hi = LENGTH_BY_K[k]
    fills = {"original_message": original_message, "original_labels": labels_text(original_intents),
             "target_label": edit["target_label"], "old_state": edit["old_state"], "new_state": edit["new_state"],
             "min_words": str(lo), "max_words": str(hi), "allowed_cues": ", ".join(cues["allowed"]),
             "forbidden_cues": ", ".join(cues["reserved"]) or "none",
             "k_words": {1: "ONE", 2: "TWO", 3: "THREE"}[k]}
    sugg = cue_suggestions(edit["new_state"], edit["record_id"], 1, cues["allowed"], cues["pools"])
    extra = (f'The new state {edit["new_state"]} means: {STATE_MEANING[edit["new_state"]]}. '
             f'Cue suggestions for {edit["target_label"]}: {" / ".join(sugg)}')
    return _msgs(prompts, _fill(prompts["CONTRAST_EDIT"], fills) + "\n" + extra)


def render_probe(probe: dict, original_message: str, original_intents: list[dict], k: int, prompts: dict, cues: dict) -> list[dict]:
    fills = {"original_message": original_message, "original_labels": labels_text(original_intents),
             "misleading_cue": probe["cue"]}
    extra = f'Attach the phrase "{probe["cue"]}" to the request labelled {probe["target_label"]}.'
    return _msgs(prompts, _fill(prompts["PROBE_EDIT"], fills) + "\n" + extra)


# ---------------------------------------------------------------- checks
def norm_text(t: str) -> str:
    return " ".join(t.lower().split())


def ngrams(text: str, n: int = 5) -> set[str]:
    t = norm_text(text)
    return {t[i:i + n] for i in range(max(len(t) - n + 1, 1))}


def jaccard(a: set, b: set) -> float:
    return len(a & b) / len(a | b) if a | b else 1.0


def parse_output(content: str | None, names: set[str]) -> dict | None:
    """The parsed object if it satisfies the output schema, else None."""
    try:
        obj = json.loads(content or "")
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(obj, dict) or set(obj) != {"message", "intents"} or not isinstance(obj["message"], str):
        return None
    if not isinstance(obj["intents"], list) or len(obj["intents"]) > 3:
        return None
    for it in obj["intents"]:
        if not (isinstance(it, dict) and set(it) == {"label", "state", "evidence_span"}
                and it["label"] in names and it["state"] in STATES and isinstance(it["evidence_span"], str)):
            return None
    return obj


def spans_ok(msg: str, intents: list[dict]) -> bool:
    """Every span is a non-empty exact substring (first occurrence) and spans do not overlap."""
    spans = []
    for it in intents:
        s = it["evidence_span"]
        pos = msg.find(s) if s else -1
        if pos < 0:
            return False
        spans.append((pos, pos + len(s)))
    spans.sort()
    return all(spans[i][1] <= spans[i + 1][0] for i in range(len(spans) - 1))


def run_checks(res, c: dict, names: set[str], records: list[dict], grams: dict) -> tuple[dict, dict | None]:
    """c: expected (list of (label,state)), min_words, max_words, reserved, exempt (record ids), original (str|None), cue (str|None)."""
    checks: dict[str, bool] = dict.fromkeys(CHECK_NAMES[:9], False)
    checks["api_ok"] = bool(res.ok and res.content)
    checks["not_truncated"] = checks["api_ok"] and res.finish_reason != "length"
    checks["provider_pinned"] = "coreweave" in (res.provider or "").lower()
    obj = parse_output(res.content, names) if checks["api_ok"] else None
    checks["json_schema"] = obj is not None
    if obj:
        msg = obj["message"]
        checks["spec_match"] = Counter((x["label"], x["state"]) for x in obj["intents"]) == Counter(map(tuple, c["expected"]))
        checks["word_count"] = c["min_words"] <= len(msg.split()) <= c["max_words"]
        checks["spans_verbatim"] = spans_ok(msg, obj["intents"])
        banned = [p for p in c["reserved"] if p != c.get("cue")]       # a requested probe cue is exempt (never reserved)
        checks["reserved_cue_absent"] = not any(_cue_present(msg, p) for p in banned)
        g = ngrams(msg)
        checks["not_duplicate"] = all(jaccard(g, grams[r["record_id"]]) < 0.8
                                      for r in records if r["record_id"] not in c["exempt"])
        if c.get("original") is not None:
            checks["text_changed"] = norm_text(msg) != norm_text(c["original"])
        if c.get("cue") is not None:
            checks["cue_introduced"] = (not _cue_present(c["original"], c["cue"])) and _cue_present(msg, c["cue"])
        checks["declined_final"] = declined_final(obj["intents"])
        checks["no_filler"] = no_filler(msg, len(c["expected"]))
        if c.get("now_implicit"):
            checks["now_implicit"] = IMMEDIACY_RE.search(msg) is None
        if c.get("paraphrase"):
            checks["label_paraphrased"] = not any(label_named(l, msg) for l in c["paraphrase"])
    elif c.get("original") is not None:
        checks["text_changed"] = False
        if c.get("cue") is not None:
            checks["cue_introduced"] = False
    return checks, obj


# ---------------------------------------------------------------- generation loop
def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class PoolRun:
    """One generation run for a pool: runs items with retries and replacements, collects records and attempts."""

    def __init__(self, pool: str, out_dir: Path, seed: int, prompts: dict, cues: dict, names: list[str],
                 sampler: Sampler, rng):
        self.pool, self.out, self.seed = pool, out_dir, seed
        self.prompts, self.cues, self.names, self.nameset = prompts, cues, names, set(names)
        self.sampler, self.rng = sampler, rng
        self.verifier = Verifier(names)
        self.fmt = {"type": "json_schema",
                    "json_schema": {"name": "quotedscope_message", "strict": True, "schema": build_schema(names)}}
        self.records: list[dict] = []
        self.grams: dict[str, set] = {}
        self.attempts: list[dict] = []
        self.specs: list[dict] = []
        self.probe_links: list[dict] = []
        self.outcomes: list[dict] = []     # one row per (item, round): mode, item id, accepted?
        self.failed_items: list[str] = []
        self.stopped: str | None = None
        self.run_cost = 0.0
        self._att_file = None

    # ---- low level
    def _log_attempt(self, row: dict) -> None:
        self.attempts.append(row)
        self._att_file.write(json.dumps(row, ensure_ascii=False) + "\n")
        self._att_file.flush()

    def _try(self, spec_row: dict, mode: str, messages: list[dict], c: dict, group_id) -> tuple[dict | None, int]:
        """Up to MAX_ATTEMPTS calls for one record; returns (parsed output | None, attempts used)."""
        rid = spec_row["record_id"]
        for attempt in range(1, MAX_ATTEMPTS + 1):
            res = chat(messages, record_id=rid, attempt=attempt, purpose=f"generate_pool_{self.pool}",
                       response_format=self.fmt)
            checks, obj = run_checks(res, c, self.nameset, self.records, self.grams)
            if c.get("original") is None:                       # text_changed / cue_introduced only apply to edits
                checks.pop("text_changed", None)
                checks.pop("cue_introduced", None)
            elif c.get("cue") is None:
                checks.pop("cue_introduced", None)
            reason = next((n for n in CHECK_NAMES if n in checks and not checks[n]), None)
            verdict = None
            if reason is None:                                  # verifier only after every model-free check passed
                verdict = self.verifier(obj["message"], record_id=rid, attempt=attempt, purpose=self.pool)
                self.run_cost += verdict["cost_usd"]
                checks["label_supported"] = label_supported([e[0] for e in c["expected"]], verdict)
                if not checks["label_supported"]:
                    reason = "label_supported"
                obj["_verifier"] = verdict
            self.run_cost += res.cost_usd
            self._log_attempt({
                "record_id": rid, "group_id": group_id, "pool": self.pool, "role": spec_row["role"], "mode": mode,
                "attempt": attempt, "seed": res.seed, "prompt_id": PROMPT_ID, "messages": messages,
                "expected": [list(e) for e in c["expected"]], "content": res.content,
                "finish_reason": res.finish_reason, "provider": res.provider, "generation_id": res.generation_id,
                "input_tokens": res.input_tokens, "output_tokens": res.output_tokens, "cost_usd": res.cost_usd,
                "checks": checks, "decision": "reject" if reason else "accept", "rejection_reason": reason,
                "error": res.error, "verifier": verdict, "timestamp": now_iso()})
            print(f"{rid} [{mode}] attempt {attempt}: {'reject ' + reason if reason else 'accept'} "
                  f"(run ${self.run_cost:.5f}, ledger ${ledger_spent():.5f})", flush=True)
            if not reason:
                return obj, attempt
        return None, MAX_ATTEMPTS

    def _accept(self, spec_row: dict, obj: dict, role: str, group_id, mode: str, k: int, style: str, tone: str,
                changed_label=None, extra: dict | None = None) -> dict:
        rec = {"record_id": spec_row["record_id"], "message": obj["message"],
               "intents": [{"label": i["label"], "state": i["state"]} for i in obj["intents"]],
               "group_id": group_id, "role": role, "changed_label": changed_label,
               "mode": mode, "k": k, "style": style, "tone": tone,
               "evidence_spans": [i["evidence_span"] for i in obj["intents"]], **(extra or {})}
        if obj.get("_verifier"):
            v = obj["_verifier"]
            rec["verifier_intents"] = [{"label": x["label"], "state": x["state"]} for x in v["intents"]]
            rec["state_flags"] = state_flags([(i["label"], i["state"]) for i in obj["intents"]], v)
        self.records.append(rec)
        self.grams[rec["record_id"]] = ngrams(rec["message"])
        return rec

    def _standard_check(self, spec: dict) -> dict:
        return {"expected": [(x["label"], x["state"]) for x in spec["intents"]], "min_words": spec["min_words"],
                "max_words": spec["max_words"], "reserved": self.cues["reserved"], "exempt": set(),
                "original": None, "cue": None, "now_implicit": spec.get("now_implicit", False),
                "paraphrase": [x["label"] for x in spec["intents"] if x.get("paraphrase")]}

    # ---- items
    def run_standard(self, spec: dict) -> bool:
        for rnd in (0, 1):
            if rnd:
                spec = resample_standard(spec, self.sampler)
            self.specs.append(spec)
            obj, _ = self._try(spec, spec["mode"], render_generate(spec, self.prompts, self.cues),
                               self._standard_check(spec), None)
            self.outcomes.append({"mode": spec["mode"], "item": spec["record_id"], "ok": obj is not None})
            if obj:
                self._accept(spec, obj, "standard", None, spec["mode"], spec["k"], spec["style"], spec["tone"],
                             extra={"source_ids": [x["source_id"] for x in spec["intents"]]})
                return True
        self.failed_items.append(spec["record_id"].removesuffix("-r1"))
        print(f"{self.failed_items[-1]}: FAILED after replacement; moving on", flush=True)
        return False

    def run_pair(self, pair: dict) -> bool:
        for rnd in (0, 1):
            if rnd:
                pair = resample_pair(pair, self.pool, self.sampler)
            a, e = pair["a"], pair["edit"]
            self.specs.extend([{**a, "kind": "pair_a"}, {**e, "kind": "pair_b", "k": a["k"],
                                                         "source_ids": [x["source_id"] for x in a["intents"]]}])
            obj_a, _ = self._try(a, a["mode"], render_generate(a, self.prompts, self.cues),
                                 self._standard_check(a), a["group_id"])
            self.outcomes.append({"mode": a["mode"], "item": a["record_id"], "ok": obj_a is not None})
            if not obj_a:
                continue
            exp_b = [(x["label"], e["new_state"] if i == e["target_idx"] else x["state"])
                     for i, x in enumerate(a["intents"])]
            msgs = render_contrast(e, obj_a["message"], obj_a["intents"], a["k"], self.prompts, self.cues)
            c = {"expected": exp_b, "min_words": a["min_words"], "max_words": a["max_words"],
                 "reserved": self.cues["reserved"], "exempt": {a["record_id"]}, "original": obj_a["message"],
                 "cue": None}
            obj_b, _ = self._try(e, "CONTRAST_EDIT", msgs, c, a["group_id"])
            self.outcomes.append({"mode": "CONTRAST_EDIT", "item": e["record_id"], "ok": obj_b is not None})
            if obj_b:
                srcs = [x["source_id"] for x in a["intents"]]
                self._accept(a, obj_a, "contrast_a", a["group_id"], "GENERATE", a["k"], a["style"], a["tone"],
                             e["target_label"], {"source_ids": srcs})
                self._accept(e, obj_b, "contrast_b", a["group_id"], "CONTRAST_EDIT", a["k"], a["style"], a["tone"],
                             e["target_label"], {"source_ids": srcs, "old_state": e["old_state"],
                                                 "new_state": e["new_state"]})
                return True
        self.failed_items.append(pair["group_id"].removesuffix("-r1"))
        print(f"{self.failed_items[-1]}: pair FAILED after regeneration; moving on", flush=True)
        return False

    def run_probe(self, probe: dict) -> bool:
        for rnd in (0, 1):
            if rnd:
                probe = resample_probe(probe, self.cues, self.rng)
            self.specs.append({k: v for k, v in probe.items() if k != "original"} | {"original_id": probe["original"]["record_id"]})
            o = probe["original"]
            msgs = render_probe(probe, o["message"], o["intents"], len(o["intents"]), self.prompts, self.cues)
            k = len(o["intents"])
            lo, hi = LENGTH_BY_K[k]
            c = {"expected": [(x["label"], x["state"]) for x in o["intents"]], "min_words": lo, "max_words": hi,
                 "reserved": self.cues["reserved"], "exempt": {o["record_id"]}, "original": o["message"],
                 "cue": probe["cue"]}
            obj, _ = self._try(probe, "PROBE_EDIT", msgs, c, probe["group_id"])
            self.outcomes.append({"mode": "PROBE_EDIT", "item": probe["record_id"], "ok": obj is not None})
            if obj:
                orig_rec = next(r for r in self.records if r["record_id"] == o["record_id"])
                orig_rec["group_id"] = probe["group_id"]            # original stays role "standard"
                rec = self._accept(probe, obj, "probe_edit", probe["group_id"], "PROBE_EDIT", k,
                                   orig_rec["style"], orig_rec["tone"], None,
                                   {"probe_of": o["record_id"], "probe_cue": probe["cue"],
                                    "probe_label": probe["target_label"]})
                self.probe_links.append({"group_id": probe["group_id"], "original": o["record_id"],
                                         "edit": rec["record_id"], "cue": probe["cue"]})
                return True
        self.failed_items.append(probe["record_id"].removesuffix("-r1"))
        print(f"{self.failed_items[-1]}: probe FAILED after replacement; moving on", flush=True)
        return False

    # ---- orchestration
    def run(self, std_specs: list[dict], pair_specs: list[dict], n_probes: int) -> None:
        self.out.mkdir(parents=True, exist_ok=True)
        self._att_file = open(self.out / "attempts.jsonl", "a", encoding="utf-8", newline="\n")
        try:
            for s in std_specs:
                self.run_standard(s)
            for p in pair_specs:
                self.run_pair(p)
            if n_probes:
                originals = [r for r in self.records if r["role"] == "standard" and r["k"] >= 1]
                probes = build_probe_specs(self.pool, originals, n_probes, self.cues, self.rng)
                if len(probes) < n_probes:
                    print(f"WARNING: only {len(probes)} probes could be specified (wanted {n_probes})")
                for pr in probes:
                    self.run_probe(pr)
        except BudgetError as e:
            self.stopped = str(e)
            print(f"STOPPED (budget): {e}", flush=True)
        finally:
            self._att_file.close()
            self.write_outputs()

    # ---- outputs
    def write_outputs(self) -> None:
        write_jsonl(self.out / "specs.jsonl", self.specs)
        write_jsonl(self.out / "records.jsonl", self.records)
        write_jsonl(self.out / "probe_links.jsonl", self.probe_links)
        (self.out / "summary.json").write_text(json.dumps(self.summary(), indent=2, ensure_ascii=False) + "\n",
                                               encoding="utf-8")

    def summary(self) -> dict:
        att, rec = self.attempts, self.records
        by_attempt = {}
        for n in range(1, MAX_ATTEMPTS + 1):
            a = [x for x in att if x["attempt"] == n]
            ok = sum(x["decision"] == "accept" for x in a)
            by_attempt[n] = {"attempts": len(a), "accepted": ok, "acceptance_rate": round(ok / len(a), 3) if a else None}
        modes = {}
        for m in sorted({x["mode"] for x in att}):
            a = [x for x in att if x["mode"] == m]
            g = [o for o in self.outcomes if o["mode"] == m]
            modes[m] = {"attempts": len(a), "accepted_attempts": sum(x["decision"] == "accept" for x in a),
                        "attempt_acceptance_rate": round(sum(x["decision"] == "accept" for x in a) / len(a), 3),
                        "item_rounds": len(g), "item_rounds_accepted": sum(o["ok"] for o in g),
                        "rejections_by_reason": dict(Counter(x["rejection_reason"] for x in a if x["rejection_reason"]))}
        std = [r for r in rec if r["role"] == "standard"]
        return {"pool": self.pool, "seed": self.seed, "attempts": len(att), "accepted_records": len(rec),
                "records_by_role": dict(Counter(r["role"] for r in rec)),
                "acceptance_by_attempt_number": by_attempt, "by_mode": modes,
                "rejections_by_reason": dict(Counter(x["rejection_reason"] for x in att if x["rejection_reason"])),
                "spec_match_failures_detail": spec_match_detail(att),
                "truncations": sum(x["finish_reason"] == "length" for x in att),
                "cost_usd_run": round(sum(x["cost_usd"] for x in att), 6),
                "cost_usd_ledger_total": round(ledger_spent(), 6),
                "failed_items": self.failed_items, "stopped_reason": self.stopped,
                "k_distribution_standard": dict(sorted(Counter(r["k"] for r in std).items())),
                "state_distribution_all_intents": dict(Counter(i["state"] for r in rec for i in r["intents"])),
                "state_distribution_standard": dict(Counter(i["state"] for r in std for i in r["intents"])),
                "style_distribution_standard": dict(Counter(r["style"] for r in std)),
                "tone_distribution_standard": dict(Counter(r["tone"] for r in std)),
                "probe_cues": dict(Counter(r["probe_cue"] for r in rec if r["role"] == "probe_edit")),
                "contrast_transitions": dict(Counter(f'{r["old_state"]}->{r["new_state"]}' for r in rec if r["role"] == "contrast_b"))}


def spec_match_detail(att: list[dict]) -> dict:
    """Why spec_match failed: extra intents, missing intents, or a wrong state on a requested label."""
    out: Counter = Counter()
    for a in att:
        if a["rejection_reason"] != "spec_match":
            continue
        try:
            got = Counter((i["label"], i["state"]) for i in json.loads(a["content"])["intents"])
        except Exception:
            continue
        want = Counter(map(tuple, a["expected"]))
        gl, wl = {l for l, _ in got}, {l for l, _ in want}
        if gl - wl:
            out["extra_intent_added"] += 1
        if wl - gl:
            out["requested_intent_missing"] += 1
        if any(l in wl and (l, s) not in want for l, s in got):
            out["wrong_state_on_requested_label"] += 1
        if gl == wl and got != want and not any(l in wl and (l, s) not in want for l, s in got):
            out["duplicate_or_count_mismatch"] += 1
    return dict(out)


# ---------------------------------------------------------------- review packages
def review_columns() -> list[str]:
    cols = ["item_no", "message", "n_intents"]
    for n in (1, 2, 3):
        cols += [f"i{n}_{f}" for f in ("description", "label", "status", "polarity", "timing", "evidence_span")]
    return cols + ["naturalness", "minutes_spent", "notes", "pair_or_probe_check"]


def _intents_text(r: dict) -> str:
    return "; ".join(f'{i["label"]}:{i["state"]}' for i in r["intents"]) or "(none)"


def _write_csv(path: Path, cols: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


README_BLIND = """# {pool} - blind review

{who}

- Review independently and **blind**: do not open `data/generated/{pool}/` (it contains the intended labels and the key).
- Follow `docs/annotation_guide.md`. Leave `item_no` and `message` unchanged.
- Allowed values: `n_intents` 0, 1, 2, 3 or unclear; `iN_label` one of the 77 BANKING77 labels or unclear;
  `iN_status` done / open; `iN_polarity` want / not_want / N/A; `iN_timing` now / later / N/A;
  `naturalness` ok / not ok. `iN_description` and `iN_evidence_span` are free text (shortest supporting span).
- Write `minutes_spent` for every message.
- `pair_or_probe_check` is free text. Leave it empty during the blind pass; it is used later, unblinded, to record
  whether a contrast pair or cue-swap probe is valid (same labels except the one changed state / same labels and states).
- The file contains {n} messages: standard messages, both versions of every contrast pair and every cue-swap probe edit,
  shuffled so that matched messages are not adjacent.
"""

README_AUDIT = """# pilot_main - audit sample

{n} messages drawn from the accepted pilot training messages, stratified by number of intents (k) and balanced over
style, tone and state. Audits are **not blind**: the intended labels are shown (`intended_labels`).

For each message fill `labels_correct` (yes / no: does the wording support exactly the intended labels and states?),
`naturalness` (ok / not ok) and `notes`. The audit estimates the error rate of automatically accepted training data;
it does not accept or reject individual records.
"""


def write_review(pool: str, records: list[dict], seed: int, data_dir: Path) -> Path:
    rep = ROOT / "reports" / f"{pool}_review"
    rep.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed + 99)
    if pool == "pilot_main":
        std = [r for r in records if r["role"] == "standard"]
        chosen = _audit_sample(std, 60, rng)
        rows = [{"audit_no": i, "record_id": r["record_id"], "k": r["k"], "style": r["style"], "tone": r["tone"],
                 "message": r["message"], "intended_labels": _intents_text(r), "labels_correct": "",
                 "naturalness": "", "notes": ""} for i, r in enumerate(chosen, 1)]
        _write_csv(rep / "audit_sample.csv", ["audit_no", "record_id", "k", "style", "tone", "message",
                                              "intended_labels", "labels_correct", "naturalness", "notes"], rows)
        (rep / "README.md").write_text(README_AUDIT.format(n=len(rows)), encoding="utf-8", newline="\n")
        return rep
    cols = review_columns()
    reviewers = [("shai", "review_shai.csv", 1), ("liza", "review_liza.csv", 2)] if pool == "dev_eval" \
        else [("single", "review_single.csv", 1)]
    key_rows = []
    for who, fname, s in reviewers:
        order = np.random.default_rng(seed * 10 + s).permutation(len(records))
        rows = []
        for item_no, idx in enumerate(order, 1):
            r = records[int(idx)]
            rows.append({"item_no": item_no, "message": r["message"]})
            key_rows.append({"annotator": who, "item_no": item_no, "record_id": r["record_id"], "role": r["role"],
                             "group_id": r["group_id"] or "", "changed_label": r["changed_label"] or "",
                             "intended_labels": _intents_text(r)})
        _write_csv(rep / fname, cols, rows)
    _write_csv(data_dir / "review_key.csv",
               ["annotator", "item_no", "record_id", "role", "group_id", "changed_label", "intended_labels"], key_rows)
    who_txt = ("Shai and Liza each get their own file (`review_shai.csv`, `review_liza.csv`): the same messages in a "
               "different order." if pool == "dev_eval" else
               "Single reviewer (dev tuning set): `review_single.csv`.")
    (rep / "README.md").write_text(README_BLIND.format(pool=pool, who=who_txt, n=len(records)), encoding="utf-8",
                                   newline="\n")
    return rep


def _audit_sample(std: list[dict], n: int, rng) -> list[dict]:
    """Stratified by k (proportional, largest remainder), greedily balanced over style, tone and states within k."""
    if len(std) <= n:
        return list(std)
    by_k = {k: [r for r in std if r["k"] == k] for k in range(4)}
    alloc = largest_remainder(n, {k: len(v) for k, v in by_k.items() if v})
    out = []
    for k, cnt in alloc.items():
        pool = [by_k[k][int(i)] for i in rng.permutation(len(by_k[k]))]
        seen: Counter = Counter()
        for _ in range(min(cnt, len(pool))):
            def score(r):
                keys = [("style", r["style"]), ("tone", r["tone"])] + [("state", i["state"]) for i in r["intents"]]
                return sum(1.0 / (1 + seen[x]) for x in keys)
            best = max(pool, key=score)
            pool.remove(best)
            seen.update([("style", best["style"]), ("tone", best["tone"])] + [("state", i["state"]) for i in best["intents"]])
            out.append(best)
    return [out[int(i)] for i in rng.permutation(len(out))]


# ---------------------------------------------------------------- dry run helpers
def build_all_specs(pool: str, n_standard: int, n_pairs: int, seed: int):
    """Everything that can be specified before any API call: (std, pairs, sampler, rng, names, cues, prompts)."""
    names, compat = load_label_types()
    by_label = load_sources(pool)
    missing = set(compat) - set(by_label)
    assert not missing, f"labels without eligible sources in pool {pool}: {sorted(missing)[:5]}"
    rng = np.random.default_rng(seed)
    sampler = Sampler(by_label, compat, rng)
    std = build_standard_specs(pool, n_standard, sampler, rng)
    pairs = build_pair_specs(pool, n_pairs, sampler, rng) if n_pairs else []
    return std, pairs, sampler, rng, names, load_cues(), load_prompts()


def spec_table(std: list[dict], pairs: list[dict], probes: list[dict]) -> str:
    lines = [f'{"id":22} {"role":13} {"k":1} {"style":16} {"tone":10} {"words":7} intents / edit']
    for s in std:
        it = "; ".join(f'{x["label"]}:{x["state"]}' for x in s["intents"]) or f'({s["zero_kind"]})'
        lines.append(f'{s["record_id"]:22} {"standard":13} {s["k"]} {s["style"]:16} {s["tone"]:10} '
                     f'{s["min_words"]}-{s["max_words"]:<4} {it}')
    for p in pairs:
        a, e = p["a"], p["edit"]
        it = "; ".join(f'{x["label"]}:{x["state"]}' for x in a["intents"])
        lines.append(f'{a["record_id"]:22} {"contrast_a":13} {a["k"]} {a["style"]:16} {a["tone"]:10} '
                     f'{a["min_words"]}-{a["max_words"]:<4} {it}')
        lines.append(f'{e["record_id"]:22} {"contrast_b":13} {a["k"]} {"":16} {"":10} {"":7} '
                     f'{e["target_label"]}: {e["old_state"]} -> {e["new_state"]}')
    for p in probes:
        o = p["original"]
        lines.append(f'{p["record_id"]:22} {"probe_edit":13} {len(o["intents"])} {"":16} {"":10} {"":7} '
                     f'original {o["record_id"]}; cue "{p["cue"]}" on {p["target_label"]} ({p["target_state"]})')
    return "\n".join(lines)


def prepare_output_dir(pool: str, force: bool) -> Path:
    out = ROOT / "data" / "generated" / pool
    if (out / "records.jsonl").exists():
        if not force:
            raise SystemExit(f"{out} already has records.jsonl; use --force to overwrite the outputs "
                             f"(attempts.jsonl is always appended to)")
        for name in ("specs.jsonl", "records.jsonl", "probe_links.jsonl", "summary.json", "review_key.csv"):
            (out / name).unlink(missing_ok=True)
        shutil.rmtree(ROOT / "reports" / f"{pool}_review", ignore_errors=True)
    return out
