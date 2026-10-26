#!/bin/sh
set -eu
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
test -f training_kaggle/results/profile107-gguf-completed-v3-20261012/DOWNLOAD_VERIFIED.json
.venv-wsl/bin/python -m model_workflow.install_profile_107 --export training_kaggle/results/profile107-gguf-completed-v3-20261012/ollama-profile107-gitbugs-v3-q4km
.venv-wsl/bin/python - <<'PY'
import json
import socket
import subprocess
import time
from pathlib import Path
from urllib.request import urlopen

root = Path.cwd()
with socket.socket() as sock:
    listening = sock.connect_ex(('127.0.0.1', 8005)) == 0
if not listening:
    with (root / 'lab/local-profile-107/service.log').open('a') as log:
        process = subprocess.Popen([
            str(root / '.venv-wsl/bin/python'), '-m', 'model_workflow.server',
            '--port', '8005', '--data', 'lab/results/review-v2-service',
            '--campaign', 'lab/results/personalized-workflow-20261004/run01'],
            cwd=root, stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=True)
    print(json.dumps({'application_started_pid': process.pid}))
for _ in range(30):
    try:
        with urlopen('http://127.0.0.1:8005/', timeout=2) as response:
            print(json.dumps({'application_http_status': response.status}))
        break
    except OSError:
        time.sleep(1)
else:
    raise RuntimeError('Application did not respond; inspect service.log')
PY
