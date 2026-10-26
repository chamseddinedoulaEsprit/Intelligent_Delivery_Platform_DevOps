"""Approved targeted revalidation of ten READY rows; historical evidence is immutable.

Submission refusal is exercised on real rows inside rolled-back transactions.
Only the ten approved status/input-validation fields are subsequently persisted.
No token, real session, analyzer or backend is used.
"""
import hashlib
import inspect
import json
import os
from pathlib import Path
import sqlite3
import sys
from unittest.mock import patch

APP=Path(__file__).resolve().parent;OUT=APP.parent;ROOT=OUT.parents[1]
sys.path[:0]=[str(ROOT/'devops_portal'),str(ROOT),str(OUT)]
os.environ['DJANGO_SETTINGS_MODULE']='portal.settings'
os.environ['PORTAL_SECRET_KEY']='verification-only-not-a-deployed-secret'
os.environ['PYTHONDONTWRITEBYTECODE']='1'
import django
django.setup()
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction, connection
from django.http import Http404
from django.test import RequestFactory
from delivery.models import Artifact, AnalysisRun, encoded
from delivery.registry import SPECS
from delivery.services import provenance, dispatch
from delivery.views import evidence as evidence_view
from apply_phase1 import rows_snapshot

def dump(name,data): (APP/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    assert not (APP/'blocking-result.json').exists(),'Already revalidated; stop instead of replaying mutations'
    tests=json.loads((APP/'test-results.json').read_text(encoding='utf-8'))
    assert len(tests['checks'])==3 and all(x['exit_code']==0 for x in tests['checks']),'Tests/checks must pass first'
    assert Path(inspect.getfile(provenance)).resolve()==(ROOT/'devops_portal/delivery/services/provenance.py').resolve()
    original=json.loads((APP/'business-before.json').read_text(encoding='utf-8'))
    audit=json.loads((OUT/'02-compatibility.json').read_text(encoding='utf-8'))
    target_ids={x['id'] for x in audit['analyses'] if x['stored_status']=='READY' and not x['proposed_admissible']}
    assert len(target_ids)==10,'Expected exactly ten approved rows'
    db=ROOT/'devops_portal/runtime/portal.sqlite3'
    con=sqlite3.connect(db.as_uri()+'?mode=ro',uri=True)
    assert rows_snapshot(con,'delivery_artifact')==original['artifacts'],'Historical artifacts changed; STOP'
    assert rows_snapshot(con,'delivery_analysisrun')==original['analyses'],'Analyses changed since backup; STOP'
    con.close()
    details=[];blocked_artifacts=[];requests=RequestFactory()
    foreign=get_user_model()(pk=-1,is_active=True)
    with patch('console.services.Backend.catalog',side_effect=AssertionError('Forbidden backend call')) as catalog, \
         patch('console.services.Backend.submit',side_effect=AssertionError('Forbidden backend call')) as post, \
         patch('requests.sessions.Session.request',side_effect=AssertionError('Forbidden network')) as network:
        for a in Artifact.objects.select_related('pipeline__repository__project__owner_user','pipeline__commit','job').order_by('id'):
            report=provenance.inspect_artifact(a,a.pipeline)
            assert hashlib.sha256(encoded(a.payload)).hexdigest()==a.sha256,'Artifact integrity failure'
            if not report['admissible']:
                owner=a.pipeline.repository.project.owner_user
                request=requests.get('/workspace/evidence/'+str(a.pk)+'/');request.user=owner;request.session={}
                assert evidence_view(request,a.pk).status_code==200,'Legacy artifact not consultable'
                request.user=foreign
                try: evidence_view(request,a.pk)
                except Http404: pass
                else: raise AssertionError('Foreign user access was not refused')
                request.user=AnonymousUser()
                try: evidence_view(request,a.pk)
                except PermissionDenied: pass
                else: raise AssertionError('Anonymous access was not refused')
                blocked_artifacts.append({'id':str(a.pk),'kind':a.kind,'reasons':[r['code'] for r in report['reasons']],
                    'owner_view':200,'foreign_user':404,'anonymous':'PermissionDenied'})
        assert len(blocked_artifacts)==24,'Compatibility count diverged'
        for ident in sorted(target_ids):
            row=AnalysisRun.objects.select_related('event__pipeline__repository__project__owner_user').get(pk=ident)
            assert row.status=='READY' and row.backend_run_id is None,'Target state diverged'
            user=row.event.pipeline.repository.project.owner_user
            # Exercise the applied submission path, including its own refresh_plan.
            with transaction.atomic():
                try: dispatch.submit_analysis(user,{},row.pk)
                except ValidationError as exc:
                    assert exc.messages==['analysis_prerequisites_missing'],'Unexpected refusal reason'
                else: raise AssertionError('Invalid evidence allowed a submission')
                transaction.set_rollback(True)
            details.append({'id':str(row.pk),'analyzer':row.analyzer,'submission_refused':'analysis_prerequisites_missing'})
        catalog.assert_not_called();post.assert_not_called();network.assert_not_called()
        # Persist only the ten approved rows, using the exact applied assess report.
        # Results, backend links, engine metadata and all other rows stay untouched.
        changes=[]
        with transaction.atomic():
            for ident in sorted(target_ids):
                row=AnalysisRun.objects.select_for_update().select_related('event__pipeline__repository','event__pipeline__commit','event__job').get(pk=ident)
                assert row.status=='READY' and row.backend_run_id is None
                inputs,ids,reasons,reports=dispatch.assess(row.event,SPECS[row.analyzer])
                assert reasons,'Previously invalid row became admissible; STOP'
                inputs['_evidence_report']={'contract_version':1,'reasons':reasons,'artifacts':reports}
                row.input_snapshot=inputs;row.evidence_ids=ids;row.missing=[r['message'] for r in reasons]
                row.status='WAITING_DATA'
                row.save(update_fields=['input_snapshot','evidence_ids','missing','status','updated_at'])
                changes.append({'id':ident,'analyzer':row.analyzer,'before':'READY','after':'WAITING_DATA',
                    'reason_codes':sorted({r['code'] for r in reasons})})
            catalog.assert_not_called();post.assert_not_called();network.assert_not_called()
    dump('blocking-result.json',{'applied_source':str(Path(inspect.getfile(dispatch)).relative_to(ROOT)),
        'submission_checks':details,'blocked_artifacts':blocked_artifacts,'changed_analyses':changes,
        'network_calls':0,'backend_calls':0,'artifact_writes':0,'migration_applied':False})
    connection.close()
    print(json.dumps({'submission_refusals':len(details),'legacy_consultable':len(blocked_artifacts),
        'persisted_blocked_analyses':len(changes),'backend_calls':0}))

if __name__=='__main__': main()
