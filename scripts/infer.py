"""End-to-end inference on one message: Model A (which intents?) -> Model B (which state for each?).

Shows every step: Model A's top scores and threshold, the detected intents, Model B's three head
probabilities per intent, the hierarchical decoding, and the final (intent, state) tuples.

    python scripts/infer.py --text "I was charged twice yesterday. Please don't change my PIN."
    python scripts/infer.py --text "..." --arm CF --json        # machine-readable output
    python scripts/infer.py --examples                          # the documented demo messages

Models come from models/model_a/ and models/model_b_<arm>/ (train them with notebook 04).
Scores are uncalibrated sigmoid/softmax outputs: model scores, not probabilities of being correct.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch  # before pandas on Windows

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from transformers import AutoModelForSequenceClassification, AutoTokenizer  # noqa: E402

from scripts.qs.schema import HEADS, decode_state  # noqa: E402
from scripts.train_model_a import decide, predict_probs  # noqa: E402
from scripts.train_model_b import HEAD_NAMES, collate, load_model  # noqa: E402

TOPICS12 = None  # filled lazily from the pipeline (kept optional so the script runs without the data folder)

# Demo inputs. The first is a real TRAINING message (the models have seen it). The others were written by hand
# for this demo and are in no dataset. Development messages are never used here.
EXAMPLES = [
    ("training message train-s0178 (seen in training)",
     "I've been charged twice for the same grocery payment and need help checking why. I'll ask about which "
     "countries my card works in later. Please leave my PIN as it is; I don't want it changed."),
    ("hand-written, in no dataset",
     "Hi, I already activated the new card last night, thanks. Could you tell me today's exchange rate for "
     "euros? Next month I'll probably want to close this account."),
    ("hand-written, in no dataset (no intent)",
     "Thanks a lot for sorting that out so quickly yesterday, have a nice weekend!"),
]


class Pipeline:
    def __init__(self, arm: str = "CF", device: str | None = None):
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        a_dir = ROOT / "models" / "model_a"
        self.meta_a = json.loads((a_dir / "threshold.json").read_text())
        self.tok_a = AutoTokenizer.from_pretrained(a_dir)
        self.model_a = AutoModelForSequenceClassification.from_pretrained(a_dir).to(self.device).eval()
        self.names = [self.model_a.config.id2label[i] for i in range(self.model_a.config.num_labels)]
        self.arm = arm
        self.model_b, self.tok_b, self.meta_b = load_model(ROOT / "models" / f"model_b_{arm}", self.device)

    @torch.no_grad()
    def run(self, message: str) -> dict:
        ml = self.meta_a.get("max_length", 128)
        probs = predict_probs(self.model_a, self.tok_a, [message], self.device, ml)[0]
        tau, cap = self.meta_a["tau"], self.meta_a["max_labels"]
        ids, capped = decide(probs, tau, cap)
        top = sorted(range(len(probs)), key=lambda i: -probs[i])[:5]
        out = {"message": message,
               "model_a": {"tau": tau, "cap": cap, "capped": bool(capped),
                           "top5": [{"label": self.names[i], "score": round(float(probs[i]), 3)} for i in top],
                           "detected": [self.names[i] for i in ids]},
               "model_b": [], "tuples": [], "arm": self.arm}
        if ids:
            items = [{"label": self.names[i], "message": message} for i in ids]
            b = collate(items, self.tok_b, self.meta_b.get("max_length", 128), with_labels=False)
            b = {k: v.to(self.device) for k, v in b.items()}
            logits = self.model_b(**b)
            for j, it in enumerate(items):
                p = {n: torch.softmax(logits[n][j].float(), -1).tolist() for n in HEAD_NAMES}
                arg = {n: HEADS[n][int(torch.tensor(p[n]).argmax())] for n in HEAD_NAMES}
                state = decode_state(arg["status"], arg["polarity"], arg["timing"])
                out["model_b"].append({
                    "label": it["label"],
                    "input": f"{it['label'].replace('_', ' ')} [SEP] {message[:60]}{'…' if len(message) > 60 else ''}",
                    "heads": {n: {HEADS[n][k]: round(v, 3) for k, v in enumerate(p[n])} for n in HEAD_NAMES},
                    "argmax": arg, "state": state})
                out["tuples"].append({"label": it["label"], "state": state})
        return out


def show(r: dict, title: str = "") -> None:
    a = r["model_a"]
    print("=" * 100)
    if title:
        print(f"[{title}]")
    print("MESSAGE:", r["message"])
    print(f"\nModel A (77 sigmoid outputs; keep scores >= tau={a['tau']}, at most {a['cap']}):")
    for t in a["top5"]:
        mark = "->" if t["label"] in a["detected"] else "  "
        print(f"  {mark} {t['label']:<34} {t['score']:.3f}")
    print("  detected:", a["detected"] or "none (zero intents)")
    for b in r["model_b"]:
        h = b["heads"]
        print(f"\nModel B ({r['arm']}) input: \"{b['input']}\"")
        print(f"  status   done {h['status']['done']:.2f} | open {h['status']['open']:.2f}   -> {b['argmax']['status']}")
        if b["argmax"]["status"] == "open":
            print(f"  polarity want {h['polarity']['want']:.2f} | not_want {h['polarity']['not_want']:.2f}   -> {b['argmax']['polarity']}")
            if b["argmax"]["polarity"] == "want":
                print(f"  timing   now {h['timing']['now']:.2f} | later {h['timing']['later']:.2f}   -> {b['argmax']['timing']}")
        print(f"  decoded state: {b['state']}")
    print("\nOUTPUT:", json.dumps({"intents": r["tuples"]}))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text", help="one customer message")
    ap.add_argument("--examples", action="store_true", help="run the documented demo messages")
    ap.add_argument("--arm", default="CF", help="Model B arm: main | S | CF (default CF)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of the readable trace")
    a = ap.parse_args()
    if not a.text and not a.examples:
        ap.error("give --text or --examples")
    sys.stdout.reconfigure(encoding="utf-8")
    pipe = Pipeline(a.arm)
    runs = [("", a.text)] if a.text else EXAMPLES
    for title, msg in runs:
        r = pipe.run(msg)
        print(json.dumps(r, ensure_ascii=False)) if a.json else show(r, title)


if __name__ == "__main__":
    main()
