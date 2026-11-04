"""Imported runs → measured 4.09 graph, automatic agentic planning, objectives table (synthetic API fixture)."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings
from django.urls import reverse

from delivery.models import AnalysisRun
from delivery.objectives import objectives
from delivery.services.dispatch import assess, capabilities
from delivery.registry import SPECS
from supervisor.auto_trigger import auto_key, trigger_after_import
from supervisor.models import Investigation
from supervisor.test_orchestrator import FakeOllama, MODELS, plan
from workflow.services.git_reader import register_repository
from workflow.services.projects import create_project
from workflow.tests.fixtures import build_fixture

from .services import bind, import_attempt
from .test_sprint1 import Fixture

YAML = (b'name: CI\non: push\njobs:\n  build:\n    runs-on: ubuntu-latest\n    steps:\n      - run: make\n'
        b'  tests:\n    needs: build\n    runs-on: ubuntu-latest\n    steps:\n      - run: pytest\n')
JOBS = [{'id': 11, 'name': 'build'}, {'id': 12, 'name': 'tests'}]


class SuccessFixture(Fixture):
    """SYNTHETIC API FIXTURE: same run, but green (run and jobs concluded 'success')."""
    def get(self, path, *, binary=False):
        data = super().get(path, binary=binary)
        if isinstance(data, dict) and data.get('conclusion') == 'failure':
            data = {**data, 'conclusion': 'success'}
        if isinstance(data, dict) and isinstance(data.get('jobs'), list):
            data = {**data, 'jobs': [{**j, 'conclusion': 'success'} for j in data['jobs']]}
        return data


@override_settings(IDP_BO_MODELS=MODELS, IDP_AGENTIC_ORCHESTRATOR_MODEL='llama3.1:8b',
                   IDP_OLLAMA='http://127.0.0.1:11434')
class AutoAgentTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp = TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup)
        cls.path = Path(cls.tmp.name) / 'repo';cls.shas = build_fixture(cls.path)

    def setUp(self):
        self.override = override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=(self.path.parent,))
        self.override.enable();self.addCleanup(self.override.disable)
        self.user = get_user_model().objects.create_user(username='auto')
        self.repo = register_repository(project=create_project(self.user, name='Auto', slug='auto'),
                                        name='Fixture', path=self.path, kind='REAL')
        self.sha = self.shas[1]
        self.link = bind(self.user, self.repo.pk, 'sample/repo', client=Fixture(self.sha))
        self.backend = patch('console.services.Backend.request', side_effect=AssertionError('No 8005 call')).start()
        self.addCleanup(patch.stopall)

    def imported(self, yaml=YAML, jobs=JOBS):
        api = Fixture(self.sha, jobs=jobs, workflow_path='.github/workflows/ci.yml')
        with patch('ci_integration.services.GitReader.read_file', return_value=yaml):
            return import_attempt(self.user, self.link.pk, api.run_id, api.attempt, client=api)

    def four09(self, pipeline):
        return next(c for c in capabilities(self.user, pipeline.pk) if c['analyzer'] == '4.09')

    # --- 4.09 on an imported run --------------------------------------------------------
    def test_needs_build_measured_graph_for_imported_run(self):
        row = self.imported()
        self.assertTrue(self.four09(row.pipeline)['admissible'])
        event = row.pipeline.events.get(kind='pipeline_completed')
        inputs, _, reasons, _ = assess(event, SPECS['4.09'])
        self.assertEqual(reasons, [])
        self.assertEqual(inputs['pipeline_graph']['edges'], [{'from': 'gha-11', 'to': 'gha-12', 'kind': 'hard'}])
        self.assertEqual(set(inputs['pipeline_graph']['nodes']), {'gha-11', 'gha-12'})

    def test_ambiguous_mapping_leaves_4_09_waiting_with_reason(self):
        row = self.imported(jobs=[{'id': 11, 'name': 'build'}, {'id': 12, 'name': 'tests (ubuntu)'}])
        item = self.four09(row.pipeline)
        self.assertFalse(item['admissible'])
        self.assertEqual(item['reasons'][0]['detail'], 'mapping_ambiguous')
        self.assertIn('Graphe non construit', item['reasons'][0]['message'])

    def test_import_stores_commit_diff_for_2_02(self):
        row = self.imported()
        diff = row.pipeline.evidence.filter(kind='GIT_DIFF').first()
        self.assertIsNotNone(diff)
        self.assertEqual((diff.producer, diff.origin), ('git_reader_diff_v1', 'USER_IMPORT'))
        self.assertEqual(diff.payload['head'], self.sha)
        self.assertTrue(diff.payload['diff'].startswith('diff --git'))

    # --- automatic planning ---------------------------------------------------------------
    @override_settings(IDP_AGENTIC_ORCHESTRATOR=True, IDP_AGENTIC_AUTO_TRIGGER=True)
    def test_failed_import_prepares_plan_without_submission_and_is_idempotent(self):
        row = self.imported()
        fake = FakeOllama(plan(('1.01', 'developer', [])))
        inv = trigger_after_import(self.user, row.pipeline, client=fake)
        self.assertEqual(inv.request_key, auto_key(row.pipeline_id))
        agentic = inv.summary['agentic_orchestrator']
        self.assertEqual(agentic['trigger'], 'auto_import')
        self.assertEqual(agentic['request_untrusted'], 'Pourquoi ce pipeline a-t-il échoué et quelles analyses le confirment ?')
        self.assertEqual(list(inv.steps.exclude(analyzer='').values_list('status', flat=True)), ['WAITING_APPROVAL'])
        self.assertFalse(AnalysisRun.objects.filter(event__pipeline=row.pipeline, backend_run__isnull=False).exists())
        self.backend.assert_not_called()
        again = trigger_after_import(self.user, row.pipeline, client=fake)
        self.assertEqual(again.pk, inv.pk)
        self.assertEqual(Investigation.objects.filter(pipeline=row.pipeline).count(), 1)
        self.assertEqual(len(fake.calls), 1)

    @override_settings(IDP_AGENTIC_ORCHESTRATOR=True, IDP_AGENTIC_AUTO_TRIGGER=False)
    def test_disabled_flag_plans_nothing(self):
        row = self.imported()
        self.assertIsNone(trigger_after_import(self.user, row.pipeline, client=FakeOllama(plan(('1.01', 'developer', [])))))
        self.assertFalse(Investigation.objects.exists())

    @override_settings(IDP_AGENTIC_ORCHESTRATOR=True, IDP_AGENTIC_AUTO_TRIGGER=True)
    def test_successful_run_plans_only_bo4(self):
        api = SuccessFixture(self.sha, jobs=JOBS, workflow_path='.github/workflows/ci.yml')
        with patch('ci_integration.services.GitReader.read_file', return_value=YAML):
            row = import_attempt(self.user, self.link.pk, api.run_id, api.attempt, client=api)
        self.assertEqual(row.pipeline.status, 'SUCCEEDED')
        inv = trigger_after_import(self.user, row.pipeline, client=FakeOllama(plan(('1.01', 'developer', []))))
        agentic = inv.summary['agentic_orchestrator']
        self.assertEqual(agentic['only'], ['4.04', '4.09'])
        self.assertTrue(set(agentic['capabilities']) <= {'4.04', '4.09'})   # 1.01 outside the allowlist: rules fallback
        self.assertEqual(agentic['plan']['source'], 'rules')

    @override_settings(IDP_AGENTIC_ORCHESTRATOR=True, IDP_AGENTIC_AUTO_TRIGGER=True)
    def test_pipeline_page_shows_plan_banner_and_objectives(self):
        row = self.imported()
        trigger_after_import(self.user, row.pipeline, client=FakeOllama(plan(('1.01', 'developer', []))))
        self.client.force_login(self.user)
        page = self.client.get(reverse('delivery:pipeline', args=[row.pipeline_id])).content.decode()
        self.assertIn('L’Agent a préparé un plan', page)
        self.assertIn('id="objectives"', page)
        self.assertIn('BO4 · Visibilité et prévisibilité des livraisons', page)

    def test_objectives_table_states(self):
        row = self.imported()
        table = {item['capability']: item for group in objectives(self.user, row.pipeline_id) for item in group['items']}
        self.assertEqual(len(table), 16)
        self.assertEqual(table['1.01']['state'], 'admissible')
        self.assertEqual(table['4.09']['state'], 'admissible')
        self.assertEqual(table['3.06']['state'] in ('en attente de preuves', 'non concernée'), True)
        self.assertTrue(all(i['state'] in ('admissible', 'faite', 'en cours', 'en attente de preuves', 'non concernée')
                            for i in table.values()))
