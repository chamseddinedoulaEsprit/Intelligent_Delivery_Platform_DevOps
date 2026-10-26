"""Restart only the identified idle local presentation service."""
import os
import signal
import sqlite3
import subprocess
import time
from pathlib import Path

root=Path(__file__).resolve().parents[1]
expected=[str(root/'.venv-wsl/bin/python'),'-m','model_workflow.server','--port','8005','--data','lab/results/review-v2-service','--campaign','lab/results/personalized-workflow-20261004/run01']
matching=[]
for entry in Path('/proc').iterdir():
    if not entry.name.isdigit():continue
    try:cmd= (entry/'cmdline').read_bytes().decode().rstrip('\0').split('\0')
    except (OSError,UnicodeError):continue
    if cmd==expected:matching.append(int(entry.name))
if len(matching)!=1:raise RuntimeError('Expected exactly one matching local presentation process')
pid=matching[0]
actual=Path(f'/proc/{pid}/cmdline').read_bytes().decode().rstrip('\0').split('\0')
assert actual==expected,'Unexpected process; no action taken'
with sqlite3.connect(root/'lab/results/review-v2-service/platform.sqlite') as db:
    assert db.execute("SELECT COUNT(*) FROM jobs WHERE state IN ('queued','running')").fetchone()[0]==0,'Active jobs; no restart'
os.kill(pid,signal.SIGINT)
for _ in range(100):
    if not Path(f'/proc/{pid}').exists():break
    time.sleep(.1)
else:raise RuntimeError('Old server did not exit')
dest=root/'lab/results/score-fix-20261007';dest.mkdir(exist_ok=True)
with (dest/'service.log').open('a') as log:
    p=subprocess.Popen(expected,cwd=root,stdout=log,stderr=log,stdin=subprocess.DEVNULL,start_new_session=True,
                       env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
print('Restarted local presentation service:',p.pid)
