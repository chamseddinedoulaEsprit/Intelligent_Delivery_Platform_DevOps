"""Policy facts and observed labels remain distinct from learned probabilities."""
from delivery_agents.operations import compute
from .common import result


def action_risk(inputs):
    if not all(k in inputs for k in ('decision_at', 'action', 'checks')):
        return result('2.01', status='needs_data', missing=['decision_at', 'action {destructive,reversible}', 'checks', 'observed_action_outcome_dataset'])
    policy = compute('2.01', inputs)
    return result('2.01', {'policy': policy, 'risk_score': None, 'probability_of_failure': None,
                            'expected_impact': None, 'confidence': None, 'evidence_ids': []}, status='needs_data',
                  analysis={'missing': ['observed_matched_action_outcomes_and_impact', 'independently_evaluated_calibrated_model'],
                            'policy_tier_is_not_failure_probability': True})


def remediation_rank(inputs):
    if not all(k in inputs for k in ('decision_at', 'candidates', 'policy')):
        return result('2.08', status='needs_data', missing=['decision_at', 'candidates', 'policy', 'independent_action_grades'])
    baseline = compute('2.08', inputs)
    return result('2.08', {'policy_ranking': baseline, 'learned_ranking': None, 'top1_success_probability': None,
                            'evidence_ids': sorted({e for row in inputs['candidates'] for e in row.get('evidence_ids', [])})},
                  status='needs_data', analysis={'ranking_kind': 'heuristic_policy_only',
                                                'missing': ['multiple_executed_comparable_actions_per_incident', 'measured_success_duration_impact', 'independent_relevance_grades']})


def propagation(inputs):
    if not inputs.get('decision_at') or 'pipeline_graph' not in inputs:
        return result('4.02', status='needs_data', missing=['decision_at', 'pipeline_graph_with_typed_edges_and_source', 'timestamped_observed_downstream_outcomes'])
    baseline = compute('4.02', inputs)
    return result('4.02', {'deterministic_propagation': baseline, 'downstream_failure_probability': None,
                            'propagated_risk_score': None, 'gnn_comparison': 'not_executed_no_admissible_labeled_snapshots',
                            'evidence_ids': []}, status='needs_data',
                  analysis={'summary': 'Potential reachability and observed blocking are distinct from predicted failure.',
                            'missing': ['timestamped_dependency_snapshots_with_outcomes', 'independent_test_for_classical_vs_GNN']})
