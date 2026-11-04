"""Measured DAG for 4.09 on imported GitHub Actions runs.

Nodes are the measured job durations (JOB_TIMINGS); edges are the `needs:` keys read from the
observed workflow definition (WORKFLOW_DEFINITION). PyYAML is not available, so this is a strict
reader of the `jobs:` section only: anything it cannot read with certainty is refused, never guessed.
"""
import re

KEY = re.compile(r'^([A-Za-z_][A-Za-z0-9_-]*)\s*:\s*(.*)$')
ALIAS = re.compile(r'(?:^|\s)[&*][A-Za-z0-9_]|<<\s*:')

MESSAGES = {
    'workflow_unparsed': 'section jobs illisible avec certitude',
    'anchors_unsupported': 'ancres ou alias YAML non pris en charge',
    'matrix_unsupported': 'job en matrice : correspondance job ↔ exécution non garantie',
    'reusable_workflow_unsupported': 'workflow réutilisable (uses) non pris en charge',
    'name_expression_unsupported': 'nom de job calculé (${{ }}) non pris en charge',
    'needs_unknown_job': 'needs référence un job absent du workflow',
    'mapping_ambiguous': 'correspondance nom de job GitHub ↔ workflow ambiguë',
    'mapping_incomplete': 'un job du workflow est absent du run importé',
    'duration_missing': 'durée mesurée absente pour un job',
}


class WorkflowGraphError(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code

    @property
    def message(self):
        return MESSAGES.get(self.code, self.code)


def _strip_comment(line):
    if line.lstrip().startswith('#'):
        return ''
    if '#' in line and '"' not in line and "'" not in line:
        line = re.sub(r'\s+#.*$', '', line)
    return line.rstrip()


def _indent(line):
    return len(line) - len(line.lstrip(' '))


def _scalar(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in '"\'':
        return value[1:-1]
    if not value or value[0] in '|>{[&*!' or value.startswith('${{'):
        raise WorkflowGraphError('workflow_unparsed')
    return value


def _inline_list(value):
    value = value.strip()
    if not (value.startswith('[') and value.endswith(']')):
        raise WorkflowGraphError('workflow_unparsed')
    inner = value[1:-1].strip()
    return [_scalar(item) for item in inner.split(',')] if inner else []


def parse_jobs(text):
    """Return {job_key: {'name': str|None, 'needs': [job_key, ...]}} or raise WorkflowGraphError."""
    if not isinstance(text, str) or '\t' in text:
        raise WorkflowGraphError('workflow_unparsed')
    lines = [_strip_comment(raw) for raw in text.splitlines()]
    try:
        start = next(i for i, line in enumerate(lines) if line == 'jobs:')
    except StopIteration:
        raise WorkflowGraphError('workflow_unparsed') from None
    body = []
    for line in lines[start + 1:]:
        if line and _indent(line) == 0:
            break
        body.append(line)
    content = [line for line in body if line.strip()]
    if not content:
        raise WorkflowGraphError('workflow_unparsed')
    if any(ALIAS.search(line) for line in content):
        raise WorkflowGraphError('anchors_unsupported')
    job_indent = _indent(content[0])
    jobs, current, attr_indent, pending_list = {}, None, None, None
    for line in content:
        indent, stripped = _indent(line), line.strip()
        if indent < job_indent:
            raise WorkflowGraphError('workflow_unparsed')
        if indent == job_indent:
            match = KEY.match(stripped)
            if not match or match.group(2):
                raise WorkflowGraphError('workflow_unparsed')
            current = match.group(1)
            if current in jobs:
                raise WorkflowGraphError('workflow_unparsed')
            jobs[current] = {'name': None, 'needs': []}
            attr_indent, pending_list = None, None
            continue
        if current is None:
            raise WorkflowGraphError('workflow_unparsed')
        if attr_indent is None:
            attr_indent = indent
        if indent == attr_indent and pending_list is not None and stripped.startswith('- '):
            jobs[pending_list]['needs'].append(_scalar(stripped[2:]))   # "needs:" list at the same indent
            continue
        if indent == attr_indent:
            pending_list = None
            match = KEY.match(stripped)
            if not match:
                raise WorkflowGraphError('workflow_unparsed')
            key, value = match.groups()
            if key == 'name':
                if '${{' in value:
                    raise WorkflowGraphError('name_expression_unsupported')
                jobs[current]['name'] = _scalar(value)
            elif key == 'needs':
                if not value:
                    pending_list = current
                elif value.strip().startswith('['):
                    jobs[current]['needs'] = _inline_list(value)
                else:
                    jobs[current]['needs'] = [_scalar(value)]
            elif key == 'strategy':
                raise WorkflowGraphError('matrix_unsupported')
            elif key == 'uses':
                raise WorkflowGraphError('reusable_workflow_unsupported')
        elif pending_list is not None:
            if not stripped.startswith('- '):
                raise WorkflowGraphError('workflow_unparsed')
            jobs[pending_list]['needs'].append(_scalar(stripped[2:]))
        elif indent < attr_indent:
            raise WorkflowGraphError('workflow_unparsed')
    for job in jobs.values():
        if any(need not in jobs for need in job['needs']) or len(set(job['needs'])) != len(job['needs']):
            raise WorkflowGraphError('needs_unknown_job')
    return jobs


def observed_graph(workflow_yaml, duration_statistics, imported_jobs):
    """Build {'nodes': {job_key: minutes}, 'edges': [...]} from measured facts only.

    imported_jobs: the import receipt's job list ({'job_key', 'name'}), i.e. the GitHub API names.
    The GitHub job name must equal exactly one workflow job (its `name:` or, without it, its key).
    """
    jobs = parse_jobs(workflow_yaml)
    display = {}
    for key, job in jobs.items():
        label = job['name'] or key
        if label in display:
            raise WorkflowGraphError('mapping_ambiguous')
        display[label] = key
    to_job_key, seen = {}, set()
    for item in imported_jobs or []:
        name, job_key = item.get('name'), item.get('job_key')
        workflow_key = display.get(name)
        if workflow_key is None or workflow_key in seen:
            raise WorkflowGraphError('mapping_ambiguous')
        seen.add(workflow_key)
        to_job_key[workflow_key] = job_key
    if not to_job_key or set(to_job_key) != set(jobs):
        raise WorkflowGraphError('mapping_incomplete')
    stats = duration_statistics or {}
    nodes = {}
    for workflow_key, job_key in sorted(to_job_key.items(), key=lambda kv: kv[1]):
        value = (stats.get(job_key) or {}).get('duration_s')
        if not isinstance(value, (int, float)) or value < 0:
            raise WorkflowGraphError('duration_missing')
        nodes[job_key] = round(value / 60, 6)
    edges = [{'from': to_job_key[need], 'to': to_job_key[key], 'kind': 'hard'}
             for key, job in sorted(jobs.items()) for need in job['needs']]
    return {'nodes': nodes, 'edges': edges}
