"""Combine reviewed public-source annotations into a shared Qwen SFT corpus."""
import argparse
import json
import tempfile
from pathlib import Path
from training_kaggle.build_reviewed_corpus import build


def assemble(inputs, out):
    rows, repositories, fingerprints = [], {}, {}
    for source in inputs:
        for line in Path(source).read_text(encoding='utf-8-sig').splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            split, repo = row.get('split'), row.get('repository_id')
            if not repo:
                raise ValueError('Canonical repository_id required')
            if repo in repositories and repositories[repo] != split:
                raise ValueError('Repository crosses partitions: ' + repo)
            repositories[repo] = split
            prompt = json.dumps(row.get('messages', [])[:-1], sort_keys=True)
            if prompt in fingerprints and fingerprints[prompt] != split:
                raise ValueError('Duplicate prompt crosses partitions')
            fingerprints[prompt] = split
            rows.append(row)
    destination = Path(out)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        merged = Path(temporary) / 'reviewed.jsonl'
        merged.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf-8')
        return build(merged, destination)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', action='append', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(assemble(args.input, args.out), indent=2))
