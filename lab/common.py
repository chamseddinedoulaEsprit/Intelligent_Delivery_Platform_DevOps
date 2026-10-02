from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'lab'
APP = ROOT/'voting-app'
WORK = LAB/'worktree'
PRIVATE = LAB/'controller'
RUNS = LAB/'runs'
BATCH = os.environ.get('IDP_LAB_BATCH', '')
if BATCH and not re.fullmatch(r'[A-Za-z0-9_-]+', BATCH):
    raise ValueError('IDP_LAB_BATCH must be a safe directory name')
RESULTS = LAB/'results'/BATCH if BATCH else LAB/'results'
PROJECT = 'idp-voting-lab'


def utc(): return datetime.now(timezone.utc).isoformat()


def save(path, value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding='utf-8')


def read(path): return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def command(args, timeout=120, cwd=ROOT):
    started=utc();clock=time.perf_counter()
    try:
        p=subprocess.run([str(x) for x in args],cwd=cwd,capture_output=True,encoding='utf-8',errors='replace',timeout=timeout)
        return dict(command=[str(x) for x in args],started_at=started,finished_at=utc(),duration_seconds=time.perf_counter()-clock,
                    status='passed' if p.returncode==0 else 'failed',returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)
    except (subprocess.TimeoutExpired,OSError) as e:
        output=getattr(e,'stdout',None) or ''
        if isinstance(output,bytes):output=output.decode('utf-8',errors='replace')
        return dict(command=[str(x) for x in args],started_at=started,finished_at=utc(),duration_seconds=time.perf_counter()-clock,
                    status='blocked' if isinstance(e,OSError) else 'timeout',returncode=None,stdout=output,stderr=str(e))


def docker(*args, timeout=120):
    # Use the engine selected by the execution environment/context/DOCKER_HOST.
    return command(['docker',*args],timeout)


def compose(*args, timeout=120):
    return docker('compose','--project-name',PROJECT,'--file',str(LAB/'compose.json'),*args,timeout=timeout)
