"""Consolidate the four project Qwen models into the current Ubuntu Ollama server."""
import hashlib
import json
import os
import platform
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from lab.llm import OllamaClient

ROOT = Path(__file__).resolve().parents[1]
SERVER = 'http://127.0.0.1:11434'
RECEIPTS = (
    ('idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m', 'lab/local-profile-107/activation.json'),
    ('idp-qwen3-iac-305:contract-v2-q4_k_m', 'lab/local-profile-305/activation.json'),
    ('idp-qwen3-anomaly-403:nab-v1-q4_k_m', 'lab/local-profile-403/install-20261012T195003518695Z/receipt.json'),
    ('idp-qwen3-code-localization-base:q4_k_m', 'lab/local-profile-404/activation.json'),
)


def missing_models(plan, installed):
    """Never overwrite an existing tag whose digest differs from its receipt."""
    pending = []
    for item in plan:
        current = installed.get(item['model'])
        if current is not None and current != item['digest']:
            raise ValueError('Existing tag differs from recorded digest: ' + item['model'])
        if current is None:
            pending.append(item)
    return pending


def prepare(root=ROOT):
    """Check all source GGUFs and fixed Modelfiles before the first import."""
    root = Path(root).resolve()
    plan = []
    for tag, relative in RECEIPTS:
        receipt = json.loads((root/relative).read_text(encoding='utf-8'))
        digest = receipt.get('model_digest') or receipt.get('digest')
        if receipt.get('model') != tag or not digest or not receipt.get('gguf_sha256'):
            raise ValueError('Incomplete receipt: ' + relative)
        audit = Path(receipt['audit_directory']).resolve()
        if not audit.is_relative_to(root):
            raise ValueError('Original audit must be inside repository')
        modelfile = audit/'Modelfile'
        lines = modelfile.read_text(encoding='utf-8').splitlines()
        if not lines or not lines[0].startswith('FROM '):
            raise ValueError('Missing original FROM')
        # Saved installers emitted a JSON-quoted absolute Linux filename.
        weights = Path(json.loads(lines[0][5:])).resolve()
        if not weights.is_relative_to(root) or weights.suffix != '.gguf':
            raise ValueError('GGUF must be inside repository')
        if any(line.strip() and not line.startswith('PARAMETER ') for line in lines[1:]):
            raise ValueError('Unexpected directive in saved Modelfile')
        with weights.open('rb') as source:
            actual = hashlib.file_digest(source,'sha256').hexdigest()
        if actual != receipt['gguf_sha256']:
            raise ValueError('GGUF checksum mismatch: ' + tag)
        plan.append({'model':tag,'digest':digest,'gguf_sha256':actual,
                     'modelfile':str(modelfile),'receipt':relative})
    return plan


def consolidate():
    if platform.system() != 'Linux':
        raise RuntimeError('Run inside Ubuntu; this command does not change Windows Ollama')
    executable = shutil.which('ollama')
    if not executable:
        raise RuntimeError('Ollama executable missing; no installation attempted')
    audit = ROOT/'artifacts'/('ollama-consolidation-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    audit.mkdir(parents=True,exist_ok=False)
    try:
        client = OllamaClient(SERVER)
        before = client.request('/api/tags',timeout=10)
        (audit/'before.json').write_text(json.dumps(before,indent=2),encoding='utf-8')
        plan = prepare()
        (audit/'plan.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
        pending = missing_models(plan,{m['name']:m.get('digest') for m in before.get('models',[])})
        env = dict(os.environ,OLLAMA_HOST=SERVER)
        for index,item in enumerate(pending):
            result = subprocess.run([executable,'create',item['model'],'-f',item['modelfile']],
                                    env=env,capture_output=True,text=True,timeout=900)
            (audit/f'import-{index}.json').write_text(json.dumps({'model':item['model'],
                'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr}),encoding='utf-8')
            if result.returncode:
                raise RuntimeError('Import failed: ' + item['model'] + '; partial imports retained')
            current = {m['name']:m.get('digest') for m in client.request('/api/tags',timeout=10).get('models',[])}
            if current.get(item['model']) != item['digest']:
                raise ValueError('Imported digest differs: ' + item['model'] + '; no receipt changed')
        after = client.request('/api/tags',timeout=10)
        (audit/'after.json').write_text(json.dumps(after,indent=2),encoding='utf-8')
        if missing_models(plan,{m['name']:m.get('digest') for m in after.get('models',[])}):
            raise RuntimeError('Consolidation incomplete')
        receipt = {'server':SERVER,'verified_models':[p['model'] for p in plan],
                   'imported_models':[p['model'] for p in pending], 'generations':0,
                   'deleted_models':0,'activation_receipts_changed':False,'audit':str(audit)}
        (audit/'completed.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
        return receipt
    except Exception as exc:
        (audit/'failure.json').write_text(json.dumps({'error':str(exc),'partial_imports_preserved':True}),encoding='utf-8')
        raise


if __name__ == '__main__':
    print(json.dumps(consolidate(),indent=2))
