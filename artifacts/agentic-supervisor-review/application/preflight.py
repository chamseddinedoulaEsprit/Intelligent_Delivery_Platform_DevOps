"""Conditional application gate. No changes to live sources or database."""
import difflib
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

APP=Path(__file__).resolve().parent
OUT=APP.parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT/'artifacts/evidence-consolidation-review'))
from prepare_review import protected

def sha(data):return hashlib.sha256(data).hexdigest()
def dump(name,data): (APP/name).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
def snapshot(con):
    result={}
    tables=con.execute("SELECT name,sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall()
    for table,sql in tables:
        rows=con.execute('SELECT * FROM "'+table+'"').fetchall()
        hashes=sorted(sha(json.dumps(r,ensure_ascii=False,separators=(',',':'),default=str).encode()) for r in rows)
        result[table]={'schema':sql,'count':len(rows),'rows':hashes}
    return result

def main():
    assert not (APP/'preflight.json').exists(),'Gate already executed; do not overwrite evidence'
    v=json.loads((OUT/'verification.json').read_text())
    manifest=json.loads((OUT/'manifest-sha256.json').read_text())
    for name,h in manifest.items():
        assert sha((OUT/name).read_bytes())==h,'Reviewed artifact changed: '+name
    changes=v['changes']
    expected={'devops_portal/portal/settings.py','devops_portal/portal/urls.py',
              'devops_portal/delivery/templates/delivery/pipeline.html'}
    assert len(changes)==20 and {r['path'] for r in changes if r['before']}==expected
    baseline=protected()
    assert baseline==json.loads((OUT/'after.json').read_text()),'Live protected sources or DB drifted since review'
    p1=json.loads((ROOT/'artifacts/evidence-consolidation-review/application/application-receipt.json').read_text())
    for f in p1['files']:assert sha((ROOT/f['path']).read_bytes())==f['after']
    patches=[];migrations=[]
    for r in changes:
        path=ROOT/r['path'];candidate=OUT/'proposed'/r['path']
        assert path.resolve().is_relative_to(ROOT.resolve())
        assert (sha(path.read_bytes()) if path.exists() else None)==r['before']
        old=path.read_bytes() if path.exists() else None;new=candidate.read_bytes()
        assert sha(new)==r['after']
        if old is None:assert r['path'].startswith('devops_portal/supervisor/')
        rel=r['path'];delta=f'diff --git a/{rel} b/{rel}\n'
        if old is None:
            delta+='new file mode 100644\n'
            if not new:delta+='index 0000000..e69de29\n'
        if new or old is not None:
            delta+=''.join(difflib.unified_diff(old.decode().splitlines(keepends=True) if old is not None else [],
                new.decode().splitlines(keepends=True),fromfile='a/'+rel if old is not None else '/dev/null',tofile='b/'+rel))
        patches.append(delta)
        if '/migrations/' in rel:migrations.append(delta)
    assert ''.join(patches).encode()==(OUT/'integration-proposee.diff').read_bytes()
    assert ''.join(migrations).encode()==(OUT/'migration-proposee.diff').read_bytes()
    for filename in ('integration-proposee.diff','migration-proposee.diff'):
        check=subprocess.run(['git','-c','core.fsmonitor=false','apply','--check','--',str(OUT/filename)],cwd=ROOT,shell=False,capture_output=True,text=True)
        assert check.returncode==0,check.stderr
    db=ROOT/'devops_portal/runtime/portal.sqlite3'
    con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True);con.execute('PRAGMA query_only=ON')
    assert con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert not con.execute('PRAGMA foreign_key_check').fetchall()
    state=snapshot(con)
    assert state['delivery_artifact']['count']==86
    block=json.loads((ROOT/'artifacts/evidence-consolidation-review/application/blocking-result.json').read_text())
    for r in block['changed_analyses']:
        row=con.execute('SELECT status FROM delivery_analysisrun WHERE id=?',(r['id'].replace('-',''),)).fetchone()
        assert row==('WAITING_DATA',),'Blocked analysis changed'
    backup=APP/'portal-before-phase2.sqlite3'
    assert not backup.exists()
    dest=sqlite3.connect(backup);con.backup(dest)
    assert snapshot(dest)==state and dest.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    # Restore into an isolated file, never over the live application.
    restored=APP/'restore-rehearsal.sqlite3';assert not restored.exists()
    restored_con=sqlite3.connect(restored);dest.backup(restored_con)
    assert snapshot(restored_con)==state
    assert restored_con.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    assert not restored_con.execute('PRAGMA foreign_key_check').fetchall()
    restored_con.close();dest.close();con.close()
    dump('database-before.json',state);dump('before.json',baseline)
    for r in changes:
        if r['before']:
            target=APP/'rollback'/r['path'];target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(ROOT/r['path'],target)
    # Inspect migration plan and SQL against read-only backup, using proposed sources.
    os.environ['PORTAL_SECRET_KEY']='phase2-preflight-only-not-live-secret'
    sys.path[:0]=[str(OUT/'proposed/devops_portal'),str(ROOT)]
    from django.conf import settings
    import portal.settings as config
    values={k:getattr(config,k) for k in dir(config) if k.isupper()}
    values['DATABASES']={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':backup.as_uri()+'?mode=ro','OPTIONS':{'uri':True}}}
    settings.configure(**values)
    import django
    django.setup()
    from django.db import connection
    from django.db.migrations.executor import MigrationExecutor
    from django.db.migrations.operations.models import CreateModel,AddConstraint
    from django.core.management import call_command
    executor=MigrationExecutor(connection)
    plan=executor.migration_plan([('supervisor','0001_initial')])
    assert [(m.app_label,m.name,backwards) for m,backwards in plan]==[('supervisor','0001_initial',False)],'Unexpected migration plan'
    migration=plan[0][0]
    for op in migration.operations:
        assert type(op) in (CreateModel,AddConstraint)
        assert (op.name if isinstance(op,CreateModel) else op.model_name).lower() in ('investigation','investigationstep')
    sql=io.StringIO();call_command('sqlmigrate','supervisor','0001',stdout=sql)
    (APP/'migration.sql').write_text(sql.getvalue(),encoding='utf-8')
    plan_text=io.StringIO();call_command('migrate','supervisor','0001','--plan',stdout=plan_text)
    (APP/'migration-plan.txt').write_text(plan_text.getvalue(),encoding='utf-8')
    from delivery.models import AnalysisRun
    from delivery.services.dispatch import assess
    from delivery.registry import SPECS
    for r in block['changed_analyses']:
        a=AnalysisRun.objects.get(pk=r['id'])
        assert assess(a.event,SPECS[a.analyzer])[2],'Previously blocked evidence became admissible'
    connection.close()
    assert protected()==baseline,'Concurrent drift during gate'
    dump('preflight.json',{'passed':True,'phase1_hashes_match':True,'artifacts':86,'blocked_analyses':10,
        'changes':changes,'patch_sha256':sha((OUT/'integration-proposee.diff').read_bytes()),
        'backup_sha256':sha(backup.read_bytes()),'restore_rehearsal_integrity':'ok','restored_rows_identical':True,
        'migration_plan':[['supervisor','0001_initial',False]],'migration_operations':[type(o).__name__ for o in migration.operations],
        'sql_sha256':sha((APP/'migration.sql').read_bytes()),'live_writes':0})
    print('Preflight hashes, backup and restore rehearsal OK. Plan: supervisor.0001 only. SQL awaiting inspection.')

if __name__=='__main__':main()
