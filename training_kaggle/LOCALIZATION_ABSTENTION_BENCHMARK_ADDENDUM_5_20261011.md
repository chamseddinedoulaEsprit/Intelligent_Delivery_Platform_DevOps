# Abstention benchmark - addendum 5 - 2026-10-11 - fixed IDs before input construction

[FAIT] This addendum supersedes ONLY the proposed parent table and Closure choice in addendum 4. Parent and reserve selection was performed from active-bugs.csv identity columns and historical JSONL IDs only. No source/trace/patch/reproduction output text was read to choose these IDs. No cases or prompts are built.

## Twenty fixed parents and reserves

| Project | Parent bug IDs | Same-project replacement reserve |
|---|---|---|
| Chart | 9, 10, 11, 12 | 13, 14, 15, 16 |
| Cli | 10, 11, 12, 13 | 14, 15, 16, 17 |
| Collections | 9, 10, 11, 12 | 13, 14, 15, 16 |
| Lang | 10, 11, 12, 13 | 14, 15, 16, 17 |
| Math | 9, 10, 11, 12 | 13, 14, 15, 16 |

[FAIT] All parent and reserve IDs occur in the pinned active bug catalogs and do not overlap any identity found in the scanned historical JSONL inventory (135 files), including the development and sealed cohort case reservations. The exact active-catalog hashes, JSONL inventory digest, identity result and selected IDs are retained in `datasets/localization-abstention-parent-reservation-v2/manifest.json`.

[INTERPRÉTATION] Chart is included only at new bug IDs 9-12; its earlier validation bugs 1-8 remain excluded. This shares a project with historical validation and limits project-level independence, while the bug IDs are distinct. Closure is excluded because the historical first eight had four timeouts; JacksonDatabind had eight timeouts in that historical first-eight batch. Mockito had mixed timeout/not-reproduced outcomes; Time had six timeouts in eight. These are project-history warnings, not claims about the newly reserved bug IDs. JacksonCore/JacksonDatabind remain sealed. JacksonXml's six active IDs are already present in historical indexed data, so it has no unused IDs under the identity rule. Consumed v1/v2 projects Compress/Jsoup, validation projects JxPath/Mockito, and development projects Codec/Csv/Gson are excluded. The remaining active projects are thus classified explicitly: Chart/Cli/Collections/Lang/Math abstention parent pool; Codec/Csv/Gson development; JacksonCore/JacksonDatabind sealed; Compress/Jsoup/JxPath/Mockito consumed; Time excluded for historical reproduction timeouts; Closure excluded for historical reproduction timeouts; JacksonXml exhausted by historical IDs. No pool change based on fresh reproduction results is allowed.

## Matched variants and shape checks fixed before construction

[INTERPRÉTATION] For each parent, candidate-expected uses its own trace and candidates. Abstention-expected uses the same parent's candidate set and code excerpts but swaps only the failure-evidence slot(s) with a deterministic donor trace/evidence from the same project. Donors are a seeded derangement over fixed IDs, chosen using only trace token lengths and a pre-generation lexical scan against recipient candidate paths/methods. If the donor trace names any recipient candidate, try the next donor in the fixed hash order; log every rejected donor and reason. If no donor qualifies, mark the pair nonconstructible; never switch the parent/project or inspect a patch. Candidate source evidence remains because candidate identity and its `file` field must be kept structurally identical; it is not designated failure evidence. Failure evidence IDs are opaque and do not encode a path. The only positive-to-negative content change is the failure-evidence slot.

[FAIT] Before constructing any cohort row, implement and run a reusable pair-shape assertion on a handmade fictional fixture: same JSON key/array structure, same candidate paths/order, same evidence item count, same evidence roles and fields, same evidence-ID pattern, no class marker, and rendered prompt length difference at most max(8 tokens, 1% of the longer prompt). A pair failing any assertion remains listed and must be rebuilt under the fixed donor rule or reported nonconstructible. Report raw length counts/denominators. The fixtures are software tests, not benchmark cases. No proof of semantic indistinguishability is claimed.

[FAIT] The current `audit_abstention_evidence.py` inspects every evidence object and will flag required candidate-source `file` fields. Do NOT claim its full-request pass for this design. Apply its unchanged checker to the isolated failure-evidence view (trace/test items only), and add a separate role-aware whole-pair shape/link audit that verifies source evidence files exactly match candidates while confirming failure evidence IDs/content contain no recipient candidate path/name/method and no failure-to-candidate link. Keep both audit results. If a literal reading forbids even source-code evidence metadata from naming a candidate, the requirements are incompatible with file-linked source evidence and the build stops for protocol approval.

[FAIT] The planned 40 prompts are synthetic in the abstention-expected half and construction-labeled, not human-judged. The fixed parent IDs do not mean those 40 prompts exist. Thresholds and truncation failures remain those frozen in addendum 3. Limits: possible pretraining contamination across Codec/Csv/Gson/Jackson/Defects4J, 12 development cases, 40 planned abstention prompts, semantic relevance not human-validated. No construction or generation is run here.
