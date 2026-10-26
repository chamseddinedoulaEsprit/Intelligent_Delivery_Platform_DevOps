"""Read-only, pinned small source metadata. Never downloads bulk telemetry."""
import argparse
import concurrent.futures
import json
from pathlib import Path
import requests
from .common import sha, save

REPOSITORIES = {'GHALogs': ('D2KLab/gha-dataset', 'f1cc6685cb58585eb0c619ea01b06c25bb10e131'),
                'OpenRCA': ('microsoft/OpenRCA', 'c1bd4af7f635171a1c31cdd567c07d698dff6abc'),
                'AIOpsLab': ('microsoft/AIOpsLab', 'ccf08d0d1d5fa5b30f120e2e8549662d44411b35'),
                'cfgdrift': ('Dongzhiyu0402/cfgdrift', '3a9345ec2f0d251b6eaaacbdd2976cd512452b06')}


def collect(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    def one(item):
        name, (repo, revision) = item
        entries = []
        folder = out / name; folder.mkdir()
        for file in ('README.md', 'LICENSE', 'LICENSE.md'):
            url = f'https://raw.githubusercontent.com/{repo}/{revision}/{file}'
            try:
                response = requests.get(url, timeout=12); response.raise_for_status()
                if len(response.content) > 2_000_000:
                    raise ValueError('source_file_budget_exceeded')
                p = folder / file; p.write_bytes(response.content)
                entries.append({'file': file, 'url': url, 'sha256': sha(p), 'bytes': p.stat().st_size})
            except Exception as exc:
                entries.append({'file': file, 'url': url, 'status': 'unavailable', 'error_type': type(exc).__name__})
        return {'dataset': name, 'repository': repo, 'revision': revision, 'files': entries,
                'data_license_not_inferred_from_code_license': True}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        rows = list(executor.map(one, REPOSITORIES.items()))
    save(out / 'manifest.json', {'sources': rows})
    return rows


if __name__ == '__main__':
    p = argparse.ArgumentParser(); p.add_argument('--out', required=True)
    print(json.dumps(collect(p.parse_args().out), indent=2))
