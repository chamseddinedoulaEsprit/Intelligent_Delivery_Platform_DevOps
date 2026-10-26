"""Read-only, bounded Git access to explicitly registered local repositories.

No checkout, filters, hooks, fetch, caller-selected command, or shell. Ordinary
working trees only: linked worktrees, partial clones, alternates, config includes
and metadata symlinks/junctions are rejected in this initial implementation.
This is process hardening, not a security sandbox for hostile Git binaries.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import signal
import subprocess
import threading
import time

from django.conf import settings
from django.db import transaction


class GitReadError(ValueError):
    pass


class GitBudgetExceeded(GitReadError):
    pass


SHA = re.compile(r'\A(?:[0-9a-f]{40}|[0-9a-f]{64})\Z')
MAX_COMMITS = 100
MAX_FILES = 200
MAX_OUTPUT = 1024 * 1024
MAX_BLOB = 256 * 1024
TIMEOUT = 5.0
OPERATION_TIMEOUT = 30.0
ALLOWED_COMMANDS = frozenset({'config', 'rev-parse', 'rev-list', 'cat-file', 'diff-tree', 'diff', 'ls-tree'})


def validate_file_path(value):
    if not isinstance(value, str) or not value or len(value.encode('utf-8')) > 512:
        raise GitReadError('Expected a nonempty repository-relative file path, at most 512 bytes.')
    path = PurePosixPath(value)
    if path.is_absolute() or '\\' in value or ':' in value or '\x00' in value or any(ord(c) < 32 for c in value):
        raise GitReadError('Absolute paths, control characters and pathspec expressions are forbidden.')
    if any(part in ('', '.', '..') or part.lower() == '.git' for part in value.split('/')):
        raise GitReadError('Traversal and .git paths are forbidden.')
    return value


def _sha(value):
    if not isinstance(value, str) or not SHA.fullmatch(value):
        raise GitReadError('A full lowercase commit SHA is required.')
    return value


def _roots(explicit=None):
    configured = explicit if explicit is not None else getattr(settings, 'WORKFLOW_ALLOWED_REPOSITORY_ROOTS', ())
    if not configured:
        raise GitReadError('No server-side repository roots are authorized.')
    return tuple(Path(root).resolve(strict=True) for root in configured)


def _validated_path(value, roots):
    lexical = Path(os.path.abspath(value))
    resolved = lexical.resolve(strict=True)
    root = next((r for r in roots if resolved.is_relative_to(r) and lexical.is_relative_to(r)), None)
    if root is None or not resolved.is_dir():
        raise GitReadError('Repository is outside the authorized roots.')
    current = lexical
    while current != root:
        if current.is_symlink() or getattr(current, 'is_junction', lambda: False)():
            raise GitReadError('Repository path cannot traverse symlinks or junctions.')
        current = current.parent
    if not (resolved / '.git').is_dir() or (resolved / '.git').is_symlink():
        raise GitReadError('An ordinary working tree with an owned .git directory is required.')
    # Inspect metadata without following links. Finite budget also bounds layout checks.
    pending = [resolved / '.git']
    count = 0
    deadline = time.monotonic() + TIMEOUT
    while pending:
        path = pending.pop()
        if path.is_symlink() or getattr(path, 'is_junction', lambda: False)():
            raise GitReadError('Git metadata cannot contain symlinks or junctions.')
        with os.scandir(path) as entries:
            for item in entries:
                count += 1
                if count > 10000 or time.monotonic() > deadline:
                    raise GitBudgetExceeded('Git metadata layout inspection exceeded its budget.')
                p = Path(item.path)
                if item.is_symlink() or getattr(p, 'is_junction', lambda: False)():
                    raise GitReadError('Git metadata cannot contain symlinks or junctions.')
                if item.is_dir(follow_symlinks=False):
                    pending.append(p)
    for relative in ('commondir', 'objects/info/alternates', 'objects/info/http-alternates', 'shallow'):
        p = resolved / '.git' / relative
        if p.exists():
            raise GitReadError('Linked, alternate or shallow object stores are not supported in phase 1A.')
    if any((resolved / '.git' / 'objects' / 'pack').glob('*.promisor')):
        raise GitReadError('Partial-clone object stores are not supported.')
    return resolved


def _environment():
    # Do not inherit GIT_CONFIG_*, worktree/object redirects, pager, tracing or helpers.
    keys = ('SystemRoot', 'WINDIR', 'PATH', 'PATHEXT', 'TEMP', 'TMP', 'TMPDIR')
    env = {key: os.environ[key] for key in keys if key in os.environ}
    env.update({'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': os.devnull,
                'GIT_ATTR_NOSYSTEM': '1', 'GIT_TERMINAL_PROMPT': '0',
                'GIT_OPTIONAL_LOCKS': '0', 'GIT_NO_LAZY_FETCH': '1',
                'GIT_NO_REPLACE_OBJECTS': '1', 'LC_ALL': 'C', 'LANG': 'C', 'TZ': 'UTC'})
    return env


def _validate_command(args):
    """Allow exact read grammars, not merely a Git subcommand name."""
    args = tuple(args)
    if args == ('config', '--no-includes', '--local', '--null', '--list'):
        return
    if args in (('rev-parse', '--show-toplevel'), ('rev-parse', '--absolute-git-dir')):
        return
    if len(args) == 4 and args[:3] == ('rev-parse', '--verify', '--end-of-options'):
        ref = args[3]
        if re.fullmatch(r'refs/heads/[A-Za-z0-9][A-Za-z0-9._/-]{0,254}\^\{commit\}', ref) and '..' not in ref and '//' not in ref:
            return
    if len(args) == 4 and args[0] == 'rev-list' and args[-1] == '--':
        if re.fullmatch(r'--max-count=(?:[1-9]|[1-9][0-9]|10[01])', args[1]) and SHA.fullmatch(args[2]):
            return
    if len(args) == 3 and args[0] == 'cat-file' and args[1] in ('commit', 'blob', '-t') and SHA.fullmatch(args[2]):
        return
    if len(args) == 5 and args[:2] == ('ls-tree', '-z') and args[3] == '--' and SHA.fullmatch(args[2]):
        validate_file_path(args[4])
        return
    if args[:8] == ('diff-tree', '--no-commit-id', '-r', '--numstat', '-z', '--no-renames', '--no-ext-diff', '--no-textconv') and args[-1:] == ('--',):
        revisions = args[8:-1]
        if len(revisions) == 2 and (revisions[0] == '--root' or SHA.fullmatch(revisions[0])) and SHA.fullmatch(revisions[1]):
            return
    if len(args) == 9 and args[:6] == ('diff', '--no-ext-diff', '--no-textconv', '--no-renames', '--no-color', '--unified=0') and args[-1] == '--':
        if SHA.fullmatch(args[6]) and SHA.fullmatch(args[7]):
            return
    raise GitReadError('Git command or arguments are outside the read-only allowlist.')


def _kill_tree(process):
    if os.name == 'nt':
        taskkill = str(Path(os.environ['SystemRoot']) / 'System32' / 'taskkill.exe')
        if process.poll() is None:
            try:
                subprocess.run([taskkill, '/PID', str(process.pid), '/T', '/F'], stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3, shell=False)
            finally:
                if process.poll() is None:
                    process.kill()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait(timeout=3)


def _bounded_process(argv, cwd, *, timeout=TIMEOUT, limit=MAX_OUTPUT):
    if not 0 < timeout <= TIMEOUT or not 1 <= limit <= MAX_OUTPUT:
        raise GitReadError('Invalid Git resource budget.')
    options = {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt' else {'start_new_session': True}
    process = subprocess.Popen(argv, cwd=cwd, env=_environment(), shell=False, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, **options)
    buffers = [bytearray(), bytearray()]
    lock = threading.Lock()
    exceeded = threading.Event()
    total = [0]

    def drain(stream, index):
        try:
            while True:
                chunk = stream.read(8192)
                if not chunk:
                    break
                with lock:
                    remaining = max(0, limit - total[0])
                    buffers[index].extend(chunk[:remaining])
                    total[0] += len(chunk)
                    if total[0] > limit:
                        exceeded.set()
        finally:
            stream.close()

    threads = [threading.Thread(target=drain, args=(stream, index), daemon=True)
               for index, stream in enumerate((process.stdout, process.stderr))]
    for thread in threads:
        thread.start()
    deadline = time.monotonic() + timeout
    failed = None
    try:
        while process.poll() is None:
            if exceeded.wait(.01):
                failed = 'Git output exceeded its byte budget.'
                break
            if time.monotonic() >= deadline:
                failed = 'Git exceeded its time budget.'
                break
        if failed:
            _kill_tree(process)
        for thread in threads:
            thread.join(timeout=1)
        if any(thread.is_alive() for thread in threads):
            raise GitBudgetExceeded('Git output streams did not close within the deadline.')
        if failed or exceeded.is_set():
            raise GitBudgetExceeded(failed or 'Git output exceeded its byte budget.')
        if process.returncode:
            # Git stderr may contain paths, source text or credentials; retain only the code.
            raise GitReadError('Git read failed (exit code %s).' % process.returncode)
        return bytes(buffers[0])
    finally:
        if process.poll() is None:
            _kill_tree(process)


class _Access:
    def __init__(self, path, roots):
        self.roots = roots
        self.path = _validated_path(path, roots)
        self.git = shutil.which('git')
        if not self.git:
            raise GitReadError('Git is not installed on the server.')
        self.git = str(Path(self.git).resolve(strict=True))
        if Path(self.git).is_relative_to(self.path):
            raise GitReadError('Git executable cannot come from the registered repository.')
        self.inspect()

    def command(self, *args, limit=MAX_OUTPUT, timeout=TIMEOUT):
        _validate_command(args)
        # Revalidate the registered path before every subprocess, not just at registration.
        _validated_path(self.path, self.roots)
        argv = [self.git, '--no-pager', '--no-optional-locks', '--no-replace-objects', '--literal-pathspecs',
                '-c', 'core.fsmonitor=false', '-c', 'core.untrackedCache=false',
                '-c', 'core.hooksPath=' + os.devnull, '-c', 'core.attributesFile=' + os.devnull,
                '-c', 'core.pager=cat', '-c', 'core.worktree=' + str(self.path),
                '-c', 'diff.external=', '-c', 'diff.renames=false', '-c', 'color.ui=false',
                '-c', 'log.showSignature=false', '-c', 'submodule.recurse=false',
                '-c', 'protocol.allow=never', '-c', 'credential.helper=',
                '-c', 'safe.directory=' + str(self.path),
                '--git-dir=' + str(self.path / '.git'), '--work-tree=' + str(self.path), *args]
        return _bounded_process(argv, self.path, timeout=timeout, limit=limit)

    def inspect(self):
        config = self.command('config', '--no-includes', '--local', '--null', '--list', limit=65536)
        for entry in config.split(b'\0'):
            key = entry.split(b'\n', 1)[0].lower()
            if key.startswith((b'include.', b'includeif.', b'extensions.partialclone', b'extensions.worktreeconfig')) or (key.startswith(b'remote.') and key.endswith(b'.promisor')):
                raise GitReadError('Config includes and partial-clone configuration are not supported.')
        top = self.command('rev-parse', '--show-toplevel', limit=4096).decode('utf-8').strip()
        gitdir = self.command('rev-parse', '--absolute-git-dir', limit=4096).decode('utf-8').strip()
        if Path(top).resolve() != self.path or Path(gitdir).resolve() != self.path / '.git':
            raise GitReadError('Git resolved a different working tree or metadata directory.')


def register_repository(*, project, name, path, kind, default_branch='main', allowed_roots=None):
    """Internal registration API: allowed_roots is server policy, never a form value."""
    from workflow.models import Repository
    access = _Access(path, _roots(allowed_roots))
    with transaction.atomic():
        return Repository.objects.create(project=project, name=name, kind=kind, canonical_path=str(access.path),
                                         default_branch=default_branch, registration_status=Repository.Status.VALID)


class GitReader:
    def __init__(self, repository_id, *, project_id, allowed_roots=None):
        from workflow.models import Repository
        self.repository = Repository.objects.get(pk=repository_id, project_id=project_id,
                                                registration_status=Repository.Status.VALID,
                                                project__archived=False)
        self.access = _Access(self.repository.canonical_path, _roots(allowed_roots))
        actual = hashlib.sha256(os.path.normcase(str(self.access.path)).encode('utf-8')).hexdigest()
        if self.repository.path_key != actual:
            raise GitReadError('Registered repository path hash mismatch.')

    def _ready(self):
        from workflow.models import Repository
        if not Repository.objects.filter(pk=self.repository.pk, project_id=self.repository.project_id,
                                         canonical_path=self.repository.canonical_path,
                                         path_key=self.repository.path_key, kind=self.repository.kind,
                                         registration_status=Repository.Status.VALID, project__archived=False).exists():
            raise GitReadError('Repository registration changed or was revoked.')
        self.access.inspect()

    def resolve_branch(self):
        self._ready()
        ref = 'refs/heads/' + self.repository.default_branch
        return _sha(self.access.command('rev-parse', '--verify', '--end-of-options', ref + '^{commit}', limit=256).decode().strip())

    def list_commit_shas(self, *, limit=25):
        if type(limit) is not int or not 1 <= limit <= MAX_COMMITS:
            raise GitReadError('Commit limit must be between 1 and 100.')
        sha = self.resolve_branch()
        result = self.access.command('rev-list', '--max-count=' + str(limit + 1), sha, '--', limit=8192).decode().splitlines()
        return {'shas': [_sha(s) for s in result[:limit]], 'has_more': len(result) > limit}

    def read_commit(self, sha):
        self._ready()
        sha = _sha(sha)
        raw = self.access.command('cat-file', 'commit', sha, limit=65536)
        try:
            headers, message = raw.split(b'\n\n', 1)
            fields = {}
            parents = []
            for line in headers.splitlines():
                if line.startswith(b' '):
                    continue  # gpgsig continuation is data, never a command.
                key, value = line.split(b' ', 1)
                if key == b'parent':
                    parents.append(_sha(value.decode('ascii')))
                elif key in (b'author', b'committer'):
                    if key in fields:
                        raise ValueError('duplicate identity')
                    fields[key] = value.decode('utf-8')
            if len(parents) > 32:
                raise GitBudgetExceeded('Commit parent count exceeds 32.')
            payload = {'sha': sha, 'parent_shas': parents, 'message': message.decode('utf-8')}
            for label in ('author', 'committer'):
                match = re.fullmatch(r'(.*) <([^<>\n]*)> ([0-9]+) ([+-][0-9]{4})', fields[label.encode()])
                if not match:
                    raise ValueError('invalid identity')
                name, email, epoch, offset = match.groups()
                hours, minutes = int(offset[1:3]), int(offset[3:5])
                if hours > 23 or minutes > 59:
                    raise ValueError('invalid timezone')
                delta = timedelta(hours=hours, minutes=minutes) * (-1 if offset[0] == '-' else 1)
                at = datetime.fromtimestamp(int(epoch), timezone(delta)).astimezone(timezone.utc).isoformat()
                payload[label + '_name'], payload[label + '_email'] = name, email
                payload['authored_at' if label == 'author' else 'committed_at'] = at
            payload['changed_files'] = self._changed_files(sha, parents)
            from workflow.models import Commit
            payload['metadata_sha256'] = Commit.hash_metadata(payload)
            return payload
        except (KeyError, UnicodeError, ValueError, OverflowError) as exc:
            if isinstance(exc, GitReadError):
                raise
            raise GitReadError('Commit metadata is malformed or unsupported.') from exc

    def _changed_files(self, sha, parents):
        revisions = [parents[0], sha] if parents else ['--root', sha]
        raw = self.access.command('diff-tree', '--no-commit-id', '-r', '--numstat', '-z',
                                  '--no-renames', '--no-ext-diff', '--no-textconv', *revisions, '--', limit=131072)
        rows = raw.split(b'\0')
        if rows[-1] != b'':
            raise GitReadError('Incomplete changed-file output.')
        if len(rows) - 1 > MAX_FILES:
            raise GitBudgetExceeded('More than 200 changed files; no partial commit was imported.')
        result = []
        for row in rows[:-1]:
            additions, deletions, path = row.split(b'\t', 2)
            name = validate_file_path(path.decode('utf-8'))
            result.append({'path': name, 'additions': None if additions == b'-' else int(additions),
                           'deletions': None if deletions == b'-' else int(deletions),
                           'comparison': 'first_parent' if parents else 'empty_tree'})
        return result

    def read_file(self, sha, path, *, max_bytes=MAX_BLOB):
        self._ready()
        _sha(sha)
        validate_file_path(path)
        if type(max_bytes) is not int or not 1 <= max_bytes <= MAX_BLOB:
            raise GitReadError('File budget must be between 1 and 262144 bytes.')
        entry = self.access.command('ls-tree', '-z', sha, '--', path, limit=4096)
        if not entry or entry.count(b'\0') != 1:
            raise GitReadError('Expected one existing file at this commit.')
        header, name = entry[:-1].split(b'\t', 1)
        mode, kind, object_id = header.split(b' ')
        if mode not in (b'100644', b'100755') or kind != b'blob' or name.decode('utf-8') != path:
            raise GitReadError('Symlinks, directories and submodules cannot be read as files.')
        _sha(object_id.decode('ascii'))
        return self.access.command('cat-file', 'blob', object_id.decode('ascii'), limit=max_bytes)

    def read_diff(self, base, head, *, max_bytes=MAX_OUTPUT):
        self._ready()
        # Verify object types before producing a diff; arbitrary revisions are never accepted.
        for sha in (base, head):
            _sha(sha)
            if self.access.command('cat-file', '-t', sha, limit=32).strip() != b'commit':
                raise GitReadError('Diff requires two commit objects.')
        return self.access.command('diff', '--no-ext-diff', '--no-textconv', '--no-renames',
                                   '--no-color', '--unified=0', base, head, '--', limit=max_bytes)

    def import_commits(self, *, limit=25):
        """Explicit database write; Git working tree and metadata stay read-only."""
        from workflow.models import Commit
        listing = self.list_commit_shas(limit=limit)
        deadline = time.monotonic() + OPERATION_TIMEOUT
        snapshots = []
        for sha in listing['shas']:
            if time.monotonic() >= deadline:
                raise GitBudgetExceeded('Commit collection exceeded 30 seconds; no rows imported.')
            snapshots.append(self.read_commit(sha))
        if time.monotonic() >= deadline:
            raise GitBudgetExceeded('Commit collection exceeded 30 seconds; no rows imported.')
        with transaction.atomic():
            ids = []
            for payload in snapshots:
                values = dict(payload)
                sha = values.pop('sha')
                for name in ('authored_at', 'committed_at'):
                    values[name] = datetime.fromisoformat(values[name])
                obj, created = Commit.objects.get_or_create(repository=self.repository, sha=sha, defaults=values)
                if not created and obj.metadata_sha256 != payload['metadata_sha256']:
                    raise GitReadError('Existing commit snapshot hash differs; import rolled back.')
                ids.append(str(obj.pk))
        return {'commit_ids': ids, 'has_more': listing['has_more']}
