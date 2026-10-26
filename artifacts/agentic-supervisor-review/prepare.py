"""Read-only phase-1 gate and isolated source preparation; never copies sessions."""
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT/'artifacts/evidence-consolidation-review'))
from prepare_review import protected

def main():
    if (OUT/'before.json').exists():
        raise SystemExit('Proposal already exists; refusing to overwrite baseline')
    receipt = json.loads((ROOT/'artifacts/evidence-consolidation-review/application/application-receipt.json').read_text())
    for entry in receipt['files']:
        assert hashlib.sha256((ROOT/entry['path']).read_bytes()).hexdigest() == entry['after'], entry['path']
    db = ROOT/'devops_portal/runtime/portal.sqlite3'
    con = sqlite3.connect(db.as_uri()+'?mode=ro', uri=True)
    con.execute('PRAGMA query_only=ON')
    assert con.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    assert not con.execute('PRAGMA foreign_key_check').fetchall()
    count = con.execute('SELECT COUNT(*) FROM delivery_artifact').fetchone()[0]
    assert count == 86
    for payload, expected in con.execute('SELECT payload,sha256 FROM delivery_artifact'):
        data = json.dumps(json.loads(payload),sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
        assert hashlib.sha256(data).hexdigest() == expected
    stale = con.execute("SELECT a.id,a.analyzer,a.status,b.id,b.state FROM delivery_analysisrun a JOIN console_workflowrun b ON b.id=a.backend_run_id WHERE a.status IN ('QUEUED','RUNNING') AND b.state IN ('completed','completed_with_errors')").fetchall()
    report = {'phase1_hashes_match':True,'sqlite_integrity':'ok','artifacts':count,
              'historical_desynchronizations':stale,'historical_writes':0}
    con.close()
    (OUT/'phase1-gate.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    (OUT/'before.json').write_text(json.dumps(protected(),indent=2),encoding='utf-8')
    shutil.copytree(ROOT/'devops_portal',OUT/'proposed/devops_portal',
                    ignore=shutil.ignore_patterns('.venv','runtime','__pycache__','.git','staticfiles'))
    print(json.dumps(report))

if __name__ == '__main__': main()
