"""Phase 1D reference scenarios: real Git fixtures and real trusted subprocesses."""
from copy import deepcopy
from datetime import timedelta
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import uuid
from unittest import TestCase as PlainTestCase
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction
from django.http import Http404
from django.test import TestCase, override_settings
from django.utils import timezone

from workflow.models import Project, Repository, Commit, PipelineRun, JobRun, JobDependency
from workflow.services.projects import create_project
from workflow.services.git_reader import GitReader, register_repository
from workflow.services.pipeline_manifest import validate_manifest
from workflow.services.pipelines import (create_pipeline, orchestrate, attach_manifest,
    cancel_pipeline, _write)
from workflow.services.pipeline_process import run_trusted, OUTPUT_BYTES
from workflow.services.pipeline_commands import SOURCE_PATHS
from .fixtures import build_fixture, git, snapshot


def manifest(*keys, retries=1):
    keys = keys or ('checks', 'build', 'tests')
    stage = {'checks': 'CHECKS', 'build': 'BUILD', 'tests': 'TESTS',
             'prepare': 'PREPARE', 'delivery': 'DEMO_DELIVERY', 'observe': 'OBSERVE'}
    return {'version': 1, 'jobs': [{'job_key': key, 'stage': stage[key],
        'command_id': 'demo.' + key + '.v1', 'needs': [] if n == 0 else [keys[n-1]],
        'timeout_s': 5, 'max_attempts': retries} for n, key in enumerate(keys)]}


class PipelineTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.fixture_temp = TemporaryDirectory()
        cls.addClassCleanup(cls.fixture_temp.cleanup)
        cls.source = Path(cls.fixture_temp.name).resolve() / 'source'
        cls.shas = build_fixture(cls.source)

    @classmethod
    def setUpTestData(cls):
        cls.alice = get_user_model().objects.create_user(username='pipeline-alice')
        cls.bob = get_user_model().objects.create_user(username='pipeline-bob')

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.path = self.root / 'repo'
        shutil.copytree(self.source, self.path)
        self.runtime = self.root / 'runtime'
        self.runtime.mkdir()
        self.options = override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=(self.root,), RUNTIME=self.runtime)
        self.options.enable()
        self.addCleanup(self.options.disable)
        self.network = patch('requests.sessions.Session.request', side_effect=AssertionError('Network forbidden'))
        self.network.start()
        self.addCleanup(self.network.stop)
        self.project = create_project(self.alice, name='Pipeline demo', slug='pipeline')
        self.repository = register_repository(project=self.project, name='fixture', path=self.path, kind='SIMULATION')
        GitReader(self.repository.pk, project_id=self.project.pk).import_commits()
        self.good = Commit.objects.get(repository=self.repository, sha=self.shas[0])
        self.bad = Commit.objects.get(repository=self.repository, sha=self.shas[1])

    def create(self, **kwargs):
        defaults = {'request_key': uuid.uuid4(), 'manifest': manifest(), 'commit_id': self.good.pk}
        defaults.update(kwargs)
        commit = defaults.pop('commit_id')
        return create_pipeline(self.alice, self.project.pk, self.repository.pk, commit, **defaults)

    def test_01_valid_pipeline_and_jobs(self):
        run = self.create()
        self.assertEqual(run.status, 'QUEUED')
        self.assertEqual(run.repository, self.repository)
        self.assertIsNone(run.manifest_artifact)
        self.assertEqual(run.jobs.count(), 3)
        self.assertEqual(JobDependency.objects.count(), 2)

    def test_02_replayed_key_same_run_and_new_key_new_run(self):
        key = uuid.uuid4()
        first = self.create(request_key=key)
        self.assertEqual(self.create(request_key=key).pk, first.pk)
        self.assertNotEqual(self.create().pk, first.pk)
        self.assertEqual(PipelineRun.objects.count(), 2)
        with self.assertRaises(ValidationError):
            self.create(request_key=key, commit_id=self.bad.pk)

    def test_03_foreign_repository_commit_and_user_refused(self):
        other = self.root / 'other'
        shutil.copytree(self.source, other)
        repo = register_repository(project=self.project, name='other', path=other, kind='SIMULATION')
        GitReader(repo.pk, project_id=self.project.pk).import_commits()
        foreign = Commit.objects.filter(repository=repo).first()
        with self.assertRaises(Http404):
            self.create(commit_id=foreign.pk)
        with self.assertRaises(Http404):
            create_pipeline(self.bob, self.project.pk, self.repository.pk, self.good.pk,
                            request_key=uuid.uuid4(), manifest=manifest())
        run = self.create()
        with self.assertRaises(Http404):
            orchestrate(self.bob, run.pk)

    def test_04_real_repository_never_reaches_runner(self):
        # Registered kind is intentionally immutable, so register another real repo.
        real_path = self.root / 'real'
        shutil.copytree(self.source, real_path)
        real = register_repository(project=self.project, name='real', path=real_path, kind='REAL')
        GitReader(real.pk, project_id=self.project.pk).import_commits()
        commit = Commit.objects.filter(repository=real).first()
        with patch('workflow.services.pipelines.run_trusted') as process:
            with self.assertRaises(ValidationError):
                create_pipeline(self.alice, self.project.pk, real.pk, commit.pk,
                                request_key=uuid.uuid4(), manifest=manifest())
            observed = create_pipeline(self.alice, self.project.pk, real.pk, commit.pk,
                request_key=uuid.uuid4(), mode='OBSERVED_IMPORT', manifest=manifest())
            with self.assertRaises(ValidationError):
                orchestrate(self.alice, observed.pk)
            process.assert_not_called()

    def test_05_manifest_accepts_dag_rejects_cycle_self_unknown_parent(self):
        self.assertEqual(len(validate_manifest(manifest())['jobs']), 3)
        for needs in (['checks'], ['missing'], ['tests']):
            value = manifest()
            value['jobs'][0]['needs'] = needs
            with self.assertRaises(ValidationError):
                self.create(manifest=value)
        self.assertFalse(PipelineRun.objects.exists())

    def test_06_dependency_cross_pipeline_and_self_refused(self):
        a, b = self.create(), self.create()
        one = a.jobs.get(job_key='checks')
        other = b.jobs.get(job_key='checks')
        with self.assertRaises(ValidationError):
            JobDependency.objects.create(job=one, prerequisite=other)
        with self.assertRaises(ValidationError), transaction.atomic():
            one.needs.add(one)
        # Bulk adds must validate the graph within the batch, not only the database.
        c, d = a.jobs.get(job_key='checks'), a.jobs.get(job_key='tests')
        with self.assertRaises(ValidationError):
            JobDependency.objects.bulk_create([JobDependency(job=c, prerequisite=d)])

    def test_07_no_prerequisite_and_success_chain_execute(self):
        run = self.create(manifest=manifest('checks', 'build', 'tests', 'prepare', 'delivery', 'observe'))
        before = snapshot(self.path)
        result = orchestrate(self.alice, run.pk)
        self.assertEqual(result.status, 'SUCCEEDED')
        self.assertTrue(all(j.status == 'SUCCEEDED' and j.exit_code == 0 for j in result.jobs.all()))
        self.assertTrue(all(j.duration_ms is not None and j.duration_ms >= 0 for j in result.jobs.all()))
        self.assertEqual(snapshot(self.path), before)
        contexts = [j.execution_context for j in result.jobs.all()]
        self.assertTrue(all(c['commit_sha'] == self.good.sha for c in contexts))
        self.assertTrue(all(set(c['source_hashes']) == set(SOURCE_PATHS) for c in contexts))
        with patch('workflow.services.pipelines.run_trusted') as process:
            self.assertEqual(orchestrate(self.alice, run.pk).pk, run.pk)
            process.assert_not_called()

    def test_08_failed_prerequisite_skips_dependents_exit_preserved(self):
        run = self.create(commit_id=self.bad.pk, manifest=manifest('tests', 'prepare', 'delivery'))
        result = orchestrate(self.alice, run.pk)
        self.assertEqual(result.status, 'FAILED')
        job = result.jobs.get(job_key='tests')
        self.assertEqual(job.status, 'FAILED')
        self.assertEqual(job.exit_code, 1)
        self.assertGreaterEqual(job.duration_ms, 0)
        for child in result.jobs.exclude(job_key='tests'):
            self.assertEqual(child.status, 'SKIPPED')
            self.assertIsNone(child.started_at)
            self.assertTrue(child.skip_reason)

    def test_09_retry_new_line_and_previous_attempt_immutable(self):
        run = self.create(commit_id=self.bad.pk, manifest=manifest('tests', 'prepare', retries=2))
        result = orchestrate(self.alice, run.pk)
        attempts = list(result.jobs.filter(job_key='tests').order_by('attempt'))
        self.assertEqual([j.attempt for j in attempts], [1, 2])
        self.assertEqual([j.exit_code for j in attempts], [1, 1])
        self.assertNotEqual(attempts[0].pk, attempts[1].pk)
        original = attempts[0].stdout
        attempts[0].stdout = 'overwrite'
        with self.assertRaises(ValidationError):
            attempts[0].save()
        with self.assertRaises(ValidationError):
            JobRun.objects.filter(pk=attempts[0].pk).update(stdout='overwrite')
        self.assertEqual(JobRun.objects.get(pk=attempts[0].pk).stdout, original)
        self.assertEqual(result.jobs.get(job_key='prepare').needs.get().attempt, 2)

    def test_10_unknown_command_shell_env_paths_and_variables_rejected(self):
        for field in ('run', 'shell', 'args', 'env', 'path', 'variables'):
            value = manifest()
            value['jobs'][0][field] = 'untrusted'
            with self.assertRaises(ValidationError):
                self.create(manifest=value)
        value = manifest()
        value['jobs'][0]['command_id'] = 'python -c arbitrary'
        with self.assertRaises(ValidationError):
            self.create(manifest=value)
        self.assertFalse(PipelineRun.objects.exists())

    def test_11_waiting_manifest_attach_and_replay(self):
        key = uuid.uuid4()
        run = self.create(manifest=None, request_key=key)
        self.assertEqual(run.status, 'WAITING_ARTIFACT')
        with self.assertRaises(ValidationError):
            orchestrate(self.alice, run.pk)
        attach_manifest(self.alice, run.pk, manifest())
        self.assertEqual(self.create(manifest=None, request_key=key).pk, run.pk)
        self.assertEqual(PipelineRun.objects.get(pk=run.pk).status, 'QUEUED')
        with self.assertRaises(ValidationError):
            attach_manifest(self.alice, run.pk, manifest())

    def test_12_dates_and_context_validation(self):
        run = self.create()
        run.started_at = timezone.now()
        with self.assertRaises(ValidationError):
            run.full_clean()
        job = run.jobs.first()
        job.execution_context = {'token': 'obvious-test-only-secret'}
        with self.assertRaises(ValidationError):
            job.full_clean()
        job.refresh_from_db()
        job.status, job.started_at = 'RUNNING', timezone.now()
        job.finished_at = job.started_at - timedelta(seconds=1)
        with self.assertRaises(ValidationError):
            job.full_clean()

    def test_13_cancel_before_start_no_process(self):
        run = self.create()
        with patch('workflow.services.pipelines.run_trusted') as process:
            cancel_pipeline(self.alice, run.pk)
            self.assertEqual(orchestrate(self.alice, run.pk).status, 'CANCELLED')
            process.assert_not_called()
        self.assertTrue(all(j.status == 'CANCELLED' for j in run.jobs.all()))

    def test_14_timeout_aggregated_with_errors_not_success(self):
        run = self.create(manifest=manifest('checks', 'build'))
        outcome = {'status': 'TIMED_OUT', 'exit_code': -9, 'duration_ms': 12,
                   'stdout': '', 'stderr': '', 'output_truncated': False, 'error_summary': 'process_timeout'}
        with patch('workflow.services.pipelines.run_trusted', return_value=outcome):
            result = orchestrate(self.alice, run.pk)
        self.assertEqual(result.status, 'COMPLETED_WITH_ERRORS')
        self.assertEqual(result.jobs.get(job_key='checks').status, 'TIMED_OUT')
        self.assertEqual(result.jobs.get(job_key='build').status, 'SKIPPED')

    def test_15_unapproved_source_content_never_executed(self):
        (self.path / 'app.py').write_bytes(b'raise RuntimeError("must never execute")\n')
        git(self.path, 'add', '--', 'app.py')
        git(self.path, 'commit', '-m', 'unapproved fixture source')
        GitReader(self.repository.pk, project_id=self.project.pk).import_commits()
        commit = Commit.objects.get(repository=self.repository, sha=git(self.path, 'rev-parse', 'HEAD'))
        run = self.create(commit_id=commit.pk)
        with patch('workflow.services.pipelines.run_trusted') as process:
            self.assertEqual(orchestrate(self.alice, run.pk).status, 'COMPLETED_WITH_ERRORS')
            process.assert_not_called()

    def test_16_no_backend_or_analyzer_called(self):
        run = self.create(manifest=manifest('checks'))
        with patch('console.services.Backend', side_effect=AssertionError('8005 forbidden')), \
             patch('hybrid_analyzers.service.analyze', side_effect=AssertionError('Analyzer forbidden')), \
             patch('pipeline_prototypes.service.analyze', side_effect=AssertionError('Analyzer forbidden'), create=True):
            self.assertEqual(orchestrate(self.alice, run.pk).status, 'SUCCEEDED')

    def test_17_rerun_links_parent_and_never_overwrites(self):
        first = self.create()
        next_run = self.create(trigger='RERUN', rerun_of=first.pk)
        self.assertNotEqual(first.pk, next_run.pk)
        self.assertEqual(next_run.rerun_of_id, first.pk)
        with self.assertRaises(ValidationError):
            self.create(trigger='RERUN')

    def test_18_running_crash_is_not_automatically_resumed(self):
        run = self.create()
        _write(run, 'RUNNING', started_at=timezone.now())
        with patch('workflow.services.pipelines.run_trusted') as process:
            with self.assertRaises(ValidationError):
                orchestrate(self.alice, run.pk)
            process.assert_not_called()

    def test_19_manifest_budgets_and_types(self):
        for field, value in (('timeout_s', 11), ('max_attempts', 4), ('max_attempts', True), ('needs', ['checks', 'checks'])):
            bad = manifest()
            bad['jobs'][0][field] = value
            with self.assertRaises(ValidationError):
                validate_manifest(bad)


