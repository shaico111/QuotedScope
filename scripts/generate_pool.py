"""QuotedScope pool generation CLI (library: scripts/qs/generation.py).

  python scripts/generate_pool.py --pool dev_tune   --n-standard 60  --dry-run
  python scripts/generate_pool.py --pool dev_eval   --n-standard 100 --n-pairs 25 --n-probes 20
  python scripts/generate_pool.py --pool pilot_main --n-standard 1000

Pools: dev_tune (sources pool dev_tune), dev_eval (pool dev_eval), pilot_main (pool train).
Pairs and probes exist for the dev pools only. Run from the repo root. Real runs call the OpenRouter API (cost!).
Outputs: data/generated/<pool>/{specs,attempts,records,probe_links}.jsonl, summary.json, review_key.csv (dev pools);
review package in reports/<pool>_review/.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.qs import generation as g  # noqa: E402


def dry_run(args, std, pairs, sampler, rng, cues, prompts) -> None:
    # probes need accepted standard messages: in a dry run take k >= 1 specs with a placeholder message
    originals = [{"record_id": s["record_id"], "message": g.PLACEHOLDER,
                  "intents": [{"label": x["label"], "state": x["state"]} for x in s["intents"]],
                  "style": s["style"], "tone": s["tone"]} for s in std if s["k"] >= 1]
    probes = g.build_probe_specs(args.pool, originals, args.n_probes, cues, rng) if args.n_probes else []
    print(g.spec_table(std, pairs, probes))
    print("\n--- distributions ---")
    print("k (standard):", dict(sorted(Counter(s["k"] for s in std).items())))
    print("states (standard):", dict(Counter(x["state"] for s in std for x in s["intents"])))
    if pairs:
        print("states (pair first messages):", dict(Counter(x["state"] for p in pairs for x in p["a"]["intents"])))
        print("transitions:", dict(Counter(f'{p["edit"]["old_state"]}->{p["edit"]["new_state"]}' for p in pairs)))
    if probes:
        print("probe cues:", dict(Counter(p["cue"] for p in probes)))
    print("styles:", dict(Counter(s["style"] for s in std)), "tones:", dict(Counter(s["tone"] for s in std)))
    allspecs = std + [p["a"] for p in pairs]
    n_lab = Counter(x["label"] for s in allspecs for x in s["intents"])
    n_src = Counter(x["source_id"] for s in allspecs for x in s["intents"])
    print(f"distinct labels: {len(n_lab)} (max uses {max(n_lab.values(), default=0)}); "
          f"sources used: {len(n_src)}, reused: {sum(c > 1 for c in n_src.values())}")

    def show(title: str, msgs: list[dict]) -> None:
        print(f"\n=== rendered prompt: {title} ===\n[USER]\n{msgs[1]['content']}")

    print(f"\n[SYSTEM] (shared by all modes)\n{prompts['system']}")
    first_k = next((s for s in std if s["k"] >= 1), None)
    first_0 = next((s for s in std if s["k"] == 0), None)
    if first_k:
        show(f"GENERATE ({first_k['record_id']})", g.render_generate(first_k, prompts, cues))
    if first_0:
        show(f"GENERATE_ZERO ({first_0['record_id']})", g.render_generate(first_0, prompts, cues))
    if pairs:
        a, e = pairs[0]["a"], pairs[0]["edit"]
        show(f"CONTRAST_EDIT ({e['record_id']}, placeholder original)",
             g.render_contrast(e, g.PLACEHOLDER, a["intents"], a["k"], prompts, cues))
    if probes:
        p = probes[0]
        o = p["original"]
        show(f"PROBE_EDIT ({p['record_id']}, placeholder original)",
             g.render_probe(p, g.PLACEHOLDER, o["intents"], len(o["intents"]), prompts, cues))
    print("\n(dry run: no API calls, no files written)")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pool", required=True, choices=sorted(g.POOL_SOURCE))
    ap.add_argument("--n-standard", type=int, required=True, help="number of standard messages (k = 0/1/2/3 = 10/30/35/25 %%)")
    ap.add_argument("--n-pairs", type=int, default=0, help="contrast pairs (dev pools only)")
    ap.add_argument("--n-probes", type=int, default=0, help="cue-swap probes (dev pools only)")
    ap.add_argument("--seed", type=int, default=None, help="spec sampling seed (default: fixed per pool)")
    ap.add_argument("--dry-run", action="store_true", help="build specs, print table and one prompt per mode; no API calls")
    ap.add_argument("--force", action="store_true", help="overwrite existing records/specs/summary of the pool")
    args = ap.parse_args()
    if args.pool not in g.DEV_POOLS and (args.n_pairs or args.n_probes):
        ap.error("--n-pairs and --n-probes are only allowed for dev_tune and dev_eval")
    if args.n_probes and args.n_probes > args.n_standard * 0.9:
        ap.error("--n-probes must be at most the number of standard messages with k >= 1")
    seed = g.DEFAULT_SEED[args.pool] if args.seed is None else args.seed

    std, pairs, sampler, rng, names, cues, prompts = g.build_all_specs(args.pool, args.n_standard, args.n_pairs, seed)
    if args.dry_run:
        dry_run(args, std, pairs, sampler, rng, cues, prompts)
        return

    out = g.prepare_output_dir(args.pool, args.force)
    run = g.PoolRun(args.pool, out, seed, prompts, cues, names, sampler, rng)
    run.run(std, pairs, args.n_probes)
    if run.records:
        rep = g.write_review(args.pool, run.records, seed, out)
        print(f"review package: {rep}")
    print(json.dumps(run.summary(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
