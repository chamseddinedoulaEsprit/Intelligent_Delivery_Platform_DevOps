"""Local append-only journal with redaction, idempotency and integrity checking."""
import json
import os
import time
from pathlib import Path
from .validation import digest


def redact(value):
    if isinstance(value,dict):
        return {k:('[REDACTED]' if any(s in k.lower() for s in ('password','secret','token','authorization','api_key')) else redact(v)) for k,v in value.items()}
    if isinstance(value,list):return [redact(v) for v in value]
    return value


def verify(rows):
    prev='0'*64
    for i,row in enumerate(rows):
        body={k:v for k,v in row.items() if k!='hash'}
        if body['sequence']!=i or body['previous_hash']!=prev or digest(body)!=row['hash']:raise ValueError('Audit integrity failure')
        prev=row['hash']
    return prev


def append(path,event,at):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if not isinstance(event,dict) or not event.get('id'):raise ValueError('Audit event requires an id')
    clean=redact(event)
    # Free-text log bodies are deliberately excluded; structured metadata only.
    clean={k:v for k,v in clean.items() if k not in ('logs','raw_text','prompt')}
    lock=path.with_suffix(path.suffix+'.lock');deadline=time.monotonic()+5
    while True:
        try:fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);break
        except FileExistsError:
            if time.monotonic()>deadline:raise TimeoutError('Audit journal locked')
            time.sleep(.05)
    try:
        rows=[json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []
        previous=verify(rows)
        for row in rows:
            if row['event']['id']==event['id']:
                if row['event']!=clean:raise ValueError('Audit event ID conflict')
                return {'entry':row,'duplicate':True,'integrity_verified':True}
        body={'sequence':len(rows),'previous_hash':previous,'event':clean,'recorded_at':at}
        row={**body,'hash':digest(body)}
        with path.open('a',encoding='utf-8') as f:
            f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
        return {'entry':row,'duplicate':False,'integrity_verified':True}
    finally:
        os.close(fd);lock.unlink()
