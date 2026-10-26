"""Package the tested proposal; does not apply it."""
import difflib
import hashlib
import json
from pathlib import Path
import re

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
verification = json.loads((OUT / 'verification.json').read_text(encoding='utf-8'))
if any(c['exit_code'] for c in verification['checks']) or verification['live_source_changed']:
    raise SystemExit('Verification did not pass')
diffs = []
for row in verification['files']:
    source = ROOT / row['path']
    proposed = OUT / 'proposed' / row['path']
    old = source.read_bytes() if source.exists() else b''
    new = proposed.read_bytes()
    if ((hashlib.sha256(old).hexdigest() if source.exists() else None) != row['before']
            or hashlib.sha256(new).hexdigest() != row['after']):
        raise SystemExit('Content changed after verification: ' + row['path'])
    diffs.extend(difflib.unified_diff([s+'\n' for s in old.decode('utf-8').splitlines()],
        [s+'\n' for s in new.decode('utf-8').splitlines()],
        fromfile='a/'+row['path'] if source.exists() else '/dev/null', tofile='b/'+row['path']))
(OUT / 'integration-proposee.diff').write_text(''.join(diffs), encoding='utf-8', newline='\n')
log = (OUT / 'tests.log').read_text(encoding='utf-8')
match = re.search(r'Ran (\d+) tests in ([\d.]+)s', log)
print(match.group(0) if match else 'Test count unavailable')
print('Files:', len(verification['files']))
print('Existing files:', sum(r['before'] is not None for r in verification['files']))
manifest = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (
    OUT / 'integration-proposee.diff', OUT / 'verification.json', OUT / 'tests.log',
    OUT / 'migration-check.log', OUT / 'django-check.log', OUT / 'rapport.md')}
(OUT / 'manifest-sha256.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
print('Verified proposal packaged. Not applied.')
