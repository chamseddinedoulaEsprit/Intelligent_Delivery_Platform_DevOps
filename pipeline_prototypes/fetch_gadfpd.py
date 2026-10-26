"""Download exact licensed CSV with publisher SHA256; never overwrite."""
import argparse
import hashlib
from pathlib import Path
import time
import requests
from .common import save

URL = 'https://data.mendeley.com/public-files/datasets/mggwn7rj9f/files/19b6dd3d-d6cc-4965-b6f5-afda17583e18/file_downloaded'
SHA = 'b6a89418e39e6144f4ac71496256474c7bc27651e099557fe074d7798da1e73e'


def download(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=False)
    target = out / 'final_research_dataset_MASTER.csv'
    digest = hashlib.sha256(); total = 0; start = time.perf_counter()
    with requests.get(URL, stream=True, timeout=(10, 30)) as response:
        response.raise_for_status()
        with target.open('xb') as handle:
            for chunk in response.iter_content(1048576):
                total += len(chunk)
                if total > 200_000_000:
                    raise ValueError('download_size_exceeded')
                handle.write(chunk); digest.update(chunk)
    if digest.hexdigest() != SHA:
        raise ValueError('publisher_sha256_mismatch_preserve_raw')
    save(out / 'manifest.json', {'source': 'https://data.mendeley.com/datasets/mggwn7rj9f/1',
                               'doi': '10.17632/mggwn7rj9f.1', 'license': 'CC-BY-4.0',
                               'sha256': SHA, 'bytes': total, 'duration_s': time.perf_counter() - start})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', required=True)
    download(parser.parse_args().out)
