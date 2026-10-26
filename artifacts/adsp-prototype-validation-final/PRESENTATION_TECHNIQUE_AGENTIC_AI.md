# Intelligent Delivery Platform DevOps
## Agentic AI architecture and 16 selected capabilities

**Validation date:** 21 October 2026  
**Scope:** isolated Django demonstration in `artifacts/adsp-prototype-validation-final/demo/`  
**Status vocabulary:** **IMPLEMENTED** means demonstrated by code/tests/evidence; **PARTIAL** means a bounded result exists but required evidence or validation is incomplete; **PLANNED** means not verified in this prototype.

> This document describes the implementation that exists. Synthetic fixtures are explicitly labelled. No production claim, trained-model claim or automatic execution claim is made.

## 1. Project overview

### 1.1 Problem and business objectives

Traditional CI/CD tools expose logs, statuses and security findings, but a developer still has to connect those facts manually. The platform assembles provenance-checked evidence, applies deterministic or statistical analysis, and asks a bounded agent role to explain what the evidence supports.

| Business objective | Meaning in the prototype |
|---|---|
| **BO1 — Reduce developer blocking time** | Find a decisive log excerpt, estimate failure risk, estimate remaining restoration time and identify contradictory reruns. |
| **BO2 — Enable safe, explainable automation** | Produce evidence-backed hypotheses, localization suggestions and policy-filtered remediation proposals without executing them. |
| **BO3 — Reduce preventable deployment failures** | Check pre-flight controls, review indicators, dependency vulnerabilities and configuration drift before delivery. |
| **BO4 — Increase delivery visibility and predictability** | Forecast delivery duration, propagate graph risk, flag unusual measurements and aggregate CI/CD behaviour. |

**French explanation — À comprendre à l'oral.** L'application collecte d'abord des faits. Les règles et les modèles calculent ensuite. Le Supervisor choisit le rôle et l'outil autorisés. Le LLM explique le résultat, mais ne peut ni inventer une donnée ni lancer une commande.

### 1.2 What is implemented

**IMPLEMENTED:** Django portal, evidence contracts, provenance and SHA-256 records, existing Supervisor and tool registry, four isolated agent roles, 16 catalog entries, synthetic fixture execution, a read-only GitHub Actions importer, four real Ollama smoke calls, owner-scoped traces and a browser-rendered dashboard.

**PARTIAL:** four capabilities (2.01, 2.08, 3.03 and 4.02), because calibrated action outcomes, complete current dependency evidence or labelled downstream outcomes are missing. GitHub metadata is real, but the run logs returned HTTP 403 and no JUnit report was published.

**PLANNED:** production-scale evaluation, a verified QLoRA adapter, full current OSV coverage, independent task-level benchmarks and automatic remediation. These are deliberately outside this prototype.

## 2. Global architecture

```mermaid
flowchart TD
 U[Developer / DevOps user] --> D[Django portal]
 D --> G[GitHub Actions read-only connector]
 G --> N[PipelineRun / JobRun normalizer]
 N --> E[Artifact and Evidence layer]
 E --> V[Provenance, SHA256 and contract validation]
 V --> W[WorkflowEvent / AnalysisRun]
 W --> S[Agentic AI Supervisor]
 S --> P[Deterministic plan and bounded tool registry]
 P --> A1[Developer agent]
 P --> A2[Investigation agent]
 P --> A3[Security agent]
 P --> A4[Delivery agent]
 A1 --> C[16 capability registry]
 A2 --> C
 A3 --> C
 A4 --> C
 C --> M[Rules / ML / statistics / graph / optional Qwen explanation]
 M --> R[Schema, citation, number and permission validation]
 R --> H[Human-readable explanation and recommendations]
 H --> D
 X[Fixed synthetic fixture] --> F[Local fixture worker]
 F --> S
 B[Backend 8005 authorization service] -. required for real analysis .-> S
```

The **real path** is `GitHub → connector → normalized run/jobs → evidence → Supervisor`. The **fixture path** is separate: a fixed input is passed to an existing safe helper and never runs imported repository code. Backend 8005 remains an authorization dependency for real analyses; it was unavailable during the final local verification and was not bypassed.

### 2.1 Components and data flow

1. Django authenticates the owner and enforces isolation.
2. The connector reads public CI metadata with bounded URLs, pagination, body size and timeout controls.
3. Normalization stores the provider identity, repository, commit, attempt, job and origin.
4. Evidence validation checks type, provenance, SHA-256, dates and references.
5. The Supervisor selects an investigation plan from the authorized registry; consultation does not submit an analysis.
6. A role invokes only an allowlisted deterministic tool or a bounded explanation profile.
7. The result verifier checks schema, evidence IDs, citations, numbers and `authorizes_execution=false`.
8. Django stores the trace and shows the result for human review.

### 2.2 Storage map

| Record | Purpose | Prototype status |
|---|---|---|
| `Project`, `Repository`, `Commit` | Owner-scoped source identity and Git references | IMPLEMENTED in workflow app |
| `PipelineRun`, `JobRun` | Local or observed CI execution metadata | IMPLEMENTED; imported runs are never labelled local |
| `Artifact` | Typed, hashed evidence with origin and schema version | IMPLEMENTED in delivery app |
| `WorkflowEvent`, `AnalysisRun` | Event selection and analysis history | IMPLEMENTED in existing portal |
| `Investigation`, `InvestigationStep` | Supervisor plan, tool calls, observations and budgets | IMPLEMENTED in supervisor app |
| `PrototypeRun` | Isolated fixture owner, request key, result and trace | IMPLEMENTED in `prototype_lab` |
| Agent memory | Query retrieval of owner-filtered records | IMPLEMENTED; no vector DB or verified RAG |

