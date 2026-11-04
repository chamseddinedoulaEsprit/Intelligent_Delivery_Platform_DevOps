"""Phase 1C UI/service checks. Temporary deterministic repositories; no HTTP."""
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import uuid
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import Http404
from django.test import TestCase, Client, override_settings
from django.urls import reverse

from workflow.models import Project, Repository, Commit
from workflow.services.projects import create_project
from workflow.services.portal import (add_repository, import_repository_commits,
    validate_repository, PortalInputError)
from workflow.services import git_reader
from .fixtures import build_fixture, git, snapshot, expected_fixture_shas

PASSWORD = 'fixed-unit-test-password-only'
TOKEN = 'phase1c-test-only-token-0000000000000000'


class PortalTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.fixture_temp = TemporaryDirectory()
        cls.addClassCleanup(cls.fixture_temp.cleanup)
        cls.fixture_path = Path(cls.fixture_temp.name).resolve() / 'source'
        cls.shas = build_fixture(cls.fixture_path)

    @classmethod
    def setUpTestData(cls):
        cls.alice = get_user_model().objects.create_user(username='portal-alice', password=PASSWORD)
        cls.bob = get_user_model().objects.create_user(username='portal-bob', password=PASSWORD)

    def setUp(self):
        self.no_network = patch('requests.sessions.Session.request', side_effect=AssertionError('Real HTTP forbidden'))
        self.no_network.start()
        self.addCleanup(self.no_network.stop)
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.path = self.root / 'repository'
        shutil.copytree(self.fixture_path, self.path)
        self.policy = override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=(self.root,))
        self.policy.enable()
        self.addCleanup(self.policy.disable)
        self.project = create_project(self.alice, name='Alice private project', slug='alice')
        self.other = create_project(self.bob, name='Bob private project', slug='bob')
        self.client.force_login(self.alice)

    def url(self, action, project=None, repository=None):
        args = []
        if project:
            args.append(project.pk)
        if repository:
            args.append(repository.pk)
        return reverse('workflow:' + action, args=args)

    def data(self, **changes):
        return {'name': 'Local repo', 'path': str(self.path), 'kind': 'REAL', 'default_branch': 'main', **changes}

    def register(self):
        response = self.client.post(self.url('repository_create', self.project), self.data())
        self.assertEqual(response.status_code, 302)
        return Repository.objects.get(project=self.project)

    def test_01_anonymous_refused_on_all_endpoints(self):
        client = Client()
        pk = uuid.uuid4()
        routes = [('project_list', [], 'get'), ('project_create', [], 'post'),
                  ('project_detail', [self.project.pk], 'get'),
                  ('repository_create', [self.project.pk], 'post'),
                  ('repository_detail', [self.project.pk, pk], 'get'),
                  ('repository_validate', [self.project.pk, pk], 'post'),
                  ('repository_import', [self.project.pk, pk], 'post')]
        with patch('workflow.services.git_reader._Access') as access:
            for name, args, method in routes:
                with self.subTest(route=name):
                    response = getattr(client, method)(reverse('workflow:' + name, args=args))
                    self.assertEqual(response.status_code, 403)
            access.assert_not_called()

    def test_02_create_project_uses_django_identity(self):
        response = self.client.post(self.url('project_create'), {'name': 'New private', 'slug': 'new-private'})
        self.assertEqual(response.status_code, 302)
        project = Project.objects.get(slug='new-private')
        self.assertEqual(project.owner_user, self.alice)
        self.assertIsNone(project.owner_key)
        self.assertContains(self.client.get(response.url), 'New private')

    def test_03_injected_owner_and_unknown_fields_refused(self):
        for injected in ({'owner_user': self.bob.pk}, {'owner_key': 'b' * 64}, {'owner_user_id': self.bob.pk}):
            response = self.client.post(self.url('project_create'), {'name': 'Injected', 'slug': 'injected', **injected})
            self.assertEqual(response.status_code, 400)
        self.assertFalse(Project.objects.filter(slug='injected').exists())

    def test_04_relogin_keeps_project_and_backend_not_required(self):
        self.client.post('/logout/')
        response = self.client.post('/login/', {'username': self.alice.username, 'password': PASSWORD})
        self.assertEqual(response.status_code, 302)
        self.assertContains(self.client.get(self.url('project_list')), self.project.name)
        self.assertEqual(self.client.get(self.url('project_detail', self.project)).status_code, 200)

    def test_05_cross_user_project_ids_are_404(self):
        self.assertNotContains(self.client.get(self.url('project_list')), self.other.name)
        self.assertEqual(self.client.get(self.url('project_detail', self.other)).status_code, 404)
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(self.url('project_detail', self.project)).status_code, 404)
        self.assertNotContains(self.client.get(self.url('project_list')), self.project.name)

    def test_06_cross_user_repository_creation_refused_before_git(self):
        with patch('workflow.services.git_reader._Access') as access:
            response = self.client.post(self.url('repository_create', self.other), self.data())
            self.assertEqual(response.status_code, 404)
            access.assert_not_called()
        self.assertFalse(Repository.objects.exists())

    def test_07_valid_real_repository_is_read_only(self):
        before = snapshot(self.path)
        repository = self.register()
        self.assertEqual(repository.kind, 'REAL')
        self.assertEqual(repository.project, self.project)
        self.assertEqual(repository.canonical_path, str(self.path))
        self.assertEqual(repository.registration_status, 'VALID')
        self.assertIsNotNone(repository.last_scanned_at)
        self.assertFalse(Commit.objects.exists())
        self.assertEqual(snapshot(self.path), before)

    def test_08_outside_root_and_missing_repository_refused(self):
        with TemporaryDirectory() as outside:
            cases = [str(Path(outside).resolve()), str(self.root / 'missing'), str(self.root)]
            for path in cases:
                with self.subTest(path_kind='outside-or-invalid'):
                    self.assertEqual(self.client.post(self.url('repository_create', self.project), self.data(path=path)).status_code, 400)
        self.assertFalse(Repository.objects.exists())

    def test_09_no_root_policy_means_no_registration(self):
        with override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=()):
            self.assertEqual(self.client.post(self.url('repository_create', self.project), self.data()).status_code, 400)
        self.assertFalse(Repository.objects.exists())

    def test_10_missing_branch_rolls_back_registration(self):
        response = self.client.post(self.url('repository_create', self.project), self.data(default_branch='absent'))
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Repository.objects.exists())

    def test_11_duplicate_path_and_name_are_generic(self):
        self.register()
        response = self.client.post(self.url('repository_create', self.project), self.data(name='Duplicate path'))
        self.assertEqual(response.status_code, 400)
        # A second owned project receives no information about the first registration.
        another = create_project(self.alice, name='Second', slug='second')
        response = self.client.post(self.url('repository_create', another), self.data())
        self.assertEqual(response.status_code, 400)
        other_path = self.root / 'other-path'
        shutil.copytree(self.fixture_path, other_path)
        response = self.client.post(self.url('repository_create', self.project), self.data(path=str(other_path)))
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Repository.objects.count(), 1)

    def test_12_cross_user_repository_routes_are_404(self):
        repository = self.register()
        self.client.force_login(self.bob)
        with patch('workflow.services.git_reader._Access') as access:
            self.assertEqual(self.client.get(self.url('repository_detail', self.project, repository)).status_code, 404)
            for action in ('repository_validate', 'repository_import'):
                self.assertEqual(self.client.post(self.url(action, self.project, repository), {'limit': 1}).status_code, 404)
            access.assert_not_called()

    def test_13_repository_cannot_be_swapped_between_project_urls(self):
        repository = self.register()
        another = create_project(self.alice, name='Second', slug='second')
        self.assertEqual(self.client.get(self.url('repository_detail', another, repository)).status_code, 404)
        for action in ('repository_validate', 'repository_import'):
            self.assertEqual(self.client.post(self.url(action, another, repository), {'limit': 1}).status_code, 404)

    def test_14_import_limit_and_idempotence(self):
        self.assertEqual(self.shas, expected_fixture_shas())
        repository = self.register()
        before = snapshot(self.path)
        url = self.url('repository_import', self.project, repository)
        response = self.client.post(url, {'limit': 1})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['has_more'])
        self.assertEqual(Commit.objects.count(), 1)
        self.assertEqual(Commit.objects.get().sha, self.shas[1])
        self.assertEqual(self.client.post(url, {'limit': 1}).status_code, 200)
        self.assertEqual(Commit.objects.count(), 1)
        self.assertEqual(self.client.post(url, {'limit': 2}).status_code, 200)
        self.assertEqual(Commit.objects.count(), 2)
        self.assertEqual(snapshot(self.path), before)

    def test_15_invalid_limits_and_client_git_options_never_reach_reader(self):
        repository = self.register()
        with patch('workflow.services.portal._PublicMetadataReader') as reader:
            for limit in ('0', '101', '-1', 'true', '1.5', ''):
                self.assertEqual(self.client.post(self.url('repository_import', self.project, repository), {'limit': limit}).status_code, 400)
            self.assertEqual(self.client.post(self.url('repository_import', self.project, repository),
                {'limit': 1, 'allowed_roots': str(self.root)}).status_code, 400)
            reader.assert_not_called()

    def test_16_gets_do_not_write_or_run_git(self):
        repository = self.register()
        with patch('workflow.services.git_reader._Access') as access:
            self.assertEqual(self.client.get(self.url('repository_detail', self.project, repository)).status_code, 200)
            for action in ('repository_validate', 'repository_import'):
                self.assertEqual(self.client.get(self.url(action, self.project, repository)).status_code, 405)
            access.assert_not_called()
        self.assertFalse(Commit.objects.exists())

    def test_17_revalidate_uses_reader_and_current_policy(self):
        repository = self.register()
        url = self.url('repository_validate', self.project, repository)
        self.assertContains(self.client.post(url), self.shas[1])
        with override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=()):
            self.assertEqual(self.client.post(url).status_code, 400)
        self.assertEqual(self.client.get(self.url('repository_detail', self.project, repository)).status_code, 200)

    def test_18_csrf_is_required_and_valid_csrf_works(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.alice)
        url = self.url('project_create')
        self.assertEqual(client.post(url, {'name': 'No CSRF', 'slug': 'no-csrf'}).status_code, 403)
        self.assertEqual(client.get(url).status_code, 200)
        response = client.post(url, {'name': 'With CSRF', 'slug': 'csrf-valid',
            'csrfmiddlewaretoken': client.cookies[settings.CSRF_COOKIE_NAME].value})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Project.objects.get(slug='csrf-valid').owner_user, self.alice)
        repository = self.register()
        for action in ('repository_validate', 'repository_import'):
            self.assertEqual(client.post(self.url(action, self.project, repository), {'limit': 1}).status_code, 403)

    def test_19_no_owner_roots_project_or_git_command_fields(self):
        with patch('workflow.services.git_reader._Access') as access:
            for name in ('owner_user', 'owner_key', 'project', 'project_id', 'canonical_path', 'allowed_roots', 'command'):
                response = self.client.post(self.url('repository_create', self.project), self.data(**{name: 'untrusted'}))
                self.assertEqual(response.status_code, 400)
            access.assert_not_called()

    def test_20_sensitive_submission_is_not_echoed_or_saved(self):
        session = self.client.session
        session['backend_authorization'] = {'token': TOKEN, 'generation': 'test-generation'}
        session.save()
        cases = [TOKEN, 'password=not-a-real-password', 'https://person:private@example.invalid/repo',
                 '-----BEGIN PRIVATE KEY-----']
        for secret in cases:
            response = self.client.post(self.url('project_create'), {'name': 'Unsafe', 'slug': 'unsafe', 'description': secret})
            self.assertEqual(response.status_code, 400)
            self.assertNotIn(secret, response.content.decode())
        self.assertFalse(Project.objects.filter(slug='unsafe').exists())

    def test_21_secret_in_commit_rolls_back_whole_import(self):
        repository = self.register()
        git(self.path, 'commit', '--allow-empty', '-m', 'token=test-fixture-credential-not-real')
        response = self.client.post(self.url('repository_import', self.project, repository), {'limit': 3})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Commit.objects.exists())
        self.assertNotIn('test-fixture-credential-not-real', response.content.decode())

    def test_22_known_session_credential_in_commit_is_rejected(self):
        repository = self.register()
        session = self.client.session
        session['backend_authorization'] = {'token': TOKEN, 'generation': 'test-generation'}
        session.save()
        git(self.path, 'commit', '--allow-empty', '-m', TOKEN)
        response = self.client.post(self.url('repository_import', self.project, repository), {'limit': 3})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Commit.objects.exists())
        self.assertNotIn(TOKEN, response.content.decode())

    def test_23_duplicate_slug_is_handled_and_same_slug_other_owner_allowed(self):
        self.assertEqual(self.client.post(self.url('project_create'), {'name': 'Again', 'slug': self.project.slug}).status_code, 400)
        self.assertEqual(self.client.post(self.url('project_create'), {'name': 'Same slug', 'slug': self.other.slug}).status_code, 302)

    def test_24_archive_and_inactive_identity_refused(self):
        self.project.archived = True
        self.project.save()
        self.assertEqual(self.client.post(self.url('repository_create', self.project), self.data()).status_code, 400)
        self.assertFalse(Repository.objects.exists())
        self.alice.is_active = False
        self.alice.save()
        self.assertEqual(self.client.get(self.url('project_list')).status_code, 403)

    def test_25_service_layer_also_enforces_ownership(self):
        repository = self.register()
        with patch('workflow.services.git_reader._Access') as access:
            with self.assertRaises(Http404):
                add_repository(self.bob, self.project.pk, **self.data())
            with self.assertRaises(Http404):
                validate_repository(self.bob, self.project.pk, repository.pk)
            with self.assertRaises(Http404):
                import_repository_commits(self.bob, self.project.pk, repository.pk)
            access.assert_not_called()

    def test_26_reader_allowlist_covers_every_portal_git_process(self):
        original = subprocess.Popen
        observed = []
        def checked(argv, *positional, **kwargs):
            self.assertFalse(kwargs['shell'])
            self.assertEqual(Path(argv[0]).resolve(), Path(shutil.which('git')).resolve())
            index = next(i for i, value in enumerate(argv) if value.startswith('--work-tree='))
            args = tuple(argv[index + 1:])
            git_reader._validate_command(args)
            observed.append(args[0])
            return original(argv, *positional, **kwargs)
        with patch('subprocess.Popen', side_effect=checked):
            repository = self.register()
            self.assertEqual(self.client.post(self.url('repository_import', self.project, repository), {'limit': 2}).status_code, 200)
        self.assertTrue({'config', 'rev-parse', 'rev-list', 'cat-file', 'diff-tree'} <= set(observed))
        self.assertTrue(set(observed) <= git_reader.ALLOWED_COMMANDS)

    def test_27_pagination_is_bounded(self):
        repository = self.register()
        for n in range(23):
            create_project(self.alice, name=f'Extra {n:02}', slug=f'extra-{n:02}')
        response = self.client.get(self.url('project_list'))
        self.assertEqual(len(response.context['projects']), 20)
        self.assertEqual(response.context['page'].paginator.count, 24)
        self.assertEqual(len(self.client.get(self.url('project_list') + '?page=2').context['projects']), 4)
        # No fabricated commit SHAs: pagination uses real additional empty commits.
        for n in range(25):
            git(self.path, 'commit', '--allow-empty', '-m', 'pagination fixture ' + str(n))
        self.assertEqual(self.client.post(self.url('repository_import', self.project, repository), {'limit': 27}).status_code, 200)
        response = self.client.get(self.url('repository_detail', self.project, repository))
        self.assertEqual(len(response.context['commits']), 25)
        self.assertEqual(response.context['page'].paginator.count, 27)
        self.assertEqual(len(self.client.get(self.url('repository_detail', self.project, repository) + '?page=2').context['commits']), 2)

    def test_28_nonlocal_paths_and_revision_injection_rejected_before_git(self):
        with patch('workflow.services.git_reader._Access') as access:
            for path in ('relative/path', 'https://example.invalid/repo', '//host/share/repo', '\\\\host\\share\\repo', str(self.root / '..' / 'outside')):
                self.assertEqual(self.client.post(self.url('repository_create', self.project), self.data(path=path)).status_code, 400)
            for branch in ('--help', 'main..other', 'main//other', 'main@{1}', 'HEAD:app.py'):
                self.assertEqual(self.client.post(self.url('repository_create', self.project), self.data(default_branch=branch)).status_code, 400)
            access.assert_not_called()

    def test_29_html_is_escaped_and_legacy_secret_is_hidden(self):
        self.project.description = '<script>alert(1)</script>'
        self.project.save()
        self.assertContains(self.client.get(self.url('project_detail', self.project)), '&lt;script&gt;')
        self.project.description = 'token=legacy-private-not-real'
        self.project.save()
        response = self.client.get(self.url('project_detail', self.project))
        self.assertNotIn('legacy-private-not-real', response.content.decode())

    def test_30_registration_errors_do_not_echo_git_stderr(self):
        with patch('workflow.services.portal.register_repository', side_effect=git_reader.GitReadError('private git stderr')):
            response = self.client.post(self.url('repository_create', self.project), self.data())
        self.assertEqual(response.status_code, 400)
        self.assertNotIn('private git stderr', response.content.decode())

    def test_31_global_duplicate_does_not_reveal_other_owner(self):
        response = self.client.post(self.url('repository_create', self.project),
                                    self.data(name='Alice repository private label'))
        self.assertEqual(response.status_code, 302)
        self.client.force_login(self.bob)
        response = self.client.post(self.url('repository_create', self.other), self.data(name='Bob request'))
        self.assertEqual(response.status_code, 400)
        self.assertNotIn('Alice repository private label', response.content.decode())
        self.assertNotIn(self.project.name, response.content.decode())
        self.assertEqual(Repository.objects.count(), 1)

    def test_32_deeply_nested_json_input_is_refused_without_server_error(self):
        response = self.client.post(self.url('project_create'), {'name': 'Nested input',
            'slug': 'nested-input', 'description': '[' * 1100 + '0' + ']' * 1100})
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Project.objects.filter(slug='nested-input').exists())
