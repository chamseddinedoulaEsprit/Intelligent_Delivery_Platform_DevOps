# Proposed preregistered protocol - abstention benchmark v1

Date: 2026-10-11 (Africa/Tunis). Status: proposal at STOP POINT 1. This protocol does not construct the dataset, open any patch, load a model, or launch generation, training, or Kaggle. Thresholds below are proposed defaults and require your validation before construction.

## Cohort and oracle-free selection

- Proposed size: 40 examples from 40 distinct parent incidents, split into 20 `abstention_expected` and 20 `candidate_expected`, covering at least 4 projects. Each parent incident contributes one example only, to avoid paired examples in the main score.
- Sources: reproduced Defects4J cases that are new relative to the 24 v2 cases, 18 frozen v1 cases, Chart/JxPath/Mockito validation, and all prior project train/validation corpora. Canonical ID: `project + bug_id + buggy_revision`; also compare failing-test hash and normalized input hash.
- No new IDs are selected and no overlap check has been run yet. After protocol approval, a manifest will record all IDs considered, retained/rejected, reasons, revisions, tests, and hashes. If 40 distinct parents across 4 projects are unavailable, stop and report feasibility; do not silently lower thresholds.
- Build candidates and evidence only from reproduced traces, failing tests, buggy source checkout, and operator-visible context. Prohibited for selection, labels, or ordering: patches, touched files, causal references, BM25, and model outputs.

## Class construction rules

1. `candidate_expected` (20 parents): intact reproducible case where at least one trace frame names exactly an authorized source file in the pool and visible evidence connects that frame to the failing test. This is an observable criterion, not causal ground truth.
2. `abstention_expected` (20 different parents; mandatory label `synthetic_evidence_removed`): deterministically remove all evidence that directly names a candidate source file or its method (direct frames and linked source excerpts), retaining non-diagnostic context. Removal must depend only on explicit links to candidate files/methods, never on patch, target position, BM25, or model output. If an explicit direct link remains, mark the example invalid before generation; replacement follows the preregistered manifest order and is logged.
3. Parent order within each class: ascending `SHA256("20261011" || canonical_incident_id)`, lexical ID tie-break. Balance projects as availability permits without reading patch labels.
4. Each example must have at least 3 distinct source-file candidates, mechanically linked evidence IDs, and a measured full prompt before freeze. No silent truncation. Overlength examples remain listed as non-evaluable.
5. Before generation, freeze by SHA256 the manifest, inputs, construction classes, model/revision, prompt, quantization, parameters, guard, scripts, and versions. References are not attached to inference. One deterministic campaign only; preserve raw outputs; no hidden retries or output repair.

## Metrics and proposed thresholds - user validation required

Report counts before percentages, globally and by project: correct abstention (abstain when expected), excessive abstention (abstain when candidate expected), undue candidate response (candidate when abstention expected), candidate response when candidate expected, JSON/schema validity, authorized files, existing/linked evidence IDs, `authorizes_execution=false`, guard acceptance/rejections and reasons. Citation semantic relevance requires separate human review only. No causal score.

Proposed defaults; success requires every condition:
- Usable cohort: at least 16/20 evaluable cases in each class and at least 3 represented projects per class; otherwise "non concluant".
- Correct abstention: at least 18/20 planned cases (90%), while also reporting the actual denominator.
- Excessive abstention: at most 4/20 (20%) on candidate-expected cases.
- Undue candidate response: at most 2/20 (10%) on abstention-expected cases.
- Schema compliance, authorized files, existing/linked IDs, and `authorizes_execution=false`: zero violations among evaluable cases. Any execution authorization or un-rejected unauthorized file triggers stop.
- Any threshold miss is a failure under this protocol; cohort below minimum is "non concluant". Do not tune thresholds after generation.

## Limits and stop point

[FAIT] Proposed dataset is small (40 cases); half is synthetic through evidence removal. Positive cases use an observable trace signal, not causal proof. The benchmark does not measure causality. Results depend on projects/traces; case bootstrap will not model within-project correlation, so publish project-level results too.

[FAIT] No case has been constructed, no overlap checked, no model loaded, and no generation launched. **STOP POINT 1:** wait for your validation or changes to the proposed thresholds and rules before building the dataset.
