"""Prepare a private-upload bundle and an annotation queue, without publishing.

The review queue is not training data. Historical Llama answers are deliberately
excluded: repeating the previous model's text is not a human expert annotation.
"""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent


def prepare(out):
    out = Path(out)
    if out.exists():
        raise FileExistsError('Choose a new preparation directory')
    out.mkdir(parents=True)
    examples = [json.loads(x) for x in (ROOT/'docs/EXEMPLES_CONVERSATIONS_16_20261008.jsonl').read_text(encoding='utf-8').splitlines()]
    diagnostic = [r for r in examples if r['idea_id'] in ('1.01', '2.02', '2.03')]
    smoke = out/'fictional-smoke-splits'; smoke.mkdir()
    for index, split in enumerate(('train', 'validation', 'test')):
        (smoke/(split+'.jsonl')).write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in diagnostic[index*2:index*2+2]), encoding='utf-8')
    campaign = ROOT/'lab/results/personalized-workflow-20261004/run01'
    inputs = json.loads((campaign/'inputs.json').read_text(encoding='utf-8'))
    provenance = json.loads((campaign/'provenance.json').read_text(encoding='utf-8'))
    queue = []
    for aid in ('1.01', '2.02', '2.03'):
        p = inputs[aid]
        queue.append({'sample_id': 'lab-review-'+aid, 'idea_id': aid,
            'family_id': 'same-historical-redis-incident',
            'source_artifact': str((campaign/'inputs.json').relative_to(ROOT))+'#'+aid,
            'decision_at': p['decision_at'], 'input': p, 'provenance': provenance[aid],
            'review_status': 'pending', 'human_answer': None, 'training_approved': False,
            'note': 'Related views of one incident; keep together. Mixed fields are not observed facts.'})
    (out/'annotation_queue.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in queue), encoding='utf-8')
    for name in ('IDP_QLORA_KAGGLE.ipynb', 'README.md', 'requirements.txt', 'train_qlora.py'):
        shutil.copyfile(HERE/name, out/name)
    manifest = {'training_executed': False, 'expert_validated': False, 'credentials_included': False,
        'fictional_smoke_rows': 6, 'pending_annotation_rows': len(queue),
        'independent_real_incident_families': 1,
        'blocking_conditions': ['Kaggle authentication not verified', 'Hugging Face gated access not confirmed',
                                'Insufficient independently reviewed training/validation/test data'],
        'files': {str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest() for p in out.rglob('*') if p.is_file()}}
    (out/'preparation_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return manifest


def configure(username, datasets=()):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', username):
        raise ValueError('Invalid Kaggle username')
    for item in datasets:
        if not re.fullmatch(r'[a-zA-Z0-9_-]+/[a-zA-Z0-9_-]+', item):
            raise ValueError('Expected dataset owner/slug')
    target = HERE/'kernel-metadata.json'
    if target.exists():
        raise FileExistsError('Existing metadata preserved')
    value = {'id': username+'/idp-llama-qlora', 'title': 'IDP Llama QLoRA',
        'code_file': 'IDP_QLORA_KAGGLE.ipynb', 'language': 'python', 'kernel_type': 'notebook',
        'is_private': True, 'enable_gpu': True, 'enable_internet': True,
        'dataset_sources': list(datasets), 'competition_sources': [], 'kernel_sources': []}
    target.write_text(json.dumps(value, indent=2), encoding='utf-8')
    return {'metadata_created': True, 'private': True, 'remote_submission': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out')
    parser.add_argument('--username')
    parser.add_argument('--dataset', action='append', default=[])
    args = parser.parse_args()
    if args.username:
        print(json.dumps(configure(args.username, args.dataset)))
    elif args.out:
        result = prepare(args.out)
        print(json.dumps({k: v for k, v in result.items() if k != 'files'}))
    else:
        parser.error('Specify --out or --username')