### 2.3 Security and evidence path

```mermaid
flowchart LR
 T[User/session] --> O[Owner and permission check]
 O --> Q[Explicit analysis request]
 Q --> C[Connector or fixed fixture]
 C --> H[Bounded HTTP/subprocess helper]
 H --> Z[Artifact contract]
 Z --> S[SHA256 + provenance + reference checks]
 S -->|valid| A[Authorized analyzer]
 S -->|missing/403/invalid| B[WAITING_DATA or BLOCKED]
 A --> R[Result validation]
 R --> V[Human review]
```

Secrets are held only in the temporary connector/session context. They are not written into `Artifact`, `PipelineRun`, `PrototypeRun`, results or audit output. No tool can execute a remediation. The synthetic worker calls `run_trusted` with a fixed helper and no user command or shell string.

## 3. Agentic AI Supervisor

The Supervisor is more than a chatbot because it interprets an objective, chooses an authorized plan, selects bounded tools, records observations, validates outputs and stops when evidence or budget conditions are not satisfied.

```mermaid
flowchart TD
 I[Objective + pipeline context] --> G[Goal mapping]
 G --> PL[Deterministic plan]
 PL --> AU{Owner, permission and evidence?}
 AU -- no --> BL[Blocked / waiting data]
 AU -- yes --> TR[Tool registry selection]
 TR --> EX[One bounded tool call]
 EX --> OB[Observation + trace]
 OB --> CH{Contract and citation checks pass?}
 CH -- no --> BL
 CH -- yes --> MO{More authorized steps?}
 MO -- yes --> PL
 MO -- no --> OUT[Validated consultative result]
```

The verified loop is deterministic and budgeted (`planning_steps=10`, fixture budget 10 seconds, output limit 65,536 bytes, profile output budget 160 tokens). The isolated lab records a current `PrototypeRun` trace and owner-scoped references to prior records. It does not claim autonomous LLM replanning or a vector RAG loop.

**French explanation — À comprendre à l'oral.** Le Supervisor est le chef d'orchestre. Il ne remplace pas les analyseurs : il décide quel rôle peut appeler quel outil, vérifie les preuves et arrête l'analyse si une donnée manque.

## 4. BO-specific Ollama model routing

The architecture keeps four bounded agent profiles and routes each profile to its configured Ubuntu Ollama model:

| BO / profile | Ollama model |
|---|---|
| BO1 / developer | `idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m` |
| BO2 / investigation | `idp-qwen3-code-localization-base:q4_k_m` |
| BO3 / security | `idp-qwen3-iac-305:contract-v2-q4_k_m` |
| BO4 / delivery | `idp-qwen3-anomaly-403:nab-v1-q4_k_m` |

```mermaid
flowchart TD
 O[Supervisor] --> D[BO1 developer profile]
 O --> I[BO2 investigation profile]
 O --> S[BO3 security profile]
 O --> L[BO4 delivery profile]
 D --> MD[Incident-retrieval model]
 I --> MI[Code-localization model]
 S --> MS[IaC model]
 L --> ML[Anomaly model]
 MD --> V[Evidence and schema validator]
 MI --> V
 MS --> V
 ML --> V
```

The LLMs advise capability ordering and bounded explanations. They do not replace TF-IDF, the frozen classifier, policy rules, OSV matching, structured diffs, coverage matching, robust statistics or graph algorithms. Model presence and JSON-shape inference are checked per profile from the Models page. A model tag alone does not prove fine-tuning quality or task accuracy.

## 5. Memory architecture

```mermaid
flowchart LR
 IN[Input evidence] --> CTX[Investigation context]
 CTX --> ST[Short-term trace]
 ST --> DB[(Django records)]
 DB --> RET[Owner-filtered query retrieval]
 RET --> CTX
 DB --> PR[Later authorized consultation]
```

Short-term memory is the current objective, steps, tool outputs and validation results. Persistent memory is `Investigation`, `InvestigationStep`, `AnalysisRun`, `Artifact` and `PrototypeRun`. Retrieval is ordinary Django query retrieval; there is no verified embedding index, therefore no RAG claim. All four roles use the same owner filter and may cite only supplied evidence IDs.

## 6. Four specialized agents

### Developer agent

**BO1.** Handles 1.01, 1.02, 1.04 and 1.07. It reads logs, commit features, comparable reruns and prior incident documents. Its tools are excerpt extraction, frozen logistic prediction, mixed-outcome rules and temporal TF-IDF retrieval. It can return a suggestion or an abstention; it cannot classify an unvalidated family as fact or execute a repair.

```mermaid
flowchart LR
 E[Logs, commits, reruns] --> D[Developer agent]
 D --> X[Excerpt / risk / flakiness / retrieval tool]
 X --> C[Citation and limitation checks]
 C --> U[Developer dashboard]
```

### Investigation agent

**BO2.** Handles 2.01, 2.02, 2.03 and 2.08. It combines policy checks, evidence-based hypotheses, signature localization and policy-filtered rankings. A proposal is never an action. The role may explain supplied facts with Qwen, but the policy engine controls admissibility.

