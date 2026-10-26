"""Verify the actual applied portal; no proposal source imports or migrations."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

APP=Path(__file__).resolve().parent
OUT=APP.parent
ROOT=OUT.parents[1]
PORTAL=ROOT/'devops_portal'
env={**os.environ,'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1',
    'PYTHONIOENCODING':'utf-8','PORTAL_SECRET_KEY':'verification-only-not-a-deployed-secret','PORTAL_PRODUCTION':'0'}
checks=[('tests-applied.log',['test','workflow','console','delivery','--settings=workflow.test_settings','-v','2']),
    ('migration-check-applied.log',['makemigrations','--check','--dry-run']),
    ('django-check-applied.log',['check'])]
results=[]
for name,args in checks:
    with (APP/name).open('wb') as log:
        result=subprocess.run([sys.executable,'-B',str(PORTAL/'manage.py'),*args],cwd=PORTAL,env=env,
            stdout=log,stderr=subprocess.STDOUT,shell=False,timeout=1800)
    results.append({'log':name,'command':[str(PORTAL/'manage.py'),*args],'exit_code':result.returncode})
    (APP/'test-results.json').write_text(json.dumps({'source':'applied live portal','test_database':'in memory',
        'checks':results,'migration_applied':False},indent=2),encoding='utf-8')
    print(name,result.returncode,flush=True)
    if result.returncode:
        raise SystemExit('STOP: failed verification; no correction authorized')
receipt=json.loads((APP/'application-receipt.json').read_text(encoding='utf-8'))
for f in receipt['files']:
    assert hashlib.sha256((ROOT/f['path']).read_bytes()).hexdigest()==f['after'],'Applied file changed during tests'
print('Applied file hashes still match approved proposal',flush=True)
