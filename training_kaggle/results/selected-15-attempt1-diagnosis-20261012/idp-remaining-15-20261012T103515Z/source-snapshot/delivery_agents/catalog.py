"""The selected and backup columns of the four user-supplied BO images."""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Spec:
    id: str
    name: str
    selection: str
    method: str
    required: tuple
    objective: str

    @property
    def tool_name(self):
        return 'analyze_' + self.id.replace('.', '_')


ROWS = [
 ('1.01','Automatic Failure Classification','selected','evidence_rules',('logs',), 'Separate the observed failure phase from its supported mechanism; abstain if conflicting.'),
 ('1.02','Pipeline Failure Prediction','selected','supervised_logistic',('history','features'), 'Estimate a class score before the run from eligible earlier labeled runs; never claim calibration.'),
 ('1.03','MTTR Prediction','selected','kaplan_meier',('incidents',), 'Estimate remaining restoration time with right censoring; distinguish incident duration from mean MTTR.'),
 ('1.04','Flaky Test Detection','selected','matched_attempts',('test_attempts',), 'Identify mixed outcomes in the same artifact and environment; label instability as suspected.'),
 ('1.07','Similar Incident Retrieval','backup','temporal_tfidf',('documents','query_text'), 'Retrieve eligible historical evidence; similarity is neither cause nor probability of repair.'),
 ('1.09','Culprit Commit Detection','backup','candidate_ranking',('commits','symptom_files'), 'Rank candidate commits and identify the next reproduction; do not claim causality without experiments.'),
 ('1.08','Recommended Fix Generation','backup','runbook_retrieval',('documents','query_text'), 'Propose sourced historical procedures and preconditions, without executing them.'),
 ('2.01','Action Risk / Confidence Scoring','selected','action_risk_rules',('action','checks'), 'Separate action risk, evidence completeness and unknown success likelihood.'),
 ('2.02','AI Root-Cause Explanation','selected','evidence_dossier',('observations',), 'Explain sourced observations and uncertainty; distinguish established facts from causal hypotheses.'),
 ('2.03','Automated Fault Localization','selected','evidence_localization',('logs','components'), 'Rank concrete configuration paths, files and components rather than merely naming a category.'),
 ('2.08','AI Remediation Ranking','selected','admissible_ranking',('candidates','policy'), 'Exclude forbidden actions before ranking reversible, supported candidates; keep unknown outcomes explicit.'),
 ('2.07','Dry-Run Action Simulation','backup','isolated_state_simulation',('state','changes','assertions'), 'Actually apply a declarative configuration change to an isolated copy and verify stated assertions; no runtime-health guarantee.'),
 ('2.06','Rollback Success Prediction','backup','supervised_logistic',('history','features'), 'Estimate restoration class score for a specific rollback context; this never authorizes rollback.'),
 ('2.11','Human Override Learning','backup','feedback_learning',('feedback',), 'Learn contextual empirical preferences and verified outcomes separately; acceptance is not effectiveness.'),
 ('2.04','Human Approval Threshold','backup','approval_policy',('action','policy'), 'Evaluate the supplied policy and exact action context; unknown evidence cannot grant execution.'),
 ('2.09','Policy-Based Automation Guardrails','backup','policy_guard',('action','policy'), 'Reject forbidden kinds, environments and parameters independently of any model suggestion.'),
 ('2.14','Action Audit Trail','backup','append_only_audit',('event',), 'Append a redacted event, verify the hash chain, and expose provenance without claiming tamper-proof storage.'),
 ('3.01','Pre-Flight Deployment Risk Scoring','selected','supervised_logistic',('history','features'), 'Estimate post-deployment incident class score at preflight; distinguish this target from pipeline failure.'),
 ('3.02','Module-Level Defect Prediction','selected','supervised_logistic',('history','features'), 'Estimate defect class score for one module-change from prior verified labels.'),
 ('3.03','Dependency Vulnerability Gating','selected','scanner_policy',('scan', 'policy'), 'Evaluate findings from a dated scanner report, including incompleteness and exceptions; no scan is fabricated.'),
 ('3.04','Configuration Drift Detection','selected','structural_diff',('expected_config','observed_config','reference_version'), 'Compute exact typed configuration differences and distinguish approved drift.'),
 ('3.05','IaC Misconfiguration Detection','backup','iac_static_rules',('iac_resources',), 'Inspect normalized IaC resources with explicit rules and report unsupported resources as unknown.'),
 ('3.12','Rollback Readiness Score','backup','three_state_readiness',('target_context','rollback_checks'), 'Check fresh evidence for the exact rollback context; readiness is not a success probability.'),
 ('3.06','Test Coverage Gap Detection','backup','versioned_coverage_diff',('commit_id','coverage_commit_id','changed_lines','covered_lines'), 'Find uncovered changed executable lines in the same revision; missing coverage is unknown.'),
 ('4.01','Delivery Timeline Forecasting','selected','empirical_dag_forecast',('pipeline_graph','duration_history'), 'Estimate remaining pipeline duration from prior comparable stage samples; expose scheduling assumptions.'),
 ('4.02','Cross-Pipeline Dependency Risk Propagation','selected','typed_dependency_graph',('pipeline_graph',), 'Propagate blocking state over hard dependencies and keep potential impact separate.'),
 ('4.03','Early-Warning Anomaly Detection','selected','robust_temporal_threshold',('history','observed_value','context'), 'Compare an observation with an eligible context-specific baseline; a deviation is not a predicted incident.'),
 ('4.04','Large-Scale CI/CD Behavior Analysis','selected','cohort_analytics',('runs','period_start','period_end'), 'Reconcile descriptive counts, cancellations and durations by explicit population; no scale claim from a small fixture.'),
 ('4.05','SLA Breach Prediction','backup','forecast_tail',('pipeline_graph','duration_history','deadline'), 'Derive estimated deadline exceedance from the same remaining-duration distribution as timeline forecasting.'),
 ('4.09','Critical Path Detection','backup','dag_longest_path',('pipeline_graph',), 'Compute the longest path across the full DAG, timings and slack; reject cycles.'),
 ('4.10','Incident Impact Mapping','backup','graph_impact_ownership',('pipeline_graph',), 'Map reachable resources and owners, separating potential impact from observed unhealthy nodes.'),
]
# User-approved portfolio change, 2026-10-12. Preserve all original IDs/tools.
REPLACEMENTS = {'1.03': '1.07', '3.01': '3.05', '3.02': '3.06', '4.01': '4.09'}
ROWS = [(row[0], row[1],
         'backup' if row[0] in REPLACEMENTS else 'selected' if row[0] in REPLACEMENTS.values() else row[2],
         *row[3:]) for row in ROWS]
SPECS = {row[0]: Spec(*row) for row in ROWS}


def catalog():
    from .presentation import presentation
    from .examples import example
    return [{**asdict(spec), 'bo':'BO'+spec.id[0], 'agent_id':'agent-'+spec.id,
             'tool':spec.tool_name, 'model':'llama3.1:8b',
             'status':spec.selection, 'runtime':'local_ollama_with_specialist_tool',
             'required':['decision_at', *spec.required],
             'presentation':presentation(spec.id), 'example':example(spec.id)} for spec in SPECS.values()]