```mermaid
flowchart LR
 E[Failure evidence] --> I[Investigation agent]
 I --> P[Policy / hypothesis / localization / ranking]
 P --> Q[Optional Qwen explanation]
 Q --> H[Hypothesis with citations]
```

### Security agent

**BO3.** Handles 3.03, 3.04, 3.05 and 3.06. It matches versioned dependencies to hashed OSV snapshots, computes structured configuration differences, checks normalized IaC resources and finds uncovered changed lines bound to the same revision. A finding is not a security guarantee and a difference is not automatically an unauthorized change.

```mermaid
flowchart LR
 C[Manifests, config, IaC, coverage] --> S[Security agent]
 S --> R[Rules / OSV / JSON diff]
 R --> G[Guard or review finding]
 G --> H[Human decision]
```

### Delivery agent

**BO4.** Handles 4.02, 4.03, 4.04 and 4.09. It uses graph reachability, robust anomaly statistics, deduplicated descriptive aggregation and critical-path analysis. It separates possible propagation from predicted failure and descriptive trends from causal claims.

```mermaid
flowchart LR
 P[Pipeline history and graph] --> D[Delivery agent]
 D --> T[Propagation / anomaly / cohort / critical-path tools]
 T --> V[Validation and uncertainty]
 V --> A[Delivery dashboard]
```

An **agent role** owns context, permissions, planning and explanation. A **specialized analyzer** is the bounded calculation invoked by that role. They are not four renamed ML models.

## 7. Architecture of the 16 selected ideas

The following entries are deliberately concise but complete. Each identifies the real data, model or rule, memory, permitted action, tool, pipeline, evidence and limitation.

### 1.01 — Automatic Failure Classification / decisive excerpt

**Business problem:** a failed job can contain thousands of lines. The useful output is a cited passage, not a guessed diagnosis. **Agent:** developer. **Dataset:** LogChunks, CC BY 4.0; the isolated retained split is 112/20/21 and exploratory. **LLM:** none in the demonstrated extractor; optional Qwen may reformulate only. **Memory:** log and prior owner-scoped trace. **Actions:** rank candidates and request human review; no repair.

**Tools and technique:** TF-IDF line ranking in `hybrid_analyzers/failure_excerpt.py`, deterministic family hypothesis from `delivery_agents/operations.py`, exact excerpt validator. **Pipeline:** log → lines and scores → top passages → line/span check → suggestion. **Evidence:** `fixture-runs.json` primary 1.01 is `COMPLETED`; candidate excerpt is checked against the original log. **Limitation:** F1 0.507 validation / 0.250 project CV applies to extraction only; family is not a trained label.

```mermaid
flowchart LR
 L[JOB_LOG] --> T[TF-IDF line vectors]
 T --> K[Top-k candidates]
 K --> V[Exact line and excerpt check]
 V --> O[Suggestion with score]
 O --> H[Human review]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| No for extraction | Current log and trace | Cite only | TF-IDF, validator | Input→rank→verify→review | Ranking, deterministic hypothesis |

**Slide-ready summary:** The developer agent ranks the most useful CI lines. Every citation must exist in the source log. The measured extraction score is exploratory. Failure family remains a hypothesis.  
**French:** Le système propose les lignes les plus utiles et vérifie qu'elles existent réellement dans le log.

### 1.02 — Pre-Execution Pipeline Failure Prediction

**Business problem:** identify risk before spending CI time. **Agent:** developer. **Dataset:** GADFPD v1, CC BY 4.0, plus historical features; frozen portable logistic model. **LLM:** none for the probability. **Memory:** commit features and previous run summaries. **Actions:** display risk only. **Tools:** `pipeline_prototypes/portable_logistic.py`.

**Pipeline:** commit statistics → chronology/leakage checks → logistic score → frozen sigmoid → risk label. **Evidence:** primary fixture `COMPLETED`; exploratory AP 0.524 versus historical 0.730. **Limitation:** missing feature imputation is visible, and calibration is not validated for this application.

```mermaid
flowchart LR
 C[Commit features] --> G[Chronological feature guard]
 G --> LR[Frozen logistic regression]
 LR --> P[Failure probability]
 P --> H[Exploratory risk display]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| No | Commit and run history | Display only | Portable logistic | Features→score→guard | Classification, calibration check |

**Slide-ready summary:** The model uses only information available before execution. It is compared with a historical baseline. Its AP is exploratory and below that baseline. It cannot authorize a pipeline.  
**French:** C'est une estimation de risque avant le lancement, pas une certitude.

### 1.07 — Similar Incident Retrieval

**Business problem:** find earlier incidents whose evidence may help the current investigation. **Agent:** developer. **Dataset:** fixed synthetic incident documents with decision timestamps. **LLM:** the BO1 incident-retrieval model may explain returned candidates; retrieval remains temporal TF-IDF. **Memory:** owner-scoped incident documents and current query. **Actions:** display candidates and citations only.

**Tools:** `delivery_agents/operations.py`. **Pipeline:** eligible historical documents → decision-time filter → TF-IDF similarity → ranked references → human applicability review. **Evidence:** primary fixture is deterministic. **Limitation:** similarity is neither causality nor proof that a previous resolution applies.

