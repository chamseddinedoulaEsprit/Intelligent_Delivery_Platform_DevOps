import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings

from workflow.models import Project, Repository, Commit
from workflow.services.git_reader import (GitReader, GitReadError, GitBudgetExceeded,
    register_repository, _environment, _bounded_process)
from .fixtures import build_fixture, expected_fixture_shas, git, snapshot


class ReaderTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.fixture_temp = TemporaryDirectory()
        cls.addClassCleanup(cls.fixture_temp.cleanup)
        cls.fixture_path = Path(cls.fixture_temp.name).resolve() / 'source'
        cls.shas = build_fixture(cls.fixture_path)

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.path = self.root / 'registered'
        shutil.copytree(self.fixture_path, self.path)
        self.policy = override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=(self.root,))
        self.policy.enable()
        self.addCleanup(self.policy.disable)
        self.project = Project.objects.create(name='Reader', slug='reader', owner_key='a' * 64)
        self.repo = register_repository(project=self.project, name='fixture', path=self.path, kind='REAL')

    def reader(self):
        return GitReader(self.repo.pk, project_id=self.project.pk)

    def test_fixed_sha_matches_independent_object_encoding(self):
        self.assertEqual(self.shas, expected_fixture_shas())
        another = self.root / 'reproduced'
        self.assertEqual(build_fixture(another), self.shas)

    def test_read_metadata_files_and_diff_without_repository_writes(self):
        before = snapshot(self.path)
        reader = self.reader()
        listing = reader.list_commit_shas(limit=1)
        self.assertEqual(listing, {'shas': [self.shas[1]], 'has_more': True})
        commit = reader.read_commit(self.shas[1])
        self.assertEqual(commit['parent_shas'], [self.shas[0]])
        self.assertEqual(commit['author_name'], 'IDP Fixture')
        self.assertEqual(commit['authored_at'], '2001-01-01T00:00:00+00:00')
        self.assertEqual(commit['changed_files'], [{'path': 'app.py', 'additions': 1, 'deletions': 1, 'comparison': 'first_parent'}])
        self.assertEqual(reader.read_file(self.shas[0], 'app.py'), b'def add(a, b):\n    return a + b\n')
        diff = reader.read_diff(*self.shas)
        self.assertIn(b'@@ -2 +2 @@', diff)
        self.assertIn(b'+    return a - b', diff)
        self.assertEqual(snapshot(self.path), before)

    def test_root_commit_files(self):
        commit = self.reader().read_commit(self.shas[0])
        self.assertEqual(commit['parent_shas'], [])
        self.assertEqual({r['path'] for r in commit['changed_files']}, {'.gitattributes', 'app.py', 'test_app.py'})

    def test_import_is_atomic_and_idempotent(self):
        reader = self.reader()
        first = reader.import_commits()
        self.assertEqual(Commit.objects.count(), 2)
        self.assertEqual(reader.import_commits(), first)
        observed = Commit.objects.get(sha=self.shas[1])
        self.assertEqual(observed.metadata_sha256, reader.read_commit(observed.sha)['metadata_sha256'])

    def test_changed_snapshot_hash_aborts_import(self):
        self.reader().import_commits()
        Commit.objects.filter(sha=self.shas[0]).update(metadata_sha256='f' * 64)
        with self.assertRaises(GitReadError):
            self.reader().import_commits()
        self.assertEqual(Commit.objects.count(), 2)

    def test_registered_project_required(self):
        other = Project.objects.create(name='Other', slug='other', owner_key='b' * 64)
        with self.assertRaises(Repository.DoesNotExist):
            GitReader(self.repo.pk, project_id=other.pk)
        with self.assertRaises(Repository.DoesNotExist):
            GitReader(other.pk, project_id=self.project.pk)

    def test_revoked_registration_is_checked_on_every_read(self):
        reader = self.reader()
        Repository.objects.filter(pk=self.repo.pk).update(registration_status='ARCHIVED')
        with self.assertRaises(GitReadError):
            reader.read_file(self.shas[0], 'app.py')

    def test_root_policy_cannot_be_omitted_or_escaped(self):
        with override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=()):
            with self.assertRaises(GitReadError):
                self.reader()
        with override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=(self.path / '.git',)):
            with self.assertRaises(GitReadError):
                self.reader()

    def test_path_traversal_options_and_revision_injection_rejected(self):
        reader = self.reader()
        for path in ('../secret', '/etc/passwd', 'C:/secret', '.git/config', 'x/../app.py', ':glob', 'app.py\0', 'a\\b'):
            with self.subTest(path=path), self.assertRaises(GitReadError):
                reader.read_file(self.shas[0], path)
        for sha in ('HEAD', '--help', self.shas[0] + ':app.py', 'main..other', '0' * 39):
            with self.subTest(sha=sha), self.assertRaises(GitReadError):
                reader.read_commit(sha)

    def test_write_commands_even_config_are_rejected(self):
        access = self.reader().access
        before = snapshot(self.path)
        for args in [('checkout', 'main'), ('config', 'core.fsmonitor', 'evil'), ('cat-file', '--filters', 'HEAD:app.py'), ('diff', '--ext-diff')]:
            with self.subTest(args=args), self.assertRaises(GitReadError):
                access.command(*args)
        self.assertEqual(snapshot(self.path), before)

    def test_external_programs_are_never_invoked(self):
        # Fixed executable trap, outside the repository. No repository code is run.
        marker = self.root / 'external-program-ran'
        trap = self.root / 'trap.py'
        trap.write_text('from pathlib import Path\nPath(' + repr(str(marker)) + ').write_text("BAD")\n')
        command = '"' + sys.executable.replace('\\', '/') + '" "' + str(trap).replace('\\', '/') + '"'
        for key in ('core.fsmonitor', 'diff.external', 'diff.evil.command', 'diff.evil.textconv', 'filter.evil.clean', 'filter.evil.smudge'):
            git(self.path, 'config', key, command)
        git(self.path, 'config', 'core.hooksPath', str(self.root))
        # Exercise an attribute-selected driver from the observed commit.
        (self.path / '.gitattributes').write_bytes(b'* text eol=lf\napp.py diff=evil\n')
        git(self.path, 'add', '--', '.gitattributes')
        git(self.path, 'commit', '-m', 'attribute driver trap')
        head = git(self.path, 'rev-parse', 'HEAD')
        before = snapshot(self.path)
        with patch.dict(os.environ, {'GIT_EXTERNAL_DIFF': command, 'GIT_CONFIG_COUNT': '1', 'GIT_CONFIG_KEY_0': 'core.fsmonitor', 'GIT_CONFIG_VALUE_0': command}):
            reader = self.reader()
            reader.read_commit(head)
            reader.read_file(head, 'app.py')
            reader.read_diff(self.shas[0], head)
        self.assertFalse(marker.exists())
        self.assertEqual(snapshot(self.path), before)

    def test_includes_are_rejected_without_following_them(self):
        git(self.path, 'config', 'include.path', str(self.root / 'not-read'))
        with self.assertRaises(GitReadError):
            self.reader()

    def test_partial_clone_and_alternates_are_rejected(self):
        git(self.path, 'config', 'remote.origin.promisor', 'true')
        with self.assertRaises(GitReadError):
            self.reader()
        git(self.path, 'config', '--unset', 'remote.origin.promisor')
        alternate = self.path / '.git/objects/info/alternates'
        alternate.parent.mkdir(exist_ok=True)
        alternate.write_text(str(self.root))
        with self.assertRaises(GitReadError):
            self.reader()

    def test_symlink_metadata_or_registered_path_rejected(self):
        link = self.root / 'linked'
        try:
            link.symlink_to(self.path, target_is_directory=True)
        except OSError:
            self.skipTest('OS does not permit creation of test symlinks')
        with self.assertRaises(GitReadError):
            register_repository(project=self.project, name='link', path=link, kind='REAL')
        (self.path / '.git/linked-config').symlink_to(self.path / '.git/config')
        with self.assertRaises(GitReadError):
            self.reader()

    def test_byte_and_commit_budgets(self):
        reader = self.reader()
        with self.assertRaises(GitBudgetExceeded):
            reader.read_file(self.shas[0], 'app.py', max_bytes=4)
        for n in (0, 101, True):
            with self.assertRaises(GitReadError):
                reader.list_commit_shas(limit=n)
        with patch('workflow.services.git_reader.MAX_FILES', 1):
            with self.assertRaises(GitBudgetExceeded):
                reader.import_commits()
        self.assertFalse(Commit.objects.exists())

    def test_no_inherited_git_redirect_trace_or_command_settings(self):
        with patch.dict(os.environ, {'GIT_DIR': 'elsewhere', 'GIT_EXEC_PATH': 'elsewhere', 'GIT_CONFIG_COUNT': '1', 'GIT_TRACE': 'secret.log', 'GIT_SSH_COMMAND': 'bad', 'GIT_ALTERNATE_OBJECT_DIRECTORIES': 'elsewhere'}):
            env = _environment()
        for key in ('GIT_DIR', 'GIT_EXEC_PATH', 'GIT_CONFIG_COUNT', 'GIT_TRACE', 'GIT_SSH_COMMAND', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
            self.assertNotIn(key, env)

    def test_subprocess_output_limit_and_timeout_are_enforced(self):
        original = subprocess.Popen
        def helper(code):
            def spawn(args, **kwargs):
                self.assertFalse(kwargs['shell'])
                if Path(args[0]).name.lower() == 'taskkill.exe':
                    return original(args, **kwargs)
                # Controlled test harness code, never loaded from a registered repo.
                return original([sys.executable, '-I', '-c', code], **kwargs)
            return spawn
        start = time.monotonic()
        with patch('workflow.services.git_reader.subprocess.Popen', side_effect=helper('import time; time.sleep(20)')):
            with self.assertRaises(GitBudgetExceeded):
                _bounded_process(['unused'], self.root, timeout=.2, limit=4096)
        self.assertLess(time.monotonic() - start, 8)
        with patch('workflow.services.git_reader.subprocess.Popen', side_effect=helper('import sys; sys.stdout.buffer.write(b"x"*100000); sys.stderr.buffer.write(b"y"*100000)')):
            with self.assertRaises(GitBudgetExceeded):
                _bounded_process(['unused'], self.root, limit=4096)
