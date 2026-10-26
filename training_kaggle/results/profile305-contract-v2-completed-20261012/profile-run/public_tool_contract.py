"""Replay public fixtures/CI metadata; no human annotations or causal labels."""
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def instant(text):
    return datetime.fromisoformat(text.replace('Z', '+00:00'))


def outcome(decision, data, limitations):
    return {'status': 'computed', 'decision': decision, 'data': data,
            'limitations': limitations, 'required': [], 'authorizes_execution': False}


def normalize_security_groups(document):
    resources = []
    for block in document.get('resource', []):
        for name, conf in block.get('aws_security_group', {}).items():
            # Fixtures' pass/fail names are discarded; IDs follow source order only.
            item = {'id': 'resource-' + str(len(resources)), 'type': 'security_group', 'properties': {}}
            if 'ingress' in conf:
                ingress = []
                valid = isinstance(conf['ingress'], list)
                for rule in conf['ingress'] if valid else []:
                    lo, hi = rule.get('from_port'), rule.get('to_port')
                    if type(lo) not in (int, float) or type(hi) not in (int, float):
                        valid = False
                        break
                    for field in ('cidr_blocks', 'ipv6_cidr_blocks'):
                        cidrs = rule.get(field, [])
                        if cidrs is None:
                            cidrs = []
                        if not isinstance(cidrs, list) or any(not isinstance(c, str) or '${' in c for c in cidrs):
                            valid = False
                            break
                        ingress.extend({'cidr': c, 'from_port': lo, 'to_port': hi} for c in cidrs)
                if valid:
                    item['properties']['ingress'] = ingress
            resources.append(item)
    return resources


def result_iac(resources):
    findings, unknown = [], []
    for resource in resources:
        if 'ingress' not in resource['properties']:
            unknown.append(resource['id'])
            continue
        for rule in resource['properties']['ingress']:
            if rule['cidr'] in ('0.0.0.0/0', '::/0') and rule['from_port'] <= 22 <= rule['to_port']:
                findings.append({'resource': resource['id'], 'rule': 'public_ssh'})
    return outcome('misconfiguration' if findings else 'unknown' if unknown else 'no_scoped_violation',
                   {'findings': findings, 'unsupported_or_missing': unknown},
                   ['Bounded analyzer for normalized security-group and storage resources only; not a complete IaC scanner.'])


def normalize_runs(document):
    rows, excluded = [], []
    mapping = {'success': 'success', 'failure': 'failed', 'cancelled': 'cancelled', 'timed_out': 'failed'}
    for run in document['workflow_runs']:
        if run.get('status') != 'completed' or run.get('conclusion') not in mapping:
            excluded.append({'id': run['id'], 'reason': 'unfinished_or_unsupported_conclusion'})
            continue
        start = instant(run.get('run_started_at') or run['created_at'])
        end = instant(run['updated_at'])
        if end < start:
            raise ValueError('Negative observed run span')
        rows.append({'id': str(run['id']), 'status': mapping[run['conclusion']],
                     'pipeline_type': str(run['workflow_id']), 'finished_at': run['updated_at'],
                     'available_at': run['updated_at'], 'duration_min': (end - start).total_seconds() / 60})
    rows.sort(key=lambda row: (row['finished_at'], row['id']))
    return rows, excluded


def result_ci(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row['pipeline_type']].append(row)
    cohorts = {}
    for name, group in groups.items():
        counts = Counter(row['status'] for row in group)
        denominator = counts['success'] + counts['failed']
        cohorts[name] = {'count': len(group), 'statuses': dict(counts),
                         'failure_rate_excluding_cancelled': counts['failed'] / denominator if denominator else None,
                         'median_duration_min': median(row['duration_min'] for row in group)}
    return outcome('descriptive', {'cohorts': cohorts, 'excluded': [], 'other_counts': {}},
                   ['Descriptive analysis; no large-scale throughput or causal trend claim.'])


def validate_row(row, directory):
    root = Path(directory).resolve()
    source = (root / row['source_artifact']).resolve()
    if not source.is_relative_to(root / 'upstream') or sha(source) != row['source_sha256']:
        raise ValueError('Public source path/hash mismatch')
    if row.get('annotation_provenance') != 'replayed_tool_on_public_source' or row.get('training_approved') is not False:
        raise ValueError('No human approval may be invented')
    if row['task'] == '3.05':
        import hcl2
        with source.open(encoding='utf-8') as stream:
            resources = normalize_security_groups(hcl2.load(stream))
        index = row['resource_index']
        expected = result_iac([resources[index]])
        if row.get('synthetic') is not True or row['source_dataset'] != 'Checkov_public_authored_fixtures':
            raise ValueError('Checkov fixtures are authored tests, not observed production incidents')
        groups = {'train': ('SecurityGroupUnrestrictedIngress22', 'SecurityGroupUnrestrictedIngress3389'),
                  'validation': ('SecurityGroupUnrestrictedIngress80',), 'test': ('SecurityGroupUnrestrictedIngressAny',)}
        if (row['repository_id'] != 'bridgecrewio/checkov'
                or row['source_revision'] != '0f2f7cdf16dc0b71f06e2d33bef097ae1f960446'
                or row['license_spdx'] != 'Apache-2.0'
                or row['partition_group_id'] != row['split']
                or not any('/example_' + name + '/' in source.as_posix() for name in groups[row['split']])):
            raise ValueError('IaC split/license/revision mismatch')
    elif row['task'] == '4.04':
        rows, _ = normalize_runs(json.loads(source.read_text(encoding='utf-8')))
        selected = rows[row['window_start']:row['window_start'] + 5]
        if len(selected) != 5 or row.get('synthetic') is not False or row['source_dataset'] != 'GitHub_public_workflow_runs':
            raise ValueError('Actual five-run windows required')
        projects = {'train': 'scikit-learn/scikit-learn', 'validation': 'pallets/flask', 'test': 'fastapi/fastapi'}
        if row['repository_id'] != projects[row['split']] or row['license_spdx'] not in ('BSD-3-Clause', 'MIT'):
            raise ValueError('CI repository split/license mismatch')
        expected = result_ci(selected)
    else:
        raise ValueError('Unsupported public source task')
    context = json.loads(row['messages'][1]['content'])
    answer = json.loads(row['messages'][-1]['content'])
    if (context['computed'] != expected or answer['decision'] != expected['decision']
            or answer['evidence_ids'] != [context['evidence_id']]
            or answer['authorizes_execution'] is not False
            or not isinstance(answer.get('next_check'), str)
            or not answer['next_check'].strip()):
        raise ValueError('Target or tool output differs from source replay')
