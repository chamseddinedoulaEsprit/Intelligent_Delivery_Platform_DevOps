import json
import secrets
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from .models import WorkflowRun
from .services import Backend, STAGES, OBJECTIVES, build_plan, demo_inputs, audit
from .presentation import cards

def owner(request):
    return request.session.get('owner')

def home(request):
    return render(request, 'home.html', {'stages': STAGES.items(), 'objectives': OBJECTIVES, 'logged_in': bool(owner(request)), 'runs': WorkflowRun.objects.filter(owner=owner(request)).order_by('-created')[:20] if owner(request) else []})

@require_POST
def login(request):
    token = request.POST.get('token', '')
    try:
        Backend(token).catalog()
    except Exception:
        return render(request, 'message.html', {'message': 'Connexion refusée ou serveur existant indisponible.'}, status=403)
    request.session.cycle_key()
    request.session['owner'] = secrets.token_hex(24)
    request.session['backend_token'] = token
    return redirect('home')

@require_POST
def logout(request):
    request.session.flush()
    return redirect('home')

@require_POST
def plan(request):
    if not owner(request):
        return JsonResponse({'error': 'authentication_required'}, status=401)
    stage = request.POST.get('stage')
    mode = request.POST.get('mode')
    if stage not in STAGES or mode not in ('demo', 'real'):
        return JsonResponse({'error': 'invalid_stage_or_mode'}, status=400)
    try:
        inputs = demo_inputs(stage) if mode == 'demo' else json.loads(request.POST.get('observations', '{}'))
        if not isinstance(inputs, dict) or any(k not in STAGES[stage][1] or not isinstance(v, dict) for k, v in inputs.items()):
            raise ValueError('invalid observations')
        log = request.POST.get('ci_log', '')
        if mode == 'real' and stage in ('ci', 'incident') and log.strip():
            inputs['1.01'] = {'log': log, 'job_context': {'repository': request.POST.get('repository', '')[:500], 'commit_sha': request.POST.get('commit_sha', '')[:64], 'provenance': 'user_supplied_not_independently_verified'}}
    except (ValueError, TypeError):
        return JsonResponse({'error': 'Expected an object mapping allowed analyzer IDs to input objects.'}, status=400)
    item = WorkflowRun.objects.create(owner=owner(request), stage=stage, mode=mode, intent=request.POST.get('intent', '')[:2000], inputs=inputs, state='planning')
    # Worker handles inference; HTTP requests never wait for model loading.
    return redirect('run', pk=item.pk)

def run(request, pk):
    item = get_object_or_404(WorkflowRun, pk=pk, owner=owner(request))
    return render(request, 'run.html', {'item': item, 'cards': cards(item.results), 'plan_json': json.dumps(item.plan, ensure_ascii=False, indent=2), 'results_json': json.dumps(item.results, ensure_ascii=False, indent=2), 'pending': item.state in ('planning', 'queued', 'running')})

@require_POST
def start(request, pk):
    item = get_object_or_404(WorkflowRun, pk=pk, owner=owner(request))
    WorkflowRun.objects.filter(pk=item.pk, state='planned').update(state='queued')
    return redirect('run', pk=item.pk)

def health(request):
    return JsonResponse({'status': 'alive', 'prototype': True, 'authorizes_execution': False})
