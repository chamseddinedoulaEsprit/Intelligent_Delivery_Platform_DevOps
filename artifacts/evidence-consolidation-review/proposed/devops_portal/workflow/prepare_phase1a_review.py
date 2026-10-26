"""Prepare review artifacts only; never edits settings or migrates the portal DB."""
import difflib
import hashlib
import json
from pathlib import Path
import runpy
import sqlite3
import subprocess
import sys


def main():
    root = Path(__file__).resolve().parents[2]
    portal = root / 'devops_portal'
    folder = root / 'artifacts/workflow-phase1a-20261015'
    folder.mkdir(exist_ok=True)
    settings = portal / 'portal/settings.py'
    before = settings.read_bytes()
    text = before.decode('utf-8')
    old = "INSTALLED_APPS = ['django.contrib.auth', 'django.contrib.contenttypes', 'django.contrib.sessions', 'django.contrib.staticfiles', 'console']"
    new = old[:-1] + ", 'workflow.apps.WorkflowConfig']"
    if text.count(old) != 1 or 'WORKFLOW_ALLOWED_REPOSITORY_ROOTS' in text:
        raise RuntimeError('Settings changed; inspect before preparing a new diff.')
    newline = '\r\n' if b'\r\n' in before else '\n'
    after = text.replace(old, new).rstrip('\r\n') + newline + 'WORKFLOW_ALLOWED_REPOSITORY_ROOTS = (RUNTIME / \'simulations\',)' + newline
    patch = ''.join(difflib.unified_diff(text.replace('\r\n', '\n').splitlines(True),
                                      after.replace('\r\n', '\n').splitlines(True),
                                      fromfile='a/devops_portal/portal/settings.py', tofile='b/devops_portal/portal/settings.py'))
    (folder / 'integration-proposee.diff').write_text(patch, encoding='utf-8', newline='\n')
    (folder / 'settings-preview.txt').write_bytes(after.encode('utf-8'))
    receipt = {'target': 'devops_portal/portal/settings.py', 'before_sha256': hashlib.sha256(before).hexdigest(),
               'proposed_sha256': hashlib.sha256(after.encode('utf-8')).hexdigest(), 'applied': False}
    (folder / 'settings-hashes.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    commands = {
        'migration-drift.txt': ['makemigrations', 'workflow', '--check', '--dry-run'],
        'migration-preview.sql': ['sqlmigrate', 'workflow', '0001'],
    }
    for name, args in commands.items():
        result = subprocess.run([sys.executable, '-B', str(portal / 'manage.py'), *args, '--settings=workflow.test_settings'],
                                cwd=root, text=True, encoding='utf-8', capture_output=True, timeout=30, shell=False)
        (folder / name).write_text(result.stdout + result.stderr, encoding='utf-8')
        if result.returncode:
            raise RuntimeError('Migration verification failed; inspect saved output.')
    with sqlite3.connect((portal / 'runtime/portal.sqlite3').as_uri() + '?mode=ro', uri=True) as connection:
        tables = connection.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name LIKE 'workflow_%'").fetchone()[0]
        migrations = connection.execute("SELECT COUNT(*) FROM django_migrations WHERE app='workflow'").fetchone()[0]
    fixture = runpy.run_path(str(portal / 'workflow/tests/fixtures.py'))
    observed = {'git_version': subprocess.check_output(['git', '--version'], text=True).strip(),
                'expected_fixture_shas': fixture['expected_fixture_shas'](),
                'application_workflow_tables': tables, 'application_workflow_migrations': migrations,
                'settings_diff_applied': False, 'authentication_modified': False,
                'existing_analyzers_modified': False, 'repository_code_executed': False}
    (folder / 'verification.json').write_text(json.dumps(observed, indent=2), encoding='utf-8')
    files = [p for p in (portal / 'workflow').rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    files += [p for p in folder.iterdir() if p.is_file() and p.name != 'manifest.json']
    manifest = {str(p.relative_to(root)).replace('\\', '/'): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}
    (folder / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps(observed, indent=2))
    print(patch)


if __name__ == '__main__':
    main()
