"""Review the additive implementation against an in-memory DB, no live migrations."""
from pathlib import Path
import hashlib
import json
import os
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
before = json.loads((OUT / 'before.json').read_text(encoding='utf-8'))
commands = [
    ('tests-all.log', ['test', 'workflow', 'console', 'delivery', '--settings=delivery.review_settings', '-v', '2']),
    ('migration-drift.log', ['makemigrations', '--check', '--dry-run', '--settings=delivery.review_settings']),
    ('checks.log', ['check', '--settings=delivery.review_settings']),
]
env = {**os.environ, 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONIOENCODING': 'utf-8'}
results = []
for filename, args in commands:
    with (OUT / filename).open('wb') as log:
        result = subprocess.run([sys.executable, '-B', str(ROOT/'devops_portal/manage.py'), *args],
            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=1800, shell=False)
    results.append({'log': filename, 'exit_code': result.returncode})
    print(filename, result.returncode, flush=True)
changed = [name for name, digest in before.items() if not (ROOT/name).exists() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest]
(OUT/'verification.json').write_text(json.dumps({'checks': results, 'existing_files_changed': changed,
    'application_database_migrated': False, 'review_database': 'SQLite memory',
    'network_in_tests': 'mocked; real HTTP forbidden', 'production_ready': False}, indent=2), encoding='utf-8')
if changed or any(r['exit_code'] for r in results):
    raise SystemExit(1)
