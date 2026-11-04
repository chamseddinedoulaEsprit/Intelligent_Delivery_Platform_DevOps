"""Sprint 1 — real-data evidence: JUnit binding, log windows, workflow definition, multi-run import.
Synthetic API fixtures, explicitly labelled; real Git repository, ORM and connector code."""
import io
import json
import re
import zipfile
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.conf import settings
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, SimpleTestCase, override_settings
from workflow.tests.fixtures import build_fixture
from workflow.services.git_reader import register_repository
from workflow.services.projects import create_project
from delivery.models import Artifact
from delivery.services.dispatch import capabilities
from .client import GitHub, CIError, junit, junit_binding
from .diagnostics import collection_status
from .log_windows import decisive_windows, LIMIT
from .models import CIImport
from .services import bind, import_attempt

XML = '<testsuite><testcase name="synthetic_add" time="0.1"><failure/></testcase></testsuite>'
TOKEN = 'ghp_' + 'Z' * 36  # Synthetic credential used only to prove it is never persisted.


def report(binding=None, xml=XML):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        z.writestr('junit.xml', xml)
        if binding is not None:
            z.writestr('idp-binding.json', json.dumps(binding))
    return b.getvalue()


class Fixture(GitHub):
    """SYNTHETIC API FIXTURE: configurable runs, jobs, logs and artifacts."""
    def __init__(self, sha, *, run_id=8, attempt=1, jobs=None, artifacts=None, zips=None, log=None,
                 workflow_path=None, runs=None, token=''):
        super().__init__('sample/repo', token=token)
        self.sha, self.run_id, self.attempt = sha, run_id, attempt
        self.jobs = jobs or [{'id': 11, 'name': 'tests'}]
        self.artifacts, self.zips = artifacts or [], zips or {}
        self.log = log or b'SYNTHETIC API FIXTURE\nAssertionError: fixture failure\n'
        self.workflow_path, self.runs = workflow_path, runs or []

    def get(self, path, *, binary=False):
        if path == '':
            return {'id': 99, 'full_name': 'sample/repo', 'private': False}
        if path == '/actions/runs?per_page=30&page=1':
            return {'total_count': len(self.runs), 'workflow_runs': self.runs}
        if path == f'/actions/runs/{self.run_id}/attempts/{self.attempt}':
            run = {'id': self.run_id, 'run_attempt': self.attempt, 'repository': {'id': 99}, 'status': 'completed',
                   'conclusion': 'failure', 'head_sha': self.sha, 'workflow_id': 3, 'run_started_at': '2026-01-01T10:00:00Z'}
            if self.workflow_path:
                run['path'] = self.workflow_path
            return run
        if '/jobs?' in path:
            return {'total_count': len(self.jobs), 'jobs': [{**j, 'run_id': self.run_id, 'run_attempt': self.attempt,
                    'head_sha': self.sha, 'status': 'completed', 'conclusion': 'failure',
                    'started_at': '2026-01-01T10:00:01Z', 'completed_at': '2026-01-01T10:00:03Z'} for j in self.jobs]}
        if path.endswith('/logs'):
            return self.log
        if '/artifacts?' in path:
            return {'total_count': len(self.artifacts), 'artifacts': self.artifacts}
        if path.startswith('/actions/artifacts/') and path.endswith('/zip'):
            return self.zips[int(path.split('/')[3])]
        raise AssertionError(path)


def artifact(aid, name, run_id, sha):
    return {'id': aid, 'name': name, 'expired': False, 'workflow_run': {'id': run_id, 'head_sha': sha}}


