# ADSP prototype — technical reference for the presentation

This reference describes the isolated demonstration application. `DEMO_FIXTURE`
records are synthetic and are never treated as GitHub observations. Real imports
remain `OBSERVED_IMPORT` and keep the existing Supervisor and 8005 authorization.

| ID | Agent | Dataset / evidence | Engine actually used | Actions and tools | Pipeline / memory | Status and limits |
|---|---|---|---|---|---|---|
|1.01|Developer|LogChunks CC BY 4.0; frozen train-only extractor|TF-IDF line extractor + deterministic family hypothesis|`failure_excerpt.py`, evidence citation validator|Input → excerpt ranking → exact line check → human review; owner-scoped trace|Completed on fixture. F1 0.507 val / 0.250 project CV applies to extraction only; family is not learned.|
|1.02|Developer|GADFPD v1 CC BY 4.0; frozen portable model|Train-only portable logistic baseline|`portable_logistic.py`; no shell|Features → chronology checks → score → validation; prior lab references|Completed exploratory. AP 0.524 vs historical 0.730; not calibrated for this project.|
|1.07|Developer|Synthetic prior incidents with decision timestamps|Temporal TF-IDF retrieval|`delivery_agents.operations`; no learned applicability score|Decision-time filter → similarity → ranked references → review|Completed fixture. Similarity does not establish cause or applicability.|
|1.04|Developer|Comparable rerun observations; no admissible cause corpus|Deterministic mixed-outcome rules|`flaky_test.py`; evidence references|Reruns → grouping → contradiction check → unconfirmed hypothesis|Completed fixture. Causes remain unconfirmed.|
|2.01|Investigation|Action and control fixture|Policy engine|`pipeline_prototypes.operations`; no actuator|Proposal → policy checks → admissibility → human approval|Partial: policy tier exists; calibrated success probability unavailable.|
|2.02|Investigation|Supplied synthetic observations|Evidence template; optional BO2 Qwen explanation|`root_cause.py`, citation validation|Evidence → bounded hypothesis → quote validation → review|Completed fixture; no cause is confirmed.|
|2.03|Investigation|Log and component map fixture|Signature matching|Existing `delivery_agents.operations`; Supervisor read tools|Log → candidate signatures → references → review|Completed fixture; localization is a suggestion.|
|2.08|Investigation|Action proposals and policy|Policy filtering/ranking|`pipeline_prototypes.operations`|Candidates → policy filter → ranking → review|Partial: no independent action-outcome labels or efficacy score.|
|3.05|Security|Synthetic normalized IaC resources|Bounded static security rules|`delivery_agents.operations`; optional BO3 explanation|Supported types → rules → cited findings → review|Completed fixture. Unsupported resource types remain unknown.|
|3.06|Security|Synthetic changed/covered lines bound to one revision|Version-bound coverage diff|`delivery_agents.operations`; positive-line guards|Commit match → set difference → file/line findings → review|Completed fixture. Coverage does not measure assertion quality.|
|3.03|Security|Versioned manifests + hashed OSV snapshots|OSV matching|`dependencies.py`, bounded OSV client|Manifest → exact versions → OSV → gate|Partial: historical snapshot and incomplete transitive graph.|
|3.04|Security|Expected/observed config|Structured JSON diff|`drift.py`; JSON Pointer evidence|Expected/current → diff → approval-known flag → review|Completed structural diff; difference does not prove unauthorized change.|
|4.09|Delivery|Synthetic workflow DAG and measured durations|Critical-path longest-path algorithm|`delivery_agents.operations`; optional BO4 explanation|Acyclic validation → topological traversal → path/slack → review|Completed fixture. Resource contention is not modelled.|
|4.02|Delivery|Typed dependency graph fixture|Graph reachability|`operations.py`; no LLM needed|Graph → topological propagation → affected nodes|Partial: reachability is not failure probability.|
|4.03|Delivery|Synthetic comparable metric series|Median/MAD|Existing anomaly operation|History → robust baseline → anomaly signal|Completed fixture. Historical stale result is never replayed.|
|4.04|Delivery|Synthetic cohort; real imported single attempt|Deduplicated descriptive aggregation|Existing behavior analysis|Runs → deduplication → cohorts → review|Completed descriptive result; no large-scale claim.|

## Four BO profiles and Ubuntu Ollama models

One Ubuntu Ollama instance serves four bounded profiles. Developer uses
`idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m`; investigation uses
`idp-qwen3-code-localization-base:q4_k_m`; security uses
`idp-qwen3-iac-305:contract-v2-q4_k_m`; delivery uses
`idp-qwen3-anomaly-403:nab-v1-q4_k_m`. Each profile has an allowlist, JSON
schema, evidence requirement, forbidden actions and 160-token output budget.
The Models page probes installation and JSON-shape inference independently for
each profile. This does not establish fine-tuning quality or task accuracy.

Short-term memory is the current `PrototypeRun` trace and tool result. Persistent
memory is owner-filtered Django `PrototypeRun`, `Investigation`, `InvestigationStep`,
`AnalysisRun`, and `Artifact` references. Retrieval is Django query retrieval;
there is no vector database and therefore no RAG claim.
