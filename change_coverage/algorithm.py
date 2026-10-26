import ast
from datetime import datetime, timezone
from fnmatch import fnmatch
from pathlib import Path
import re
import subprocess

from delivery_agents.operations import compute
from .reports import CoverageReport, normalize

DEFAULT_EXCLUDES = ('tests/*', 'test/*', '*/tests/*', '*/test/*', 'test_*.py', '*/test_*.py',
                    '*Test.java', '*Tests.java', '*_test.py', '*.generated.*', 'generated/*', '*/generated/*',
                    '*.json', '*.yml', '*.yaml', '*.toml', '*.ini', '*.xml', '*.lock')
SOURCE_SUFFIXES = {'.py', '.java', '.js', '.ts', '.jsx', '.tsx', '.c', '.h', '.cpp', '.cc', '.cs', '.go', '.rb', '.php', '.rs'}


def git(repo, *arguments, timeout=30):
    result = subprocess.run(['git', '-c', 'core.quotepath=false', *arguments], cwd=repo,
                            capture_output=True, timeout=timeout)
    if result.returncode:
        raise ValueError('Git read-only operation failed: ' + arguments[0])
    return result.stdout


def resolve_commit(repo, revision):
    if not isinstance(revision, str) or revision.startswith('-') or '\x00' in revision:
        raise ValueError('Invalid revision')
    return git(repo, 'rev-parse', '--verify', '--end-of-options', revision + '^{commit}').decode().strip()


def added_lines(diff):
    changed = []
    line_no = None
    for row in diff.splitlines():
        match = re.match(r'^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@', row)
        if match:
            line_no = int(match[1])
        elif line_no is not None and row.startswith('+'):
            changed.append(line_no)
            line_no += 1
        elif line_no is not None and row.startswith(' '):
            line_no += 1
    return changed


def read_changes(repo, base, head, excludes=DEFAULT_EXCLUDES):
    repo = Path(repo).resolve()
    base_sha, head_sha = resolve_commit(repo, base), resolve_commit(repo, head)
    paths = git(repo, 'diff', '--name-only', '-z', '--diff-filter=AMR', base_sha, head_sha).decode().split('\x00')
    changes, sources, ignored = {}, {}, []
    for file in sorted(set(paths) - {''}):
        if any(fnmatch(file, pattern) for pattern in excludes) or Path(file).suffix not in SOURCE_SUFFIXES:
            ignored.append(file)
            continue
        raw = git(repo, 'diff', '--no-ext-diff', '--no-textconv', '--unified=0', base_sha, head_sha, '--', file)
        if b'Binary files' in raw or b'GIT binary patch' in raw:
            ignored.append(file)
            continue
        lines = added_lines(raw.decode('utf-8', errors='replace'))
        if lines:
            changes[file] = lines
            sources[file] = git(repo, 'show', head_sha + ':' + file).decode('utf-8', errors='replace')
    test_paths = [p for p in git(repo, 'ls-tree', '-r', '--name-only', head_sha).decode().splitlines()
                  if any(fnmatch(p, pattern) for pattern in DEFAULT_EXCLUDES[:9]) and Path(p).suffix in SOURCE_SUFFIXES]
    return changes, sources, test_paths, {'repo': str(repo), 'base': base_sha, 'head': head_sha, 'ignored_files': ignored}


def contiguous(lines):
    blocks = []
    for line in sorted(set(lines)):
        if blocks and line == blocks[-1][-1] + 1:
            blocks[-1].append(line)
        else:
            blocks.append([line])
    return blocks


