"""Start the existing Ubuntu presentation service without replacing another process."""
import os
from pathlib import Path
import subprocess
import time
from urllib.request import urlopen


def main():
    root = Path(__file__).resolve().parents[1]
    url = 'http://127.0.0.1:8005/health/live'
    try:
        with urlopen(url, timeout=3) as response:
            if response.status == 200:
                print('Presentation service already responds: http://127.0.0.1:8005')
                return
    except OSError:
        pass
    expected = [str(root / '.venv-wsl/bin/python'), '-m', 'model_workflow.server', '--port', '8005',
                '--data', 'lab/results/review-v2-service', '--campaign', 'lab/results/personalized-workflow-20261004/run01']
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit():
            try:
                command = (entry / 'cmdline').read_bytes().decode().rstrip('\0').split('\0')
            except (OSError, UnicodeError):
                continue
            if command == expected:
                raise RuntimeError('Existing process is not responsive; no duplicate service started')
    out = root / 'artifacts/application-start-20261014'
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'service.log').open('a', encoding='utf-8') as log:
        process = subprocess.Popen(expected, cwd=root, stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                                   start_new_session=True, env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
    for _ in range(30):
        if process.poll() is not None:
            raise RuntimeError('Startup failed; inspect artifacts/application-start-20261014/service.log')
        try:
            with urlopen(url, timeout=2) as response:
                if response.status == 200:
                    print('Presentation service started: http://127.0.0.1:8005 ; PID ' + str(process.pid))
                    return
        except OSError:
            time.sleep(.5)
    raise RuntimeError('Startup health check timed out; process retained, inspect log')


if __name__ == '__main__':
    main()
