"""Fixed, LF-only Git fixture. Repository Python code is NEVER executed."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess


IDENTITY = {'GIT_AUTHOR_NAME': 'IDP Fixture', 'GIT_AUTHOR_EMAIL': 'fixture@example.invalid',
            'GIT_COMMITTER_NAME': 'IDP Fixture', 'GIT_COMMITTER_EMAIL': 'fixture@example.invalid',
            'GIT_AUTHOR_DATE': '2001-01-01T00:00:00+00:00', 'GIT_COMMITTER_DATE': '2001-01-01T00:00:00+00:00'}


def fixture_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(IDENTITY, GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
               GIT_ATTR_NOSYSTEM='1', LC_ALL='C', TZ='UTC')
    return env


def git(path, *args):
    executable = str(Path(shutil.which('git')).resolve())
    result = subprocess.run([executable, '--no-pager', '-c', 'core.autocrlf=false', '-c', 'core.filemode=false',
                             '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=' + os.devnull,
                             '-c', 'core.fsmonitor=false', '-c', 'safe.directory=' + str(path), *args],
                            cwd=path, env=fixture_env(), stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            timeout=10, shell=False, check=True)
    return result.stdout.decode('utf-8').strip()


def build_fixture(path):
    path = Path(path)
    path.mkdir()
    template = path.parent / (path.name + '-empty-template')
    template.mkdir()
    git(path, 'init', '--initial-branch=main', '--object-format=sha1', '--template=' + str(template))
    git(path, 'config', 'core.autocrlf', 'false')
    git(path, 'config', 'core.filemode', 'false')
    (path / '.gitattributes').write_bytes(b'* text eol=lf\n')
    (path / 'app.py').write_bytes(b'def add(a, b):\n    return a + b\n')
    (path / 'test_app.py').write_bytes(b'import unittest\nfrom app import add\nclass TestAdd(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n')
    git(path, 'add', '--', '.gitattributes', 'app.py', 'test_app.py')
    git(path, 'commit', '-m', 'healthy')
    first = git(path, 'rev-parse', 'HEAD')
    (path / 'app.py').write_bytes(b'def add(a, b):\n    return a - b\n')
    git(path, 'add', '--', 'app.py')
    git(path, 'commit', '-m', 'regression')
    second = git(path, 'rev-parse', 'HEAD')
    return first, second


def snapshot(path):
    return {str(p.relative_to(path)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in Path(path).rglob('*') if p.is_file() and not p.is_symlink()}


def expected_fixture_shas():
    """Independent Git SHA1 object encoding, no subprocess or platform line endings."""
    def obj(kind, body):
        return hashlib.sha1(kind.encode() + b' ' + str(len(body)).encode() + b'\0' + body).digest()
    files = {'.gitattributes': b'* text eol=lf\n',
             'app.py': b'def add(a, b):\n    return a + b\n',
             'test_app.py': b'import unittest\nfrom app import add\nclass TestAdd(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(2, 3), 5)\n'}
    def commit(message, parent=None):
        tree = b''.join(b'100644 ' + name.encode() + b'\0' + obj('blob', content) for name, content in sorted(files.items()))
        body = b'tree ' + obj('tree', tree).hex().encode() + b'\n'
        if parent:
            body += b'parent ' + parent.hex().encode() + b'\n'
        who = b'IDP Fixture <fixture@example.invalid> 978307200 +0000\n'
        body += b'author ' + who + b'committer ' + who + b'\n' + message + b'\n'
        return obj('commit', body)
    first = commit(b'healthy')
    files['app.py'] = b'def add(a, b):\n    return a - b\n'
    second = commit(b'regression', first)
    return first.hex(), second.hex()
