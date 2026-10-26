# Hybrid localization - phase 1 addendum 1 - 2026-10-11

[FAIT] This additive protocol is written before reserving cases or constructing inputs. Historical protocols, prompt B, the route, runtime profile 2.03 and guards remain untouched. No model generation, weights loading, training or Kaggle submission is authorized by this phase.

## Cohort rule fixed before selection

[INTERPRETATION] Reserve four active bug IDs per project, in ascending numerical order after excluding all IDs from the four consumed cohorts and all IDs in the historical reproduction-v3 inventory. Development projects: Codec, Csv, Gson. Sealed evaluation projects: JacksonCore, JacksonDatabind. Keep the two related Jackson projects together. These project choices are operational choices, not evidence of representativeness. No transfer between cohorts is permitted.

[FAIT] Only the bug.id column of the pinned active-bugs catalogs is used for selection; no revision pair, patch, target file or model output is used. Missing artifacts do not cause substitution of cases. Reserve IDs even if their acquisition is blocked. Check intersections using canonical project/bug identifiers, not prompt hashes alone. Preserve the consumed source files and their SHA256 in the audit. Catalog membership is not a reproduced incident or an evaluation input.

## Input construction rule (not executed without available artifacts)

[INTERPRETATION] Reuse the v2 source-only pool and deterministic selection: trace source paths first, then test/source normalized name match (exact match, token Jaccard, package distance, path lexical tie-break), then remaining sources in the same package (package distance, name similarity, lexical path). Tests remain evidence, never candidates. Retain at most four sources as in v2; flag fewer than three distinct source paths. BM25 is not used to build this pool. Selection-order baseline is not independent of the pool.

[INTERPRETATION] The only intended context improvement is a 256-token source excerpt anchored to observable code: use the first stack frame resolving exactly to that source path; center on its valid line number. If the line is invalid, locate the declaration of its named method (not a call site). Without a resolving frame, use the first method declaration in source order; without a method declaration, use the first nonblank line. Ties use the first physical source line. Include the anchor line, then expand by complete adjacent lines, alternately preceding then following, while the excerpt including an omission notice fits 256 tokenizer tokens. If the anchor line alone exceeds the budget, use its token prefix and append an explicit omission notice. Record original/retained tokens, anchor reason, line interval, token cut and source SHA256 in metadata. This rule uses no patch, target, reference or model output.

[INTERPRETATION] Keep v2 trace head/tail clipping (640 tokens), failing-test identifier budget (64 tokens), explicit clipping notices, selection order before shuffle, shuffle seed 20261010 and maximum rendered prompt length 4096. Preserve the exact pinned tokenizer and chat template. Prompt B is immutable. B-rendered prompt lengths are a phase-1 reference measurement; they cannot certify the future prompt C, which must be measured separately after its freeze. Mark excessive length as non-evaluable, never silently truncate the rendered prompt or remove cases.

[FAIT] References stay closed. Freeze actual requests and their SHA256 only after buggy worktrees, production-source root exports, failing tests and recorded traces are available and checked. A reservation manifest must never be represented as a frozen model-input corpus. Missing prompt lengths and candidate counts must be null, not zero or estimated.

## Limits and stop

[INTERPRETATION] Defects4J pretraining contamination remains possible; project correlation limits independent-case statistics. Same-package pools simplify the task. Patch overlap remains a weak target. Semantic relevance is not human-validated. Status remains prototype.

[FAIT] Stop at checkpoint 1. If required local artifacts or access are absent, report the obstruction and stop input construction. No phase 2 prompt, abstention game or model evaluation is executed here.