def context(file, source, lines, max_chars=3000):
    rows = source.splitlines()
    start, end = min(lines), max(lines)
    name = None
    method = 'line_context_only'
    if file.endswith('.py'):
        try:
            functions = [n for n in ast.walk(ast.parse(source)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                         and n.lineno <= start and n.end_lineno >= end]
            if functions:
                function = min(functions, key=lambda n: n.end_lineno - n.lineno)
                start, end, name = function.lineno, function.end_lineno, function.name
                method = 'python_ast'
        except SyntaxError:
            method = 'python_ast_failed_line_context'
    else:
        # Non-Python regex is a hint, not a verified method boundary.
        for index in range(min(start - 1, len(rows) - 1), -1, -1):
            match = re.search(r'\b([A-Za-z_]\w*)\s*\([^;]*\)\s*(?:throws\s+[^\{]+)?\{', rows[index])
            if match and match[1] not in ('if', 'while', 'for', 'switch', 'catch'):
                name = match[1]
                start = index + 1
                end = min(len(rows), max(end, start + 20))
                method = 'regex_method_hint_not_verified'
                break
    excerpt = '\n'.join(f'{i}: {rows[i-1]}' for i in range(start, min(end, len(rows)) + 1))
    truncated = len(excerpt) > max_chars
    if truncated:
        excerpt = excerpt[:max_chars] + '\n[EXCERPT_TRUNCATED]'
    return {'enclosing_function': name, 'context_method': method, 'code_excerpt': excerpt,
            'excerpt_truncated': truncated, 'context_start_line': start, 'context_end_line': min(end, len(rows))}


def calculate_coverage(changes, report, *, sources=None, test_paths=(), head='supplied', base='supplied', repo='supplied'):
    if not isinstance(report, CoverageReport):
        return {'status': 'needs_data', 'changed_coverage_pct': None, 'gaps': [], 'missing': ['coverage_report'], 'evidence_ids': []}
    if report.commit_sha and report.commit_sha != head:
        return {'status': 'needs_data', 'changed_coverage_pct': None, 'gaps': [], 'missing': ['coverage_revision_mismatch'], 'evidence_ids': []}
    executable, covered, unmeasured = {}, {}, []
    for file, lines in changes.items():
        yes, no = report.get_covered_lines(file), report.get_uncovered_lines(file)
        if yes is None:
            unmeasured.append(file)
            continue
        executable[file] = sorted(set(lines) & (yes | no))
        covered[file] = sorted(yes)
    legacy = compute('3.06', {'decision_at': datetime.now(timezone.utc).isoformat(),
                             'commit_id': head, 'coverage_commit_id': report.commit_sha or head,
                             'changed_lines': executable, 'covered_lines': covered})
    total = sum(len(lines) for lines in executable.values())
    missing_sources = []
    gaps = []
    for file, lines in sorted(legacy['data']['uncovered_changed_lines'].items()):
        for block in contiguous(lines):
            gap_id = f'GAP-{len(gaps) + 1:03d}'
            source = (sources or {}).get(file)
            if source is None:
                missing_sources.append(file)
            gaps.append({'gap_id': gap_id, 'file': file, 'lines': block, 'evidence_ids': [gap_id],
                         **context(file, source or '', block),
                         'existing_tests': sorted(p for p in test_paths if Path(file).stem.lower() in Path(p).stem.lower()),
                         'test_reference_method': 'filename substring heuristic, not verified imports'})
    uncovered = sum(len(lines) for lines in legacy['data']['uncovered_changed_lines'].values())
    missing = sorted(set(unmeasured + missing_sources))
    status = 'needs_data' if missing else legacy['decision']
    return {'repo': repo, 'base': base, 'head': head, 'status': status,
            'changed_coverage_pct': (100 * (total - uncovered) / total) if total and not unmeasured else None,
            'changed_executable_lines': total, 'uncovered_changed_lines_count': uncovered,
            'gaps': gaps, 'missing': missing, 'evidence_ids': [g['gap_id'] for g in gaps] + ['COV-001'],
            'coverage_revision_verified': report.commit_sha is not None,
            'limitations': ['Line coverage does not validate assertions.',
                            'Coverage revision unverified unless report metadata binds commit_sha.',
                            'Deletion-only changes and non-executable lines are outside changed-line coverage.']}
