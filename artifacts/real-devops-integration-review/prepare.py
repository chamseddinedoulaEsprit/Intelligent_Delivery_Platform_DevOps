"""Phase 2 gate, immutable baseline and isolated source copy. No live writes."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT/'artifacts/evidence-consolidation-review'))
from prepare_review import protected

def main():
    assert not (OUT/'before.json').exists(), 'Already prepared'
    for phase in ('evidence-consolidation-review', 'agentic-supervisor-review'):
        receipt = json.loads((ROOT/'artifacts'/phase/'application/application-receipt.json').read_text())
        for entry in receipt['files']:
            assert hashlib.sha256((ROOT/entry['path']).read_bytes()).hexdigest() == entry['after']
    db = ROOT/'devops_portal/runtime/portal.sqlite3'
    con = sqlite3.connect(db.as_uri()+'?mode=ro', uri=True)
    assert con.execute('PRAGMA integrity_check').fetchone()[0] == 'ok'
    assert con.execute("SELECT COUNT(*) FROM django_migrations WHERE app='supervisor' AND name='0001_initial'").fetchone()[0] == 1
    con.close()
    (OUT/'before.json').write_text(json.dumps(protected(), indent=2))
    shutil.copytree(ROOT/'devops_portal', OUT/'proposed/devops_portal',
        ignore=shutil.ignore_patterns('.venv','runtime','__pycache__','.git','staticfiles'))
    env = {**os.environ, 'PYTHONPATH':str(ROOT), 'PYTHONDONTWRITEBYTECODE':'1',
           'PYTHONIOENCODING':'utf-8','PORTAL_SECRET_KEY':'phase3-isolated-verification',
           'PORTAL_PRODUCTION':'0'}
    with (OUT/'phase2-regression.log').open('wb') as log:
        result = subprocess.run([sys.executable, '-B', 'manage.py', 'test',
            'workflow','console','delivery','supervisor','--settings=workflow.test_settings','-v','2'],
            cwd=OUT/'proposed/devops_portal', env=env, stdout=log, stderr=subprocess.STDOUT,
            shell=False, timeout=1800)
    assert result.returncode == 0, 'STOP: phase 2 regression'
    (OUT/'phase2-gate.json').write_text(json.dumps({
        'user_final_approval':True,'phase1_and_phase2_source_hashes_match':True,
        'supervisor_0001_applied':True,'integrity':'ok','regression_exit':0,
        'log':'phase2-regression.log','live_writes':0},indent=2))
    print('Phase 2 gate OK; isolated copy ready.')

if __name__ == '__main__':
    main()