class Sprint1ImportTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup)
        cls.path = Path(cls.tmp.name) / 'repo';cls.shas = build_fixture(cls.path)

    def setUp(self):
        self.override = override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=(self.path.parent,))
        self.override.enable();self.addCleanup(self.override.disable)
        self.user = get_user_model().objects.create_user(username='s1')
        self.repo = register_repository(project=create_project(self.user, name='S1', slug='s1'),
                                        name='Fixture', path=self.path, kind='REAL')
        self.sha = self.shas[1]
        self.link = bind(self.user, self.repo.pk, 'sample/repo', client=Fixture(self.sha))

    def run_import(self, api):
        return import_attempt(self.user, self.link.pk, api.run_id, api.attempt, client=api)

    def binding(self, **change):
        return {'run_id': 8, 'run_attempt': 1, 'head_sha': self.sha, 'job': 'tests', **change}

    def codes(self, row):
        return [i['code'] for i in row.receipt['issues'] if i.get('resource') == 'tests']

    # --- JUnit: textual key vs numeric id -------------------------------------------------
    def test_textual_report_with_proven_binding_is_accepted(self):
        api = Fixture(self.sha, artifacts=[artifact(21, 'junit-job-tests', 8, self.sha)], zips={21: report(self.binding())})
        row = self.run_import(api)
        self.assertTrue(row.pipeline.evidence.filter(kind='CI_TEST_REPORT').exists())
        self.assertEqual(self.codes(row), [])

    def test_duplicate_textual_reports_are_refused_before_download(self):
        api = Fixture(self.sha, artifacts=[artifact(21, 'junit-job-tests', 8, self.sha),
                                           artifact(22, 'junit-job-tests', 8, self.sha)], zips={})
        row = self.run_import(api)
        self.assertFalse(row.pipeline.evidence.filter(kind='CI_TEST_REPORT').exists())
        self.assertEqual(self.codes(row), ['report_absent_or_ambiguous'])

    def test_unmatched_textual_reports_are_ignored(self):
        api = Fixture(self.sha, artifacts=[artifact(21, 'junit-job-tests', 8, self.sha),
                                           artifact(22, 'junit-job-lint', 8, self.sha),
                                           artifact(23, 'junit-job-docs', 8, self.sha)],
                      zips={21: report(self.binding())})
        row = self.run_import(api)
        self.assertTrue(row.pipeline.evidence.filter(kind='CI_TEST_REPORT').exists())
        self.assertEqual(self.codes(row), [])

    def test_numeric_report_still_accepted(self):
        api = Fixture(self.sha, artifacts=[artifact(21, 'junit-job-11', 8, self.sha)], zips={21: report()})
        self.assertTrue(self.run_import(api).pipeline.evidence.filter(kind='CI_TEST_REPORT').exists())

    def test_binding_of_other_run_sha_or_attempt_is_refused(self):
        # One distinct attempt per case, so each case is a fresh import.
        cases = [('run_id', 9), ('head_sha', 'f' * 40), ('run_attempt', 99), ('job', 'lint')]
        for attempt, (field, wrong) in enumerate(cases, start=1):
            with self.subTest(field=field):
                good = {'run_id': 8, 'run_attempt': attempt, 'head_sha': self.sha, 'job': 'tests'}
                api = Fixture(self.sha, attempt=attempt, artifacts=[artifact(21, 'junit-job-tests', 8, self.sha)],
                              zips={21: report({**good, field: wrong})})
                row = self.run_import(api)
                self.assertFalse(row.pipeline.evidence.filter(kind='CI_TEST_REPORT').exists())
                self.assertEqual(self.codes(row), ['report_binding_unproven'])
                self.assertEqual(collection_status(row.pipeline)['missing'][-1]['code'], 'report_binding_unproven')

    def test_textual_report_without_binding_or_wrong_scope_is_refused(self):
        api = Fixture(self.sha, artifacts=[artifact(21, 'junit-job-tests', 8, self.sha)], zips={21: report()})
        self.assertEqual(self.codes(self.run_import(api)), ['report_binding_unproven'])

    def test_wrong_artifact_scope_is_refused_without_download(self):
        api = Fixture(self.sha, artifacts=[artifact(21, 'junit-job-tests', 77, self.sha)], zips={})
        row = self.run_import(api)  # zips is empty: a download attempt would raise KeyError.
        self.assertEqual(self.codes(row), ['report_binding_unproven'])

    def test_duplicate_job_names_cannot_be_bound(self):
        api = Fixture(self.sha, jobs=[{'id': 11, 'name': 'tests'}, {'id': 12, 'name': 'tests'}],
                      artifacts=[artifact(21, 'junit-job-tests', 8, self.sha)], zips={21: report(self.binding())})
        row = self.run_import(api)
        self.assertFalse(row.pipeline.evidence.filter(kind='CI_TEST_REPORT').exists())
        self.assertEqual(self.codes(row), ['report_binding_unproven', 'report_binding_unproven'])

    def test_textual_and_numeric_for_same_job_is_ambiguous(self):
        api = Fixture(self.sha, artifacts=[artifact(21, 'junit-job-tests', 8, self.sha), artifact(22, 'junit-job-11', 8, self.sha)],
                      zips={21: report(self.binding()), 22: report()})
        row = self.run_import(api)
        self.assertFalse(row.pipeline.evidence.filter(kind='CI_TEST_REPORT').exists())
        self.assertEqual(self.codes(row), ['report_absent_or_ambiguous'])

    # --- Log windows ----------------------------------------------------------------------
    def test_large_log_gets_labelled_window_evidence_and_full_log_is_kept(self):
        noise = ''.join(f'2026-01-01T10:00:00Z step output line {i}\n' for i in range(900))
        log = (noise + 'E   AssertionError: boom\n##[error]Process completed with exit code 1.\n' + noise[:2000]).encode()
        row = self.run_import(Fixture(self.sha, log=log))
        logs = list(row.pipeline.evidence.filter(kind='JOB_LOG').order_by('created_at'))
        self.assertEqual([a.producer for a in logs], ['github_actions_public_v1', 'decisive_log_windows_v1'])
        self.assertGreater(len(logs[0].payload['log']), LIMIT)
        self.assertLessEqual(len(logs[1].payload['log']), LIMIT)
        self.assertIn('AssertionError: boom', logs[1].payload['log'])
        self.assertIn('run 8, attempt 1', logs[1].payload['_evidence']['source']['reference'])
        one01 = next(c for c in capabilities(self.user, row.pipeline_id) if c['analyzer'] == '1.01')
        self.assertTrue(one01['admissible']);self.assertEqual(one01['evidence_ids'], [str(logs[1].pk)])

    # --- Workflow definition --------------------------------------------------------------
    def test_workflow_definition_imported_with_provenance(self):
        yaml = b'name: CI\non: push\njobs:\n  tests:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo ok\n'
        with patch('ci_integration.services.GitReader.read_file', return_value=yaml) as read:
            row = self.run_import(Fixture(self.sha, workflow_path='.github/workflows/ci.yml'))
        read.assert_called_once_with(self.sha, '.github/workflows/ci.yml')
        item = row.pipeline.evidence.get(kind='WORKFLOW_DEFINITION')
        self.assertEqual(item.producer, 'git_reader_workflow_v1');self.assertEqual(item.origin, 'USER_IMPORT')
        self.assertIn(self.sha, item.payload['_evidence']['source']['reference'])
        self.assertEqual(row.pipeline.mode, 'OBSERVED_IMPORT')
        self.assertTrue(all(j.command_id == '' for j in row.pipeline.jobs.all()))
        four09 = next(c for c in capabilities(self.user, row.pipeline_id) if c['analyzer'] == '4.09')
        self.assertTrue(four09['admissible'])

    def test_missing_workflow_file_leaves_no_evidence(self):
        row = self.run_import(Fixture(self.sha, workflow_path='.github/workflows/absent.yml'))
        self.assertFalse(row.pipeline.evidence.filter(kind='WORKFLOW_DEFINITION').exists())

    # --- Multi-run import, idempotence, token never stored --------------------------------
    def test_import_runs_command_idempotent_and_token_never_stored(self):
        runs = [{'id': 8, 'run_attempt': 1, 'workflow_id': 3, 'status': 'completed'},
                {'id': 6, 'run_attempt': 1, 'workflow_id': 4, 'status': 'completed'},
                {'id': 7, 'run_attempt': 1, 'workflow_id': 3, 'status': 'in_progress'}]
        make = lambda name, token='': Fixture(self.sha, runs=runs, token=token)
        out = StringIO()
        with patch.dict('os.environ', {'GH_T': TOKEN}), patch('ci_integration.management.commands.import_runs.GitHub', side_effect=make):
            call_command('import_runs', user='s1', repository='sample/repo', workflow_id=3, limit=5, stdout=out)
            call_command('import_runs', user='s1', repository='sample/repo', workflow_id=3, limit=5, stdout=out)
        self.assertEqual(CIImport.objects.count(), 1)  # Only run 8 matches; second call reuses it.
        self.assertNotIn(TOKEN, out.getvalue())
        stored = json.dumps([list(Artifact.objects.values_list('payload', flat=True)),
                             list(CIImport.objects.values_list('receipt', flat=True))], default=str)
        self.assertNotIn(TOKEN, stored);self.assertNotIn('ghp_', stored)

    def test_import_runs_exception_does_not_expose_token(self):
        secret = 'synthetic-secret-token'
        out = StringIO()
        with patch.dict('os.environ', {'GH_T': secret}), patch(
                'ci_integration.management.commands.import_runs.GitHub', side_effect=Exception(secret)):
            with self.assertRaisesRegex(CommandError, 'listing refused') as raised:
                call_command('import_runs', user='s1', repository='sample/repo', workflow_id=3, stdout=out)
        self.assertNotIn(secret, str(raised.exception));self.assertNotIn(secret, out.getvalue())


