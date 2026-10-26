"""Structural diff by the application's existing engine; authorization separate."""
import json
import re
import capabilities
from .common import result


def parse_config(value, kind='json'):
    if isinstance(value, (dict, list)):
        return value
    if not isinstance(value, str):
        raise ValueError('configuration_object_or_text_required')
    if kind == 'json':
        from explainer_core.llm_client import parse_object
        return parse_object(value)
    if kind in ('yaml', 'kubernetes', 'compose'):
        # Same duplicate-safe loader as workflow, without needing jobs.
        import yaml
        class Unique(yaml.SafeLoader): pass
        def mapping(loader, node, deep=False):
            output = {}
            for key, val in node.value:
                key = loader.construct_object(key, deep=deep)
                if key in output: raise ValueError('duplicate_yaml_key')
                output[key] = loader.construct_object(val, deep=deep)
            return output
        Unique.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
        return yaml.load(value, Loader=Unique)
    if kind == 'terraform':
        import hcl2
        return hcl2.loads(value)
    raise ValueError('unsupported_configuration_format')


def detect(inputs):
    if 'expected_config' not in inputs or 'current_config' not in inputs or not inputs.get('reference_version'):
        return result('3.04', status='needs_data', missing=['expected_config', 'current_config', 'reference_version'])
    try:
        expected = parse_config(inputs['expected_config'], inputs.get('format', 'json'))
        current = parse_config(inputs['current_config'], inputs.get('format', 'json'))
    except ImportError:
        return result('3.04', status='needs_data', missing=['python-hcl2_for_terraform'])
    legacy = capabilities.run('3.04', {'expected_config': expected, 'observed_config': current, 'reference_version': inputs['reference_version']})
    differences = legacy['output']['diff']
    approved = inputs.get('approved_changes')
    changes = []
    for index, row in enumerate(differences):
        pointer = row.get('path', row.get('pointer'))
        changes.append({**row, 'evidence_id': f'DRIFT-{index + 1:03d}',
                        'authorized': None if approved is None else pointer in approved})
    violations = []
    for rule in inputs.get('rules', []):
        from delivery_agents.validation import lookup
        exists, value = lookup(current, rule['path'])
        breached = (rule.get('required') is True and not exists) or ('equals' in rule and (not exists or value != rule['equals']))
        if breached:
            violations.append({'rule_id': rule['id'], 'path': rule['path'], 'severity': rule.get('severity', 'UNKNOWN'),
                               'evidence_id': rule['id']})
    order = {'UNKNOWN': -1, 'LOW': 0, 'MEDIUM': 1, 'HIGH': 2, 'CRITICAL': 3}
    severity = max((r['severity'] for r in violations), key=lambda s: order.get(s, -1), default='UNKNOWN')
    facts = {'drift_detected': bool(changes), 'changes': changes, 'violations': violations,
             'severity': severity, 'drift_score': None, 'reference_version': inputs['reference_version'],
             'authorization_known': approved is not None,
             'evidence_ids': [r['evidence_id'] for r in changes + violations]}
    return result('3.04', facts, analysis={'summary': 'Structural differences, not proof of unauthorized change.',
                                         'misconfiguration': bool(violations) if inputs.get('rules') else None,
                                         'limitations': legacy['limitations']})
