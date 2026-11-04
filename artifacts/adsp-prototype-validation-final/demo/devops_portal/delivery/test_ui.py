"""Presentation tests use isolated test records; no real session, backend or model."""
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
from django.conf import settings
from django.test import TestCase, Client, SimpleTestCase
from django.utils import timezone
from django.urls import reverse
from delivery import tests as existing
from delivery.models import AnalysisRun, Artifact
from supervisor.models import Investigation, InvestigationStep
from workflow.services.pipelines import _write


class ReadOnlyUITests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.fixture=TemporaryDirectory();cls.addClassCleanup(cls.fixture.cleanup)
        cls.fixture_path=Path(cls.fixture.name)/'source';cls.shas=existing.build_fixture(cls.fixture_path)
    setUpTestData=classmethod(existing.WorkspaceTests.setUpTestData.__func__)
    setUp=existing.WorkspaceTests.setUp
    new=existing.WorkspaceTests.new
    finish=existing.WorkspaceTests.finish

    def investigation(self, run):
        now=timezone.now()
        return Investigation.objects.create(pipeline=run, requested_by=self.alice,
            goal='failed_pipeline', status='WAITING_APPROVAL', started_at=now,
            deadline_at=now+timedelta(seconds=180), summary={'agentic_orchestrator':{
                'request_untrusted':'Pourquoi cette vérification a-t-elle échoué ?',
                'plan':{'decision':'plan','goal':'Examiner les faits disponibles.',
                    'reason':'Un job a échoué.','steps':[{'capability':'1.01','agent':'developer',
                    'why':'Consulter le passage décisif.'}], 'stop_condition':'Attendre une revue humaine.'},
                'executed':0, 'max_steps':6, 'trace':[{'type':'plan','llm_called':False,
                    'model':'deterministic','latency_ms':0,'verdict':'Plan enregistré',
                    'prompt_sha256':'a'*64,'response_sha256':'b'*64}],
                'authorizes_execution':False}})

    def urls(self, run, inv):
        return [reverse('delivery:pipeline_status',args=[run.pk]),
                reverse('supervisor:agent_status_json',args=[inv.pk])]

    def test_json_owner_and_get_only(self):
        run=self.new();inv=self.investigation(run)
        outsider=Client();outsider.force_login(self.bob)
        for url in self.urls(run,inv):
            self.assertEqual(self.client.get(url).status_code,200)
            self.assertIn(outsider.get(url).status_code,(403,404))
            self.assertIn(Client().get(url).status_code,(302,403))
            self.assertEqual(self.client.post(url).status_code,405)

    def test_dashboard_filters_by_owned_repository_only(self):
        run=self.new();url=reverse('delivery:dashboard')
        page=self.client.get(url+'?depot='+str(self.repo.pk))
        self.assertContains(page,'Pipelines récents · Demo');self.assertContains(page,str(run.commit.sha)[:12])
        self.assertContains(page,'pour ce dépôt')
        unknown=self.client.get(url+'?depot=00000000-0000-0000-0000-000000000000')
        self.assertNotContains(unknown,'pour ce dépôt');self.assertContains(unknown,str(run.commit.sha)[:12])
        outsider=Client();outsider.force_login(self.bob)
        self.assertNotContains(outsider.get(url+'?depot='+str(self.repo.pk)),str(run.commit.sha)[:12])

    def test_json_is_read_only_and_does_not_disclose_payloads(self):
        run=self.new();inv=self.investigation(run)
        # A synthetic marker checks that even arbitrary stored payloads are not serialized.
        marker='PRIVATE_TEST_MARKER_NOT_A_CREDENTIAL'
        AnalysisRun.objects.filter(event__pipeline=run).update(result={'private':marker})
        Investigation.objects.filter(pk=inv.pk).update(summary={**inv.summary,'private':marker})
        models=(AnalysisRun, Investigation, InvestigationStep, Artifact)
        before=[list(model.objects.order_by('pk').values()) for model in models]
        for url in self.urls(run,inv):
            result=self.client.get(url)
            self.assertEqual(result.status_code,200)
            self.assertNotIn(marker,result.content.decode())
            self.assertNotIn('backend_authorization',result.content.decode())
            self.assertEqual(result['Cache-Control'],'private, no-store')
        self.assertEqual(before,[list(model.objects.order_by('pk').values()) for model in models])

    def test_status_change_is_detected_without_exposing_results(self):
        run=self.new();inv=self.investigation(run);url=self.urls(run,inv)[0]
        first=self.client.get(url).json()
        AnalysisRun.objects.filter(event__pipeline=run).update(status='RUNNING')
        second=self.client.get(url).json()
        self.assertNotEqual(first['version'],second['version'])
        self.assertTrue(second['active'])
        self.assertTrue(all(set(row)=={'id','idea','name','status','label','version'} for row in second['analyses']))

    def test_accessible_pages_keep_forms_and_escape_untrusted_text(self):
        run=self.new();inv=self.investigation(run)
        data=inv.summary;data['agentic_orchestrator']['request_untrusted']='<script>alert(1)</script>'
        Investigation.objects.filter(pk=inv.pk).update(summary=data)
        for name,key in [('delivery:pipeline',run.pk),('supervisor:agent_status',inv.pk)]:
            page=self.client.get(reverse(name,args=[key]))
            self.assertContains(page,'aria-live="polite"')
            self.assertContains(page,'/static/idp/ui.css')
            self.assertNotContains(page,'.submit()')
        self.assertContains(self.client.get(reverse('supervisor:agent_status',args=[inv.pk])), '&lt;script&gt;')
        self.assertContains(self.client.get(reverse('delivery:pipeline',args=[run.pk])),'id="objectives"')

    def test_render_states_and_optional_capture(self):
        failed=self.finish();healthy=self.finish(healthy=True);running=self.new()
        _write(running,'RUNNING',started_at=timezone.now())
        first=running.jobs.order_by('created_at').first()
        if first: _write(first,'RUNNING',started_at=timezone.now())
        inv=self.investigation(failed)
        # Display-only synthetic trace; no Ollama or orchestration is invoked.
        agentic=inv.summary['agentic_orchestrator']
        agentic.update(executed=1,finished=True,final={'source':'deterministic',
            'text':'Le journal de test contient un échec. Vérifiez le résultat avant toute décision.',
            'summary':'Une vérification de test a échoué.',
            'by_capability':[{'capability':'1.01','status_fr':'Terminé — revue humaine requise',
                'evidence_ids':[str(failed.evidence.first().pk)]}]})
        agentic['trace']=[{'type':kind,'llm_called':False,'model':'deterministic',
            'latency_ms':0,'verdict':'Scénario synthétique de vérification visuelle',
            'prompt_sha256':'a'*64,'response_sha256':'b'*64}
            for kind in ('plan','delegate','observe','explain','evaluate','judge','decide','final')]
        inv.summary={'agentic_orchestrator':agentic};inv.status='COMPLETED';inv.save()
        step=InvestigationStep.objects.create(investigation=inv,ordinal=1,
            objective='Lire le journal de test',tool='inspect_analysis_result',
            agent_role='developer',analyzer='1.01',status='SUCCEEDED',result={})
        agentic['reviews']={str(step.pk):{'specialist':{'detail':'Le journal synthétique montre un test en échec. Revue humaine requise.'},
            'response_evaluator':{'deterministic_accepted':True}}}
        inv.summary={'agentic_orchestrator':agentic};inv.save()
        pages={'pipeline-failed':reverse('delivery:pipeline',args=[failed.pk]),
               'pipeline-running':reverse('delivery:pipeline',args=[running.pk]),
               'pipeline-succeeded':reverse('delivery:pipeline',args=[healthy.pk]),
               'agent':reverse('supervisor:agent_status',args=[inv.pk]),
               'dashboard':reverse('delivery:dashboard')}
        capture=os.environ.get('IDP_UI_CAPTURE_DIR')
        for key,url in pages.items():
            page=self.client.get(url)
            self.assertEqual(page.status_code,200)
            self.assertContains(page,'aria-live')
            if capture:
                target=Path(capture).resolve()
                allowed=(settings.BASE_DIR/'ui-evidence').resolve()
                self.assertEqual(target,allowed)
                target.mkdir(exist_ok=True)
                (target/(key+'.html')).write_bytes(page.content)
                # Browser snapshots are explicitly synthetic test records, not production evidence.
                if key.startswith('pipeline'):
                    snapshot=self.client.get(url+'status.json').json()
                    (target/(key+'.json')).write_text(json.dumps(snapshot),encoding='utf-8')
        if capture:
            (target/'agent.json').write_text(json.dumps(self.client.get(reverse('supervisor:agent_status_json',args=[inv.pk])).json()),encoding='utf-8')


