"""Write a deletion plan for byte-verified duplicate downloads; never delete files."""
import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT/'training_kaggle/results'
MODELS = (
    ('profile107-gguf-completed-v3-20261012/ollama-profile107-gitbugs-v3-q4km/idp-profile107-gitbugs-v3-q4_k_m.gguf',
     '6416a8b17de616dc9eeff9b2716dfe551fa84039020340de82fbd7fa6d69475c'),
    ('profile305-gguf-completed-v1-20261012/ollama-profile305-iac-v2-q4km/idp-profile305-iac-v2-q4_k_m.gguf',
     'b185fd5dd74345417adf0b0c71de05849c08357abe67de79887b4b8d05198606'),
    ('profile403-gguf-completed-v1-20261012/ollama-profile403-nab-v1-q4km/idp-profile403-nab-v1-q4_k_m.gguf',
     '7caca31c95a4db69d7c4afad4d24a866334061848d7e049fd084cd94c7cd08ef'),
)


def safe(path):
    path=Path(path)
    resolved=path.resolve(strict=True)
    if not resolved.is_relative_to(ROOT) or resolved!=path.absolute() or not resolved.is_file():
        raise ValueError('Expected regular file within repository: '+str(path))
    return resolved


def sha(path):
    with safe(path).open('rb') as source:
        return hashlib.file_digest(source,'sha256').hexdigest()


def segment_hash(path,start,length):
    h=hashlib.sha256()
    with safe(path).open('rb') as source:
        source.seek(start)
        while length:
            chunk=source.read(min(length,8*1024*1024))
            if not chunk: raise ValueError('Source range exceeds file')
            h.update(chunk)
            length-=len(chunk)
    return h.hexdigest()


def main():
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=ROOT/'artifacts'/('storage-cleanup-'+stamp)
    out.mkdir(parents=True,exist_ok=False)
    removals=[]; retained=[]; skipped=[]
    for relative,expected in MODELS:
        source=safe(RESULTS/relative)
        if sha(source)!=expected: raise ValueError('Complete GGUF differs from recorded checksum')
        retained.append({'path':str(source),'sha256':expected,'bytes':source.stat().st_size,
                         'mtime_ns':source.stat().st_mtime_ns})
        parts=list(source.parent.glob(source.name+'.part-*'))
        prefix=source.parent/'interrupted-download-prefix.bin'
        if prefix.is_file(): parts.append(prefix)
        for part in parts:
            match=re.fullmatch(re.escape(source.name)+r'\.part-(\d+)-(\d+)',part.name)
            if part==prefix: start=0; length=part.stat().st_size
            elif match:
                start,end=map(int,match.groups()); length=end-start+1
            else:
                skipped.append(str(part)); continue
            if length<=0 or part.stat().st_size!=length:
                skipped.append(str(part)); continue
            measured=sha(part)
            if measured!=segment_hash(source,start,length):
                skipped.append(str(part)); continue
            removals.append({'path':str(safe(part)),'bytes':length,'sha256':measured,
                             'reason':'Exact byte range duplicated in retained complete GGUF',
                             'retained_source':str(source),'range_start':start,'range_length':length})
    # The installed/importable v5 remains canonical; delete v3 only if identical.
    v5=safe(RESULTS/'qwen3-base-gguf-kaggle-output-v5-downloaded-20261012/ollama-qwen3-base-q4km-rerun-v5/qwen3-4b-instruct-2507-bf16-q4_k_m.gguf')
    expected='f7f98ed2ba0fd75e817b9d5de6cf592caf3da36f6e4d850c8cc907e388b5bdb5'
    if sha(v5)!=expected: raise ValueError('Canonical base checksum mismatch')
    retained.append({'path':str(v5),'sha256':expected,'bytes':v5.stat().st_size,'mtime_ns':v5.stat().st_mtime_ns})
    v3=RESULTS/'qwen3-base-gguf-kaggle-output-v3-20261012/ollama-qwen3-base-q4km-rerun-v3/qwen3-4b-instruct-2507-bf16-q4_k_m.gguf'
    if v3.is_file():
        measured=sha(v3)
        if measured==expected:
            removals.append({'path':str(safe(v3)),'bytes':v3.stat().st_size,'sha256':measured,
                             'reason':'Exact duplicate of retained canonical base GGUF','retained_source':str(v5)})
        else: skipped.append(str(v3))
    plan={'repository':str(ROOT),'created_at':stamp,'retained':retained,'remove':removals,'skipped':skipped,
          'files_to_remove':len(removals),'bytes_to_remove':sum(r['bytes'] for r in removals),
          'disk_free_before':shutil.disk_usage(ROOT).free,
          'preserved':'All logs, generations, manifests, protocols, datasets, adapters, environments and four canonical GGUFs',
          'applied':False}
    path=out/'plan.json'
    path.write_text(json.dumps(plan,indent=2),encoding='utf-8')
    (out/'plan.sha256').write_text(hashlib.sha256(path.read_bytes()).hexdigest(),encoding='utf-8')
    print(json.dumps({'plan':str(path),'files':len(removals),'bytes':plan['bytes_to_remove'],'skipped':skipped}),flush=True)


if __name__=='__main__': main()
