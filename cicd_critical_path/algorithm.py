from copy import deepcopy
from itertools import product
import math
import re
from statistics import median, pstdev

from delivery_agents.operations import critical, graph


class InvalidWorkflow(ValueError):
    pass


class MissingData(ValueError):
    pass


def parse_workflow(text):
    import yaml
    class UniqueLoader(yaml.SafeLoader):
        pass
    def mapping(loader, node, deep=False):
        result = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if key in result:
                raise InvalidWorkflow('Duplicate YAML key')
            result[key] = loader.construct_object(value_node, deep=deep)
        return result
    UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, mapping)
    try:
        raw = yaml.load(text, Loader=UniqueLoader)
    except yaml.YAMLError as exc:
        raise InvalidWorkflow('Invalid YAML') from exc
    if not isinstance(raw, dict) or not isinstance(raw.get('jobs'), dict) or not raw['jobs']:
        raise InvalidWorkflow('Nonempty jobs mapping required')
    jobs = {}
    for job_id, body in raw['jobs'].items():
        if not isinstance(job_id, str) or not isinstance(body, dict):
            raise InvalidWorkflow('Invalid job')
        needs = body.get('needs', [])
        needs = [needs] if isinstance(needs, str) else needs
        if not isinstance(needs, list) or any(not isinstance(n, str) for n in needs):
            raise InvalidWorkflow('needs must be a string or string array')
        if any('${{' in n for n in needs):
            raise MissingData('Dynamic needs are unsupported')
        if 'uses' in body:
            raise MissingData('Reusable workflow job requires explicit expanded timings')
        matrix = body.get('strategy', {}).get('matrix') if isinstance(body.get('strategy', {}), dict) else None
        if matrix is not None and not isinstance(matrix, dict):
            raise MissingData('Dynamic matrix is unsupported')
        jobs[job_id] = {'needs': sorted(set(needs)), 'name': body.get('name', job_id), 'matrix': matrix}
    _input(jobs, {j: 0 for j in jobs})  # Existing graph routine checks references/cycles.
    try:
        graph(_input(jobs, {j: 0 for j in jobs}))
    except ValueError as exc:
        raise InvalidWorkflow(str(exc)) from exc
    return jobs


def _input(jobs, durations):
    for job_id, job in jobs.items():
        for parent in job['needs']:
            if parent not in jobs:
                raise InvalidWorkflow('Unknown dependency: ' + parent)
        value = durations.get(job_id)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
            raise MissingData('Missing/invalid duration: ' + job_id)
    return {'pipeline_graph': {'nodes': {j: {'duration_min': durations[j] / 60} for j in sorted(jobs)},
                              'edges': [(p, j) for j in sorted(jobs) for p in jobs[j]['needs']]}}


def analyze_dag(jobs, durations):
    payload = _input(jobs, durations)
    try:
        _, _, _, _, parents, order = graph(payload)
        computed = critical(payload)
    except ValueError as exc:
        raise InvalidWorkflow(str(exc)) from exc
    # Existing critical() does not expose per-job earliest times. Obtain each
    # ancestor-subgraph total through the same routine, rather than reimplementing
    # its longest-path recurrence. Bounded to 200 nodes by existing graph().
    ancestors = {}
    timings = {}
    for job_id in order:
        ancestors[job_id] = {job_id}.union(*(ancestors[p] for p in parents[job_id]))
        subset = {j: jobs[j] for j in ancestors[job_id]}
        end_s = critical(_input(subset, durations))['duration_min'] * 60
        timings[job_id] = {'start_s': end_s - durations[job_id], 'finish_s': end_s,
                           'duration_s': durations[job_id], 'slack_s': computed['slack_min'][job_id] * 60}
    total = computed['duration_min'] * 60
    return {'critical_path': computed['path'], 'total_s': total, 'jobs': timings,
            'shares': {j: durations[j] * 100 / total if total else 0 for j in computed['path']},
            'slack': {j: computed['slack_min'][j] * 60 for j in jobs}}