```mermaid
flowchart LR
 Q[Current incident text] --> F[Decision-time filter]
 H[Historical incidents] --> F
 F --> T[TF-IDF similarity]
 T --> R[Ranked references]
 R --> U[Human applicability review]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| Optional BO1 explanation | Prior incident documents | Suggest only | Temporal TF-IDF | Filter→rank→cite→review | Information retrieval |

### 1.04 — Flaky Test Detection

**Business problem:** a test that alternates PASS and FAIL wastes developer time. **Agent:** developer. **Dataset:** three comparable synthetic reruns; no admissible cause corpus. **LLM:** optional explanation only; the observed status is deterministic. **Memory:** test, commit, environment, seed and order identifiers. **Actions:** label `flaky_observed` and request more reruns.

**Tools:** `hybrid_analyzers/flaky_test.py`. **Pipeline:** group comparable attempts → count contradictions → calculate failure percentage → cite runs → unconfirmed hypotheses. **Evidence:** primary `COMPLETED`. **Limitation:** contradictory outcomes do not prove the cause.

```mermaid
flowchart LR
 R[Rerun reports] --> G[Same test/commit/environment]
 G --> M[Mixed outcome rule]
 M --> E[Attempts and failure rate]
 E --> H[Unconfirmed explanation]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| Optional explanation | Comparable reruns | Observe only | pytest/JUnit rules | Group→count→cite→review | Rule reasoning |

**Slide-ready summary:** The detector requires comparable reruns. It reports an observed contradiction, not a confirmed root cause. Evidence IDs remain attached to each attempt.  
**French:** Plusieurs résultats contradictoires montrent un signal d'instabilité, pas sa cause.

### 2.01 — Action Risk / Confidence Scoring

**Business problem:** a proposed intervention may be destructive or irreversible. **Agent:** investigation. **Dataset:** explicit action/control fixture; no calibrated outcomes. **LLM:** not used for policy. **Memory:** proposal and controls. **Actions:** allow, warn or block a proposal; never execute it. **Tools:** policy checks in `pipeline_prototypes/operations.py`.

**Pipeline:** proposal → required controls → policy flags → admissibility tier → human approval. **Evidence:** `PARTIAL`: policy facts computed but no success probability. **Limitation:** policy risk is not a probability of success or failure.

```mermaid
flowchart LR
 A[Action proposal] --> C[Destructive/reversible/permission controls]
 C --> P[Policy engine]
 P --> B[Admissible / blocked]
 B --> H[Human approval only]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| No for decision | Proposal and controls | Policy decision | Rule engine | Check→tier→review | Rule-based reasoning |

**Slide-ready summary:** The policy engine protects the operator before any intervention. It does not estimate calibrated outcome probability. A blocked action remains blocked.  
**French:** La politique décide si une action est acceptable ; elle ne prédit pas son succès.

### 2.02 — AI Root-Cause Explanation

**Business problem:** several mechanisms can explain the same failure. **Agent:** investigation. **Dataset:** supplied synthetic observations. **LLM:** optional shared Qwen explanation; the fixture result uses an evidence template/rules, not retrieval. **Memory:** evidence IDs, prior authorized investigation steps. **Actions:** rank possible causes and cite observations, never confirm them.

**Tools:** `pipeline_prototypes/root_cause.py`, citation validator and optional Qwen profile. **Pipeline:** evidence package → bounded hypotheses → quote/reference check → caveats. **Evidence:** primary `COMPLETED`. **Limitation:** supporting observations do not establish causality.

```mermaid
flowchart LR
 E[Logs, metrics, diff] --> P[Evidence package]
 P --> H[Bounded hypothesis template]
 H --> Q[Optional Qwen wording]
 Q --> V[Quote and evidence validation]
 V --> O[Possible causes]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| Optional Qwen | Evidence and investigation history | Explain hypotheses | Template, validator | Evidence→hypothesis→cite | Prompted explanation, rules |

**Slide-ready summary:** The agent explains evidence that was already collected. Each cause is explicitly unconfirmed. The verifier rejects invented citations. The fixture did not prove a real root cause.  
**French:** Le modèle formule des hypothèses à partir des preuves, sans les présenter comme certaines.

### 2.03 — Automated Fault Localization

**Business problem:** reduce the search space after a failure. **Agent:** investigation. **Dataset:** synthetic log and component map. **LLM:** not needed for signature matching; optional wording only. **Memory:** component references and prior incident context. **Actions:** suggest components or configuration locations.

**Tools:** signature matching and existing delivery operations. **Pipeline:** log signature → candidate component → evidence link → human review. **Evidence:** primary `COMPLETED`. **Limitation:** configuration localization is not independently evaluated source-code localization.

```mermaid
flowchart LR
 L[Failure log] --> S[Known signatures]
 S --> C[Component/config candidates]
 C --> E[Evidence references]
 E --> H[Investigator review]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| Optional | Log and component map | Suggest only | Signature matcher | Match→cite→review | Ranking, rules |

**Slide-ready summary:** Localization narrows investigation using observable signatures. It does not claim that a component is defective. Every candidate remains a suggestion.  
**French:** L'outil indique où chercher, sans affirmer que le composant est la cause.

### 2.08 — AI Remediation Ranking

**Business problem:** several admissible interventions may exist. **Agent:** investigation. **Dataset:** synthetic proposals and explicit policy; no measured action outcomes. **LLM:** optional explanation, not efficacy estimation. **Memory:** proposals, policy results and evidence. **Actions:** filter and rank proposals; never run them.

**Tools:** policy filtering and deterministic ranking in `pipeline_prototypes/operations.py`. **Pipeline:** candidates → policy filter → rank → evidence/caveats → human decision. **Evidence:** `PARTIAL`. **Limitation:** ordering does not prove that a remediation will work.

```mermaid
flowchart LR
 C[Candidate remediations] --> F[Policy filter]
 F --> R[Deterministic ranking]
 R --> Q[Optional explanation]
 Q --> H[Human choice]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| Optional wording | Proposals and controls | Rank only | Policy/ranker | Filter→rank→review | Learning-to-rank planned; rules implemented |

