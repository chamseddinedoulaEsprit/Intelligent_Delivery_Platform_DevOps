"""Reproduce isolated checks with existing interpreter, without installing anything."""
import json
import os
from pathlib import Path
import subprocess
import sys

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
PORTAL=OUT/'proposed/devops_portal'
env={**os.environ,'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1','PYTHONIOENCODING':'utf-8',
     'PORTAL_SECRET_KEY':'isolated-supervisor-test-key-not-used-by-live-portal','PORTAL_PRODUCTION':'0'}
mode=sys.argv[1] if len(sys.argv)>1 else 'full'
checks={
    'e2e':[('e2e.log',['test','supervisor.tests.SupervisorTests.test_end_to_end_failed_pipeline_results_and_django','--settings=supervisor.test_settings','-v','2','--failfast'])],
    'diagnostic':[('diagnostic.log',['test','supervisor.tests.SupervisorTests.test_start_is_admissible_bounded_no_submission','--settings=supervisor.test_settings','-v','2','--failfast'])],
    'quick':[('supervisor-tests.log',['test','supervisor','--settings=supervisor.test_settings','-v','2'])],
    'schema':[('migration-proposal.log',['makemigrations','supervisor','--settings=supervisor.schema_settings']),
              ('migration-check.log',['makemigrations','--check','--dry-run','--settings=supervisor.schema_settings'])],
    'full':[('all-tests.log',['test','workflow','console','delivery','supervisor','--settings=supervisor.test_settings','-v','2']),
            ('django-check.log',['check','--settings=supervisor.test_settings']),
            ('migration-check.log',['makemigrations','--check','--dry-run','--settings=supervisor.schema_settings'])],
}[mode]
results=[]
for name,args in checks:
    with (OUT/name).open('wb') as log:
        result=subprocess.run([sys.executable,'-B',str(PORTAL/'manage.py'),*args],env=env,cwd=PORTAL,
            shell=False,stdout=log,stderr=subprocess.STDOUT,timeout=1800)
    results.append({'log':name,'args':args,'exit_code':result.returncode})
    (OUT/(mode+'-results.json')).write_text(json.dumps(results,indent=2),encoding='utf-8')
    print(name,result.returncode,flush=True)
    if result.returncode:
        print((OUT/name).read_text(encoding='utf-8')[-9000:])
        raise SystemExit(result.returncode)
