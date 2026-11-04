"""Synthetic API fixtures explicitly labelled; real Git, ORM and Supervisor."""
from copy import deepcopy
import io
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import uuid
import zipfile
from unittest.mock import patch, Mock
from urllib.error import HTTPError, URLError
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.http import Http404
from django.test import TestCase, SimpleTestCase, Client, override_settings
from workflow.tests.fixtures import build_fixture
from workflow.services.git_reader import register_repository, GitReadError
from workflow.services.projects import create_project
from workflow.models import PipelineRun, JobRun
from delivery.models import Artifact, AnalysisRun, ExecutionTicket
from delivery.services.dispatch import capabilities
from console.models import WorkflowRun
from supervisor.services import start, request_step
from supervisor.models import Investigation
from .client import GitHub, CIError, junit, repository_name
from .services import bind, import_attempt
from .models import CIConnection, CIImport

def archive(xml):
    b=io.BytesIO()
    with zipfile.ZipFile(b,'w') as z:z.writestr('junit.xml',xml)
    return b.getvalue()

class FixtureGitHub(GitHub):
    def __init__(self,sha,attempt=1):
        super().__init__('sample/repo')
        self.sha=sha;self.attempt=attempt;self.paths=[];self.log_error=False
    def get(self,path,*,binary=False):
        self.paths.append(path)
        if path=='':return {'id':99,'full_name':'sample/repo','private':False}
        if path==f'/actions/runs/8/attempts/{self.attempt}':
            return {'id':8,'run_attempt':self.attempt,'repository':{'id':99},
                'status':'completed','conclusion':'failure','head_sha':self.sha,
                'workflow_id':3,'run_started_at':'2026-01-01T10:00:00Z'}
        if '/jobs?' in path:
            return {'total_count':1,'jobs':[{'id':11,'run_id':8,'run_attempt':self.attempt,
                'head_sha':self.sha,'status':'completed','conclusion':'failure','name':'Synthetic test',
                'started_at':'2026-01-01T10:00:01Z','completed_at':'2026-01-01T10:00:03Z'}]}
        if path=='/actions/jobs/11/logs':
            if self.log_error:raise CIError('http_403')
            return b'SYNTHETIC API FIXTURE\nAssertionError: fixture failure\n'
        if '/artifacts?' in path:
            return {'total_count':1,'artifacts':[{'id':12,'name':'junit-job-11','expired':False,
                'workflow_run':{'id':8,'head_sha':self.sha}}]}
        if path=='/actions/artifacts/12/zip':
            return archive('<testsuite><testcase name="synthetic_add" time="0.1"><failure/></testcase></testsuite>')
        raise AssertionError(path)

class SkippedAfterFailure(FixtureGitHub):
    """Second job skipped after the failure, with GitHub's inverted timestamps."""
    conclusion='skipped'
    def get(self,path,*,binary=False):
        if '/jobs?' in path:
            data=super().get(path,binary=binary)
            data['jobs'].append({'id':13,'run_id':8,'run_attempt':self.attempt,'head_sha':self.sha,
                'status':'completed','conclusion':self.conclusion,'name':'Synthetic package',
                'started_at':'2026-01-01T10:00:05Z','completed_at':'2026-01-01T10:00:04Z'})
            data['total_count']=2
            return data
        if path=='/actions/jobs/13/logs':raise CIError('http_404')
        return super().get(path,binary=binary)

class ImportTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tmp=TemporaryDirectory();cls.addClassCleanup(cls.tmp.cleanup)
        cls.path=Path(cls.tmp.name)/'repo';cls.shas=build_fixture(cls.path)
    @classmethod
    def setUpTestData(cls):
        cls.a=get_user_model().objects.create_user(username='ci-a')
        cls.b=get_user_model().objects.create_user(username='ci-b')
    def setUp(self):
        self.override=override_settings(WORKFLOW_ALLOWED_REPOSITORY_ROOTS=(self.path.parent,))
        self.override.enable();self.addCleanup(self.override.disable)
        self.project=create_project(self.a,name='CI A',slug='ci-a')
        self.repo=register_repository(project=self.project,name='Public fixture',path=self.path,kind='REAL')
        self.api=FixtureGitHub(self.shas[1])
        self.link=bind(self.a,self.repo.pk,'sample/repo',client=self.api)
        self.client.force_login(self.a)
        self.backend=patch('console.services.Backend.request',side_effect=AssertionError('No 8005 call')).start()
        self.addCleanup(patch.stopall)
    def imported(self,api=None):
        return import_attempt(self.a,self.link.pk,8,(api or self.api).attempt,client=api or self.api)
    def test_import_real_models_observed_no_execution(self):
        row=self.imported();p=row.pipeline;j=p.jobs.get()
        self.assertEqual(p.mode,'OBSERVED_IMPORT');self.assertEqual(p.status,'FAILED')
        self.assertEqual(j.duration_ms,2000);self.assertIsNone(j.exit_code)
        self.assertEqual(j.command_id,'');self.assertFalse(j.needs.exists())
        self.assertFalse(ExecutionTicket.objects.exists());self.assertFalse(WorkflowRun.objects.exists())
    def test_replay_returns_existing_without_network(self):
        one=self.imported()
        with patch.object(self.api,'collect',side_effect=AssertionError('no recollect')):
            two=self.imported()
        self.assertEqual(one.pk,two.pk);self.assertEqual(PipelineRun.objects.count(),1)
    def test_new_attempt_preserves_previous(self):
        first=self.imported();old=first.sha256
        second=self.imported(FixtureGitHub(self.shas[1],2))
        self.assertNotEqual(first.pipeline_id,second.pipeline_id)
        first.refresh_from_db();self.assertEqual(first.sha256,old)
    def test_other_user_denied_before_network(self):
        with self.assertRaises(Http404):import_attempt(self.b,self.link.pk,8,1,client=Mock())
    def test_other_user_bind_denied(self):
        with self.assertRaises(Http404):bind(self.b,self.repo.pk,'sample/repo',client=Mock())
    def test_anonymous_denied(self):
        self.assertEqual(Client().get('/ci/').status_code,403)
    def test_cross_owner_ui_hidden_and_direct_refused(self):
        self.imported();self.client.force_login(self.b)
        self.assertNotContains(self.client.get('/ci/'),'sample/repo')
        self.assertEqual(self.client.post(f'/ci/{self.link.pk}/catalog/').status_code,404)
        self.assertEqual(self.client.post('/ci/import/',{'connection':self.link.pk,'run_id':8,'attempt':1}).status_code,404)
    def test_skipped_job_with_inverted_times_imported_with_zero_duration(self):
        # Real GitHub case (run 40885682720): a skipped job "starts" one second after it ends.
        api=SkippedAfterFailure(self.shas[1])
        row=self.imported(api);skipped=row.pipeline.jobs.get(job_key='gha-13')
        self.assertEqual(skipped.status,'SKIPPED');self.assertEqual(skipped.started_at,skipped.finished_at)
        self.assertEqual(skipped.duration_ms,0);self.assertEqual(skipped.skip_reason,'remote_skipped')
        self.assertEqual(row.pipeline.jobs.get(job_key='gha-11').duration_ms,2000)
    def test_job_that_ran_with_inverted_times_still_refused(self):
        api=SkippedAfterFailure(self.shas[1]);api.conclusion='failure'
        with self.assertRaisesRegex(CIError,'job_time_mismatch'):self.imported(api)
        self.assertFalse(PipelineRun.objects.exists())
    def test_get_does_not_collect_or_analyze(self):
        row=self.imported()
        with patch('ci_integration.views.GitHub',side_effect=AssertionError('network')):
            self.assertEqual(self.client.get('/ci/').status_code,200)
            page=self.client.get(f'/workspace/pipelines/{row.pipeline_id}/')
            self.assertContains(page,'Prérequis : inconnus')
            self.assertContains(page,'non fourni par la CI')
            self.assertContains(page,'Durées issues des horodatages distants')
        self.assertFalse(Investigation.objects.exists());self.assertFalse(WorkflowRun.objects.exists())
    def test_post_requires_csrf_and_get_cannot_import(self):
        c=Client(enforce_csrf_checks=True);c.force_login(self.a)
        self.assertEqual(c.post('/ci/import/',{}).status_code,403)
        self.assertEqual(c.get('/ci/import/').status_code,405)
    def test_missing_local_commit_rolls_back(self):
        with self.assertRaises(GitReadError):self.imported(FixtureGitHub('f'*40))
        self.assertFalse(PipelineRun.objects.exists())
    def test_wrong_remote_repository_refused(self):
        data=self.api.collect(8,1);data['repository_id']=123
        with patch.object(self.api,'collect',return_value=data),self.assertRaises(CIError):self.imported()
        self.assertFalse(CIImport.objects.exists())
    def test_secret_log_rejected_not_persisted(self):
        data=self.api.collect(8,1);data['logs']['11']='ghp_'+'a'*36
        with patch.object(self.api,'collect',return_value=data),self.assertRaises(ValueError):self.imported()
        self.assertFalse(Artifact.objects.exists())
    def test_optional_log_failure_is_visible(self):
        self.api.log_error=True;row=self.imported()
        self.assertFalse(row.pipeline.evidence.filter(kind='JOB_LOG').exists())
        self.assertIn('http_403',str(row.receipt['issues']))
        self.assertEqual(AnalysisRun.objects.get(event__pipeline=row.pipeline,analyzer='1.01').status,'WAITING_DATA')
    def test_network_failure_creates_nothing(self):
        with patch.object(self.api,'collect',side_effect=CIError('ci_unavailable')),self.assertRaises(CIError):self.imported()
        self.assertFalse(PipelineRun.objects.exists())
    def test_evidence_contracts_and_junit_not_flaky(self):
        row=self.imported();p=row.pipeline
        for a in p.evidence.all():
            self.assertEqual(a.payload['_evidence']['context']['commit_sha'],self.shas[1])
            self.assertEqual(a.origin,'USER_IMPORT')
        self.assertTrue(p.evidence.filter(kind='CI_TEST_REPORT').exists())
        self.assertFalse(p.evidence.filter(kind='TEST_EXECUTIONS').exists())
        caps=capabilities(self.a,p.pk)
        self.assertTrue(next(c for c in caps if c['analyzer']=='1.01')['admissible'])
        self.assertFalse(next(c for c in caps if c['analyzer']=='4.09')['admissible'])
        self.assertFalse(next(c for c in caps if c['analyzer']=='1.04')['admissible'])
    def test_test_report_cannot_claim_other_job(self):
        from delivery.services.provenance import inspect_artifact
        row=self.imported();artifact=row.pipeline.evidence.get(kind='CI_TEST_REPORT')
        artifact.payload['source_job_id']=99
        from delivery.models import encoded
        import hashlib
        artifact.sha256=hashlib.sha256(encoded(artifact.payload)).hexdigest()
        result=inspect_artifact(artifact,row.pipeline)
        self.assertFalse(result['admissible'])
        self.assertEqual(result['reasons'][0]['code'],'WRONG_JOB')
    def test_supervisor_investigates_import_without_automatic_execution(self):
        row=self.imported();inv=start(self.a,row.pipeline_id,uuid.uuid4())
        step=inv.steps.get(analyzer='1.01')
        self.assertTrue(step.evidence_ids)
        self.assertFalse(WorkflowRun.objects.exists())
        result=request_step(self.a,{},inv.pk,step.pk)
        self.assertEqual(result.stop_reason,'authorization_missing_expired_or_revoked')
        step.refresh_from_db();self.assertEqual(step.status,'BLOCKED')
        self.assertFalse(WorkflowRun.objects.exists())
    def test_read_only_receipt(self):
        row=self.imported();row.remote_attempt=2
        with self.assertRaises(ValidationError):row.save()
    def test_local_runner_refuses_observed(self):
        from workflow.services.pipelines import orchestrate
        row=self.imported()
        with patch('workflow.services.pipelines.run_trusted',side_effect=AssertionError('No execution')):
            result=orchestrate(self.a,row.pipeline_id)
        self.assertEqual(result.pk,row.pipeline_id)
        self.assertEqual(result.status,'FAILED')
        self.assertFalse(ExecutionTicket.objects.exists())
    def test_explicit_authorized_request_on_import(self):
        row=self.imported();inv=start(self.a,row.pipeline_id,uuid.uuid4())
        step=inv.steps.get(analyzer='1.01')
        token='ci-fixture-personal-authorization-only'
        with patch('console.services.Backend.catalog',return_value=[]):
            self.assertEqual(self.client.post('/login/',{'action':'backend_connect','token':token}).status_code,302)
            request_step(self.a,self.client.session,inv.pk,step.pk)
        step.refresh_from_db()
        self.assertEqual(step.status,'WAITING_RESULTS')
        self.assertEqual(WorkflowRun.objects.count(),1)
        self.assertNotIn(token,str(CIImport.objects.get().receipt))
    def test_empty_local_command_still_invalid_for_simulation(self):
        from workflow.services.pipeline_commands import COMMANDS
        self.assertNotIn('',COMMANDS)
        row=self.imported();job=row.pipeline.jobs.get()
        job.command_id='arbitrary_shell'
        with self.assertRaises(ValidationError):job.full_clean()
    def test_known_ci_credential_echo_is_rejected(self):
        api=FixtureGitHub(self.shas[1]);api.sensitive_values=('opaque-personal-credential',)
        data=api.collect(8,1);data['logs']['11']='opaque-personal-credential'
        with patch.object(api,'collect',return_value=data),self.assertRaises(ValueError):self.imported(api)
        self.assertFalse(PipelineRun.objects.exists())
    def test_supervisor_distinguishes_403_missing_and_unavailable(self):
        self.api.log_error=True
        row=self.imported();inv=start(self.a,row.pipeline_id,uuid.uuid4(),goal='security')
        self.assertEqual(inv.summary['collection']['status'],'COLLECTION_PARTIAL')
        self.assertEqual(inv.summary['collection']['access_refused'][0]['code'],'http_403')
        unavailable=next(x for x in inv.summary['unavailable_capabilities'] if x['analyzer']=='3.06')
        self.assertIn('CAPABILITY_UNAVAILABLE',[r['code'] for r in unavailable['reasons']])
        self.assertEqual(inv.status,'BLOCKED')
        self.assertEqual(inv.summary['possible_root_causes'],[])
        page=self.client.get(f'/investigations/{inv.pk}/')
        self.assertContains(page,'http_403')
        self.assertContains(page,'Accès refusé par la CI')
    def test_verified_synthetic_result_is_partial_not_confirmed_cause(self):
        row=self.imported()
        analysis=AnalysisRun.objects.get(event__pipeline=row.pipeline,analyzer='1.01')
        line=analysis.input_snapshot['log'].splitlines()[1]
        analysis.status='SUCCEEDED'
        analysis.result={'analyzer':'1.01','status':'ok','facts':{},'authorizes_execution':False,
            'analysis':{'excerpt':line,'start_line':2,'end_line':2,'summary':'Synthetic integration fixture only'},
            'validation':{'schema_ok':True,'references_ok':True,'numbers_ok':True,'source':'rules'}}
        analysis.save()
        inv=start(self.a,row.pipeline_id,uuid.uuid4())
        self.assertEqual(inv.status,'PARTIAL')
        self.assertTrue(inv.summary['verified_results'])
        self.assertEqual(inv.summary['possible_root_causes'],[])
    def test_temporary_credential_not_in_sqlite_or_debug_response(self):
        token='opaque-private-ci-fixture-value'
        def failed(*args,**kwargs):raise RuntimeError(token)
        with patch('ci_integration.views.import_attempt',side_effect=failed):
            response=self.client.post('/ci/import/',{'connection':self.link.pk,'run_id':8,'attempt':1,'ci_token':token})
        self.assertEqual(response.status_code,400)
        self.assertNotIn(token,response.content.decode())
        from django.db import connection
        with connection.cursor() as cursor:
            for table in connection.introspection.table_names():
                cursor.execute('SELECT * FROM '+connection.ops.quote_name(table))
                self.assertNotIn(token,str(cursor.fetchall()),table)
    def test_receipt_wrong_attempt_rejected_even_with_rehashed_payload(self):
        row=self.imported();row.remote_attempt=2
        with self.assertRaises(ValidationError):row.full_clean()

