"""Create an owned tiny Git repository and measure good/broken/fixed unittest runs."""
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

def main():
    root = Path(__file__).resolve().parent / 'runtime' / 'simulations' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')
    repo = root / 'repo'
    repo.mkdir(parents=True)
    def git(*args):
        return subprocess.check_output(['git', '-c', 'user.name=IDP Simulation', '-c', 'user.email=simulation@example.invalid', *args], cwd=repo, text=True, stderr=subprocess.STDOUT).strip()
    git('init')
    workflow = repo / '.github' / 'workflows'
    workflow.mkdir(parents=True)
    (workflow / 'ci.yml').write_text('name: Simulation CI\non: [push, pull_request]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - uses: actions/setup-python@v5\n        with:\n          python-version: "3.12"\n      - run: python -m unittest -v\n')
    (repo / 'README.md').write_text('Synthetic repository for IDP integration tests. No deployment step.\n')
    (repo / '.gitignore').write_text('__pycache__/\n')
    (repo / 'test_app.py').write_text('import unittest\nfrom app import add\nclass TestAdd(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n')
    outputs = []
    for label, expression in [('good', 'a + b'), ('broken', 'a - b'), ('fixed', 'sum((a, b))')]:
        (repo / 'app.py').write_text(f'def add(a, b):\n    return {expression}\n')
        git('add', '.')
        git('commit', '-m', label)
        result = subprocess.run([sys.executable, '-B', '-m', 'unittest', '-v'], cwd=repo, text=True, capture_output=True)
        log = result.stdout + result.stderr
        (root / (label + '.log')).write_text(log, encoding='utf-8')
        outputs.append({'state': label, 'commit_sha': git('rev-parse', 'HEAD'), 'returncode': result.returncode, 'log_sha256': hashlib.sha256(log.encode()).hexdigest()})
        if label == 'broken':
            (root / 'ci-observations.json').write_text(json.dumps({'1.01': {'log': log, 'job_context': 'Synthetic repository; actual unittest execution'}}, indent=2), encoding='utf-8')
    (root / 'changes.diff').write_text(git('diff', outputs[0]['commit_sha'], outputs[1]['commit_sha'], '-U0'), encoding='utf-8')
    (root / 'manifest.json').write_text(json.dumps({'synthetic_repository': True, 'measured_executions': True, 'runs': outputs}, indent=2))
    print(root)
    print(json.dumps(outputs, indent=2))
    if [r['returncode'] for r in outputs] != [0, 1, 0]:
        raise RuntimeError('Unexpected simulation outcomes')

if __name__ == '__main__':
    main()
