"""Run ONLY after approval of the integration diff and both migrations."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply-approved', action='store_true')
    args = parser.parse_args()
    if not args.apply_approved:
        raise SystemExit('No change made. Explicit approval is required before --apply-approved.')
    info = json.loads((OUT/'integration-manifest.json').read_text(encoding='utf-8'))
    for name, entry in info['files'].items():
        path = ROOT/name
        expected = entry['before'] if entry['before'] is not None else entry['after']
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit('Review snapshot changed: ' + name)
        if entry['before'] is not None:
            candidate = OUT/'proposed'/name
            if hashlib.sha256(candidate.read_bytes()).hexdigest() != entry['after']:
                raise SystemExit('Proposed file changed: ' + name)
    db = ROOT/'devops_portal/runtime/portal.sqlite3'
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    backup = db.parent/'backups'/('before-delivery-' + stamp + '.sqlite3')
    backup.parent.mkdir(exist_ok=True)
    with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as source, sqlite3.connect(backup) as target:
        source.backup(target)
        if target.execute('PRAGMA integrity_check').fetchone() != ('ok',):
            raise SystemExit('Backup integrity failed; no source file changed.')
        applied = set(target.execute('SELECT app,name FROM django_migrations'))
    if ('workflow', '0001_initial') not in applied or ('console', '0001_initial') not in applied:
        raise SystemExit('Prerequisite migrations missing; no source file changed.')
    originals = OUT/'application-originals'
    for name in info['existing_files']:
        dest = originals/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes((ROOT/name).read_bytes())
        (ROOT/name).write_bytes((OUT/'proposed'/name).read_bytes())
    # Refuse an unexpected dependency plan instead of applying unrelated migrations.
    sys.path[:0] = [str(ROOT/'devops_portal'), str(ROOT)]
    os.environ['DJANGO_SETTINGS_MODULE'] = 'portal.settings'
    import django
    django.setup()
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor
    plan = MigrationExecutor(connection).migration_plan([('delivery', '0001_evidence_workflow')])
    allowed = {('workflow', '0002_pipeline_runs'), ('delivery', '0001_evidence_workflow')}
    if any(backward or (migration.app_label, migration.name) not in allowed for migration, backward in plan):
        for name in info['existing_files']:
            (ROOT/name).write_bytes((originals/name).read_bytes())
        raise SystemExit('Unexpected migration plan; source integration restored, DB unchanged.')
    receipt = {'backup': str(backup.relative_to(ROOT)), 'backup_integrity': 'ok',
               'backup_sha256': hashlib.sha256(backup.read_bytes()).hexdigest(), 'checks': []}
    commands = [
        ('migration-workflow.log', ['migrate', 'workflow', '0002', '--noinput']),
        ('migration-delivery.log', ['migrate', 'delivery', '0001', '--noinput']),
        ('tests-applied.log', ['test', 'workflow', 'console', 'delivery', '--settings=delivery.review_settings', '-v', '2']),
        ('drift-applied.log', ['makemigrations', '--check', '--dry-run']),
    ]
    for filename, command in commands:
        with (OUT/filename).open('wb') as log:
            result = subprocess.run([sys.executable, '-B', str(ROOT/'devops_portal/manage.py'), *command], cwd=ROOT,
                env={**os.environ, 'PYTHONIOENCODING': 'utf-8', 'PYTHONDONTWRITEBYTECODE': '1'},
                stdout=log, stderr=subprocess.STDOUT, timeout=1800, shell=False)
        receipt['checks'].append({'log': filename, 'exit_code': result.returncode})
        (OUT/'application-receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
        if result.returncode:
            raise SystemExit('Stopped; consult ' + filename + '. No automatic rollback of application data.')
    receipt['activated'] = True
    (OUT/'application-receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print('Applied reviewed workspace; backup verified; tests logged. No service restarted.')


if __name__ == '__main__':
    main()
