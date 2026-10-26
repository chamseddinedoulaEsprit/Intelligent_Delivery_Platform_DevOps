"""Apply exact approved source bytes, then only the inspected migration."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from preflight import APP,OUT,ROOT,sha,dump,protected

def run(log,args):
    env={**os.environ,'PYTHONPATH':str(ROOT),'PYTHONDONTWRITEBYTECODE':'1','PYTHONIOENCODING':'utf-8',
         'PORTAL_SECRET_KEY':'phase2-verification-only-not-live-secret','PORTAL_PRODUCTION':'0'}
    with (APP/log).open('wb') as stream:
        result=subprocess.run([sys.executable,'-B',str(ROOT/'devops_portal/manage.py'),*args],
            cwd=ROOT/'devops_portal',env=env,stdout=stream,stderr=subprocess.STDOUT,shell=False,timeout=1800)
    if result.returncode:raise RuntimeError('STOP: '+log+' failed; no corrective action authorized')

def main():
    assert not (APP/'application-receipt.json').exists(),'Already attempted; inspect before any replay'
    gate=json.loads((APP/'preflight.json').read_text())
    assert gate['passed']
    assert protected()==json.loads((APP/'before.json').read_text()),'Concurrent change before application'
    assert sha((OUT/'integration-proposee.diff').read_bytes())==gate['patch_sha256']
    assert sha((APP/'portal-before-phase2.sqlite3').read_bytes())==gate['backup_sha256']
    sql=(APP/'migration.sql').read_text(encoding='utf-8')
    assert sha((APP/'migration.sql').read_bytes())==gate['sql_sha256']
    targets=re.findall(r'(?:CREATE TABLE|DROP TABLE|ALTER TABLE|INSERT INTO)\s+"([^"]+)"',sql)
    assert targets and set(targets)<={
        'supervisor_investigation','supervisor_investigationstep',
        'new__supervisor_investigation','new__supervisor_investigationstep'}
    receipt={'files':gate['changes'],'applied_files':[],'migration_applied':False,'sql_reviewed':True,
             'backup_sha256':gate['backup_sha256'],'patch_sha256':gate['patch_sha256']}
    dump('application-receipt.json',receipt)
    for item in gate['changes']:
        candidate=OUT/'proposed'/item['path'];target=ROOT/item['path']
        assert sha(candidate.read_bytes())==item['after']
        assert (sha(target.read_bytes()) if target.exists() else None)==item['before']
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(candidate.read_bytes())
        assert sha(target.read_bytes())==item['after']
        receipt['applied_files'].append(item['path']);dump('application-receipt.json',receipt)
    run('models-check.log',['check'])
    run('model-drift-check.log',['makemigrations','--check','--dry-run'])
    run('applied-migration-plan.txt',['migrate','supervisor','0001','--plan'])
    assert (APP/'applied-migration-plan.txt').read_text(encoding='utf-8').splitlines()==(APP/'migration-plan.txt').read_text(encoding='utf-8').splitlines(),'Migration plan drift'
    run('migration-result.log',['migrate','supervisor','0001','--noinput'])
    receipt['migration_applied']=True;dump('application-receipt.json',receipt)
    run('showmigrations.log',['showmigrations','supervisor'])
    print('20 approved files applied. supervisor.0001 applied. Model checks OK.')

if __name__=='__main__':main()
