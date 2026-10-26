"""Build an explicitly artificial LOCAL DEMO git repository, not a corpus."""
import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import sys


def prepare(directory):
    root = Path(directory).resolve()
    root.mkdir(parents=True, exist_ok=False)
    def command(args):
        run = subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=30)
        with (root / 'commands.jsonl').open('a', encoding='utf-8') as log:
            log.write(json.dumps({'args': args, 'returncode': run.returncode,
                                  'stdout': run.stdout, 'stderr': run.stderr}) + '\n')
        if run.returncode:
            raise RuntimeError('demo_command_failed')
        return run.stdout.strip()
    command(['git', 'init'])
    (root / 'fees.py').write_text('def fee(weight):\n    return weight * 2\n', encoding='utf-8')
    command(['git', 'add', 'fees.py'])
    command(['git', '-c', 'user.name=IDP Demo', '-c', 'user.email=demo@example.invalid', 'commit', '-m', 'Demo base'])
    base = command(['git', 'rev-parse', 'HEAD'])
    (root / 'fees.py').write_text('def fee(weight):\n    if weight < 0:\n        raise ValueError("negative weight")\n    if weight == 0:\n        return 0\n    return weight * 3\n', encoding='utf-8')
    (root / 'test_fees.py').write_text('import unittest\nfrom fees import fee\n\nclass FeeTests(unittest.TestCase):\n    def test_positive(self):\n        self.assertEqual(fee(2), 6)\n', encoding='utf-8')
    command(['git', 'add', 'fees.py', 'test_fees.py'])
    command(['git', '-c', 'user.name=IDP Demo', '-c', 'user.email=demo@example.invalid', 'commit', '-m', 'Demo head'])
    head = command(['git', 'rev-parse', 'HEAD'])
    command([sys.executable, '-m', 'unittest', 'discover', '-v'])
    available = importlib.util.find_spec('coverage') is not None
    if available:
        command([sys.executable, '-m', 'coverage', 'run', '--source=fees', '-m', 'unittest', 'discover'])
        command([sys.executable, '-m', 'coverage', 'json', '-o', 'coverage.json'])
    metadata = {'synthetic_demo': True, 'base': base, 'head': head,
                'coverage_actually_executed': available,
                'coverage_report': str(root / 'coverage.json') if available else None,
                'blocked_reason': None if available else 'coverage.py_not_installed'}
    (root / 'demo-manifest.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    return metadata


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--out', required=True)
    print(json.dumps(prepare(parser.parse_args().out)))
