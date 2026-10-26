"""Create an isolated source proposal and inspect only business tables, read-only."""
import hashlib
import json
import shutil
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def protected():
    result = {}
    for name in ('devops_portal', 'delivery_agents', 'platform_lab', 'model_workflow', 'pipeline_prototypes', 'hybrid_analyzers', 'analysis_framework', 'explainer_core'):
        for p in (ROOT / name).rglob('*'):
            if p.is_file() and not any(x in ('runtime', '.venv', '__pycache__', '.git', 'staticfiles') for x in p.relative_to(ROOT / name).parts):
                result[p.relative_to(ROOT).as_posix()] = digest(p)
    db = ROOT / 'devops_portal/runtime/portal.sqlite3'
    result[db.relative_to(ROOT).as_posix()] = digest(db)
    return result

def inventory():
    db = ROOT / 'devops_portal/runtime/portal.sqlite3'
    con = sqlite3.connect(db.as_uri() + '?mode=ro', uri=True)
    con.row_factory = sqlite3.Row
    con.execute('PRAGMA query_only=ON')
    con.execute('BEGIN')
    tables = ('workflow_project','workflow_repository','workflow_commit','workflow_pipelinerun','workflow_jobrun','delivery_artifact','delivery_workflowevent','delivery_analysisrun','delivery_interventionproposal')
    counts = {t: con.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in tables}
    rows = con.execute('''SELECT a.*, p.repository_id, p.commit_id, p.started_at AS pipeline_started,
        p.finished_at AS pipeline_finished, c.sha AS commit_sha, j.pipeline_run_id AS job_pipeline,
        j.attempt AS job_attempt, j.job_key, j.finished_at AS job_finished
        FROM delivery_artifact a LEFT JOIN workflow_pipelinerun p ON p.id=a.pipeline_id
        LEFT JOIN workflow_commit c ON c.id=p.commit_id LEFT JOIN workflow_jobrun j ON j.id=a.job_id
        ORDER BY a.kind,a.created_at,a.id''').fetchall()
    details=[]
    def stamp(v):
        d=datetime.fromisoformat(v.replace('Z','+00:00'))
        return d.replace(tzinfo=timezone.utc) if d.tzinfo is None else d
    for r in rows:
        p=json.loads(r['payload']); issues=[]
        h=hashlib.sha256(json.dumps(p,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
        if h != r['sha256']: issues.append('HASH_MISMATCH')
        if not r['commit_sha']: issues.append('BROKEN_PIPELINE_COMMIT')
        if r['job_id'] and r['job_pipeline'] != r['pipeline_id']: issues.append('JOB_PIPELINE_MISMATCH')
        if stamp(r['observed_at']) > stamp(r['created_at']): issues.append('OBSERVED_AFTER_STORED')
        for key in ('head','commit_sha'):
            if key in p and p[key] != r['commit_sha']: issues.append('PAYLOAD_COMMIT_MISMATCH')
        ctx=p.get('job_context',{})
        if isinstance(ctx,dict) and ctx.get('commit_sha',r['commit_sha']) != r['commit_sha']: issues.append('LOG_COMMIT_MISMATCH')
        if 'decision_at' in p:
            decision=stamp(p['decision_at'])
            if decision>stamp(r['created_at']): issues.append('DECISION_AFTER_STORED')
            for key in ('runs','history','observations','test_attempts'):
                for record in p.get(key,[]):
                    if record.get('available_at') and stamp(record['available_at'])>decision: issues.append('FUTURE_RECORD_AT_DECISION')
                    if record.get('observed_at') and record.get('available_at') and stamp(record['observed_at'])>stamp(record['available_at']): issues.append('OBSERVED_AFTER_AVAILABLE')
            if 'period_end' in p and stamp(p['period_end'])>decision: issues.append('PERIOD_AFTER_DECISION')
            if 'runs' in p and 'period_start' in p and 'period_end' in p:
                if any(not stamp(p['period_start'])<=stamp(x['finished_at'])<stamp(p['period_end']) for x in p['runs']): issues.append('RUN_OUTSIDE_REPORTED_PERIOD')
        details.append(dict(id=r['id'],kind=r['kind'],origin=r['origin'],producer=r['producer'],pipeline=r['pipeline_id'],
            repository=r['repository_id'],commit=r['commit_sha'],job=r['job_id'],attempt=r['job_attempt'],
            observed_at=r['observed_at'],created_at=r['created_at'],sha256_present=bool(r['sha256']),hash_ok=h==r['sha256'],
            payload_fields=sorted(p),schema=p.get('_evidence',{}).get('schema_version','legacy/unversioned'),issues=issues))
    matrix=[]
    for kind in sorted({d['kind'] for d in details}):
        ds=[d for d in details if d['kind']==kind]
        matrix.append(dict(kind=kind,count=len(ds),origins=dict(Counter(d['origin'] for d in ds)),
            producers=dict(Counter(d['producer'] for d in ds)),hash_ok=sum(d['hash_ok'] for d in ds),
            issue_counts=dict(Counter(x for d in ds for x in d['issues'])),
            fields=sorted({k for d in ds for k in d['payload_fields']}),schema='legacy/unversioned'))
    output=dict(audited_at=datetime.now(timezone.utc).isoformat(),read_only=True,counts=counts,
        migrations=[list(r) for r in con.execute("SELECT app,name FROM django_migrations WHERE app IN ('console','workflow','delivery') ORDER BY app,name")],
        analysis_statuses=[dict(r) for r in con.execute('SELECT analyzer,status,COUNT(*) AS count FROM delivery_analysisrun GROUP BY analyzer,status')],
        by_type=matrix,by_origin=dict(Counter(d['origin'] for d in details)),by_producer=dict(Counter(d['producer'] for d in details)),
        by_pipeline=dict(Counter(d['pipeline'] for d in details)),by_commit=dict(Counter(d['commit'] for d in details)),artifacts=details,
        limitation='No log contents, sessions, credentials or model test data exported; source truth not independently attested.')
    con.rollback();con.close()
    (OUT/'02-inventory.json').write_text(json.dumps(output,indent=2,ensure_ascii=False),encoding='utf-8')
    print(json.dumps({k:output[k] for k in ('counts','by_origin','by_producer')},ensure_ascii=False))

if __name__=='__main__':
    if '--inventory' in sys.argv:
        inventory()
        raise SystemExit()
    if (OUT/'before.json').exists():
        raise SystemExit('Review already prepared; refusing to overwrite baseline')
    (OUT/'before.json').write_text(json.dumps(protected(),indent=2),encoding='utf-8')
    shutil.copytree(ROOT/'devops_portal',OUT/'proposed/devops_portal',ignore=shutil.ignore_patterns('.venv','runtime','__pycache__','.git','staticfiles'))
    inventory()
