# Seven prototypes — protocol fixed 13 October 2026

[FAIT] Status prototype; all outputs consultative, authorizes_execution=false.
No invented labels, no LLM targets, no action execution, no installation. Existing
application/operations.py unchanged by this work. Test 1.01 remains sealed.

[FAIT] 1.02 source priority GADFPD v1 DOI 10.17632/mggwn7rj9f.1, CC BY 4.0,
publisher CSV SHA256 b6a89418e39e6144f4ac71496256474c7bc27651e099557fe074d7798da1e73e.
Published count 303079, mixed Travis/GitHub sources, actual count to measure.
GHALogs logs are not pre-run features; no current-run logs/duration/steps/outcome
may enter the predictor. Exclude features without provable pre-decision origin.
Final conclusion is target only. Missing outcome/time/repository excludes record.
No missing label imputed. Feature imputation is train-fitted, with indicators.

[FAIT] Select feature availability from raw column audit before fitting. Retain
only commit metrics known by trigger, static repository/workflow attributes with
provenance, UTC hour/day, and historical runs FINISHED before trigger. If finish
timestamps are missing, no historical labels/durations are used. Previous run
start alone does not establish label availability. Full dataset outcome counts
are descriptive, not model selection criteria.

[FAIT] Temporal boundaries: 70th and 85th percentile distinct trigger timestamps.
Repo split: SHA256(repo) first eight hex digits modulo 100: train <70, validation
70..84, test >=85. Train: old window AND train repos; validation: middle window
AND validation repos; test: newest window AND test repos. Other records remain
reported as excluded_by_split, never quietly reused. Duplicate run/commit groups
are removed before split; ambiguous conflicting labels exclude their group.
The price is smaller partitions and a harder cross-repository task.

[FAIT] Train cap 50000 earliest eligible records, validation/test cap 20000 each,
deterministic, report retained and excluded counts. At least 200 train and two
classes per partition; otherwise stop ML and return needs_data. Fixed seed 42.
No hyperparameter search: LogisticRegression class_weight=balanced; RF 120 trees,
depth 12, min_leaf 5; XGB/LGBM 120 trees depth 6, lr 0.05, single CPU thread.
Class weights computed on train only. Constant prior and previous-observable-rate
baselines. Choose on validation average precision (PR-AUC/AP), then F1, then smaller
model. Threshold 0.5 for prediction; risk LOW <0.3, MEDIUM <0.7, HIGH otherwise.
These thresholds are product policy, not validated risk categories.

[FAIT] Logistic calibration sigmoid fitted to the first chronological half of
validation, candidate selection on its second half. No calibration on test.
Test evaluated once after selection; precision/recall/F1, ROC-AUC, AP, trapezoidal
PR area, Brier, confusion matrix, equal-count calibration bins. Project-cluster
bootstrap 1000 draws, fixed seed. No claims of scientific superiority from point
scores alone. SHAP background limited to 100 train rows, explanations 10 held-out
rows; values explain model output, never causality. Model/artifact hashes required.

[FAIT] 2.01 requires observed matched incident/action outcomes and measured impact,
including action availability and result time. RCA labels are not action outcomes.
No score/confidence/probability may be fabricated from severity/reversibility rules.
Existing deterministic safety checks retained as policy baseline. Labeled action
dataset absent => policy only, learned fields null, needs_data. No live fault
injection/AIOpsLab mitigation authorized by this request's advisory product scope.

[FAIT] 2.08 requires multiple actions per incident, actually observed outcomes,
timings/impact on a comparable testbed, predefined utility and incident-group split.
Human code patch in SWE-bench is not a failed alternative operational action.
Heuristic policy order is labelled heuristic, no NDCG/Top1-success claim without
independent grades. No LLM-generated negatives or pseudo-outcome labels.

[FAIT] 2.02 labels causal service/type from injection benchmark only; no human
explanations presumed. Telemetry summaries use predeclared baseline/incident windows,
robust deviations and trace/log evidence. Cause hypotheses remain unconfirmed,
confidence null without calibration. Compare anomaly baseline/retrieval/LLM only
when usable data and disjoint system partitions verified; no instruction targets
manufactured from templates/LLM as reliable training data.

[FAIT] 3.03 uses OSV exact package/version queries; missing version or unsupported
manifest => needs_data, never clean. Traverse supplied lock dependency graph,
report unreachable entries and unknown/incomplete transitives. No LLM decides
vulnerable versions. Severity fixed-version records come from advisories;
absence of an exploit/exposure value is unknown, not false. Risk combines only
explicit supplied factors and is labelled policy score, not probability.

[FAIT] 3.04 differences are calculated exactly with existing engine. Authorization
needs explicit approved pointers/version; drift does not imply unauthorized or
misconfigured. Severity only from documented supplied rule violations, otherwise
UNKNOWN. No IsolationForest trained on pairs labelled by the same diff engine.
Terraform parsed only with an installed real HCL adapter, otherwise needs_data.

[FAIT] 4.02 imported typed-DAG reachability is a deterministic baseline, not a
learned downstream probability. Independent weighted heuristic requires supplied
weights/risks, explicitly not calibrated. ML/GNN comparison needs timestamped
dependency snapshots with pre-decision features and observed downstream failures.
GHALogs logs alone do not establish cross-pipeline causal dependency. No graph or
downstream labels invented. Training dispatcher refuses GNN without admissible data.

[INTERPRÉTATION] Seven working contracts do not imply seven validated models.
Dataset license applies separately from source code. Public-data contamination,
sampling bias, source mixing, project correlation, imputation and version drift
must be reported. Any integration diff shown and approved before existing edits.
