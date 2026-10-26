"""Existing interpreter, isolated sources and test database only."""
import json, os, subprocess, sys
from pathlib import Path
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
P=OUT/'proposed/devops_portal'
env={**os.environ,'PYTHONPATH':str(ROOT),'PORTAL_SECRET_KEY':'phase3-isolated-test-only',
     'PORTAL_PRODUCTION':'0','PYTHONDONTWRITEBYTECODE':'1','PYTHONIOENCODING':'utf-8'}
mode=sys.argv[1] if len(sys.argv)>1 else 'quick'
checks={
    'schema':[('migration-generation.log',['makemigrations','ci_integration','delivery','workflow','--settings=workflow.test_settings']),
              ('migration-check.log',['makemigrations','--check','--dry-run','--settings=workflow.test_settings'])],
    'quick':[('ci-tests.log',['test','ci_integration','--settings=workflow.test_settings','-v','2'])],
    'full':[('all-tests.log',['test','workflow','console','delivery','supervisor','ci_integration','--settings=workflow.test_settings','-v','2']),
            ('django-check.log',['check','--settings=workflow.test_settings']),
            ('migration-check.log',['makemigrations','--check','--dry-run','--settings=workflow.test_settings'])]
}[mode]
result=[]
for log,args in checks:
    with (OUT/log).open('wb') as stream:
        p=subprocess.run([sys.executable,'-B',str(P/'manage.py'),*args],cwd=P,env=env,
            shell=False,stdout=stream,stderr=subprocess.STDOUT,timeout=1800)
    result.append({'log':log,'args':args,'exit_code':p.returncode})
    (OUT/(mode+'-results.json')).write_text(json.dumps(result,indent=2))
    print(log,p.returncode,flush=True)
    if p.returncode:
        print((OUT/log).read_text(encoding='utf-8')[-7000:])
        raise SystemExit(p.returncode)
