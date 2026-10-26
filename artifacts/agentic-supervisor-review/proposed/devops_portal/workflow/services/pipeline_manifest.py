"""Closed pipeline definition, bounded deterministic DAG and immutable hash."""
import hashlib
import json
import re
from django.core.exceptions import ValidationError
from .pipeline_commands import COMMANDS
from .portal import require_public_content

MAX_JOBS, MAX_ATTEMPTS, MAX_TIMEOUT = 12, 3, 10
KEY = re.compile(r'\A[A-Za-z][A-Za-z0-9_-]{0,47}\Z')


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def digest(value):
    return hashlib.sha256(canonical(value).encode('ascii')).hexdigest()


def topological(needs):
    if len(needs) > MAX_JOBS or any(not isinstance(v, list) or len(v) > MAX_JOBS for v in needs.values()):
        raise ValidationError('pipeline_graph_budget')
    for key, parents in needs.items():
        if key in parents or len(parents) != len(set(parents)) or set(parents) - needs.keys():
            raise ValidationError('pipeline_invalid_dependency')
    pending, order = set(needs), []
    while pending:
        ready = sorted(k for k in pending if set(needs[k]) <= set(order))
        if not ready:
            raise ValidationError('pipeline_cycle')
        order.extend(ready)
        pending.difference_update(ready)
    return order


def validate_manifest(value):
    try:
        require_public_content(value)
        if not isinstance(value, dict) or set(value) != {'version', 'jobs'} or type(value['version']) is not int or value['version'] != 1:
            raise ValueError()
        jobs = value['jobs']
        if not isinstance(jobs, list) or not 1 <= len(jobs) <= MAX_JOBS:
            raise ValueError()
        result = {}
        for job in jobs:
            required = {'job_key', 'stage', 'command_id', 'needs'}
            if not isinstance(job, dict) or not required <= job.keys() or set(job) - required - {'timeout_s', 'max_attempts'}:
                raise ValueError()
            key, command, parents = job['job_key'], job['command_id'], job['needs']
            if not isinstance(key, str) or not KEY.fullmatch(key) or key in result or not isinstance(command, str) or command not in COMMANDS or COMMANDS[command] != job['stage']:
                raise ValueError()
            if not isinstance(parents, list) or len(parents) > MAX_JOBS or any(not isinstance(p, str) or not KEY.fullmatch(p) for p in parents):
                raise ValueError()
            timeout, attempts = job.get('timeout_s', 5), job.get('max_attempts', 1)
            if type(timeout) is not int or not 1 <= timeout <= MAX_TIMEOUT or type(attempts) is not int or not 1 <= attempts <= MAX_ATTEMPTS:
                raise ValueError()
            result[key] = {**job, 'needs': sorted(parents), 'timeout_s': timeout, 'max_attempts': attempts}
        order = topological({k: row['needs'] for k, row in result.items()})
        return {'version': 1, 'jobs': [result[k] for k in order]}
    except (ValueError, TypeError, KeyError, RecursionError):
        raise ValidationError('pipeline_manifest_invalid') from None


def validate_context(value):
    required = {'version', 'commit_sha', 'manifest_sha256', 'command_id', 'source_hashes', 'worker_sha256'}
    if value == {}:
        return
    if not isinstance(value, dict) or set(value) != required or type(value['version']) is not int or value['version'] != 1:
        raise ValidationError('job_context_invalid')
    if value['command_id'] not in COMMANDS or not isinstance(value['source_hashes'], dict) or set(value['source_hashes']) != {'app.py', 'test_app.py'}:
        raise ValidationError('job_context_invalid')
    for name in ('manifest_sha256', 'worker_sha256'):
        if not isinstance(value[name], str) or not re.fullmatch('[0-9a-f]{64}', value[name]):
            raise ValidationError('job_context_invalid')
    if not isinstance(value['commit_sha'], str) or not re.fullmatch('(?:[0-9a-f]{40}|[0-9a-f]{64})', value['commit_sha']):
        raise ValidationError('job_context_invalid')
    if any(not isinstance(v, str) or not re.fullmatch('[0-9a-f]{64}', v) for v in value['source_hashes'].values()):
        raise ValidationError('job_context_invalid')
    require_public_content(value)
