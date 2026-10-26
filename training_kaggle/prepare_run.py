"""Prepare an isolated private Kaggle submission without credentials.

Never submits automatically. Fictional smoke training must be explicit.
"""
import argparse
import json
from pathlib import Path

from training_kaggle.build_notebook import build


def prepare(destination, *, lab_smoke=False, dataset=None, data_root=None):
    if lab_smoke and (dataset or data_root):
        raise ValueError('Choose smoke data or a reviewed dataset, not both')
    if not lab_smoke and not (dataset and data_root):
        raise ValueError('Reviewed training requires dataset and data_root')
    if data_root and not data_root.startswith('/kaggle/input/'):
        raise ValueError('data_root must be inside /kaggle/input/')
    if dataset and (len(dataset.split('/')) != 2 or any(not p for p in dataset.split('/'))):
        raise ValueError('Expected dataset owner/slug')
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError('Choose a new directory to preserve previous runs')
    build()
    here = Path(__file__).resolve().parent
    notebook = json.loads((here/'IDP_QLORA_KAGGLE.ipynb').read_text(encoding='utf-8'))
    changed = 0
    for cell in notebook['cells']:
        source = ''.join(cell['source'])
        if 'DATA_ROOT = None\nLAB_SMOKE = False\n' in source:
            source = source.replace('DATA_ROOT = None\nLAB_SMOKE = False\n',
                                    f'DATA_ROOT = {data_root!r}\nLAB_SMOKE = {lab_smoke!r}\n')
            cell['source'] = source.splitlines(keepends=True)
            changed += 1
    if changed != 1:
        raise ValueError('Notebook configuration cell not uniquely identified')
    metadata = json.loads((here/'kernel-metadata.json').read_text(encoding='utf-8'))
    metadata.update(id='chamsdl/idp-qwen3-qlora-machinery-test' if lab_smoke else 'chamsdl/idp-qwen3-qlora',
                    title='IDP Qwen3 QLoRA Machinery Test' if lab_smoke else 'IDP Qwen3 QLoRA',
                    is_private=True, enable_gpu=True, dataset_sources=[dataset] if dataset else [])
    destination.mkdir(parents=True)
    (destination/'IDP_QLORA_KAGGLE.ipynb').write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding='utf-8')
    (destination/'kernel-metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    (destination/'PREPARATION.json').write_text(json.dumps({
        'training_executed': False, 'expert_validated': False,
        'lab_smoke': lab_smoke, 'credentials_embedded': False,
        'model': 'Qwen/Qwen3-4B-Instruct-2507',
        'requires': ['Internet access to public Qwen weights', 'Kaggle GPU quota'],
    }, indent=2), encoding='utf-8')
    return destination


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--lab-smoke', action='store_true')
    parser.add_argument('--dataset')
    parser.add_argument('--data-root')
    args = parser.parse_args()
    print(prepare(args.out, lab_smoke=args.lab_smoke, dataset=args.dataset, data_root=args.data_root))
