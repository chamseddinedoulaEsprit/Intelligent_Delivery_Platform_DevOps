"""Synthetic import fixtures for derived hybrid observations and planning only."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.http import Http404
from django.test import TestCase, override_settings

from workflow.tests.fixtures import build_fixture
from workflow.services.git_reader import register_repository
from workflow.services.projects import create_project
from delivery.services.dispatch import capabilities
from delivery.services.evidence import put
from .services import bind, import_attempt
from .test_sprint1 import Fixture


def empty_engine(log, output_dir):
    return {'facts': {'candidates': []}}


class Sprint3bImportTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.path = Path(cls.tmp.name) / 'repo'
        cls.shas = build_fixture(cls.path)

    def setUp(self):
        scope = override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=(self.path.parent,))
        scope.enable()
        self.addCleanup(scope.disable)
        self.user = get_user_model().objects.create_user(username='s3b-owner')
        repo = register_repository(project=create_project(self.user, name='S3B', slug='s3b'),
                                   name='Fixture', path=self.path, kind='REAL')
        self.sha = self.shas[1]
        self.link = bind(self.user, repo.pk, 'sample/repo', client=Fixture(self.sha))

    def run_import(self, log):
        with patch('ci_integration.hybrid_excerpt._engine', side_effect=empty_engine):
            return import_attempt(self.user, self.link.pk, 8, 1, client=Fixture(self.sha, log=log))

    def test_explicit_rules_create_bounded_exact_provenance_and_chain(self):
        log = ('2026-01-01T10:00:00Z ##[error]synthetic first\n'
               'E   AssertionError: synthetic second\n'
               'Error: synthetic third\n'
               'check................Failed\n').encode()
        imported = self.run_import(log)
        source = imported.pipeline.evidence.get(kind='JOB_LOG')
        item = imported.pipeline.evidence.get(kind='OBSERVATIONS')
        self.assertEqual(item.producer, 'hybrid_decisive_lines_v1_0_1')
        self.assertEqual(item.observed_at, source.observed_at)
        self.assertEqual(item.job_id, source.job_id)
        reference = item.payload['_evidence']['source']['reference']
        for value in (f'job=11', 'run=8', 'attempt=1', f'sha={self.sha}',
                      f'job_log_sha256={source.sha256}'):
            self.assertIn(value, reference)
        observations = item.payload['observations']
        self.assertEqual(len(observations), 3)
        self.assertEqual([row['statement'] for row in observations],
                         ['##[error]synthetic first', 'E   AssertionError: synthetic second',
                          'Error: synthetic third'])
        self.assertEqual([row['source_line'] for row in observations], [1, 2, 3])
        self.assertTrue(all(row['rule'] == 'generic_rule' for row in observations))
        self.assertTrue(all(row['available_at'] == source.observed_at.isoformat() for row in observations))
        selected = {row['analyzer']: row for row in capabilities(self.user, imported.pipeline_id)}
        self.assertTrue(selected['2.02']['admissible'], selected['2.02']['reasons'])
        self.assertEqual(selected['2.02']['analysis_status'], 'READY')
        self.assertFalse(selected['2.03']['admissible'])
        self.assertEqual(selected['2.03']['analysis_status'], 'WAITING_DATA')
        self.assertTrue(any(reason.get('artifact_type') == 'COMPONENT_MAP' or
                            reason.get('message', '').find('COMPONENT_MAP') >= 0
                            for reason in selected['2.03']['reasons']))
        self.assertFalse(selected['2.02']['authorizes_execution'])
        other = get_user_model().objects.create_user(username='s3b-other')
        with self.assertRaises(Http404):
            capabilities(other, imported.pipeline_id)

    def test_no_rule_means_no_observations(self):
        imported = self.run_import(b'Backport label added\nEverything fine\n')
        self.assertFalse(imported.pipeline.evidence.filter(kind='OBSERVATIONS').exists())
        row = next(item for item in capabilities(self.user, imported.pipeline_id)
                   if item['analyzer'] == '2.02')
        self.assertEqual(row['analysis_status'], 'WAITING_DATA')

    def test_engine_candidate_is_never_promoted_to_observation(self):
        ranked = [{'start_line': 1, 'end_line': 1, 'score': 0.9, 'source': 'engine_1_01_window'}]
        with patch('ci_integration.services.rank_decisive', return_value=ranked):
            imported = import_attempt(self.user, self.link.pk, 8, 1,
                                      client=Fixture(self.sha, log=b'synthetic possible line\n'))
        self.assertFalse(imported.pipeline.evidence.filter(kind='OBSERVATIONS').exists())

    def test_derived_failure_does_not_break_import(self):
        with patch('ci_integration.services.rank_decisive', side_effect=ValueError('synthetic failure')):
            imported = import_attempt(self.user, self.link.pk, 8, 1,
                                      client=Fixture(self.sha, log=b'E   AssertionError: synthetic\n'))
        self.assertTrue(imported.pipeline.evidence.filter(kind='JOB_LOG').exists())
        self.assertFalse(imported.pipeline.evidence.filter(kind='OBSERVATIONS').exists())

    def test_derived_evidence_write_failure_rolls_back_only_savepoint(self):
        def reject_derived(run, kind, payload, **kwargs):
            if kind == 'OBSERVATIONS':
                raise ValueError('synthetic derived write failure')
            return put(run, kind, payload, **kwargs)
        with patch('ci_integration.hybrid_excerpt._engine', side_effect=empty_engine), \
                patch('ci_integration.services.put', side_effect=reject_derived):
            imported = import_attempt(self.user, self.link.pk, 8, 1,
                                      client=Fixture(self.sha, log=b'E   AssertionError: synthetic\n'))
        self.assertTrue(imported.pipeline.evidence.filter(kind='JOB_LOG').exists())
        self.assertFalse(imported.pipeline.evidence.filter(kind='OBSERVATIONS').exists())
