"""Guards for future action-risk/ranking/graph datasets; no pseudo labels."""
from datetime import datetime
import math


def instant(value):
    date = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if date.tzinfo is None: raise ValueError('timezone_required')
    return date


def validate_rows(rows, task):
    if task not in ('action_risk', 'remediation_ranking', 'risk_propagation'):
        raise ValueError('unknown_observed_task')
    required = {'source', 'source_revision', 'license', 'project', 'incident_id', 'decision_at',
                'features_available_at', 'outcome_available_at', 'label_origin'}
    extras = {'action_risk': {'action_id', 'action_failed', 'measured_impact'},
              'remediation_ranking': {'action_id', 'success', 'time_to_recover_s', 'risk_observed', 'side_effects_observed'},
              'risk_propagation': {'snapshot_id', 'pipeline_id', 'dependencies', 'downstream_failed'}}[task]
    valid, rejected = [], []
    for index, row in enumerate(rows):
        absent = sorted((required | extras) - row.keys())
        if absent:
            rejected.append({'index': index, 'reason': 'missing_observation_fields', 'fields': absent}); continue
        if row['label_origin'] not in ('executed_tool_observation', 'human_reviewed_outcome'):
            rejected.append({'index': index, 'reason': 'no_llm_or_rule_generated_targets'}); continue
        if not instant(row['features_available_at']) <= instant(row['decision_at']) < instant(row['outcome_available_at']):
            rejected.append({'index': index, 'reason': 'temporal_leakage'}); continue
        if task == 'action_risk' and (type(row['action_failed']) is not bool or
                type(row['measured_impact']) not in (int, float) or not math.isfinite(row['measured_impact'])):
            rejected.append({'index': index, 'reason': 'observed_outcome_and_impact_required'}); continue
        valid.append(row)
    return valid, rejected
