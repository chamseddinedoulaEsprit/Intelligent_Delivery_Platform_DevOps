import json
from django.contrib.auth import authenticate, login as django_login, logout as django_logout
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_POST
from .models import WorkflowRun
from .services import Backend, BackendError, STAGES, OBJECTIVES
from .services import build_plan, demo_inputs, audit
from .presentation import cards
from .identity import owner_for_user
from .authorization import (AuthorizationUnavailable, connect_backend, disconnect_backend,
                            session_token, bind_run, check_business_input)


def owner(request):
    return owner_for_user(request.user) if request.user.is_authenticated and request.user.is_active else None


def home(request):
    logged_in = bool(owner(request))
    return render(request, 'home.html', {'stages': STAGES.items(), 'objectives': OBJECTIVES,
        'logged_in': logged_in, 'backend_connected': bool(request.session.get('backend_authorization')) if logged_in else False,
        'runs': WorkflowRun.objects.filter(owner=owner(request)).order_by('-created')[:20] if logged_in else []})


@sensitive_post_parameters('password', 'token')
@sensitive_variables('token', 'password')
@require_POST
def login(request):
    action = request.POST.get('action', 'login')
    if action in ('backend_connect', 'backend_disconnect'):
        if not owner(request):
            return JsonResponse({'error': 'django_authentication_required'}, status=401)
        if action == 'backend_disconnect':
            disconnect_backend(request.session)
            return redirect('home')
        try:
            connect_backend(request.user, request.session, request.POST.get('token', ''))
        except AuthorizationUnavailable:
            return render(request, 'message.html', {'message': 'Jeton absent ou invalide. Votre connexion Django reste active.'}, status=400)
        except BackendError as exc:
            return render(request, 'message.html', {'message': 'Autorisation backend refusée ou service indisponible. Votre connexion Django reste active.'}, status=exc.portal_status)
        return redirect('home')
    if action != 'login':
        return JsonResponse({'error': 'invalid_login_action'}, status=400)
    user = authenticate(request, username=request.POST.get('username', ''), password=request.POST.get('password', ''))
    if user is None or not user.is_active:
        return render(request, 'message.html', {'message': 'Identifiants Django invalides.'}, status=403)
    disconnect_backend(request.session)
    django_login(request, user)
    return redirect('home')


@require_POST
def logout(request):
    disconnect_backend(request.session)
    django_logout(request)
    return redirect('home')


@sensitive_post_parameters()
@sensitive_variables('token')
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
        token = session_token(request.user, request.session)
        intent = request.POST.get('intent', '')[:2000]
        check_business_input({'inputs': inputs, 'intent': intent}, token)
        Backend(token).catalog()  # No run is created when 8005 is unavailable or rejects the token.
        with transaction.atomic():
            item = WorkflowRun.objects.create(owner=owner(request), stage=stage, mode=mode, intent=intent, inputs=inputs, state='authorization_pending')
            item.plan = {'access_context': bind_run(item, request.user, request.session)}
            item.state = 'planning'
            item.save()
    except AuthorizationUnavailable:
        return JsonResponse({'error': 'backend_authorization_required'}, status=403)
    except BackendError as exc:
        return JsonResponse({'error': exc.code}, status=exc.portal_status)
    except (ValueError, TypeError):
        return JsonResponse({'error': 'invalid_or_sensitive_analysis_input'}, status=400)
    return redirect('run', pk=item.pk)


def run(request, pk):
    item = get_object_or_404(WorkflowRun, pk=pk, owner=owner(request))
    return render(request, 'run.html', {'item': item, 'cards': cards(item.results), 'plan_json': json.dumps(item.plan, ensure_ascii=False, indent=2), 'results_json': json.dumps(item.results, ensure_ascii=False, indent=2), 'pending': item.state in ('planning', 'queued', 'running')})


@sensitive_variables('token')
@require_POST
def start(request, pk):
    item = get_object_or_404(WorkflowRun, pk=pk, owner=owner(request))
    try:
        if item.state == 'planned':
            token = session_token(request.user, request.session)
            Backend(token).catalog()
            with transaction.atomic():
                claimed = WorkflowRun.objects.filter(pk=item.pk, owner=owner(request), state='planned').update(state='authorization_pending')
                if claimed:
                    item = WorkflowRun.objects.get(pk=item.pk, owner=owner(request))
                    item.plan['access_context'] = bind_run(item, request.user, request.session)
                    item.state = 'queued'
                    item.save()
    except AuthorizationUnavailable:
        return JsonResponse({'error': 'backend_authorization_required'}, status=403)
    except BackendError as exc:
        return JsonResponse({'error': exc.code}, status=exc.portal_status)
    return redirect('run', pk=item.pk)


def health(request):
    return JsonResponse({'status': 'alive', 'prototype': True, 'authorizes_execution': False})