def scenarios(jobs, durations, reduction_pct=20):
    if isinstance(reduction_pct, bool) or not 0 < reduction_pct < 100:
        raise ValueError('reduction_pct must be in (0,100)')
    baseline = analyze_dag(jobs, durations)
    actions = []
    def add(job_id, kind, altered_jobs, altered_durations, **extra):
        calculated = analyze_dag(altered_jobs, altered_durations)
        action_id = f'ACT-{len(actions) + 1:03d}'
        actions.append({'action_id': action_id, 'job_id': job_id, 'kind': kind,
                        'gain_s': max(0, baseline['total_s'] - calculated['total_s']),
                        'new_total_s': calculated['total_s'], 'evidence_ids': ['DAG-001', 'JOB-' + job_id],
                        'requires_verification': True, **extra})
    for job_id in baseline['critical_path']:
        faster = {**durations, job_id: durations[job_id] * (1 - reduction_pct / 100)}
        add(job_id, 'reduce_duration', jobs, faster, reduction_pct=reduction_pct)
        # Hypothesis only: equal-work partitions with zero overhead, both required
        # by downstream jobs. This is not an automatically applicable YAML patch.
        split = deepcopy(jobs)
        duration_split = dict(durations)
        left, right = job_id + '__part_a', job_id + '__part_b'
        if left not in jobs and right not in jobs and len(jobs) < 200:
            original = split.pop(job_id)
            split[left] = deepcopy(original)
            split[right] = deepcopy(original)
            for body in split.values():
                if job_id in body['needs']:
                    body['needs'] = sorted((set(body['needs']) - {job_id}) | {left, right})
            duration_split[left] = duration_split[right] = duration_split.pop(job_id) / 2
            add(job_id, 'parallel_split', split, duration_split, assumption='equal work, zero overhead, independent partitions')
        for parent in jobs[job_id]['needs']:
            removed = deepcopy(jobs)
            removed[job_id]['needs'].remove(parent)
            add(job_id, 'remove_dependency', removed, durations, dependency=parent,
                assumption='dependency necessity must be verified; never execute automatically')
    return actions


def matrix_rows(matrix):
    if matrix is None:
        return [{}]
    axes = {k: v for k, v in matrix.items() if k not in ('include', 'exclude')}
    if any(not isinstance(v, list) or not v for v in axes.values()):
        raise MissingData('Dynamic/empty matrix axis')
    count = math.prod(len(v) for v in axes.values())
    if count > 200:
        raise MissingData('Matrix exceeds 200 instances')
    original = [dict(zip(axes, values)) for values in product(*axes.values())] if axes else []
    rows = [dict(row) for row in original]
    for include in matrix.get('include', []):
        if not isinstance(include, dict):
            raise MissingData('Invalid matrix include')
        matched = False
        for before, row in zip(original, rows):
            if all(k not in before or before[k] == v for k, v in include.items()):
                row.update(include)
                matched = True
        if not matched:
            rows.append(dict(include))
    rows = [r for r in rows if not any(all(r.get(k) == v for k, v in excluded.items())
                                      for excluded in matrix.get('exclude', []))]
    if not rows:
        raise MissingData('Matrix has no instances')
    return rows


def instance_names(job_id, job):
    rows = matrix_rows(job['matrix'])
    names = []
    for row in rows:
        name = job['name']
        if not isinstance(name, str):
            raise MissingData('Unsupported job name')
        name = re.sub(r'\$\{\{\s*matrix\.([\w-]+)\s*\}\}',
                      lambda match: str(row[match[1]]) if match[1] in row else match[0], name)
        if '${{' in name:
            raise MissingData('Unsupported dynamic job name')
        if job['matrix'] is not None and job['name'] == job_id:
            name += ' (' + ', '.join(str(v) for v in row.values()) + ')'
        names.append(name)
    return names


def duration_statistics(samples):
    return {'duration_s': median(samples), 'min_s': min(samples), 'max_s': max(samples),
            'stddev_s': pstdev(samples), 'samples': len(samples), 'low_confidence': len(samples) < 3}
