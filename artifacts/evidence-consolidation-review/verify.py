"""Tests use the isolated tree and in-memory DB. Also emit diff and hash proof."""
import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from prepare_review import protected
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
COPY=OUT/'proposed'
PORTAL=COPY/'devops_portal'
env={**os.environ,'PYTHONPATH':os.pathsep.join((str(OUT),str(ROOT))),
    'PYTHONDONTWRITEBYTECODE':'1','PYTHONIOENCODING':'utf-8',
    'PORTAL_SECRET_KEY':'isolated-review-no-live-secrets','PORTAL_PRODUCTION':'0'}
checks=[('tests.log',['test','workflow','console','delivery','--settings=review_settings','-v','2']),
    ('migration-check.log',['makemigrations','--check','--dry-run','--settings=review_settings']),
    ('django-check.log',['check','--settings=review_settings'])]
if '--targeted' in sys.argv:
    checks=[('tests-targeted.log',['test','delivery.test_evidence_contracts','--settings=review_settings','-v','2'])]
results=[]
for name,args in checks:
    with (OUT/name).open('wb') as output:
        p=subprocess.run([sys.executable,'-B',str(PORTAL/'manage.py'),*args],cwd=PORTAL,env=env,
            stdout=output,stderr=subprocess.STDOUT,shell=False,timeout=1800)
    results.append({'log':name,'exit_code':p.returncode});print(name,p.returncode,flush=True)
before=json.loads((OUT/'before.json').read_text(encoding='utf-8'))
after=protected()
changed=[n for n,h in before.items() if after.get(n)!=h]
added=sorted(set(after)-set(before))
files=[];patch=[]
for p in sorted(PORTAL.rglob('*')):
    if not p.is_file() or any(n in ('runtime','__pycache__') for n in p.relative_to(PORTAL).parts): continue
    rel=p.relative_to(COPY).as_posix(); live=ROOT/rel
    old=live.read_bytes() if live.exists() else b'';new=p.read_bytes()
    if old==new: continue
    files.append({'path':rel,'before':hashlib.sha256(old).hexdigest() if live.exists() else None,
        'after':hashlib.sha256(new).hexdigest()})
    patch.extend(difflib.unified_diff([x+'\n' for x in old.decode('utf-8').splitlines()],
        [x+'\n' for x in new.decode('utf-8').splitlines()],fromfile='a/'+rel if live.exists() else '/dev/null',tofile='b/'+rel))
(OUT/'integration-proposee.diff').write_text(''.join(patch),encoding='utf-8',newline='\n')
(OUT/('verification-targeted.json' if '--targeted' in sys.argv else 'verification.json')).write_text(json.dumps({
    'checks':results,'live_changed':changed,'live_added':added,'protected_file_count':len(before),
    'files':files,'applied':False,'database':'in-memory only','live_database_unchanged':not any('portal.sqlite3' in n for n in changed)},indent=2),encoding='utf-8')
(OUT/'after.json').write_text(json.dumps(after,indent=2),encoding='utf-8')
if changed or added or any(r['exit_code'] for r in results): raise SystemExit(1)