**Slide-ready summary:** The system removes policy-incompatible actions first. It then ranks the remaining proposals. No action outcome corpus is available, so efficacy is unproven.  
**French:** Le classement aide à choisir, mais ne garantit pas que la solution réussira.

### 3.05 — IaC Misconfiguration Detection

**Business problem:** identify covered infrastructure policy violations before delivery. **Agent:** security. **Dataset:** fixed normalized IaC resources. **LLM:** the BO3 IaC model may explain validated findings; deterministic rules decide them. **Memory:** resource identity, decision time and evidence references. **Actions:** report or block review; never deploy or rewrite infrastructure.

**Tools:** bounded IaC rules in `delivery_agents/operations.py`. **Pipeline:** normalized resources → supported-type check → security rules → cited findings → human review. **Limitation:** unsupported resource types remain unknown and a covered rule finding is not a complete cloud-security assessment.

```mermaid
flowchart LR
 I[Normalized IaC resources] --> S[Supported-type guard]
 S --> R[Static security rules]
 R --> F[Cited findings]
 F --> H[Human review]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| Optional BO3 explanation | Resource evidence | Report only | IaC rule engine | Validate→check→cite→review | Deterministic rules |

### 3.06 — Changed-Line Coverage Gaps

**Business problem:** reveal executable lines changed by a commit that were not exercised by its coverage report. **Agent:** security. **Dataset:** fixed synthetic changed-line and covered-line maps bound to one revision. **LLM:** optional BO3 explanation only. **Memory:** commit, coverage revision and file-line references. **Actions:** request tests or review; never modify code.

**Tools:** version-bound coverage diff in `delivery_agents/operations.py`. **Pipeline:** commit identity check → validate positive line numbers → changed/covered set difference → file-line evidence → review. **Limitation:** missing line coverage does not measure assertion quality; real use requires a genuine report for the exact commit.

```mermaid
flowchart LR
 D[Changed executable lines] --> V[Same-revision guard]
 C[Covered lines] --> V
 V --> G[Set difference]
 G --> H[Coverage gaps for review]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| Optional BO3 explanation | Commit and coverage evidence | Suggest tests | Coverage matcher | Bind→diff→cite→review | Deterministic matching |

### 3.03 — Dependency Vulnerability Gating

**Business problem:** vulnerable dependency versions should be visible before delivery. **Agent:** security. **Dataset:** versioned manifests and hashed historical OSV snapshots. **LLM:** none for matching; optional explanation only. **Memory:** manifest, snapshot hash and provenance. **Actions:** gate or warn; never auto-upgrade.

**Tools:** `pipeline_prototypes/dependencies.py`, bounded OSV snapshot client. **Pipeline:** manifest → exact package/version → snapshot lookup → hash validation → findings/gate. **Evidence:** `PARTIAL`, because observations are historical and transitive scope is incomplete. **Limitation:** historical OSV evidence is not current security certification.

```mermaid
flowchart LR
 M[Dependency manifest] --> P[Package/version parser]
 P --> O[Hashed OSV snapshot]
 O --> F[Vulnerability findings]
 F --> G[Gate or review]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| No for matching | Manifest and snapshot provenance | Warn/gate | OSV adapter | Parse→match→hash→gate | Rule matching |

**Slide-ready summary:** Exact versions are matched to a recorded advisory snapshot. Hash checking protects provenance. The result is time-bound and incomplete for transitive dependencies.  
**French:** Le contrôle indique ce que le snapshot connaissait à sa date ; il ne garantit pas la sécurité actuelle.

### 3.04 — Configuration Drift Detection

**Business problem:** observed configuration may differ from the expected policy. **Agent:** security. **Dataset:** expected and observed structured configurations. **LLM:** none for the diff. **Memory:** both documents, pointers and approval indicator. **Actions:** display changes and request review.

**Tools:** `pipeline_prototypes/drift.py`, JSON Pointer evidence. **Pipeline:** parse expected/current → structural diff → approval-known mapping → cited change blocks. **Evidence:** primary `COMPLETED`. **Limitation:** a difference alone does not prove unauthorized change.

```mermaid
flowchart LR
 E[Expected JSON/YAML] --> N[Normalize]
 O[Observed JSON/YAML] --> N
 N --> D[Structural diff / JSON Pointer]
 D --> A[Approval-known guard]
 A --> H[Review finding]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| No | Expected/observed config | Cite differences | Parser and diff | Normalize→diff→guard | Deterministic comparison |

**Slide-ready summary:** Drift detection reports structural differences precisely. It preserves the pointer to the changed value. Authorization is a separate fact that must be supplied.  
**French:** Une différence de configuration n'est pas automatiquement une violation.

### 4.09 — Critical Path Analysis

**Business problem:** identify the chain of jobs that determines measured pipeline duration. **Agent:** delivery. **Dataset:** fixed synthetic DAG with measured job durations. **LLM:** the BO4 model may explain the graph result; the path is computed deterministically. **Memory:** workflow nodes, edges and timings. **Actions:** show the critical path, slack and hypothetical optimization targets.

