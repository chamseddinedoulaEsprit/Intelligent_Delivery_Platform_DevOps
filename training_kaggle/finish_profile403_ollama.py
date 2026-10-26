"""Wait for the authorized conversion, verify export, import once in Ubuntu."""
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KERNEL = 'chamsdl/idp-profile403-nab-gguf'


def main():
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    audit = ROOT / 'lab/local-profile-403' / ('pipeline-' + stamp)
    audit.mkdir(parents=True, exist_ok=False)
    deadline = time.monotonic() + 5400
    while time.monotonic() < deadline:
        run = subprocess.run(['kaggle', 'kernels', 'status', KERNEL], cwd=ROOT,
                             capture_output=True, text=True, timeout=60)
        status = run.stdout + run.stderr
        with (audit / 'status.log').open('a', encoding='utf-8') as log:
            log.write(datetime.now(timezone.utc).isoformat() + '\n' + status)
        if run.returncode:
            raise RuntimeError('Kaggle status unavailable; stopped without guessing')
        if 'KernelWorkerStatus.COMPLETE' in status:
            break
        if any(token in status for token in ('KernelWorkerStatus.ERROR', 'KernelWorkerStatus.FAILED', 'KernelWorkerStatus.CANCEL')):
            raise RuntimeError('Conversion failed; inspect Kaggle output, no installation')
        time.sleep(30)
    else:
        raise TimeoutError('Conversion not completed within 90 minutes; stopped')
    output = 'training_kaggle/results/profile403-gguf-completed-v1-20261012'
    stages = [('download', [sys.executable, 'training_kaggle/download_profile107_gguf.py',
                           '--kernel', KERNEL, '--output', output,
                           '--preparation', 'training_kaggle/submission-profile403-gguf-v1-20261012/PREPARATION.json']),
              ('install', ['wsl', '-d', 'Ubuntu', '--', 'sh',
                           '/mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps/lab/local-profile-403/install-ubuntu.sh'])]
    for name, args in stages:
        with (audit / (name + '.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run(args, cwd=ROOT, stdout=log, stderr=log, timeout=5400)
        (audit / (name + '-result.json')).write_text(json.dumps({'returncode': result.returncode}))
        if result.returncode:
            raise RuntimeError(name + ' failed; logs retained, no automatic retry')
    (audit / 'completed.json').write_text(json.dumps({'pipeline_completed': True, 'application_activated': False}))
    print('Ollama installation completed; audit: ' + str(audit), flush=True)


if __name__ == '__main__':
    main()
