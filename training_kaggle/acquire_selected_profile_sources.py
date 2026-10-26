"""Acquire bounded immutable upstream artifacts for the active portfolio.

Downloads are source snapshots, not SFT admissions or human-reviewed labels.
Never fetch existing reserved Defects4J cohorts or local authentication files.
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
import requests

REPOS = {
    'postmortems': ('icco/postmortems', ['1.07']),
    'checkov': ('bridgecrewio/checkov', ['3.05']),
    'ci-datasets': ('elbaum/CI-Datasets', ['1.02', '4.04']),
    'lrts': ('lrtsuser/LRTS', ['1.01', '1.02', '4.04']),
}


def get(url, limit=12_000_000):
    with requests.get(url, timeout=60, stream=True) as response:
        response.raise_for_status()
        content = bytearray()
        for chunk in response.iter_content(65536):
            content.extend(chunk)
            if len(content) > limit:
                raise ValueError('Bounded acquisition exceeded byte limit')
        return bytes(content)


def wanted(name, path):
    lower = path.lower()
    if '/' not in path and lower.startswith(('readme', 'license', 'copying')):
        return True
    if name == 'postmortems':
        return path.startswith('data/') and path.endswith('.md')
    if name == 'checkov':
        return path.startswith('tests/terraform/checks/resource/aws/') and path.endswith('.tf') and any(
            s in lower for s in ('securitygroupunrestrictedingress22', 's3bucketpublicaccess', 's3bucketencryption'))
    if name == 'ci-datasets':
        return path.endswith(('.csv', '.json'))
    if name == 'lrts':
        return path.endswith('.csv') and 'metadata' in lower
    return False


def acquire(out, max_files=300):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    records = []
    for name, (repo, profiles) in REPOS.items():
        folder = out / name
        folder.mkdir()
        record = {'source': name, 'repository': repo, 'profiles': profiles, 'files': [],
                  'training_approved': False, 'human_review': 'not_performed'}
        try:
            info = json.loads(get('https://api.github.com/repos/' + repo))
            commit = json.loads(get('https://api.github.com/repos/' + repo + '/commits/' + info['default_branch']))
            revision = commit['sha']
            record.update(revision=revision, commit_date=commit['commit']['committer']['date'],
                          license_spdx=(info.get('license') or {}).get('spdx_id'))
            tree = json.loads(get('https://api.github.com/repos/' + repo + '/git/trees/' + revision + '?recursive=1'))
            if tree.get('truncated'):
                raise ValueError('Incomplete upstream tree')
            paths = [r['path'] for r in tree['tree'] if r['type'] == 'blob' and wanted(name, r['path'])]
            # Preserve documentation first, then deterministic artifact order.
            paths.sort(key=lambda p: ('/' in p, p))
            record['matching_files'] = len(paths)
            for path in paths[:max_files]:
                relative = PurePosixPath(path)
                if relative.is_absolute() or '..' in relative.parts:
                    raise ValueError('Unsafe upstream path')
                url = 'https://raw.githubusercontent.com/' + repo + '/' + revision + '/' + path
                target = folder.joinpath(*relative.parts)
                blob = get(url)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(blob)
                record['files'].append({'path': path, 'sha256': hashlib.sha256(blob).hexdigest(),
                                        'bytes': len(blob), 'url': url})
            record['status'] = 'snapshot_acquired_not_admitted'
        except Exception as error:
            record.update(status='acquisition_incomplete', error_type=type(error).__name__, error=str(error))
        (folder / 'source.json').write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
        records.append(record)
        print(name + ': ' + record['status'] + ', files=' + str(len(record['files'])), flush=True)
    report = {'acquired_at': datetime.now(timezone.utc).isoformat(), 'sources': records,
              'training_executed': False, 'expert_validated': False,
              'limits': ['Public postmortem enrichment is not human causal annotation.',
                         'CI duration/test outcomes do not supply a measured pipeline dependency DAG.',
                         'Coverage requires actual execution against the same source revision.',
                         'Scanner fixtures are not production incidents.']}
    (out / 'inventory.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'SHA256.json').write_text(json.dumps({str(p.relative_to(out)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(out.rglob('*')) if p.is_file()}, indent=2), encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    result = acquire(args.out)
    if any(s['status'] == 'acquisition_incomplete' for s in result['sources']):
        raise SystemExit(1)