**Tools:** DAG longest-path operation in `delivery_agents/operations.py`. **Pipeline:** validate acyclic graph → topological traversal → accumulate durations → critical path/slack → human review. **Evidence:** primary fixture is deterministic. **Limitation:** the graph assumes no resource contention; parallelization gains are hypothetical.

```mermaid
flowchart LR
 G[Workflow DAG + durations] --> V[Acyclic graph validation]
 V --> T[Topological longest path]
 T --> P[Critical path and slack]
 P --> H[Delivery review]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| Optional BO4 explanation | DAG and timings | Explain only | Critical-path engine | Validate→traverse→report | Graph algorithm |

### 4.02 — Cross-Pipeline Dependency Risk Propagation

**Business problem:** an upstream failure can affect downstream pipelines. **Agent:** delivery. **Dataset:** typed synthetic graph and observed node states; no labelled outcomes. **LLM:** none. **Memory:** graph edges, owners and observed health. **Actions:** show potentially affected nodes.

**Tools:** typed graph reachability in `pipeline_prototypes/operations.py`. **Pipeline:** validate graph → traverse dependencies → distinguish hard blocking from possible reachability → display affected set. **Evidence:** `PARTIAL`; no calibrated downstream probability.

```mermaid
flowchart LR
 U[Upstream failure] --> G[Typed dependency graph]
 G --> T[Topological traversal]
 T --> A[Potentially affected pipelines]
 A --> H[Operator review]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| No | Graph and node states | Inform only | Graph traversal | Validate→propagate→review | Graph reasoning |

**Slide-ready summary:** The graph identifies possible reachability and hard blockers. It does not estimate the probability that each downstream pipeline fails. Labels and independent tests remain necessary.  
**French:** Le graphe montre les pipelines potentiellement touchés, pas une probabilité de panne.

### 4.03 — Early-Warning Anomaly Detection

**Business problem:** unusual duration or metric values should receive attention early. **Agent:** delivery. **Dataset:** explicit synthetic historical series. **LLM:** none. **Memory:** comparable time series and exclusions. **Actions:** raise an anomaly signal.

**Tools:** Median and MAD operation. **Pipeline:** filter comparable history → robust median/MAD baseline → threshold → anomaly signal → review. **Evidence:** primary `COMPLETED`. **Limitation:** signal is not an incident confirmation; the historical desynchronized AnalysisRun is never replayed automatically.

```mermaid
flowchart LR
 H[Comparable metric history] --> B[Median + MAD baseline]
 B --> T[Robust threshold]
 T --> A[Current value]
 A --> O[Anomaly signal]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| No | Time series and exclusions | Signal only | Median/MAD | Baseline→threshold→flag | Robust statistics |

**Slide-ready summary:** Median and MAD reduce sensitivity to extreme historical values. The alert means “unusual,” not “confirmed incident.” Historical stale results are not silently rerun.  
**French:** Une anomalie est un écart inhabituel, pas une preuve d'incident.

### 4.04 — Large-Scale CI/CD Behavior Analysis

**Business problem:** teams need descriptive visibility over outcomes and duration. **Agent:** delivery. **Dataset:** synthetic cohort; real GitHub data is separately inspectable but only one attempted job was available. **LLM:** optional summary wording, not aggregation. **Memory:** deduplicated run history. **Actions:** display counts and cohorts.

**Tools:** deterministic aggregation in `delivery_agents/operations.py`. **Pipeline:** normalize statuses → deduplicate runs → separate cancellation/failure → calculate counts and medians → review. **Evidence:** primary `COMPLETED`. **Limitation:** no large-scale throughput or causal claim.

```mermaid
flowchart LR
 R[Pipeline observations] --> D[Deduplicate]
 D --> S[Separate success/failure/cancel]
 S --> A[Cohort aggregation]
 A --> V[Descriptive dashboard]
```

| LLM Used | Memory | Actions | Tools | Agent Pipeline | AI Techniques |
|---|---|---|---|---|---|
| Optional summary | Historical runs | Describe only | Pandas-like deterministic aggregation | Normalize→aggregate→display | Descriptive statistics |

**Slide-ready summary:** This capability describes what happened across cohorts. Cancellation is not silently counted as failure. The fixture does not justify a large-scale performance claim.  
**French:** Le tableau décrit les exécutions ; il ne prétend pas prédire le futur.

## 8. Real GitHub Actions integration

The verified public source is `actions/hello-world-javascript-action`, run `24355267857`, attempt 1, commit `bac7286622589a3ef9f1be674c72890339d35a94`, job `71120441823`. The clone verified the commit. The remote job duration was 110 seconds. Metadata import is read-only and idempotent.

```mermaid
sequenceDiagram
 participant G as GitHub Actions
 participant C as Secure connector
 participant P as PipelineRun/JobRun
 participant E as Evidence layer
 participant S as Supervisor
 G->>C: Read run, jobs, commit metadata
 C->>P: Normalize provider records
 C->>E: Store provenance and hashes
 E-->>S: Valid evidence
 G-->>C: Logs HTTP 403
 C-->>E: Refused collection status
 S-->>S: Block missing-evidence analyses
