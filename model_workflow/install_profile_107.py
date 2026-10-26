"""Run on Ubuntu: verify exported GGUF, import, smoke-test, then enable ONLY 1.07."""
import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from jsonschema import Draft202012Validator
from lab.llm import OllamaClient
from .profile_107 import ACTIVATION, SCHEMA, SYSTEM, TAG

BASE_REVISION = 'cdbee75f17c01a7cc42f958dc650907174af0554'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def install(directory):
    directory = Path(directory).resolve()
    manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
    if (manifest.get('model_revision') != BASE_REVISION or manifest.get('adapter_included') is not True
            or manifest.get('profile_id') != '1.07' or manifest.get('quantization') != 'Q4_K_M'
            or manifest.get('smoke_test_returncode') != 0):
        raise ValueError('Expected verified fine-tuned 1.07 export, not the base GGUF')
    prep = Path(__file__).resolve().parents[1] / 'training_kaggle/submission-profile107-gguf-v1-20261012/PREPARATION.json'
    expected = json.loads(prep.read_text(encoding='utf-8'))['adapter_sha256']
    if manifest.get('adapter_sha256') != expected:
        raise ValueError('Export adapter fingerprint mismatch')
    gguf = (directory / manifest['gguf_file']).resolve()
    if not gguf.is_relative_to(directory) or not gguf.is_file() or sha(gguf) != manifest['gguf_sha256']:
        raise ValueError('GGUF path/hash mismatch')
    client = OllamaClient()
    client.request('/api/version', timeout=5)
    tags = client.request('/api/tags', timeout=5).get('models', [])
    if any(m.get('name') == TAG for m in tags):
        raise FileExistsError('Distinct 1.07 tag already exists; inspect its receipt rather than overwrite')
    # Timestamped audit files; do not overwrite past import/smoke attempts.
    timestamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    audit = ACTIVATION.parent / ('install-' + timestamp)
    audit.mkdir(parents=True, exist_ok=False)
    modelfile = audit / 'Modelfile'
    modelfile.write_text('FROM ' + json.dumps(str(gguf)) + '\nPARAMETER temperature 0\nPARAMETER seed 42\nPARAMETER num_ctx 2048\nPARAMETER num_predict 512\n', encoding='utf-8')
    run = subprocess.run(['ollama', 'create', TAG, '-f', str(modelfile)], capture_output=True, text=True, timeout=900)
    (audit / 'import.json').write_text(json.dumps({'returncode': run.returncode, 'stdout': run.stdout, 'stderr': run.stderr}, ensure_ascii=False, indent=2), encoding='utf-8')
    if run.returncode:
        raise RuntimeError('Ollama import failed; audit retained, profile not enabled')
    # Manual technical example, outside every benchmark or training corpus.
    context = {'task': '1.07', 'query_text': 'Le job ne trouve pas le fichier settings-local.ini.',
        'query_summary_was_capped': False,
        'documents': [{'id': 'manual-install-smoke', 'text': 'Un job précédent ne trouvait pas settings-local.ini.',
            'summary_was_capped': False, 'created': '2026-01-01T00:00:00Z'}]}
    request = {'model': TAG, 'stream': False, 'think': False, 'keep_alive': 0,
        'options': {'temperature': 0, 'seed': 42, 'num_ctx': 2048, 'num_predict': 512},
        'messages': [{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': json.dumps(context, ensure_ascii=False)}]}
    (audit / 'smoke-request.json').write_text(json.dumps(request, ensure_ascii=False, indent=2), encoding='utf-8')
    response = client.chat(request, timeout=300)
    (audit / 'smoke-response.json').write_text(json.dumps(response, ensure_ascii=False, indent=2), encoding='utf-8')
    if response.get('done_reason') == 'length':
        raise ValueError('Smoke truncated; profile not enabled, response retained')
    value = json.loads(response['message']['content'])
    Draft202012Validator(SCHEMA).validate(value)
    if set(value['evidence_ids']) - {'manual-install-smoke'} or (value['decision'] == 'retrieved' and not value['evidence_ids']):
        raise ValueError('Smoke references invalid; profile not enabled')
    installed = next(m for m in client.request('/api/tags', timeout=5)['models'] if m['name'] == TAG)
    receipt = {'enabled': True, 'model': TAG, 'model_digest': installed['digest'],
        'gguf_sha256': manifest['gguf_sha256'], 'adapter_sha256': expected,
        'status': 'prototype', 'expert_validated': False, 'local_accuracy_validated': False,
        'installed_at': datetime.now(timezone.utc).isoformat(), 'audit_directory': str(audit)}
    temporary = ACTIVATION.with_suffix('.tmp')
    temporary.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')
    temporary.replace(ACTIVATION)
    return receipt


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export', required=True)
    print(json.dumps(install(parser.parse_args().export), ensure_ascii=False, indent=2))