class UIAssetTests(SimpleTestCase):
    def test_ui_script_is_valid_javascript(self):
        # Text checks alone let a syntax error through (31/10/2026: a "//" comment swallowed the end of a
        # line and the whole front stopped). Node is optional: the check is skipped where it is absent.
        import shutil, subprocess, unittest
        node=shutil.which('node')
        if not node:
            raise unittest.SkipTest('node absent')
        out=subprocess.run([node,'--check',str(settings.BASE_DIR/'delivery/static/idp/ui.js')],capture_output=True,text=True)
        self.assertEqual(out.returncode,0,out.stderr[-500:])

    def test_local_assets_reduce_motion_and_never_post_automatically(self):
        css=(settings.BASE_DIR/'delivery/static/idp/ui.css').read_text(encoding='utf-8')
        js=(settings.BASE_DIR/'delivery/static/idp/ui.js').read_text(encoding='utf-8')
        self.assertIn('prefers-reduced-motion:reduce',css)
        self.assertIn('animation:none!important',css)
        self.assertIn('transition:none!important',css)
        self.assertNotIn('.submit()',js)
        # One automatic submission only: the existing orchestration form, gated by the user's checkbox
        # and by the server's read-only work_available signal.
        self.assertEqual(js.count('requestSubmit'),1)
        self.assertIn("!data.work_available || !form || !auto()?.checked",js)
        # Regression (Agent stopped until its 180 s budget ran out): the "being sent" mark is cleared as soon
        # as the server answers, BEFORE the merge, so the merged page can submit the next turn.
        answered=js.index("if(form) delete form.dataset.pending;")
        self.assertLess(js.index("posting = false"),answered)
        self.assertLess(answered,js.index("render(doc, false);"))
        self.assertNotIn("method:'POST'",js)
        # A POST only ever comes from a submitted form (user click, or the gated orchestration form above);
        # the live channel and page re-reads use GET only.
        self.assertEqual(js.count('{method, body: data, form}'),1)
        self.assertIn("document.addEventListener('submit'",js)
        self.assertIn("socket.addEventListener('message'",js)
        self.assertNotIn('socket.send',js)
        self.assertIn("document.visibilityState === 'hidden'",js)
        self.assertIn('600000',js)
