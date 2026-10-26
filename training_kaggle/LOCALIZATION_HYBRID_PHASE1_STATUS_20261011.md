# Hybrid localization - checkpoint 1 status - 2026-10-11

[FAIT] The reservation script was executed with .venv Python. It reserved 20 active Defects4J case identifiers and checked their canonical project/bug IDs against the archived v2 24, v1 18, validation 18, old 8 and historical reproduction 134 records. All five intersection lists are empty. Development and sealed-evaluation projects are disjoint.

| Cohort | Project | Reserved IDs | Count | Prompt tokens / candidates |
|---|---|---|---:|---|
| Development | Codec | 9, 10, 11, 12 | 4 | unknown / unknown |
| Development | Csv | 9, 10, 11, 12 | 4 | unknown / unknown |
| Development | Gson | 9, 10, 11, 12 | 4 | unknown / unknown |
| Sealed evaluation | JacksonCore | 9, 10, 11, 12 | 4 | unknown / unknown |
| Sealed evaluation | JacksonDatabind | 9, 10, 11, 12 | 4 | unknown / unknown |

[FAIT] Counts are 12 development and 8 sealed evaluation. These are reserved IDs, not constructed prompts. None of the 20 had a worktree in the checked reproduction-v3 artifact location or an official trigger-trace file in the acquired public-source location. No alternative artifact location was established for these cases. The full per-case report stores null prompt tokens and null candidate counts.

[FAIT] `wsl.exe --list --quiet` returned exit code 1, Wsl/EnumerateDistros/Service/E_ACCESSDENIED. Input construction was stopped. No new checkout, reproduction, tokenizer measurement, model generation, training or Kaggle submission was executed. No patches or reference file contents were opened for selection. An initial script attempt failed on historical bug_id values containing project prefixes; identity parsing was corrected before successful reservation. It produced no output directory before the correction.

[INCONNU] Actual fresh source roots, traces, candidate coverage, prompt lengths and future prompt-C lengths remain unverified. There is no frozen model-input SHA256, because no model-input corpus was built. A reservation hash must not be called an input hash.

[INTERPRETATION] The proposed 256-token anchored extraction rule and unchanged v2 budgets are documented in the dated addendum. They have not been executed on new sources. Eight sealed cases would support case counts only, not a strong generalization claim. Semantic relevance remains non validated by a human; status is prototype.

## Preserved artifacts and SHA256

[FAIT] Addendum: `075d8c628a7263467874911e79245cbc136cd13e595e31767cc31b59288d75ae`.

[FAIT] Reservation JSONL: `ef5f0a4811020f0bad6cad2411c05e51a365d266ee76918c20d588a1595a7b4b`.

[FAIT] Reservation manifest: `607248846a84dcd119b74b31f27824e2914d4da97f9b59b3eaea41964d53d198`.

[FAIT] Historical source hashes, catalogs, case membership and empty intersections are recorded in `datasets/localization-hybrid-reservation-v1/manifest.json`. Existing files were preserved; the script refuses an existing output directory.

## Next action and checkpoint

[INTERPRETATION] Next prerequisite: make an isolated Defects4J reproduction environment accessible, acquire the reserved buggy versions and record bounded reproductions with production/test source-root exports. Keep reference files closed. Then construct and hash actual inputs under the frozen construction rule and report measured lengths before phase 2.

[FAIT] Checkpoint 1 is incomplete due missing artifacts/access. Stop here; do not proceed to prompt C or evaluation. The acquisition prerequisite does not authorize a Kaggle submission.
