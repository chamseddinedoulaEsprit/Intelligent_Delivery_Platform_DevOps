"""Deterministic candidate hypotheses for 2.02, derived only from stored evidence.

Rule: a function changed by the commit's Git diff AND called (or on the stack) in the failing test's
traceback becomes ONE candidate observation, carrying the `service` / `hypothesis_type` fields the 2.02
engine uses for its candidates. It cites the source observations and the GIT_DIFF artifact and states that
it is unconfirmed. Python tracebacks and unified diffs only; anything else yields no hypothesis.
"""
import re

FRAME = re.compile(r'File "([^"]+)", line \d+, in ([A-Za-z_][A-Za-z0-9_]*)')
CALL = re.compile(r'\b([A-Za-z_][A-Za-z0-9_]*)\s*\(')
DIFF_FILE = re.compile(r'^\+\+\+ b/(.+)$')
HUNK_DEF = re.compile(r'^@@[^@]*@@\s*(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)')
DEF_LINE = re.compile(r'^\s*(?:async\s+)?def\s+([A-Za-z_][A-Za-z0-9_]*)')
IGNORED = {'self', 'print', 'len', 'str', 'int', 'float', 'list', 'dict', 'set', 'tuple', 'range', 'isinstance',
           'type', 'super', 'sorted', 'open', 'repr', 'getattr', 'setattr', 'Exception', 'ValueError'}
HYPOTHESIS_TYPE = 'fonction_modifiee_appelee_par_le_test_en_echec'


def changed_functions(diff):
    """{function name: sorted files} for functions whose body or signature the diff touches.

    The enclosing function of a changed line is the last `def` seen before it in the hunk (context,
    added or removed line), or the function named in the hunk header.
    """
    found, current_file, enclosing = {}, None, None
    for line in (diff or '').splitlines():
        line = line.rstrip('\r')
        match = DIFF_FILE.match(line)
        if match:
            current_file, enclosing = match.group(1), None
            continue
        if line.startswith(('---', 'diff --git', 'index ')):
            continue
        hunk = HUNK_DEF.match(line)
        if line.startswith('@@'):
            enclosing = hunk.group(1) if hunk else None
            continue
        definition = DEF_LINE.match(line[1:]) if line[:1] in ' +-' else None
        if definition:
            enclosing = definition.group(1)
        if line[:1] in '+-' and current_file and enclosing:
            found.setdefault(enclosing, set()).add(current_file)
    return {name: sorted(files) for name, files in found.items()}


def failing_calls(observations):
    """Functions called or on the stack in failing test tracebacks, with the tests and observation IDs."""
    calls, tests = {}, set()
    for row in observations or []:
        text = row.get('statement') if isinstance(row, dict) else None
        if not isinstance(text, str) or 'Traceback' not in text and 'FAIL' not in text:
            continue
        lines = text.splitlines()
        for index, line in enumerate(lines):
            frame = FRAME.search(line)
            if not frame:
                continue
            path, function = frame.groups()
            if function.startswith('test') or path.split('/')[-1].startswith('test'):
                tests.add(function)
                code = lines[index + 1] if index + 1 < len(lines) else ''
                names = [n for n in CALL.findall(code) if n not in IGNORED and not n.startswith('assert')]
            else:
                names = [function]   # application frame below the test: the function itself is on the stack
            for name in names:
                calls.setdefault(name, set()).add(row.get('id'))
    return {name: sorted(i for i in ids if i) for name, ids in calls.items()}, sorted(tests)


def derive(observations, diff_artifact, decision_at):
    """Return candidate observation rows (possibly empty). Never states a confirmed cause."""
    payload = getattr(diff_artifact, 'payload', None) or {}
    changed = changed_functions(payload.get('diff'))
    calls, tests = failing_calls(observations)
    rows = []
    for name in sorted(set(changed) & set(calls)):
        files = ', '.join(changed[name])
        test_label = ', '.join(tests) or 'le test en échec'
        rows.append({
            'id': 'derived-change-' + name,
            'statement': (f'Hypothèse non confirmée : ce commit modifie la fonction {name} ({files}) et '
                          f'{test_label} l’appelle dans la trace d’échec. La modification pourrait expliquer '
                          f'l’échec ; à confirmer en relançant ce test sur le commit parent. '
                          f'Sources : diff Git du commit et observations {", ".join(calls[name])}.'),
            'service': f'{changed[name][0]}:{name}',
            'hypothesis_type': HYPOTHESIS_TYPE,
            'artifact_id': str(getattr(diff_artifact, 'pk', '')),
            'observed_at': decision_at, 'available_at': decision_at,
        })
    rows.extend(dependency_rows(observations, payload.get('diff'), diff_artifact, decision_at))
    return rows


