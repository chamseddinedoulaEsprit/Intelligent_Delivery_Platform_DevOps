"""One private Kaggle T4 campaign, 15 isolated contract-pilot adapters.

Sequential subprocesses preserve VRAM. Smoke failure skips full training for
that profile; every error is retained and reported, never replaced with success.
"""
import argparse
import base64
import hashlib
import json
import zlib
from pathlib import Path
from datetime import datetime, timezone

from training_kaggle.profile_campaign import SELECTED, package, sha
from training_kaggle.preflight_profile_tokens import preflight


def build(data, out, tokenizer):
    data, out = Path(data), Path(out)
    manifest = json.loads((data / 'campaign.json').read_text(encoding='utf-8'))
    profiles = [p['profile_id'] for p in manifest['profiles']]
    real = manifest.get('mode') == 'real_sources_only'
    entries = {p['profile_id']: p for p in manifest['profiles']}
    if real and (not profiles or len(profiles) != len(set(profiles)) or not set(profiles) <= set(SELECTED)):
        raise ValueError('Unique selected profiles with admitted real corpora required')
    if not real and (len(profiles) != 15 or set(profiles) != set(SELECTED) - {'1.07'}):
        raise ValueError('Exactly the remaining 15 selected profiles required')
    expected = json.loads((data / 'SHA256.json').read_text(encoding='utf-8'))
    for name, digest in expected.items():
        if sha(data / name) != digest:
            raise ValueError('Source corpus changed: ' + name)
    out.mkdir(parents=True, exist_ok=False)
    bundles, measurements = {}, {}
    for profile in profiles:
        corpus = Path(entries[profile]['data']) if real else data / profile
        benchmark = entries[profile].get('benchmark', False) if real else False
        prepared = out / 'prepared' / profile
        package(corpus, profile, prepared, 'chamsdl', tool_distillation=not real, benchmark=benchmark)
        if real:
            for split in ('train', 'validation', 'test'):
                if any(json.loads(line).get('synthetic') is not False for line in (corpus / (split + '.jsonl')).read_text(encoding='utf-8').splitlines() if line.strip()):
                    raise ValueError('Synthetic observations forbidden in real-source campaign')
        report = preflight(corpus, prepared / 'token-preflight.json', tokenizer)
        if not report['passed']:
            raise ValueError('Prompt budget exceeded: ' + profile)
        measurements[profile] = {'rows': len(report['rows']),
            'max_prompt_tokens': report['max_prompt_tokens'], 'data_sha256': report['data_sha256']}
        print(profile + ': token preflight passed, max=' + str(report['max_prompt_tokens']), flush=True)
        config = json.loads((prepared / 'PREPARATION.json').read_text(encoding='utf-8'))
        if not real and config['supervision'] != 'synthetic_contract_curriculum_not_domain_training':
            raise ValueError('Synthetic scope must remain explicit')
        config.pop('notebook_sha256')
        config.pop('rows')
        files = {**{s + '.jsonl': (corpus / (s + '.jsonl')).read_bytes()
                              for s in ('train', 'validation', 'test')},
            'config.json': json.dumps(config, ensure_ascii=False).encode('utf-8'),
            'provenance_manifest.json': (corpus / 'corpus_manifest.json').read_bytes(),
            'token-preflight.json': json.dumps(report, ensure_ascii=False).encode('utf-8')}
        if benchmark == 'nab_observed_tool':
            files.update({p.relative_to(corpus).as_posix(): p.read_bytes() for p in (corpus / 'upstream').rglob('*') if p.is_file()})
        bundles[profile] = {name: base64.b64encode(content).decode() for name, content in files.items()}
    here = Path(__file__).resolve().parent
    common = {name: base64.b64encode((here / name).read_bytes()).decode()
              for name in ('train_qlora.py', 'train_profile_qlora.py', 'requirements.txt', 'nab_corpus_contract.py')}
    snapshot = {str(p.relative_to(data / 'source-snapshot')): base64.b64encode(p.read_bytes()).decode()
                for p in (data / 'source-snapshot').rglob('*') if p.is_file()}
    blob = base64.b64encode(zlib.compress(json.dumps({'profiles': bundles, 'common': common,
        'source_snapshot': snapshot}, ensure_ascii=False).encode())).decode()
    cells = []
    def add(kind, text):
        cell = {'cell_type': kind, 'metadata': {}, 'id': 'cell-' + str(len(cells)),
                'source': text.splitlines(keepends=True)}
        if kind == 'code':
            cell.update(outputs=[], execution_count=None)
        cells.append(cell)
    add('markdown', '# IDP — 15 adaptateurs pilotes de contrats\n'
        'Scénarios synthétiques, décisions réellement calculées par les outils du projet. '
        'Aucun incident réel annoté, aucune expertise ni efficacité métier démontrée. '
        'Base exacte Qwen 4B, NF4/float16, T4. Aucun déploiement automatique.\n')
    if real:
        cells[0]['source'] = ['# IDP — campagne sur observations réelles\n',
            'Seuls les profils avec un corpus admis sont entraînés. Les profils bloqués sont listés dans le manifeste.\n',
            'Les cibles calculées par outil ne constituent pas une annotation humaine ni une validation métier.\n']
    add('code', 'import os,sys,json,base64,zlib,subprocess,hashlib\nfrom pathlib import Path\n'
        'from datetime import datetime,timezone\nos.environ["CUDA_VISIBLE_DEVICES"]="0"\n'
        'ROOT=Path("/kaggle/working")/("idp-remaining-15-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))\n'
        'ROOT.mkdir(exist_ok=False)\n'
        + f'bundle=json.loads(zlib.decompress(base64.b64decode({blob!r})))\n'
        + 'COMMON=ROOT/"common"\nCOMMON.mkdir()\n'
        + 'for name,content in bundle["common"].items(): (COMMON/name).write_bytes(base64.b64decode(content))\n'
        + 'for name,content in bundle["source_snapshot"].items():\n'
        + '    path=ROOT/"source-snapshot"/name\n    path.parent.mkdir(parents=True,exist_ok=True)\n    path.write_bytes(base64.b64decode(content))\n'
        + 'subprocess.run([sys.executable,"-m","pip","install","-r",str(COMMON/"requirements.txt")],check=True)\n')
    add('code', '''results=[]
for profile,files in bundle['profiles'].items():
    folder=ROOT/profile
    folder.mkdir()
    for name,content in files.items():
        path=folder/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(base64.b64decode(content))
    cfg=json.loads((folder/'config.json').read_text(encoding='utf-8'))
    for split,expected in cfg['data_sha256'].items():
        actual=hashlib.sha256((folder/(split+'.jsonl')).read_bytes()).hexdigest()
        if actual!=expected: raise RuntimeError('Corpus hash mismatch: '+profile+'/'+split)
    command=[sys.executable,str(COMMON/'train_profile_qlora.py'),'--data',str(folder),'--out',str(folder/'results')]
    print('START',profile,flush=True)
    with (folder/'training.log').open('x',encoding='utf-8') as log:
        process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        for line in process.stdout:
            log.write(line); log.flush(); print(profile,line,end='',flush=True)
        code=process.wait()
    record={'profile_id':profile,'returncode':code,'status':'completed' if code==0 else 'failed',
            'supervision':cfg['supervision'],'expert_validated':False,'activated':False}
    if code:
        record['failure_details']=[line for line in (folder/'training.log').read_text(encoding='utf-8').splitlines() if 'Error:' in line][-3:]
    (folder/'process-result.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    results.append(record)
    (ROOT/'campaign-results.json').write_text(json.dumps(results,indent=2),encoding='utf-8')
hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.rglob('*') if p.is_file()}
(ROOT/'SHA256.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
print(json.dumps(results,indent=2))
if any(r['returncode'] for r in results):
    raise RuntimeError('Failed profiles: '+json.dumps([{'profile_id':r['profile_id'],'failure_details':r.get('failure_details',[])} for r in results if r['returncode']]))
''')
    nb = {'nbformat': 4, 'nbformat_minor': 5, 'cells': cells,
        'metadata': {'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}}}
    for cell in cells:
        if cell['cell_type'] == 'code':
            compile(''.join(cell['source']), '<campaign notebook>', 'exec')
    (out / 'training.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'kernel-metadata.json').write_text(json.dumps({'id': 'chamsdl/idp-selected-real-source-qlora' if real else 'chamsdl/idp-selected-15-contract-pilots',
        'title': 'IDP Selected Real Source QLoRA' if real else 'IDP Selected 15 Contract Pilots', 'code_file': 'training.ipynb', 'language': 'python',
        'kernel_type': 'notebook', 'is_private': True, 'enable_gpu': True, 'enable_internet': True,
        'dataset_sources': [], 'competition_sources': [], 'kernel_sources': []}, indent=2), encoding='utf-8')
    result = {'profiles': profiles, 'measurements': measurements, 'supervision': 'real_sources_only' if real else 'synthetic_contract_curriculum_not_domain_training',
              'blocked_profiles': manifest.get('blocked_profiles', []),
              'training_executed': False, 'expert_validated': False, 'notebook_sha256': sha(out / 'training.ipynb'),
              'input_manifest_sha256': sha(data / 'SHA256.json')}
    (out / 'PREPARATION.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    (out / 'SHA256.json').write_text(json.dumps({str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*')) if p.is_file()}, indent=2), encoding='utf-8')
    return result


