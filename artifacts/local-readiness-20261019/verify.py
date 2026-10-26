"""Execute the proposed source against temporary/in-memory data, never live SQLite."""
import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
REVIEW = OUT / 'proposed'
PORTAL = REVIEW / 'devops_portal'
before = json.loads((OUT / 'before.json').read_text(encoding='utf-8'))
env = {**os.environ, 'PYTHONPATH': str(ROOT), 'PYTHONDONTWRITEBYTECODE': '1', 'PYTHONIOENCODING': 'utf-8'}
checks = [
    ('tests.log', ['test', 'workflow', 'console', 'delivery', '--settings=delivery.review_settings', '-v', '2']),
    ('migration-check.log', ['makemigrations', '--check', '--dry-run', '--settings=delivery.review_settings']),
    ('django-check.log', ['check', '--settings=delivery.review_settings']),
]
if '--targeted' in sys.argv:
    checks = [('tests-targeted.log', ['test', 'delivery.test_readiness', '--settings=delivery.review_settings', '-v', '2'])]
results = []
for filename, args in checks:
    with (OUT / filename).open('wb') as log:
        result = subprocess.run([sys.executable, '-B', str(PORTAL / 'manage.py'), *args],
            cwd=PORTAL, env=env, stdout=log, stderr=subprocess.STDOUT, shell=False, timeout=1800)
    results.append({'log': filename, 'exit_code': result.returncode})
    print(filename, result.returncode, flush=True)
diffs, files = [], []
for path in sorted(PORTAL.rglob('*')):
    if not path.is_file() or any(p in ('runtime', '__pycache__') for p in path.relative_to(PORTAL).parts):
        continue
    name = path.relative_to(REVIEW).as_posix()
    live = ROOT / name
    old = live.read_bytes() if live.exists() else b''
    new = path.read_bytes()
    if old == new:
        continue
    files.append({'path': name, 'before': hashlib.sha256(old).hexdigest() if live.exists() else None,
                  'after': hashlib.sha256(new).hexdigest()})
    diffs.extend(difflib.unified_diff([line + '\n' for line in old.decode('utf-8').splitlines()],
        [line + '\n' for line in new.decode('utf-8').splitlines()],
        fromfile='a/' + name if live.exists() else '/dev/null', tofile='b/' + name))
(OUT / 'integration-proposee.diff').write_text(''.join(diffs), encoding='utf-8', newline='\n')
changed = [name for name, digest in before.items() if not (ROOT / name).exists() or hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest]
(OUT / ('verification-targeted.json' if '--targeted' in sys.argv else 'verification.json')).write_text(json.dumps({
    'checks': results, 'live_source_changed': changed, 'files': files, 'database': 'in-memory test database',
    'applied': False, 'migration_applied': False, 'independent_model_evaluation': False}, indent=2), encoding='utf-8')
if changed or any(c['exit_code'] for c in results):
    raise SystemExit(1)
