import json,uuid
from django.contrib.auth.decorators import login_required,permission_required
from django.shortcuts import render,redirect,get_object_or_404
from django.http import JsonResponse,Http404
from django.views.decorators.http import require_POST
from workflow.models import PipelineRun
from supervisor.models import Investigation
from delivery.models import Artifact,AnalysisRun
from .catalog import IDEAS,LEGACY_IDEAS,ROLES,profiles
from .models import PrototypeRun
from .services import run_fixture,owned,digest
from .llm_probe import snapshot,probe,generate_explanation
from .adapters import choices

STATE_FR={'COMPLETED':'Résultat calculé et vérifié.','PARTIAL':'Résultat partiel : une partie est calculée, des preuves manquent.',
    'WAITING_DATA':'Bloqué : données insuffisantes, rien n’est inventé.','BLOCKED':'Refusé par la validation.',
    'FAILED':'Échec de l’exécution bornée.','TIMED_OUT':'Délai de 10 s dépassé.'}

def explain(row):
    info=next(({'label':l,'purpose':p} for k,l,_,p in choices(row.idea) if k==row.scenario),{'label':row.scenario,'purpose':''}) if row.idea in IDEAS else {'label':row.scenario,'purpose':''}
    r=row.result or {}
    return {**info,'state':STATE_FR.get(row.state,row.state),'decision':r.get('decision') or r.get('status') or 'inconnue',
        'missing':r.get('missing') or []}

def common():return {'ideas':IDEAS.values(),'profiles':profiles(),'model_status':snapshot()}

@login_required(login_url='/')
def dashboard(request):
    rows=[]
    for role in ROLES:
        cards=[]
        for k,v in IDEAS.items():
            if v['role']==role:
                last=PrototypeRun.objects.filter(owner=request.user,idea=k).order_by('-created_at').first()
                cards.append({**v,'last':last})
        rows.append({'name':role,'cards':cards})
    return render(request,'prototype_lab/dashboard.html',{**common(),'groups':rows})

@login_required(login_url='/')
def idea(request,idea):
    if idea not in IDEAS:raise Http404
    return render(request,'prototype_lab/idea.html',{**common(),'idea':IDEAS[idea],'profile':profiles()[IDEAS[idea]['role']],
        'request_key':uuid.uuid4(),'scenarios':[{'key':k,'label':l,'purpose':p} for k,l,_,p in choices(idea)],'runs':PrototypeRun.objects.filter(owner=request.user,idea=idea).order_by('-created_at')[:10]})

@require_POST
@login_required(login_url='/')
def execute(request,idea):
    try:row=run_fixture(request.user,idea,request.POST.get('scenario','primary'),request.POST.get('request_key',''))
    except ValueError:return JsonResponse({'error':'invalid_fixed_fixture_request'},status=400)
    return redirect('prototype_lab:trace',pk=row.pk)