class Sprint1UnitTests(SimpleTestCase):
    def test_windows_respect_limit_and_absent_markers(self):
        self.assertEqual(decisive_windows('all good\nnothing here\n')[0], None)
        big = '\n'.join(f'##[error] failure {i} ' + 'x' * 200 for i in range(200))
        excerpt, info = decisive_windows(big)
        self.assertLessEqual(len(excerpt), LIMIT);self.assertGreater(info['markers'], 0)

    def test_windows_detect_timestamped_and_naked_e_markers(self):
        for log, marker in (('2026-10-02T12:54:32.1Z E           ResourceWarning: boom', 'ResourceWarning: boom'),
                            ('E   AssertionError: boom', 'AssertionError: boom')):
            excerpt, info = decisive_windows(log)
            self.assertIsNotNone(excerpt);self.assertIn(marker, excerpt);self.assertEqual(info['markers'], 1)

    def test_windows_ignore_non_error_lines(self):
        for log in ('2026-01-01T10:00:00Z Everything fine', 'HELLO   world'):
            self.assertIsNone(decisive_windows(log)[0])

    def test_workflow_yaml_binding_contract(self):
        path = settings.BASE_DIR.parent / '.github' / 'workflows' / 'idp-ci.yml'
        if not path.is_file():
            root = next((parent for parent in settings.BASE_DIR.parents
                         if (parent / 'artifacts').is_dir()), None)
            self.assertIsNotNone(root, 'Repository root containing artifacts not found')
            path = root / 'artifacts' / 'agentic-orchestrator-production-review' / 'isolated-copy' / '.github' / 'workflows' / 'idp-ci.yml'
        self.assertTrue(path.is_file(), f'Workflow contract file not found: {path}')
        workflow = path.read_text(encoding='utf-8')
        jobs = re.search(r'^jobs:\s*$', workflow, re.MULTILINE)
        self.assertIsNotNone(jobs)
        job_keys = re.findall(r'^  [A-Za-z_][\w-]*:\s*$', workflow[jobs.end():], re.MULTILINE)
        self.assertEqual(job_keys, ['  tests:'])
        self.assertNotRegex(workflow, r'(?m)^\s+strategy:|^\s+matrix:|^    name:')
        self.assertIn('idp-binding.json', workflow)
        self.assertIn('github.event.pull_request.head.sha || github.sha', workflow)

        upload = re.search(r'(?m)^      - name: Upload JUnit\s*$', workflow)
        self.assertIsNotNone(upload)
        next_step = re.search(r'(?m)^      - ', workflow[upload.end():])
        upload_block = workflow[upload.start():upload.end() + next_step.start() if next_step else None]
        self.assertIn('uses: actions/upload-artifact@', upload_block)
        self.assertIn('name: junit-job-${{ github.job }}', upload_block)
        path_field = re.search(r'(?m)^          path: \|\s*$', upload_block)
        self.assertIsNotNone(path_field)
        path_lines = []
        for line in upload_block[path_field.end():].splitlines():
            if line.strip() and not line.startswith('            '):
                break
            if line.strip():
                path_lines.append(line.strip())
        self.assertEqual(path_lines, ['reports/junit/*.xml', 'reports/junit/idp-binding.json'])

        merge = re.search(r'(?m)^      - name: Merge JUnit files[^\n]*$', workflow)
        self.assertIsNotNone(merge)
        next_step = re.search(r'(?m)^      - ', workflow[merge.end():])
        merge_block = workflow[merge.start():merge.end() + next_step.start() if next_step else None]
        self.assertIn('ET.ElementTree(root).write', merge_block)
        self.assertIn('reports/junit/junit.xml', merge_block)

    def test_binding_reader_rejects_malformed(self):
        self.assertIsNone(junit_binding(report()))
        self.assertIsNone(junit_binding(report({'run_id': '8', 'run_attempt': 1, 'head_sha': 'a', 'job': 't'})))
        self.assertIsNone(junit_binding(report({'run_id': 8, 'run_attempt': 1, 'head_sha': 'a', 'job': 't', 'x': 1})))
        self.assertEqual(junit(report({'run_id': 8, 'run_attempt': 1, 'head_sha': 'a', 'job': 't'}))[0]['outcome'], 'fail')

    def test_403_is_forbidden_not_missing(self):
        class Row:  # Minimal receipt holder for diagnostics only.
            pass
        with patch('ci_integration.diagnostics.CIImport.objects') as manager:
            receipt = {'issues': [{'resource': 'log', 'job_id': 1, 'code': 'http_403'},
                                  {'resource': 'tests', 'job_id': 1, 'code': 'report_binding_unproven'}]}
            import hashlib
            from delivery.models import encoded
            row = Row();row.receipt = receipt;row.sha256 = hashlib.sha256(encoded(receipt)).hexdigest()
            row.remote_run_id = 8;row.remote_attempt = 1
            manager.filter.return_value.first.return_value = row
            run = type('R', (), {'evidence': type('E', (), {'values': staticmethod(lambda *a: [])})()})()
            status = collection_status(run)
        self.assertEqual([i['code'] for i in status['access_refused']], ['http_403'])
        self.assertEqual([i['code'] for i in status['missing']], ['report_binding_unproven'])