class BoundedProcessTests(PlainTestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()

    def execute(self, code, timeout=.4):
        helper = self.root / 'trusted-test-helper.py'
        # Server-owned testing helper, never accepted from a repository/manifest.
        helper.write_text('import sys\nassert sys.stdin.buffer.readline(32)==b"IDP_START\\n"\n' + code, encoding='utf-8')
        return run_trusted([sys.executable, '-I', '-S', '-B', str(helper)], self.root, timeout_s=timeout)

    def test_exit_and_duration_measured_monotonically(self):
        with patch('workflow.services.pipeline_process.time.time', side_effect=AssertionError('Wall clock forbidden')):
            result = self.execute('print("out")\nprint("err",file=sys.stderr)\nraise SystemExit(7)\n', timeout=3)
        self.assertEqual(result['exit_code'], 7)
        self.assertEqual(result['status'], 'FAILED')
        self.assertIn('out', result['stdout'])
        self.assertIn('err', result['stderr'])
        self.assertGreaterEqual(result['duration_ms'], 0)

    def test_timeout_kills_descendant_tree(self):
        marker = self.root / 'descendant-survived'
        child = 'import time; from pathlib import Path; time.sleep(2); Path(' + repr(str(marker)) + ').write_text("BAD")'
        code = 'import subprocess,time\nsubprocess.Popen([sys.executable,"-I","-c",' + repr(child) + '])\nprint("child-spawned",flush=True)\ntime.sleep(10)\n'
        result = self.execute(code, timeout=1.2)
        self.assertEqual(result['status'], 'TIMED_OUT')
        self.assertIn('child-spawned', result['stdout'])
        # A short polling window verifies the descendant's delayed write cannot occur.
        time.sleep(2.2)
        self.assertFalse(marker.exists())
        self.assertIsNotNone(result['exit_code'])

    def test_output_bounded_on_both_streams(self):
        result = self.execute('sys.stdout.buffer.write(b"x"*100000)\nsys.stdout.flush()\nsys.stderr.buffer.write(b"y"*100000)\n', timeout=3)
        self.assertEqual(result['status'], 'FAILED')
        self.assertTrue(result['output_truncated'])
        self.assertLessEqual(len(result['stdout'].encode()) + len(result['stderr'].encode()), OUTPUT_BYTES)

    def test_shell_false_and_environment_not_inherited(self):
        original = subprocess.Popen
        def checked(argv, **kwargs):
            self.assertIs(kwargs['shell'], False)
            self.assertNotIn('PYTHONPATH', kwargs['env'])
            return original(argv, **kwargs)
        with patch('workflow.services.pipeline_process.subprocess.Popen', side_effect=checked):
            self.assertEqual(self.execute('pass\n', timeout=3)['status'], 'SUCCEEDED')