@login_required(login_url='/')
def trace(request,pk):
    row=owned(request.user,pk)
    metadata=IDEAS.get(row.idea) or LEGACY_IDEAS.get(row.idea)
    if metadata is None:raise Http404
    facts=row.result.get('facts',row.result.get('data',{}))
    summary={
      '1.01':row.result.get('analysis',{}).get('excerpt','No excerpt accepted'),
      '1.02':'Exploratory failure score: '+str(facts.get('failure_probability','unknown')),
      '1.03':'Remaining median restoration minutes: '+str(facts.get('remaining_median_min','unknown')),
      '1.04':'Observed rerun state: '+str(facts.get('observed_status','unknown')),
      '1.07':'Similar incidents returned: '+str(len(facts.get('matches',[])))+'; applicability requires human review',
      '2.01':'Policy tier: '+str(facts.get('policy',{}).get('data',{}).get('risk_tier','unknown'))+'; calibrated probability unavailable',
      '2.02':row.result.get('analysis',{}).get('summary','Evidence-based possible causes; none confirmed'),
      '2.03':'Localization decision: '+str(row.result.get('decision','unknown')),
      '2.08':'Policy ranking computed; learned remediation effectiveness unavailable',
      '3.01':'Rule-based policy risk: '+str(facts.get('policy_risk','unknown')),
      '3.02':'Review priority: '+str(facts.get('review_priority','unknown'))+'; defect prediction unavailable',
      '3.03':'Historical OSV findings returned; incomplete transitive scope, no deployment certification',
      '3.04':'Structural drift detected: '+str(facts.get('drift_detected','unknown')),
      '3.05':'IaC decision: '+str(row.result.get('decision','unknown')),
      '3.06':'Changed-line coverage decision: '+str(row.result.get('decision','unknown')),
      '4.01':'Remaining duration P50 / P90 minutes: '+str(facts.get('remaining_p50_min','unknown'))+' / '+str(facts.get('remaining_p90_min','unknown')),
      '4.02':'Graph propagation calculated; downstream failure probability unavailable',
      '4.03':'Statistical observation: '+str(row.result.get('decision','unknown')),
      '4.04':'Descriptive cohorts: '+str(len(facts.get('cohorts',{}))),
      '4.09':'Critical path: '+str(facts.get('critical_path','unknown')),
    }[row.idea] if row.state in ('COMPLETED','PARTIAL') else 'No accepted result. Inspect missing observations or execution failure below.'
    return render(request,'prototype_lab/trace.html',{**common(),'run':row,'idea':metadata,'legacy':row.idea in LEGACY_IDEAS,
        'summary':summary,'answer':explain(row),'profile':profiles()[metadata['role']],
        'llm':next((s for s in row.trace if s.get('stage')=='LLM EXPLANATION'),None),
        'integrity':row.input_sha256==digest(row.inputs) and row.result_sha256==digest(row.result),
        'input_json':json.dumps(row.inputs,indent=2,ensure_ascii=False),'result_json':json.dumps(row.result,indent=2,ensure_ascii=False)})

@require_POST
@permission_required('prototype_lab.run_fixture',raise_exception=True)
def explain_view(request,pk):
    row=owned(request.user,pk)
    done=any(s.get('stage')=='LLM EXPLANATION' and s.get('status')=='SUCCEEDED' for s in row.trace)
    if row.idea in IDEAS and row.state in ('COMPLETED','PARTIAL','WAITING_DATA') and not done:
        step=generate_explanation(row.idea,explain(row)['label'],row.state,row.result)
        # Stored in the trace only: inputs/result and their SHA-256 stay unchanged.
        row.trace=[s for s in row.trace if s.get('stage')!='LLM EXPLANATION']+[step];row.save()
    return redirect('prototype_lab:trace',pk=row.pk)

@login_required(login_url='/')
def memory(request):
    return render(request,'prototype_lab/memory.html',{**common(),
      'runs':PrototypeRun.objects.filter(owner=request.user).order_by('-created_at')[:40],
      'investigations':Investigation.objects.filter(requested_by=request.user).order_by('-created_at')[:20],
      'artifacts':Artifact.objects.filter(pipeline__repository__project__owner_user=request.user)[:32],
      'analysis_count':AnalysisRun.objects.filter(event__pipeline__repository__project__owner_user=request.user).count()})

@login_required(login_url='/')
def real(request):
    runs=PipelineRun.objects.filter(repository__project__owner_user=request.user,mode='OBSERVED_IMPORT')
    return render(request,'prototype_lab/real.html',{**common(),'pipelines':runs})

@login_required(login_url='/')
def models(request):return render(request,'prototype_lab/models.html',{**common(),'status_json':json.dumps(snapshot(),indent=2)})

@require_POST
@permission_required('prototype_lab.run_fixture',raise_exception=True)
def model_probe(request):
    probe(infer=True);return redirect('prototype_lab:models')

@login_required(login_url='/')
def architecture(request):return render(request,'prototype_lab/architecture.html',common())
