"""Apply only the user-approved, hash-verified proposal, then test live source.

No migration, installation, model evaluation or production data mutation.
SQLite backup contains sessions: keep local; never print its contents.
"""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

manifest = json.loads((OUT / 'manifest-sha256.json').read_text(encoding='utf-8'))
for name, digest in manifest.items():
    if sha(OUT / name) != digest:
        raise SystemExit('Review artifact changed: ' + name)
review = json.loads((OUT / 'verification.json').read_text(encoding='utf-8'))
before = json.loads((OUT / 'before.json').read_text(encoding='utf-8'))
if any(c['exit_code'] for c in review['checks']):
    raise SystemExit('Review failed')
for name, digest in before.items():
    if sha(ROOT / name) != digest:
        raise SystemExit('Active source changed: ' + name)
for row in review['files']:
    relative = Path(row['path'])
    if relative.is_absolute() or '..' in relative.parts or relative.parts[0] != 'devops_portal':
        raise SystemExit('Invalid proposal path')
    target = ROOT / relative
    if (sha(target) if target.exists() else None) != row['before']:
        raise SystemExit('Target differs from approved version: ' + row['path'])
    if sha(OUT / 'proposed' / relative) != row['after']:
        raise SystemExit('Proposed content changed: ' + row['path'])
receipt_path = OUT / 'application-receipt.json'
if receipt_path.exists():
    raise SystemExit('Application receipt already exists; inspect before continuing')

stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
backup_dir = ROOT / 'devops_portal/runtime/backups'
backup_dir.mkdir(exist_ok=True)
database = ROOT / 'devops_portal/runtime/portal.sqlite3'
backup = backup_dir / ('before-local-readiness-' + stamp + '.sqlite3')
with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True) as src, sqlite3.connect(backup) as dst:
    src.backup(dst)
    integrity = dst.execute('PRAGMA integrity_check').fetchone()[0]
if integrity != 'ok':
    raise SystemExit('SQLite backup integrity failure')
for row in review['files']:
    target = ROOT / row['path']
    if target.exists():
        saved = OUT / 'rollback' / row['path']
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(target, saved)
for row in review['files']:
    target = ROOT / row['path']
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(OUT / 'proposed' / row['path'], target)
    if sha(target) != row['after']:
        raise SystemExit('Applied content hash mismatch: ' + row['path'])
receipt = {'applied': True, 'applied_at_utc': stamp, 'files': review['files'],
    'sqlite_backup': str(backup.relative_to(ROOT)), 'backup_integrity': integrity,
    'backup_sha256': sha(backup), 'migration_applied': False, 'checks': []}
receipt_path.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
print('Approved source applied. SQLite backup integrity: ok. No migrations applied.', flush=True)

commands = [
    ('tests-applied.log', ['test', 'workflow', 'console', 'delivery', '--settings=delivery.review_settings', '-v', '2']),
    ('migration-check-applied.log', ['makemigrations', '--check', '--dry-run', '--settings=delivery.review_settings']),
    ('django-check-applied.log', ['check']),
    ('migration-state-applied.log', ['migrate', '--check']),
]
env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONIOENCODING': 'utf-8'}
for filename, args in commands:
    with (OUT / filename).open('wb') as log:
        result = subprocess.run([sys.executable, '-B', str(ROOT / 'devops_portal/manage.py'), *args],
            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=1800, shell=False)
    receipt['checks'].append({'log': filename, 'exit_code': result.returncode})
    receipt_path.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print(filename, result.returncode, flush=True)
    if result.returncode:
        raise SystemExit(1)
modified = {r['path']: r['after'] for r in review['files']}
unexpected = [name for name, digest in before.items() if sha(ROOT / name) != modified.get(name, digest)]
receipt['unexpected_source_changes'] = unexpected
receipt_path.write_text(json.dumps(receipt, indent=2), encoding='utf-8')
if unexpected:
    raise SystemExit('Unexpected source changes detected')
print('Applied source verified; ready to start the local portal.', flush=True)
