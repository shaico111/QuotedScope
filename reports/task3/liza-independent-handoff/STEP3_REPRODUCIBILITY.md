# Step 3 generation code and provider logs

This archive documents the independent QuotedScope Step 3 generation runs. It gives the exact submitted provider payloads, the corresponding saved responses, the historical Python source, and an offline verification procedure. The [run ledger](METHOD_AND_RUNS.md) explains why each experiment was run and how to interpret it.

> **Blind review.** Finish and freeze the independent final-20 annotation sheets before opening the provider archive. Its prompts and response bodies contain the planned labels, states and generated messages. The blind sheets remain in [final20/](final20/).

| File | Contents |
| --- | --- |
| [STEP3_GENERATION_CODE.zip](STEP3_GENERATION_CODE.zip) | Python entry points for model screening, coverage, refusal, fixed-base edits, structured smoke test, original pilot and both later standalone batches. Includes the Step 3 bridge, response schema, prompts, tests, and relevant Step 1/2 source files. `verify_provider_logs.py` checks the separate logs ZIP. |
| [STEP3_PROVIDER_LOGS.zip](STEP3_PROVIDER_LOGS.zip) | Full saved application-level JSON requests and responses, contract and validation files where generated, and the active assignment inputs and lock for the standalone runs. `MANIFEST.json` records counts, costs and a SHA-256 checksum for each archived artifact. |

## Run coverage

| Experiment | OpenRouter responses | Entry point |
| --- | ---: | --- |
| Four-model screen | 16 | `QuotedScope-openrouter-screen/screen.py` |
| Zero- and three-topic coverage | 4 | `QuotedScope-openrouter-screen/coverage.py` |
| Three-topic refusal retest | 2 | `QuotedScope-openrouter-screen/refusal_recheck.py` |
| Fixed-base edit comparison | 6 | `QuotedScope-openrouter-screen/edit_pilot.py` |
| Structured JSON smoke test | 1 | `QuotedScope-openrouter-screen/production_json_smoke.py` |
| Original pilot, first five and remaining fifteen | 20 | `QuotedScope-openrouter-screen/pilot_five.py` and `pilot_remaining.py` |
| Fresh independent cohort | 15 | `QuotedScope-independent-15/prepare_and_run.py` |
| Final independent cohort | 20 | `QuotedScope-final-20/prepare_and_run.py` |
| **Total** | **84** | **USD 0.13859395 billed** |

The archive also includes one DNS failure before an HTTP response was received, for **85 request/result pairs** in total. Three provider responses ended at the length limit and remain in the archive. All 20 final attempts have a request, response, contract and validation artifact with matching IDs. These records document standalone generation and screening. The final 20 have no matched variants and their structural results do not measure human agreement or a counterfactual training effect.

## Verify offline

Download both ZIPs from the same commit and extract the code ZIP. Run the following from the extracted code directory with Python 3.10 or later. Leave the logs ZIP intact for this check.

```sh
python3 verify_provider_logs.py /path/to/STEP3_PROVIDER_LOGS.zip
```

The script checks all file digests against the manifest, matches request and response IDs, verifies that each final-20 prompt equals its archived contract and each saved raw response equals its validation record, and totals the recorded costs. It uses the Python standard library. It makes no network requests and takes no credentials.

- Generation code SHA-256 `e626d23b465f676021fcd0b3166480430aa8e108dc0c0c106644103860543d06`
- Provider logs SHA-256 `6a7c9215796a440c01e6f173f33ef930ce96e1428b2255b87f15547940ab0701`

## Rebuild the historical request set

For request construction, extract both archives into the same directory so their `QuotedScope-*` folders are siblings. Restore the matching Step 2 output files `source_registry.csv` and `development_topic_references.jsonl` under `QuotedScope-step2/output/` from the original Step 2 package. The historical input lock records their hashes. This bundle keeps those full source inventories in the separate Step 2 package. See the [source audit](SOURCE_AUDIT.md) for provenance and split rules.

Run `python3 QuotedScope-final-20/prepare_and_run.py` without flags for the offline preflight. With the original Step 2 inputs restored, the archived code rebuilt all 20 locked final requests and replayed their structural validation against the saved responses exactly. The archive copy changes two machine-specific paths only. The log artifacts retain their original bytes. Historical live runs require their own local credential and explicit run settings. The archived provider bodies preserve the JSON returned by OpenRouter. HTTP authorization, credential files, reviewer grades, and the worksheet row map are outside these archives.