class TransportTests(SimpleTestCase):
    def test_wrong_job_commit_refused(self):
        api=FixtureGitHub('a'*40);original=api.get
        def changed(path,**kwargs):
            data=original(path,**kwargs)
            if '/jobs?' in path:data['jobs'][0]['head_sha']='b'*40
            return data
        with patch.object(api,'get',side_effect=changed),self.assertRaisesRegex(CIError,'job_scope_mismatch'):api.collect(8,1)
    def test_wrong_job_attempt_refused(self):
        api=FixtureGitHub('a'*40);original=api.get
        def changed(path,**kwargs):
            data=original(path,**kwargs)
            if '/jobs?' in path:data['jobs'][0]['run_attempt']=2
            return data
        with patch.object(api,'get',side_effect=changed),self.assertRaisesRegex(CIError,'job_scope_mismatch'):api.collect(8,1)
    def test_private_repository_refused(self):
        api=FixtureGitHub('a'*40)
        with patch.object(api,'get',return_value={'private':True}),self.assertRaisesRegex(CIError,'repository_mismatch'):api.collect(8,1)
    def test_running_attempt_refused(self):
        api=FixtureGitHub('a'*40);original=api.get
        def changed(path,**kwargs):
            data=original(path,**kwargs)
            if path.endswith('/attempts/1'):data['status']='in_progress'
            return data
        with patch.object(api,'get',side_effect=changed),self.assertRaisesRegex(CIError,'only_completed_attempts'):api.collect(8,1)
    def test_response_bytes_bounded(self):
        api=GitHub('sample/repo')
        response=Mock();response.status=200;response.read.return_value=b'x'*16384
        response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
        with patch.object(api.opener,'open',return_value=response),self.assertRaisesRegex(CIError,'response_size_limit'):
            api.get('/actions/jobs/1/logs',binary=True)
    def test_credential_not_forwarded_to_storage(self):
        api=GitHub('sample/repo',token='opaque-test-credential')
        response=Mock();response.status=200;response.read.side_effect=[b'log',b'']
        response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
        redirect=HTTPError('hidden',302,'',{'Location':'https://productionresultssa0.blob.core.windows.net/x?sig=hidden'},None)
        with patch.object(api.opener,'open',side_effect=[redirect,response]) as opened:
            api.get('/actions/jobs/1/logs',binary=True)
        self.assertEqual(opened.call_args_list[0][0][0].headers['Authorization'],'Bearer opaque-test-credential')
        self.assertNotIn('Authorization',opened.call_args_list[1][0][0].headers)
        self.assertNotIn('hidden',str(api.trace))
    def test_header_injection_credential_refused(self):
        with self.assertRaises(CIError):GitHub('sample/repo',token='x\r\nInjected: y')
    def test_names_and_free_urls_refused(self):
        for name in ['https://evil.test/x','a/../x','a/b?token=x','../b']:
            with self.assertRaises(CIError):repository_name(name)
    def test_mutating_or_arbitrary_paths_refused(self):
        api=GitHub('sample/repo')
        for path in ['/actions/runs/8/rerun','/../../x','https://evil.test','/actions/runs/8/cancel']:
            with self.assertRaises(CIError):api.get(path)
    def test_transport_only_get_no_credentials(self):
        api=GitHub('sample/repo')
        response=Mock();response.status=200;response.read.side_effect=[b'{}',b'']
        response.__enter__=Mock(return_value=response);response.__exit__=Mock(return_value=False)
        with patch.object(api.opener,'open',return_value=response) as opened:api.get('')
        request=opened.call_args[0][0]
        self.assertEqual(request.method,'GET');self.assertIsNone(request.data)
        self.assertNotIn('Authorization',request.headers)
    def test_redirect_to_localhost_refused(self):
        api=GitHub('sample/repo')
        with patch.object(api.opener,'open',side_effect=HTTPError('hidden',302,'',{'Location':'http://127.0.0.1/secret'},None)):
            with self.assertRaisesRegex(CIError,'download_redirect_refused'):api.get('/actions/jobs/1/logs',binary=True)
    def test_api_redirect_refused(self):
        api=GitHub('sample/repo')
        with patch.object(api.opener,'open',side_effect=HTTPError('hidden',302,'',{},None)):
            with self.assertRaisesRegex(CIError,'http_302'):api.get('')
    def test_http_rate_limit_safe(self):
        api=GitHub('sample/repo')
        with patch.object(api.opener,'open',side_effect=HTTPError('secret',429,'secret',{},None)):
            with self.assertRaisesRegex(CIError,'^http_429$'):api.get('')
    def test_network_error_safe(self):
        api=GitHub('sample/repo')
        with patch.object(api.opener,'open',side_effect=URLError('secret')):
            with self.assertRaisesRegex(CIError,'^ci_unavailable$'):api.get('')
    def test_budget_before_request(self):
        api=GitHub('sample/repo');api.calls=32
        with self.assertRaisesRegex(CIError,'collection_budget'):api.get('')
    def test_timeout_before_request(self):
        api=GitHub('sample/repo');api.deadline=0
        with self.assertRaisesRegex(CIError,'collection_budget'):api.get('')
    def test_pagination_complete(self):
        api=GitHub('sample/repo')
        with patch.object(api,'get',side_effect=[{'total_count':31,'jobs':[{'id':i+1} for i in range(30)]},{'total_count':31,'jobs':[{'id':31}]}]):
            self.assertEqual(len(api.listing('/actions/runs/1/attempts/1/jobs','jobs')),31)
    def test_partial_page_rejected(self):
        api=GitHub('sample/repo')
        with patch.object(api,'get',return_value={'total_count':2,'jobs':[{'id':1}]}):
            with self.assertRaisesRegex(CIError,'partial_response'):api.listing('/actions/runs/1/attempts/1/jobs','jobs')
    def test_pagination_limit(self):
        api=GitHub('sample/repo')
        with patch.object(api,'get',return_value={'total_count':10000,'jobs':[]}):
            with self.assertRaises(CIError):api.listing('/actions/runs/1/attempts/1/jobs','jobs')
    def test_junit_outcomes(self):
        cases=junit(archive('<testsuite><testcase name="a"/><testcase name="b"><failure/></testcase><testcase name="c"><skipped/></testcase></testsuite>'))
        self.assertEqual([r['outcome'] for r in cases],['pass','fail','skipped'])
    def test_xml_entities_refused(self):
        with self.assertRaisesRegex(CIError,'xml_entities'):junit(archive('<!DOCTYPE a [<!ENTITY x SYSTEM "file:///etc/passwd">]><testsuite/>'))
    def test_zip_traversal_refused(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z:z.writestr('../x.xml','<testsuite/>')
        with self.assertRaisesRegex(CIError,'archive_path'):junit(b.getvalue())
    def test_zip_bomb_size_refused(self):
        with self.assertRaisesRegex(CIError,'archive_limit'):junit(archive(' '*1048577))
    def test_nonfinite_test_time_refused(self):
        with self.assertRaisesRegex(CIError,'test_duration'):junit(archive('<testsuite><testcase name="a" time="nan"/></testsuite>'))
