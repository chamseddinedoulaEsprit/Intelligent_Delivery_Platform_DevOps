"""Apply only the six explicitly approved files after exact diff/hash and backup checks."""
import difflib
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
from datetime import datetime, timezone
from prepare_review import protected

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
APP=OUT/'application'
ALLOWED={
 'devops_portal/delivery/services/evidence.py',
 'devops_portal/delivery/services/dispatch.py',
 'devops_portal/delivery/tests.py',
 'devops_portal/delivery/evidence_contracts.py',
 'devops_portal/delivery/services/provenance.py',
 'devops_portal/delivery/test_evidence_contracts.py',
}
def sha(data): return hashlib.sha256(data).hexdigest()
def dump(path,data): path.write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')
def rows_snapshot(con,table):
    cur=con.execute('SELECT * FROM '+table+' ORDER BY id')
    names=[d[0] for d in cur.description]
    return {str(r[names.index('id')]):sha(json.dumps(dict(zip(names,r)),sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()) for r in cur.fetchall()}

def main():
    if APP.exists(): raise RuntimeError('Application directory already exists; inspect before retry')
    verification=json.loads((OUT/'verification.json').read_text(encoding='utf-8'))
    manifest=json.loads((OUT/'manifest-sha256.json').read_text(encoding='utf-8'))
    files=verification['files']
    assert len(files)==6 and {f['path'] for f in files}==ALLOWED,'Unexpected file scope'
    assert sum(f['before'] is None for f in files)==3,'Expected three additions'
    assert all(r['exit_code']==0 for r in verification['checks']),'Proposed tests failed'
    before=protected()
    reviewed=json.loads((OUT/'before.json').read_text(encoding='utf-8'))
    assert before==reviewed,'Protected sources or SQLite differ from reviewed state; STOP'
    diff=[]
    for f in files:
        target=ROOT/f['path'];candidate=OUT/'proposed'/f['path']
        assert target.resolve().is_relative_to(ROOT.resolve()),'Path outside workspace'
        old=target.read_bytes() if target.exists() else b''
        new=candidate.read_bytes()
        assert (sha(old) if target.exists() else None)==f['before'],'Live preimage differs'
        assert sha(new)==f['after']==manifest['proposed/'+f['path']],'Proposal hash differs'
        diff.extend(difflib.unified_diff([l+'\n' for l in old.decode('utf-8').splitlines()],
            [l+'\n' for l in new.decode('utf-8').splitlines()],
            fromfile='a/'+f['path'] if target.exists() else '/dev/null',tofile='b/'+f['path']))
    patch=(OUT/'integration-proposee.diff').read_bytes()
    assert sha(patch)==manifest['integration-proposee.diff'],'Approved patch hash differs'
    assert ''.join(diff).encode()==patch,'Patch does not exactly match six source replacements'
    APP.mkdir()
    dump(APP/'before.json',before)
    source=sqlite3.connect((ROOT/'devops_portal/runtime/portal.sqlite3').as_uri()+'?mode=ro',uri=True)
    source.execute('PRAGMA query_only=ON')
    backup_path=APP/'portal-before-phase1.sqlite3'
    backup=sqlite3.connect(backup_path)
    source.backup(backup)
    assert backup.execute('PRAGMA integrity_check').fetchone()[0]=='ok','Backup integrity failure'
    assert not backup.execute('PRAGMA foreign_key_check').fetchall(),'Backup foreign-key failure'
    artifacts=rows_snapshot(backup,'delivery_artifact')
    analyses=rows_snapshot(backup,'delivery_analysisrun')
    assert len(artifacts)==86 and len(analyses)==95,'Business counts differ'
    snapshot={'artifacts':artifacts,'analyses':analyses,
        'migrations':[list(r) for r in backup.execute('SELECT app,name,applied FROM django_migrations ORDER BY app,name')]}
    for table in ('workflow_project','workflow_repository','workflow_commit','workflow_pipelinerun','workflow_jobrun','delivery_workflowevent','delivery_interventionproposal','console_workflowrun'):
        snapshot[table]=rows_snapshot(backup,table)
    dump(APP/'business-before.json',snapshot)
    backup.close();source.close()
    for f in files:
        target=ROOT/f['path']
        if target.exists():
            dest=APP/'rollback'/f['path'];dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(target,dest)
    receipt={'started_at':datetime.now(timezone.utc).isoformat(),'approved_diff_sha256':sha(patch),
        'backup':str(backup_path.relative_to(ROOT)),'backup_sha256':sha(backup_path.read_bytes()),
        'backup_integrity':'ok','backup_foreign_keys':'ok','files':files,'applied_files':[],'migration_applied':False}
    dump(APP/'application-receipt.json',receipt)
    # Recheck all preimages after backup, before the first source mutation.
    assert protected()==before,'Concurrent change during backup; STOP'
    for f in files:
        target=ROOT/f['path'];target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes((OUT/'proposed'/f['path']).read_bytes())
        assert sha(target.read_bytes())==f['after']
        receipt['applied_files'].append(f['path']);dump(APP/'application-receipt.json',receipt)
    receipt['applied']=True;dump(APP/'application-receipt.json',receipt)
    print(json.dumps({'applied_files':len(files),'backup_integrity':'ok','backup_sha256':receipt['backup_sha256'],'migration_applied':False}))

if __name__=='__main__': main()