# ---------- dependency installation failures (pip) ----------

DEPENDENCY_ERRORS = (
    re.compile(r'No matching distribution found for ([A-Za-z0-9][A-Za-z0-9._-]*)\s*((?:==|>=|<=|~=|!=|>|<)\s*[^\s;,)]+)?'),
    re.compile(r'Could not find a version that satisfies the requirement '
               r'([A-Za-z0-9][A-Za-z0-9._-]*)\s*((?:==|>=|<=|~=|!=|>|<)\s*[^\s;,)]+)?'),
    re.compile(r"ModuleNotFoundError: No module named '([A-Za-z0-9_]+)"),
)
MANIFEST = re.compile(r'(?:^|/)(?:requirements[^/]*\.txt|pyproject\.toml|setup\.py|setup\.cfg|Pipfile)$')
REQUIREMENT = re.compile(r'^\s*([A-Za-z0-9][A-Za-z0-9._-]*)')
DEPENDENCY_CHANGED = 'dependance_modifiee_non_installable'
DEPENDENCY_UNCHANGED = 'dependance_non_installable'


def _package(name):
    return name.lower().replace('_', '-')


def failing_dependencies(observations):
    """{package: {'spec': '==1.0' or '', 'ids': [...]}} from explicit installation errors only."""
    found = {}
    for row in observations or []:
        text = row.get('statement') if isinstance(row, dict) else None
        if not isinstance(text, str):
            continue
        for pattern in DEPENDENCY_ERRORS:
            for match in pattern.finditer(text):
                item = found.setdefault(_package(match.group(1)), {'spec': '', 'ids': set()})
                if pattern.groups > 1 and match.group(2):
                    item['spec'] = match.group(2).replace(' ', '')
                if row.get('id'):
                    item['ids'].add(row['id'])
    return {name: {'spec': v['spec'], 'ids': sorted(v['ids'])} for name, v in found.items()}


def changed_dependencies(diff):
    """{package: {'file': path, 'line': '+requests==99.0.0'}} for lines added in dependency manifests."""
    found, current = {}, None
    for line in (diff or '').splitlines():
        line = line.rstrip('\r')
        match = DIFF_FILE.match(line)
        if match:
            current = match.group(1) if MANIFEST.search(match.group(1)) else None
            continue
        if current and line.startswith('+') and not line.startswith('+++'):
            requirement = REQUIREMENT.match(line[1:])
            if requirement and not line[1:].lstrip().startswith('#'):
                found[_package(requirement.group(1))] = {'file': current, 'line': line[1:].strip()}
    return found


def dependency_rows(observations, diff, diff_artifact, decision_at):
    failing, changed, rows = failing_dependencies(observations), changed_dependencies(diff), []
    for package, item in sorted(failing.items()):
        sources = ', '.join(item['ids']) or 'journal du job'
        error = f'{package}{item["spec"]}'
        if package in changed:
            where = changed[package]
            statement = (f'Hypothèse non confirmée : ce commit modifie la dépendance {package} dans '
                         f'{where["file"]} (« {where["line"]} ») et son installation échoue (« {error} » '
                         f'introuvable). La version demandée pourrait ne pas exister ou ne pas être publiée ; '
                         f'à vérifier sur l’index des paquets puis avec une version publiée. '
                         f'Sources : diff Git du commit et observations {sources}.')
            rows.append({'id': 'derived-dependency-' + package, 'statement': statement,
                         'service': f'{where["file"]}:{package}', 'hypothesis_type': DEPENDENCY_CHANGED,
                         'artifact_id': str(getattr(diff_artifact, 'pk', '')),
                         'observed_at': decision_at, 'available_at': decision_at})
        else:
            statement = (f'Hypothèse non confirmée : l’installation de la dépendance {package} échoue '
                         f'(« {error} »), mais ce commit ne la modifie pas. Vérifier la disponibilité de '
                         f'l’index des paquets, le réseau du runner ou une contrainte transitive. '
                         f'Sources : observations {sources}.')
            rows.append({'id': 'derived-dependency-' + package, 'statement': statement,
                         'service': f'dependance:{package}', 'hypothesis_type': DEPENDENCY_UNCHANGED,
                         'observed_at': decision_at, 'available_at': decision_at})
    return rows
