"""Build approved multitask splits; never converts pending labels to truth."""
import argparse
import hashlib
import json
from pathlib import Path
from training_kaggle.train_qlora import inspect_splits

from delivery_agents.catalog import SPECS
SELECTED = {aid for aid, spec in SPECS.items() if spec.selection == 'selected'}


def build(source, destination):
    source, destination = Path(source), Path(destination)
    if destination.exists():
        raise FileExistsError('Preserve previous corpus')
    rows = [json.loads(s) for s in source.read_text(encoding='utf-8').splitlines() if s.strip()]
    splits = {name: [] for name in ('train', 'validation', 'test')}
    for row in rows:
        if row.get('idea_id') not in SELECTED:
            raise ValueError('Unknown or unselected idea')
        if row.get('review_status') != 'approved' or not row.get('reviewer'):
            raise ValueError('Pending annotation or missing reviewer')
        if row.get('data_license_review') != 'approved' or row.get('privacy_review') != 'approved':
            raise ValueError('License and privacy review required')
        if row.get('split') not in splits:
            raise ValueError('Freeze explicit train/validation/test allocation before training')
        answer = json.loads(row['messages'][-1]['content'])
        if answer.get('authorizes_execution') is not False:
            raise ValueError('Training targets must never authorize execution')
        splits[row['split']].append(row)
    # Validate in a temporary sibling before publishing a corpus directory.
    import tempfile
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        root = Path(temporary)
        for name, part in splits.items():
            (root/(name+'.jsonl')).write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in part), encoding='utf-8')
        inspect_splits(root)
        destination.mkdir()
        for p in root.iterdir():
            (destination/p.name).write_bytes(p.read_bytes())
    manifest = {'input_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'model': 'Qwen/Qwen3-4B-Instruct-2507', 'rows': {k:len(v) for k,v in splits.items()},
        'ideas_present': sorted({r['idea_id'] for r in rows}),
        'ideas_missing': sorted(SELECTED-{r['idea_id'] for r in rows}),
        'training_executed': False, 'expert_validated': False,
        'note': 'Approval metadata is an assertion; inspect referenced artifacts independently.'}
    (destination/'corpus_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    return manifest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.source, args.out), indent=2))
