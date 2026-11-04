import hashlib,json,sys,uuid
from pathlib import Path
from django.conf import settings
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404
from workflow.services.pipeline_process import run_trusted
from console.identity import require_user
from supervisor.tools import bounded
from .catalog import IDEAS,selected_registry
from .models import PrototypeRun
from .adapters import scenario_keys

def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=True,allow_nan=False).encode()).hexdigest()
def owned(user,pk):
    require_user(user);return get_object_or_404(PrototypeRun,pk=pk,owner=user)

def run_fixture(user,idea,scenario,request_key):
    require_user(user)
    if not user.has_perm('prototype_lab.run_fixture'):raise PermissionDenied('fixture_permission_required')
    if not getattr(settings,'VALIDATION_LAB_ISOLATED',False):raise PermissionDenied('isolated_lab_required')
    if idea not in IDEAS or scenario not in scenario_keys(idea):raise ValueError('invalid_fixture')
    key=uuid.UUID(str(request_key))
    existing=PrototypeRun.objects.filter(request_key=key).first()
    if existing:
        row=owned(user,existing.pk)
        if (row.idea,row.scenario)!=(idea,scenario):raise ValueError('idempotency_payload_conflict')
        return row
    # RUNNING rows never automatically replay after interruption.
    row=PrototypeRun.objects.create(owner=user,idea=idea,scenario=scenario,request_key=key)
    registry=selected_registry(); spec=next(r for r in registry if r['id']==idea)
    history=list(PrototypeRun.objects.filter(owner=user,idea=idea).exclude(pk=row.pk).order_by('-created_at').values_list('id',flat=True)[:3])
    trace=[{'stage':'INPUT','status':'SUCCEEDED','detail':'Fixed, explicitly synthetic fixture; no user code'},
      {'stage':'AUTHORIZATION','status':'SUCCEEDED','detail':'Django run_fixture permission; no 8005 request'},
      {'stage':'MEMORY RETRIEVAL','status':'SUCCEEDED','references':[str(x) for x in history],'detail':'Owner-scoped prior lab references, no vector search'},
      {'stage':'SUPERVISOR REGISTRY','status':'SUCCEEDED','detail':spec['execution_scope'],'agent':spec['role'],'tool':'run_validation_fixture'}]
    proc=run_trusted([sys.executable,'-B',str(Path(__file__).with_name('fixture_worker.py')),idea,scenario],settings.BASE_DIR,timeout_s=10)
    row.duration_ms=proc['duration_ms']
    try:
        if proc['status']!='SUCCEEDED' or proc['output_truncated']:raise ValueError('helper_failed')
        payload=json.loads(proc['stdout']);row.inputs=bounded(payload['inputs']);row.result=bounded(payload['result'])
        row.state=('COMPLETED' if payload['verified'] else 'WAITING_DATA' if scenario=='missing' else 'PARTIAL' if payload.get('partial')
            else 'WAITING_DATA' if payload['result'].get('status')=='needs_data' else 'BLOCKED')
        trace.append({'stage':'TOOL EXECUTION','status':'SUCCEEDED','engine':payload['engine'],'duration_ms':row.duration_ms,'llm_inference':False})
        trace.append({'stage':'OUTPUT VALIDATION','status':'SUCCEEDED' if payload['verified'] else 'BLOCKED','detail':'Structural/advisory checks; exact excerpt check for 1.01. No semantic accuracy certification.'})
        trace.append({'stage':'CONDITIONAL NEXT STEP','status':'SUCCEEDED','detail':'Human review' if payload['verified'] else 'Collect missing evidence; do not retry or invent output'})
    except Exception:
        row.state='TIMED_OUT' if proc['status']=='TIMED_OUT' else 'FAILED'
        row.result={'status':'error','error':'bounded_fixture_execution_failed','authorizes_execution':False}
        trace.append({'stage':'TOOL EXECUTION','status':row.state,'detail':proc['error_summary'] or 'invalid_helper_output'})
    trace.append({'stage':'FINAL RESULT','status':row.state,'detail':'Prototype only; real pipeline analyses require the separate 8005 authorization'})
    row.trace=trace;row.input_sha256=digest(row.inputs);row.result_sha256=digest(row.result);row.save()
    return row