```

The connector does not execute, cancel, modify or delete external pipelines. Logs were denied with HTTP 403 and no JUnit report existed. Therefore no root cause was established. The real path is independent of the 16 synthetic fixture demonstrations. See [`real-github.png`](screenshots/real-github.png), [`real-pipeline-evidence.png`](screenshots/real-pipeline-evidence.png) and `evidence/live-import-result.json`.

## 9. End-to-end synthetic demonstration

The most complete repeatable path is primary 1.01. The user authenticates, opens the isolated validation dashboard, selects the developer capability and submits a fixed fixture. Django checks the owner and fixture permission. The Supervisor selects `run_validation_fixture`; the worker invokes the existing safe helper, not repository code. TF-IDF ranks log lines, the exact excerpt is verified, and the trace is persisted before the dashboard renders the suggestion.

```mermaid
sequenceDiagram
 participant U as User
 participant D as Django
 participant S as Supervisor
 participant T as TF-IDF tool
 participant V as Validator
 U->>D: POST explicit fixture request
 D->>S: Owner-scoped authorized context
 S->>T: Select developer/1.01 tool
 T-->>S: Candidate lines and score
 S->>V: Verify excerpt and references
 V-->>D: Consultative result + trace
 D-->>U: Dashboard and human-review warning
```

The same flow records `INPUT`, `AUTHORIZATION`, `MEMORY RETRIEVAL`, `SUPERVISOR REGISTRY`, `TOOL EXECUTION`, `OUTPUT VALIDATION`, `CONDITIONAL NEXT STEP` and `FINAL RESULT`. Evidence is in `evidence/fixture-runs.json`; the visual trace is [`trace-1-01.png`](screenshots/trace-1-01.png). Missing-data variants end at `WAITING_DATA` and never invent a result.

## 10. Validation matrix

| ID | Agent | Main engine | LLM | Memory | Dataset/evidence | Status | Limitation |
|---|---|---|---|---|---|---|---|
|1.01|Developer|TF-IDF + rules|Optional wording|Log/trace|LogChunks|IMPLEMENTED|Family not learned|
|1.02|Developer|Frozen logistic|No|Commit history|GADFPD|IMPLEMENTED exploratory|AP below historical baseline|
|1.07|Developer|Temporal TF-IDF|Optional BO1|Incident documents|Synthetic|IMPLEMENTED|Similarity ≠ applicability|
|1.04|Developer|Rerun rules|Optional|Comparable runs|Synthetic|IMPLEMENTED|Cause unconfirmed|
|2.01|Investigation|Policy checks|No|Proposal/controls|Synthetic|PARTIAL|No outcome probability|
|2.02|Investigation|Evidence template|Optional|Evidence steps|Synthetic|IMPLEMENTED|No causal proof|
|2.03|Investigation|Signature matching|Optional|Component map|Synthetic|IMPLEMENTED|Suggestion only|
|2.08|Investigation|Policy ranking|Optional|Proposals|Synthetic|PARTIAL|No efficacy labels|
|3.05|Security|IaC static rules|Optional BO3|Normalized resources|Synthetic|IMPLEMENTED|Supported types only|
|3.06|Security|Coverage diff|Optional BO3|Commit-bound line maps|Synthetic|IMPLEMENTED|Coverage ≠ test quality|
|3.03|Security|OSV snapshot|Optional|Manifest/hash|Historical OSV|PARTIAL|Not current certification|
|3.04|Security|Structured diff|No|Expected/observed|Synthetic|IMPLEMENTED|Difference ≠ violation|
|4.09|Delivery|Critical path|Optional BO4|Timings/DAG|Synthetic|IMPLEMENTED|No resource-contention model|
|4.02|Delivery|Graph reachability|No|Graph states|Synthetic|PARTIAL|No failure probability|
|4.03|Delivery|Median/MAD|No|Metric history|Synthetic|IMPLEMENTED|Signal only|
|4.04|Delivery|Descriptive cohorts|Optional|Run history|Synthetic + one real attempt|IMPLEMENTED|Not large-scale claim|

**University compliance matrix.** All 16 have a defined agent pipeline, tool and technique. LLM Used is **PASS** only for optional explanations and the four shared-profile smoke calls; deterministic ideas are **NOT_APPLICABLE**. Memory and Actions are **PASS** for owner-scoped consultation; production execution is deliberately **NOT_APPLICABLE**. Pipeline screenshots are **PASS** for the 16 synthetic traces and **PARTIAL** for the real GitHub pipeline because logs are unavailable. No row is marked fully PASS for predictive accuracy merely because a page exists.

## 11. Screenshot inventory

| Screenshot | Shows | Presentation use | Path |
|---|---|---|---|
| Agent dashboard | Four roles and capability overview | Global architecture | [`agent-dashboard.png`](screenshots/agent-dashboard.png) |
| Architecture | Data/control layers | Architecture | [`architecture.png`](screenshots/architecture.png) |
| Shared model profiles | Four BO models and profiles | LLM section | [`shared-model-profiles.png`](screenshots/shared-model-profiles.png) |
| Memory | Owner-scoped memory | Agentic internals | [`memory.png`](screenshots/memory.png) |
| Real GitHub | Imported external run | Real integration | [`real-github.png`](screenshots/real-github.png) |
| Real pipeline evidence | 403/missing evidence state | Evidence limits | [`real-pipeline-evidence.png`](screenshots/real-pipeline-evidence.png) |
| Real Supervisor | Investigation state | Supervisor | [`real-supervisor.png`](screenshots/real-supervisor.png) |
| Selected trace captures | Historical captures; recapture the four replacements after running them | Appendix capability cards | [`screenshots/`](screenshots/) |

The inventory is verified against `evidence/browser-captures.json`; 24 files exist.

## 12. Presentation plan (content only)

| Slide | Title | Essential content | Suggested evidence |
|---:|---|---|---|
|1|Why DevOps needs assistance|Blocking failures, uncertainty, four BOs|agent dashboard|
|2|Evidence-first principle|Facts → validation → explanation|architecture|
|3|Global architecture|Django, CI connector, evidence, Supervisor|architecture|
|4|Supervisor|Planning, tools, budgets, stopping|real-supervisor|
|5|Four agents|Role versus analyzer|agent-dashboard|
|6|BO model routing|Four bounded profiles and four Ubuntu Ollama models|shared-model-profiles|
|7|Memory and safety|Owner scope, SHA-256, no automatic execution|memory|
|8|BO1 Developer|1.01, 1.02, 1.04, 1.07 and one trace|trace-1-01|
|9|BO2 Investigation|2.01–2.08 cards and hypothesis caveats|trace-2-02|
|10|BO3 Security|3.03–3.06 dependencies, drift, IaC and coverage|trace-3-03|
|11|BO4 Delivery|4.02, 4.03, 4.04, 4.09 graph/statistics|trace-4-02|
|12|Real GitHub|Metadata imported, logs 403|real-github|
|13|End-to-end fixture|User to validated result|trace-1-01|
|14|Validation|356 tests, 12 complete, 4 partial, 16 missing-data guards|tests report|
|15|Limitations and roadmap|No QLoRA validation, no production claim|real-pipeline-evidence|

Use the 16 individual trace screenshots as an appendix rather than overcrowding the main talk.

## 13. Oral FAQ

**Why Agentic AI instead of a chatbot?** The Supervisor selects tools, enforces permissions, records observations and stops on missing evidence. A chatbot alone would not provide this control loop. *En français : l'agent agit comme un orchestrateur vérifiable.*

**Are there four models?** Yes in the corrected configuration: one Ubuntu Ollama model is routed to each BO profile. The deterministic engines still make the domain calculations. *Quatre profils, quatre modèles conseillers, et des moteurs spécialisés conservés.*

**Which ideas use an LLM?** Qwen is optional for bounded explanations in investigation and summaries. Most calculations use rules, statistics, graphs or classical ML. *Le LLM explique ; il ne remplace pas le calcul.*

**What is memory?** Owner-filtered Django records and current traces. There is no verified vector database and no RAG claim. *La mémoire est une trace contrôlée, pas une mémoire magique.*

**Was QLoRA validated?** No. No adapter was loaded in the verified runtime. *Il ne faut pas présenter un fine-tuning non vérifié comme réalisé.*

**Where is the agentic loop?** Goal mapping → plan → permission/evidence check → tool → observation → validation → stop or next bounded step. It is deterministic in this prototype.

**How are hallucinations reduced?** Evidence IDs, exact citations, schema checks, number checks, missing-data states and a prohibition on execution. These controls reduce risk; they do not prove semantic truth.

**Why are four capabilities PARTIAL?** The required action outcomes, current vulnerability evidence or labelled downstream outcomes are absent. The system exposes that gap instead of filling it.

**What was real?** GitHub repository metadata, run, commit and job identity were imported and checked. Logs returned 403 and JUnit was absent, so no real root cause was claimed.

## 14. Scientific and technical limitations

The 16 demonstrations use explicit synthetic fixtures. They validate orchestration, contracts, traces and safe fallbacks, not real-world accuracy. Only one external GitHub attempt was available, with denied logs. Per-profile Ollama probes validate local availability and JSON shape, not task performance. No QLoRA adapter is verified. Existing exploratory scores (including 1.01 F1 and 1.02 AP) remain bound to their original datasets and evaluation protocol. The backend 8005 was unavailable during the final check. There is no production-scale load, multi-tenant deployment, current OSV guarantee, causal ground truth or independently calibrated action utility.

These limitations constrain the conclusions but do not invalidate the architecture prototype: the system correctly distinguishes facts, hypotheses, partial evidence and blocked work. Production readiness would require real credentials managed by a secret store, current CI evidence, independent labels, security review, load tests, observability and an explicit approval process.

## 15. Reproduction and source references

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B artifacts\adsp-prototype-validation-final\set_demo_password.py
& .\devops_portal\.venv\Scripts\python.exe -B artifacts\adsp-prototype-validation-final\launch.py
& .\devops_portal\.venv\Scripts\python.exe -B artifacts\adsp-prototype-validation-final\verify_demo.py full
```

Open `http://127.0.0.1:8010/validation/`. The main evidence sources are `evidence/full-results.json`, `fixture-runs.json`, `llm-probe.json`, `live-import-result.json`, `browser-captures.json`, `application-diff.patch`, `technical-reference.md`, `limitations.md` and the code under `demo/devops_portal/prototype_lab/`, `workflow/`, `delivery/`, `supervisor/` and `ci_integration/`.

**Unverified details:** semantic accuracy of the four Qwen profiles, current external logs, complete transitive OSV coverage, production latency and loaded QLoRA weights. They are intentionally marked as unknown or partial above.

**Recommendation:** use the global architecture, agent dashboard, shared-model, memory, real-GitHub and one complete trace in the main presentation. Keep the remaining 15 trace screenshots and the validation matrix in the appendix.
