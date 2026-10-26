"""Stream the completed private export; verify before marking it installable."""
import hashlib
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import shutil
import argparse

import requests
from kaggle.api.kaggle_api_extended import KaggleApi


def main(kernel='chamsdl/idp-profile107-gitbugs-gguf', output='training_kaggle/results/profile107-gguf-completed-v3-20261012', preparation='training_kaggle/submission-profile107-gguf-v3-20261012/PREPARATION.json'):
    root = Path(output).resolve()
    api = KaggleApi()
    api.authenticate()
    request_type = KaggleApi.kernels_output.__globals__['ApiListKernelSessionOutputRequest']
    request = request_type()
    request.user_name, request.kernel_slug = kernel.split('/')
    with api.build_kaggle_client() as client:
        response = client.kernels.kernels_api_client.list_kernel_session_output(request)
    exports = [f for f in response.files or [] if f.file_name.endswith('/manifest.json')]
    if len(exports) != 1:
        raise ValueError('Expected one export manifest')
    with requests.get(exports[0].url, timeout=60) as reply:
        reply.raise_for_status()
        manifest = reply.json()
    prep = json.loads(Path(preparation).read_text())
    if (manifest['model_revision'] != prep['base_revision']
            or manifest['adapter_sha256'] != prep['adapter_sha256']
            or manifest.get('adapter_included') is not True
            or manifest.get('profile_id') != prep.get('profile_id', '1.07')
            or manifest.get('smoke_test_returncode') != 0):
        raise ValueError('Export provenance mismatch')
    directory = root / Path(exports[0].file_name).parent
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / manifest['gguf_file']
    remote = next(f for f in response.files if f.file_name == str(Path(exports[0].file_name).parent / manifest['gguf_file']).replace('\\', '/'))
    partial = target.with_suffix('.gguf.partial')
    if target.exists() and target.stat().st_size == manifest['gguf_bytes']:
        source = target
    else:
        # Retain the interrupted prefix, fetch four nonoverlapping byte ranges.
        prefix = partial.stat().st_size if partial.exists() else 0
        if prefix > manifest['gguf_bytes']:
            raise ValueError('Partial exceeds expected size')
        remaining = manifest['gguf_bytes'] - prefix
        step = (remaining + 3) // 4
        ranges = [(start, min(start + step, manifest['gguf_bytes']) - 1)
                  for start in range(prefix, manifest['gguf_bytes'], step)] if remaining else []

        def fetch(bounds):
            start, end = bounds
            piece = target.with_suffix(f'.gguf.part-{start}-{end}')
            have = 0
            if piece.exists():
                if piece.stat().st_size == end - start + 1:
                    return piece
                have = piece.stat().st_size
                if have > end - start + 1:
                    raise ValueError('Range exceeds expected size')
            with requests.get(remote.url, headers={'Range': f'bytes={start + have}-{end}'},
                              stream=True, timeout=(30, 60)) as reply:
                reply.raise_for_status()
                expected = f'bytes {start + have}-{end}/{manifest["gguf_bytes"]}'
                if reply.status_code != 206 or reply.headers.get('Content-Range') != expected:
                    raise ValueError('Server did not honor exact byte range')
                with piece.open('ab' if have else 'xb') as stream:
                    for block in reply.iter_content(1024 * 1024):
                        if block:
                            stream.write(block)
            if piece.stat().st_size != end - start + 1:
                raise ValueError('Incomplete range retained')
            return piece

        with ThreadPoolExecutor(max_workers=4) as pool:
            pieces = list(pool.map(fetch, ranges))
        assembled = target.with_suffix('.gguf.assembled')
        with assembled.open('xb') as stream:
            for piece in ([partial] if prefix else []) + pieces:
                with piece.open('rb') as src:
                    shutil.copyfileobj(src, stream, 8 * 1024 * 1024)
        source = assembled
    h = hashlib.sha256()
    with source.open('rb') as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b''):
            h.update(block)
    if source.stat().st_size != manifest['gguf_bytes'] or h.hexdigest() != manifest['gguf_sha256']:
        raise ValueError('GGUF size/hash mismatch; partial retained')
    if source != target:
        # The interrupted CLI left an empty placeholder, never a verified artifact.
        if target.exists() and target.stat().st_size != 0:
            raise FileExistsError('Refusing to overwrite a nonempty GGUF')
        source.replace(target)
    manifest_path = directory / 'manifest.json'
    if not manifest_path.exists():
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    receipt = {'gguf_sha256_verified': h.hexdigest(), 'bytes_verified': source.stat().st_size if source.exists() else target.stat().st_size,
               'adapter_fingerprints_match': True, 'base_revision_match': True,
               'ollama_installed': False, 'profile_activated': False}
    (root / 'DOWNLOAD_VERIFIED.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kernel', default='chamsdl/idp-profile107-gitbugs-gguf')
    parser.add_argument('--output', default='training_kaggle/results/profile107-gguf-completed-v3-20261012')
    parser.add_argument('--preparation', default='training_kaggle/submission-profile107-gguf-v3-20261012/PREPARATION.json')
    args = parser.parse_args()
    main(args.kernel, args.output, args.preparation)
