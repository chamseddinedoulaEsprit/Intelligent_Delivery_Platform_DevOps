# Addendum 2 - hybrid phase 1 - 2026-10-11

[FAIT] Written before any fresh reproduction. The 20 primary reservations and project split remain unchanged. This addendum supersedes only addendum 1's prohibition of replacement for an unavailable reproduction; it does not change prompt B, runtime, guards or historical cohorts.

## Replacement and reserve

[INTERPRETATION] Primary IDs are 9,10,11,12 for each project. Reserve IDs are 13,14,15,16 for EACH of Codec, Csv, Gson, JacksonCore and JacksonDatabind. Verify active catalog membership and historical non-overlap before any attempt. Try all primary IDs in ascending order. For each primary slot not reproduced, use the next unused reserve ID in ascending order from the SAME project, stopping after four reproduced slots or exhausted reserve. No replacement for candidate coverage, prompt length, evidence content, ranking, model output or target presence. Infrastructure failures before case checkout stop the batch; they do not consume replacements. Record every case attempt, command, exit code, duration, timeout, failure stage and replacement mapping. Failed primary/reserve attempts remain in the ledger and archive. Never transfer cases between projects or cohorts.

[FAIT] Only DEVELOPMENT (Codec/Csv/Gson) is authorized now. JacksonCore/JacksonDatabind, including their reserves, remain sealed and unexecuted until explicit approval. No model generation/training. Tokenizer-only length measurement is permitted. Counts for sealed evaluation will be descriptive; no confidence interval may be presented as conclusive.

## Reproduction plan and requirements

[FAIT] The pinned Defects4J README requires Java 11 and recommends its CLI exports. Revision: 8c16da8230843cdc918eaf4ddb449637f02b83c6. Source: https://raw.githubusercontent.com/rjust/defects4j/8c16da8230843cdc918eaf4ddb449637f02b83c6/README.md . Use isolated Temurin 11.0.32.1, archive SHA256 5c3f68887c325d36d852ba534303e1f5f1f5cae7d6cc1e951d73e0d8e98a058d, check release/java-version and git HEAD before checkout. TZ=America/Los_Angeles. CPU notebook, internet enabled, private, no GPU/model weights required. Install Git, SVN, Perl/cpanminus, build tools; preserve initialization logs. Setup has a separate bounded timeout.

[FAIT] Existing local compile.json files for JacksonCore-1..8 record 22.01..26.72 seconds; JacksonDatabind-1..8 record 100.25..113.36 seconds, all exit 0. These historical local builds are not new Jackson measurements and are not Kaggle timings. No official wall-time guarantee was found in the checked README.

[INTERPRETATION] Operational estimate: allow roughly 30..120 minutes for setup plus the 12 primary development cases; network/setup dominate uncertainty. Caps: checkout 600 s, compile 600 s, triggering tests 300 s per attempt; allow 180 s for exports per case. Twelve primary attempts have a 5-hour stage-cap total, before setup/exports. All twelve possible development reserves could double that cap; this is a safety bound, not an expected duration. Resource usage/disk availability are logged, not claimed sufficient before execution.

[FAIT] Only buggy checkouts and triggering test identifiers are used. Export dir.src.classes, dir.src.tests and tests.trigger; NEVER classes.modified, tests.relevant or patch targets. Defects4J itself may internally apply its metadata/patches to materialize a buggy checkout; the experiment does not read those patches or use them as model evidence, labels, selection criteria or references. No causal equivalence is inferred from test identifiers.

## Measurements and stop

[INTERPRETATION] Build source pools with the frozen patch-blind rule, four candidates maximum, deterministic seed 20261010, source excerpts centered on trace line/declaration with explicit omissions and cap 256 tokens. Keep trace cap 640, tests cap 64, prompt cap 4096. Measure B-reference full prompts using pinned Qwen tokenizer only. Record source candidate count, original/retained excerpt content, trace anchor, empty trace-centered excerpts, and non-evaluable lengths/coverage without replacing cases. Future prompt C must be measured independently.

[FAIT] Prompt C and abstention protocol are paper deliverables now; no abstention cases are built. Stop after development results or a technical obstacle. No sealed reproduction or model evaluation is authorized.
