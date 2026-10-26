"""Run real applied project tests, extra import check and migration drift check.

No copy/overlay is used, no package is installed and no migration is applied.
Unit-test databases and Git fixtures are temporary. Source/DB hashes are checked
against the application receipt before and after. Never prints credentials.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_scope(receipt):
    expected = {**receipt['protected_hashes'], **receipt['files']}
    mismatches = [name for name, digest in expected.items()
                  if not (ROOT / name).is_file() or sha(ROOT / name) != digest]
    actual_migrations = sorted(p.relative_to(ROOT).as_posix()
        for app in ('console', 'workflow')
        for p in (ROOT / 'devops_portal' / app / 'migrations').glob('*.py'))
    reviewed_migrations = sorted(p for p in expected if '/migrations/' in p)
    return {'file_mismatches': mismatches,
            'migrations_unchanged': actual_migrations == reviewed_migrations,
            'files_checked': len(expected)}


def main():
    receipt = json.loads((OUT / 'application-receipt.json').read_text(encoding='utf-8'))
    before = check_scope(receipt)
    if before['file_mismatches'] or not before['migrations_unchanged']:
        print(json.dumps({'scope_before': before, 'stopped': True}, indent=2))
        return 2
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONIOENCODING='utf-8',
               PYTHONPATH=os.pathsep.join([str(OUT), str(ROOT)]))
    common = [sys.executable, '-B', str(ROOT / 'devops_portal/manage.py')]
    steps = [
        ('project-tests', [*common, 'test', 'workflow', 'console', '--settings=workflow.test_settings', '-v', '2']),
        ('import25-test', [*common, 'test',
            'test_applied_import25.AppliedImport25Tests.test_exact_25_commit_import_and_over_100_rejected',
            '--settings=workflow.test_settings', '-v', '2']),
        ('migration-drift', [*common, 'makemigrations', '--check', '--dry-run']),
    ]
    records = []
    for label, command in steps:
        started = time.monotonic()
        result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True,
            text=True, encoding='utf-8', errors='replace', timeout=300, shell=False)
        output = result.stdout + result.stderr
        (OUT / ('applied-' + label + '.log')).write_text(output, encoding='utf-8')
        record = {'step': label, 'returncode': result.returncode,
                  'wall_seconds': round(time.monotonic() - started, 3), 'command': command}
        match = re.search(r'Ran (\d+) tests? in ([\d.]+)s', output)
        if match:
            record.update(tests_run=int(match[1]), test_seconds=float(match[2]))
        if label == 'migration-drift':
            record['no_changes_detected'] = 'No changes detected' in output
        records.append(record)
        print(json.dumps(record), flush=True)
        if result.returncode:
            print(output[-16000:], flush=True)
            break
    after = check_scope(receipt)
    report = {'applied': True, 'copy_or_overlay_used': False, 'steps': records,
              'scope_before': before, 'scope_after': after,
              'migration_applied': False, 'phase_1D_started': False,
              'application_database': 'untouched; tests use SQLite in memory',
              'new_git_fixtures': 'temporary deterministic fixtures; repository code never executed',
              'success': len(records) == 3 and all(r['returncode'] == 0 for r in records)
                and not after['file_mismatches'] and after['migrations_unchanged']}
    (OUT / 'application-verification.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({k: v for k, v in report.items() if k != 'steps'}, indent=2), flush=True)
    return 0 if report['success'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