def submit_existing(out):
    import subprocess
    out = Path(out)
    prep = json.loads((out / 'PREPARATION.json').read_text(encoding='utf-8'))
    metadata = json.loads((out / 'kernel-metadata.json').read_text(encoding='utf-8'))
    real = prep['supervision'] == 'real_sources_only'
    if real and (not prep['profiles'] or not set(prep['profiles']) <= set(SELECTED)):
        raise ValueError('Unexpected real-source scope')
    if not real and (set(prep['profiles']) != set(SELECTED) - {'1.07'} or len(prep['profiles']) != 15):
        raise ValueError('Unexpected campaign scope')
    if not real and prep['supervision'] != 'synthetic_contract_curriculum_not_domain_training':
        raise ValueError('Synthetic scope missing')
    expected_id = 'chamsdl/idp-selected-real-source-qlora' if real else 'chamsdl/idp-selected-15-contract-pilots'
    if metadata['is_private'] is not True or metadata['id'] != expected_id:
        raise ValueError('Private expected kernel required')
    for name, expected in json.loads((out / 'SHA256.json').read_text(encoding='utf-8')).items():
        if sha(out / name) != expected:
            raise ValueError('Prepared artifact changed: ' + name)
    record_path = out / 'SUBMISSION.json'
    if record_path.exists():
        raise FileExistsError('Inspect existing submission; do not duplicate')
    command = ['kaggle', 'kernels', 'push', '-p', str(out), '--accelerator', 'NvidiaTeslaT4']
    record = {'submitted_at': datetime.now(timezone.utc).isoformat(), 'command': command,
              'status': 'submission_started_execution_unknown', 'expert_validated': False}
    record_path.write_text(json.dumps(record, indent=2), encoding='utf-8')
    run = subprocess.run(command, capture_output=True, text=True, timeout=180)
    record.update(returncode=run.returncode, stdout=run.stdout, stderr=run.stderr,
                  status='push_success_execution_not_verified' if not run.returncode else 'push_failed')
    record_path.write_text(json.dumps(record, indent=2), encoding='utf-8')
    if run.returncode:
        raise RuntimeError('Submission failed; inspect SUBMISSION.json')
    return record


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data'); parser.add_argument('--out', required=True)
    parser.add_argument('--tokenizer')
    parser.add_argument('--submit-existing', action='store_true')
    args = parser.parse_args()
    if args.submit_existing:
        print(json.dumps(submit_existing(args.out), indent=2))
    else:
        if not args.data or not args.tokenizer:
            parser.error('--data and --tokenizer required for preparation')
        result = build(args.data, args.out, args.tokenizer)
        print(json.dumps({'profiles': len(result['profiles']), 'training_executed': False}))
