"""Import an existing verified GGUF locally; activate 4.04 only after one strict smoke."""
import argparse
import hashlib
import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from jsonschema import Draft202012Validator
from explainer_core.llm_client import parse_object
from lab.llm import OllamaClient
from .profile_404 import ACTIVATION, TAG, SCHEMA, SYSTEM, NEXT_CHECK

ROOT = Path(__file__).resolve().parents[1]
REVISION = 'cdbee75f17c01a7cc42f958dc650907174af0554'
GGUF_SHA256 = 'f7f98ed2ba0fd75e817b9d5de6cf592caf3da36f6e4d850c8cc907e388b5bdb5'
DEFAULT_EXPORT = ROOT / 'training_kaggle/results/qwen3-base-gguf-kaggle-output-v5-downloaded-20261012/ollama-qwen3-base-q4km-rerun-v5'


def install(export):
    audit = ROOT / 'artifacts' / ('profile404-base-install-' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    audit.mkdir(parents=True, exist_ok=False)
    try:
        if ACTIVATION.exists():
            raise FileExistsError('Activation receipt already exists; preserve it and inspect before replacing')
        export = Path(export).resolve()
        manifest = json.loads((export/'manifest.json').read_text(encoding='utf-8'))
        if (manifest.get('model_revision') != REVISION or manifest.get('adapter_included') is not False
                or manifest.get('quantization') != 'Q4_K_M' or manifest.get('gguf_sha256') != GGUF_SHA256):
            raise ValueError('Expected exact base revision, no adapter, and pinned Q4_K_M hash')
        weights = export / 'qwen3-4b-instruct-2507-bf16-q4_k_m.gguf'
        with weights.open('rb') as source:
            measured = hashlib.file_digest(source, 'sha256').hexdigest()
        if measured != GGUF_SHA256:
            raise ValueError('GGUF checksum mismatch')
        executable = shutil.which('ollama')
        if executable is None:
            raise RuntimeError('Ollama executable absent; run this command inside the application Ubuntu environment')
        modelfile = audit/'Modelfile'
        modelfile.write_text('FROM ' + json.dumps(str(weights)) + '\nPARAMETER temperature 0\nPARAMETER seed 42\n', encoding='utf-8')
        imported = subprocess.run([executable,'create',TAG,'-f',str(modelfile)], capture_output=True, text=True, timeout=900)
        (audit/'import.json').write_text(json.dumps({'returncode':imported.returncode,'stdout':imported.stdout,'stderr':imported.stderr}),encoding='utf-8')
        if imported.returncode:
            raise RuntimeError('Local import failed; no activation')
        client = OllamaClient()
        item = next(m for m in client.request('/api/tags',timeout=10)['models'] if m['name']==TAG)
        # Hand-written integration fixture, outside all evaluation cohorts.
        context = {'task':'4.04','evidence_id':'manual-integration-404',
            'computed':{'status':'computed','decision':'descriptive',
                'data':{'cohorts':{'manual':{'count':2,'statuses':{'success':1,'failed':1},
                         'failure_rate_excluding_cancelled':0.5,'median_duration_min':1.5}},
                        'excluded':[],'other_counts':{}},
                'limitations':['Manual integration smoke, no production trend.'],
                'required':[],'authorizes_execution':False},
            'source':'manual_integration_smoke',
            'objective':'Expliquer le calcul borné fourni, sans prédiction ni cause confirmée.'}
        payload = {'model':TAG,'stream':False,'keep_alive':0,'format':SCHEMA,
            'options':{'temperature':0,'seed':42,'num_ctx':2048,'num_predict':512},
            'messages':[{'role':'system','content':SYSTEM},{'role':'user','content':json.dumps(context,ensure_ascii=False)}]}
        (audit/'request.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
        response = client.chat(payload,timeout=300)
        (audit/'response.json').write_text(json.dumps(response,ensure_ascii=False,indent=2),encoding='utf-8')
        if response.get('done_reason') == 'length':
            raise ValueError('Truncated local smoke; no retry or repair')
        value = parse_object(response['message']['content'])
        Draft202012Validator(SCHEMA).validate(value)
        if value['decision']!='descriptive' or value['evidence_ids']!=[context['evidence_id']] or value['next_check']!=NEXT_CHECK:
            raise ValueError('Smoke decision or references mismatch; no activation')
        after = next(m for m in client.request('/api/tags',timeout=10)['models'] if m['name']==TAG)
        if not item.get('digest') or after.get('digest') != item['digest']:
            raise ValueError('Model changed during smoke')
        receipt = {'enabled':True,'model':TAG,'model_digest':item['digest'],'smoke_passed':True,
            'revision':REVISION,'gguf_sha256':GGUF_SHA256,'weights_fine_tuned':False,
            'generated_tokens':response.get('eval_count'),'stop_reason':response.get('done_reason'),
            'status':'prototype','semantic_review':'not_performed','independent_performance_validated':False,
            'audit_directory':str(audit),'activated_at':datetime.now(timezone.utc).isoformat()}
        (audit/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
        ACTIVATION.parent.mkdir(parents=True, exist_ok=True)
        with ACTIVATION.open('x',encoding='utf-8') as target:
            json.dump(receipt,target,indent=2)
        return receipt
    except Exception as exc:
        (audit/'failure.json').write_text(json.dumps({'error':str(exc),'activated':False}),encoding='utf-8')
        raise


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export',default=str(DEFAULT_EXPORT))
    print(json.dumps(install(parser.parse_args().export),indent=2))
