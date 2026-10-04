"""SQLite WAL, versioned raw/derived events, recoverable jobs, online backup.

Initial target: a single local worker, bounded queue; no distributed-load claim.
"""
import json
import os
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime,timezone,timedelta
from pathlib import Path
from delivery_agents.validation import canonical,digest
from delivery_agents.audit import redact

SCHEMA_VERSION=1

def utc():return datetime.now(timezone.utc).isoformat()

def clean(value):
    value=redact(value)
    if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
    if isinstance(value,list):return [clean(v) for v in value]
    if isinstance(value,str):
        if value.lstrip().startswith(('{','[')):
            try:
                parsed=json.loads(value)
                if isinstance(parsed,(dict,list)):
                    sanitized=clean(parsed)
                    if sanitized!=parsed:return json.dumps(sanitized,ensure_ascii=False)
            except (ValueError,TypeError):pass
        value=re.sub(r'(?i)(authorization\s*[:=]\s*bearer\s+)[^\s,;]+',r'\1[REDACTED]',value)
        value=re.sub(r'(?i)((?:password|token|secret|api[_-]?key)\s*[:=]\s*)[^\s,;]+',r'\1[REDACTED]',value)
    return value

class Store:
    def __init__(self,path):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as db:
            version=db.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0,SCHEMA_VERSION):raise RuntimeError('Unsupported storage schema version')
            db.executescript('''
             CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY,created_at TEXT NOT NULL,kind TEXT NOT NULL,
              schema_version INTEGER NOT NULL,raw_json TEXT NOT NULL,derived_json TEXT NOT NULL,
              provenance_json TEXT NOT NULL,sha256 TEXT NOT NULL);
             CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,owner TEXT NOT NULL,state TEXT NOT NULL,
              created_at TEXT NOT NULL,updated_at TEXT NOT NULL,input_json TEXT NOT NULL,result_json TEXT,
              progress TEXT NOT NULL,cancel_requested INTEGER NOT NULL DEFAULT 0);
             CREATE TABLE IF NOT EXISTS models(version TEXT PRIMARY KEY,idea TEXT NOT NULL,manifest_json TEXT NOT NULL,
              created_at TEXT NOT NULL,active INTEGER NOT NULL DEFAULT 0);
             CREATE INDEX IF NOT EXISTS events_kind_time ON events(kind,created_at);
             CREATE INDEX IF NOT EXISTS jobs_state_time ON jobs(state,created_at);
            ''')
            db.execute(f'PRAGMA user_version={SCHEMA_VERSION}')
    @contextmanager
    def connect(self):
        db=sqlite3.connect(self.path,timeout=5);db.row_factory=sqlite3.Row
        try:
            db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA busy_timeout=5000')
            with db:yield db
        finally:db.close()
    def event(self,identity,kind,raw,derived,provenance):
        body={'raw':clean(raw),'derived':clean(derived),'provenance':clean(provenance)};sha=digest(body)
        with self.connect() as db:
            existing=db.execute('SELECT sha256 FROM events WHERE id=?',(identity,)).fetchone()
            if existing:
                if existing['sha256']!=sha:raise ValueError('Event identity conflict')
                return {'id':identity,'duplicate':True,'sha256':sha,'verified':False}
            db.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?,?)',
              (identity,utc(),kind,SCHEMA_VERSION,canonical(body['raw']),canonical(body['derived']),canonical(body['provenance']),sha))
        return {'id':identity,'duplicate':False,'sha256':sha,'verified':False}
    def create_job(self,identity,owner,payload):
        at=utc()
        with self.connect() as db:db.execute('INSERT INTO jobs(id,owner,state,created_at,updated_at,input_json,progress) VALUES(?,?,?,?,?,?,?)',
            (identity,owner,'queued',at,at,canonical(clean(payload)),'queued'))
    def observation(self,identity):
        with self.connect() as db:row=db.execute('SELECT * FROM events WHERE id=?',(identity,)).fetchone()
        if not row:return None
        r=dict(row)
        for key in ('raw_json','derived_json','provenance_json'):r[key.removesuffix('_json')]=json.loads(r.pop(key))
        return r
    def job(self,identity):
        with self.connect() as db:row=db.execute('SELECT * FROM jobs WHERE id=?',(identity,)).fetchone()
        if not row:return None
        r=dict(row)
        for key in ('input_json','result_json'):r[key.removesuffix('_json')]=json.loads(r.pop(key)) if r[key] else None
        return r
    def update_job(self,identity,*,state=None,progress=None,result=None,cancel=False):
        fields={'updated_at':utc()}
        if state is not None:fields['state']=state
        if progress is not None:fields['progress']=progress
        if result is not None:fields['result_json']=canonical(clean(result))
        if cancel:fields['cancel_requested']=1
        sql=','.join(k+'=?' for k in fields)
        with self.connect() as db:db.execute(f'UPDATE jobs SET {sql} WHERE id=?',(*fields.values(),identity))
    def recover(self):
        # No unsafe automatic re-execution after a process crash.
        with self.connect() as db:
            rows=db.execute("SELECT id FROM jobs WHERE state IN ('queued','running')").fetchall()
            db.execute("UPDATE jobs SET state='interrupted',progress='Service restarted; explicit resubmission required',updated_at=? WHERE state IN ('queued','running')",(utc(),))
        return [r['id'] for r in rows]
    def counts(self):
        with self.connect() as db:return {'events':db.execute('SELECT COUNT(*) FROM events').fetchone()[0],
            'jobs':{r['state']:r['n'] for r in db.execute('SELECT state,COUNT(*) n FROM jobs GROUP BY state')}}
    def integrity(self):
        with self.connect() as db:
            structural=db.execute('PRAGMA integrity_check').fetchone()[0]
            records=list(db.execute('SELECT * FROM events'))
        for r in records:
            if digest({'raw':json.loads(r['raw_json']),'derived':json.loads(r['derived_json']),'provenance':json.loads(r['provenance_json'])})!=r['sha256']:
                raise ValueError('Stored event content integrity mismatch')
        return {'sqlite':structural,'events_checked':len(records),'schema_version':SCHEMA_VERSION,'source_truth_verified':False}
    def backup(self,destination):
        target=Path(destination)
        if target.exists():raise FileExistsError('Backup must have a new filename')
        target.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as source,sqlite3.connect(target) as dest:source.backup(dest)
        os.chmod(target,0o600)
        return {'path':str(target),'integrity':Store(target).integrity()}
    def retain(self,days):
        if type(days) is not int or days<1:raise ValueError('Retention must be positive integer days')
        boundary=(datetime.now(timezone.utc)-timedelta(days=days)).isoformat()
        with self.connect() as db:
            events=db.execute('DELETE FROM events WHERE created_at<?',(boundary,)).rowcount
            jobs=db.execute("DELETE FROM jobs WHERE updated_at<? AND state NOT IN ('running','queued')",(boundary,)).rowcount
        return {'events_removed':events,'terminal_jobs_removed':jobs,'days':days}
