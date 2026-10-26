"""Trusted isolated demo worker. NEVER loads arbitrary repository code."""
import json
from pathlib import Path
import sys
import types
import unittest

# Only this server-owned directory, never cwd, is added to isolated sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pipeline_commands import COMMANDS, SOURCE_PATHS, verify_sources


def main():
    if sys.stdin.buffer.readline(32) != b'IDP_START\n':
        return 2
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        return 2
    sources = {name: Path(name).read_bytes() for name in SOURCE_PATHS}
    verify_sources(sources)
    command = sys.argv[1]
    if command in ('demo.checks.v1', 'demo.build.v1'):
        for name, content in sources.items():
            compile(content, name, 'exec')  # Compilation only; no bytecode file.
        print(json.dumps({'command_id': command, 'fixture_compiled': True}))
        return 0
    if command == 'demo.tests.v1':
        app = types.ModuleType('app')
        exec(compile(sources['app.py'], 'app.py', 'exec'), app.__dict__)
        sys.modules['app'] = app
        tests = types.ModuleType('test_app')
        exec(compile(sources['test_app.py'], 'test_app.py', 'exec'), tests.__dict__)
        result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(tests))
        return 0 if result.wasSuccessful() else 1
    print(json.dumps({'command_id': command, 'demo_only': True, 'deployment_performed': False}))
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError):
        print('simulation_worker_input_refused', file=sys.stderr)
        raise SystemExit(2)
