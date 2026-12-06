# Local fallback benchmark

The RTX 4080 is present with 16,376 MiB VRAM. PyTorch reports functional CUDA access. The benchmark runner pins the
model and tokenizer to revision `0e9e39f249a16976918f6564b8830bc894c89659` of `meta-llama/Llama-3.1-8B-Instruct`, uses
bitsandbytes int8, and retains the planned decoding and seed rules. It tests k = 1 and k = 3 originals plus a reword
and contrast of the same k = 3 original. It records every attempt, acceptance, output-token throughput, peak CUDA
memory and a run-time projection if usable messages are produced.

**Blocked before model load.** Hugging Face returned HTTP 401 for the pinned `config.json`. The environment has no
Hugging Face authentication and the checkpoint is gated. No generation occurred, so throughput, VRAM under model
load, acceptance, and projected hours are unmeasured. The benchmark needs a Hugging Face account with authorized
access to that checkpoint, authenticated in the project environment. [Checkpoint access](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct)

Once access is available, the benchmark command is `.venv/Scripts/python scripts/task3_local_fallback.py`. Raw outputs
stay local and the benchmark remains a fallback engineering diagnostic, separate from the one stronger-generator
eligibility run.
