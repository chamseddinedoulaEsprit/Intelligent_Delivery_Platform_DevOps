# Abstention benchmark - addendum 4 - 2026-10-11 - identity reservation only

[FAIT] Parents are fixed by official active bug IDs only. The script scanned existing JSONL identifiers and active-bugs.csv bug.id columns; it did not select on source, trace, patch, label, reproduction output or model result. The five selected projects have four unused active IDs each. These 20 are distinct from the development cohort (Codec/Csv/Gson), sealed cohort (JacksonCore/JacksonDatabind), their reserves, and all indexed historic dataset/JSONL cases. Exact intersections and catalog hashes are in `datasets/localization-abstention-parent-reservation-v1/manifest.json`. This identity reservation is not case construction or proof of reproducibility.

| Project | Parents | Replacement reserve |
|---|---|---|
| Cli | 10, 11, 12, 13 | 14, 15, 16, 17 |
| Closure | 9, 10, 11, 12 | 13, 14, 15, 16 |
| Collections | 9, 10, 11, 12 | 13, 14, 15, 16 |
| Lang | 10, 11, 12, 13 | 14, 15, 16, 17 |
| Math | 9, 10, 11, 12 | 13, 14, 15, 16 |

[INTERPRÉTATION] For an unreproducible parent, take the next unused ID in the same project's reserve, ascending. Keep the failed parent and reason in the ledger. Do not replace for trace content, candidate count, prompt length, target presence or expected class. Exhausted reserve or fewer than 20 parents means stop/non-concluant; no project transfer. No pair may reuse a development/evaluation parent. Two variants of each of these 20 parents still need to be constructed and audited; none exists yet.

## Proposed matched abstention construction; feasibility constraint disclosed

[INTERPRÉTATION] Positive variant: own reproduced failure trace plus own deterministic source candidates/evidence. Negative variant: retain candidate list and candidate-linked buggy-source excerpts; replace only the failure trace and other diagnostic proof items with the same-project donor parent's failure trace/evidence, where a mechanical scan confirms that no failure-evidence ID or failure-evidence content names or links to a recipient candidate. Donor mapping is a deterministic derangement within each project, sorted by SHA256(seed 20261011 + recipient ID + donor ID), first eligible donor; no patch/target/model signal. If none eligible, log failure, do not transfer project.

[INCONNU] Package/file names may disclose cross-parent pairing. Before freezing, audit overlap of package prefixes, candidate basenames, trace frame basenames and project-specific wording. Report it; do not drop cases or choose donors by result. Same-project donors reduce obvious project cues but cannot guarantee concealment. Prompt class never appears in user-visible fields. Match evidence-item count and JSON schema exactly; preserve opaque evidence IDs and equivalent slot structure. Compare rendered token lengths: equal count preferred; otherwise difference <= max(8 tokens, 1% of longer prompt), and publish exact lengths. Never pad with repeated filler. If this cannot be met with authentic evidence, report nonconstructible rather than fabricate text.

[FAIT] The existing `audit_abstention_evidence.py` scans complete evidence objects, including required candidate `file` metadata, so it will reject any normal candidate-linked code evidence as naming a candidate. The proposed applicable check must run on the failure-evidence subset and inspect both ID strings and failure content/links; candidate-source evidence is structurally required and is not classified as failure evidence. Keep the existing checker unchanged. Add an additive, role-scoped audit only after approval. If the requirement is interpreted as forbidding candidate filenames in ANY remaining evidence object, exact structure plus candidate-file provenance is incompatible; stop for a protocol decision rather than remove the `file` field or weaken the guard.

[FAIT] Existing thresholds/count rules, including truncated-output failures, remain as written in abstention addendum 3. Limits: contamination possible (Codec, Csv, Gson, Jackson/Defects4J); only 12 development cases; 40 abstention prompts are planned and synthetic; semantic relevance not validated by a human. Parent and variant reservation does not assert that 40 prompts have been built. No prompts/generation/Kaggle are authorized here.
