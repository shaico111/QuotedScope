"""Benchmark the planned local fallback on two bases and one matched reword/contrast group."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

MODEL = "meta-llama/Llama-3.1-8B-Instruct"
REVISION = "0e9e39f249a16976918f6564b8830bc894c89659"
OUT = ROOT / "data" / "generated" / "local_fallback_benchmark"
MAX_ATTEMPTS = 3
MAX_NEW_TOKENS = 400


def run():
    # Torch must load before transformers, pandas or pyarrow on Windows.
    import torch
    from huggingface_hub import hf_hub_download
    from huggingface_hub.errors import GatedRepoError
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    from scripts import pilot_recovery as recovery, pilot_revision as revision
    from scripts.pilot_evaluate import FULL_UNITS
    from scripts.qs import gen_v2 as v, generation as g
    from scripts.qs.openrouter import seed_for

    OUT.mkdir(exist_ok=True)
    try:
        hf_hub_download(MODEL, "config.json", revision=REVISION)
    except GatedRepoError as exc:
        probe = {"status": "blocked", "reason": "Authorized Hugging Face access to gated weights is required",
                 "http_status": exc.response.status_code, "model": MODEL, "revision": REVISION,
                 "cuda_available": torch.cuda.is_available(), "gpu": torch.cuda.get_device_name() if torch.cuda.is_available() else None}
        revision.write_json(OUT / "access_probe.json", probe)
        print(json.dumps(probe), flush=True)
        raise SystemExit(1) from None
    if not torch.cuda.is_available():
        raise SystemExit("The planned fallback benchmark requires the project CUDA GPU.")
    if (OUT / "attempts.jsonl").exists():
        raise SystemExit("Benchmark attempts already exist. Keep the previous run for traceability.")

    tokenizer = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    model = AutoModelForCausalLM.from_pretrained(MODEL, revision=REVISION, device_map={"": 0},
                                               quantization_config=BitsAndBytesConfig(load_in_8bit=True))
    model.eval()
    names, _ = g.load_label_types()
    cues, prompts = g.load_cues(), v.load_prompts_v2(v.SCREENING_PROMPT_PATH)
    frozen = json.loads((revision.OUT / "frozen.json").read_text(encoding="utf-8"))
    specs = [next(a for a in frozen["assignments"] if a["k"] == k) for k in (1, 3)]
    totals = Counter()
    accepted = {}
    torch.cuda.reset_peak_memory_stats()
    with (OUT / "attempts.jsonl").open("x", encoding="utf-8") as log:
        for a in specs:
            for part in (("base",) if a["k"] == 1 else ("base", "reword", "contrast")):
                group = f"local:benchmark:{a['id']}:"
                rid = group + part
                if part == "base":
                    msgs = v.render_base(a, prompts, cues)
                    ctx = recovery.base_ctx(a, "benchmark", cues)
                else:
                    base = accepted.get(group + "base")
                    if not base:
                        totals["skipped_without_base"] += 1
                        continue
                    mode = "REWORD_EDIT" if part == "reword" else "CONTRAST_EDIT"
                    msgs = v.render_edit(mode, a, base["message"], base["intents"], prompts, cues)
                    ctx = recovery.edit_ctx(a, "benchmark", mode, base, cues)
                    ctx["allow_contrast_repair"] = True
                ctx.update(provider_substr="local", grams={k: g.ngrams(r["message"]) for k, r in accepted.items()})
                inputs = tokenizer.apply_chat_template(msgs, tokenize=True, add_generation_prompt=True,
                                                       return_tensors="pt", return_dict=True).to(model.device)
                for attempt in range(1, MAX_ATTEMPTS + 1):
                    seed = seed_for(rid, attempt)
                    torch.manual_seed(seed)
                    torch.cuda.synchronize()
                    begin = time.perf_counter()
                    with torch.inference_mode():
                        result = model.generate(**inputs, max_new_tokens=MAX_NEW_TOKENS, do_sample=True,
                                                temperature=0.8, top_p=0.95, pad_token_id=tokenizer.eos_token_id)
                    torch.cuda.synchronize()
                    elapsed = time.perf_counter() - begin
                    generated = result[0, inputs.input_ids.shape[-1]:]
                    response = tokenizer.decode(generated, skip_special_tokens=True).strip()
                    obj = v.parse_output(response, set(names))
                    res = SimpleNamespace(ok=True, content=response, provider="local",
                                          finish_reason="length" if len(generated) == MAX_NEW_TOKENS else "stop")
                    checks = v.run_checks_v2(res, obj, ctx)
                    checks.pop("provider_pinned")
                    failure = v.first_failure(checks)
                    log.write(json.dumps({"record_id": rid, "mode": ctx["mode"], "attempt": attempt, "seed": seed,
                                          "messages": msgs, "output": response, "checks": checks, "failure": failure,
                                          "tokens": len(generated), "seconds": elapsed}, ensure_ascii=False) + "\n")
                    log.flush()
                    totals.update({"attempts": 1, "output_tokens": len(generated), "seconds": elapsed})
                    if not failure:
                        accepted[rid] = obj
                        break
    seconds, tokens = totals["seconds"], totals["output_tokens"]
    summary = {"model": MODEL, "revision": REVISION, "tokenizer_revision": REVISION, "quantization": "bitsandbytes int8",
               "prompt_sha256": hashlib.sha256(v.SCREENING_PROMPT_PATH.read_bytes()).hexdigest(),
               "gpu": torch.cuda.get_device_name(), "torch": torch.__version__, "planned_units": 4,
               "accepted_units": len(accepted), "attempts": totals["attempts"], "output_tokens": tokens,
               "generation_seconds": seconds, "tokens_per_second": tokens / seconds if seconds else None,
               "accepted_per_attempt": len(accepted) / totals["attempts"] if totals["attempts"] else 0,
               "peak_allocated_vram_mib": torch.cuda.max_memory_allocated() / 2**20,
               "peak_reserved_vram_mib": torch.cuda.max_memory_reserved() / 2**20,
               "illustrative_full_hours": seconds * FULL_UNITS / len(accepted) / 3600 if accepted else None}
    revision.write_json(OUT / "summary.json", summary)
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    run()
