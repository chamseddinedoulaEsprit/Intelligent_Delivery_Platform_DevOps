"""Explicit isolated-only settings; never points to the original portal database."""
from .settings import *
allowed_location = ((BASE_DIR.parent.name=='demo' and BASE_DIR.parent.parent.name=='adsp-prototype-validation-final')
    or (BASE_DIR.parent.name=='isolated-copy' and BASE_DIR.parent.parent.name=='agentic-orchestrator-production-review'))
if not allowed_location:
    raise RuntimeError('isolated_demo_path_required')
INSTALLED_APPS=[*INSTALLED_APPS,'prototype_lab']
# Real-time push: daphne must come first so `runserver` serves ASGI (HTTP + WebSocket).
INSTALLED_APPS=['daphne',*INSTALLED_APPS,'channels']
ASGI_APPLICATION='portal.asgi.application'
CHANNEL_LAYERS={'default':{'BACKEND':'channels.layers.InMemoryChannelLayer'}}
ROOT_URLCONF='portal.demo_urls'
# Portal, two workers and the live channels share one SQLite file. A transaction that reads then writes
# ("BEGIN" deferred) fails at once with "database is locked" when another process writes meanwhile; seen
# as a 500 right after "Autoriser". IMMEDIATE takes the write lock first and waits (timeout 20 s) instead.
DATABASES={**DATABASES,'default':{**DATABASES['default'],
    'OPTIONS':{**DATABASES['default'].get('OPTIONS',{}),'transaction_mode':'IMMEDIATE'}}}
VALIDATION_LAB_ISOLATED=True
TIME_ZONE='Africa/Tunis'
DEBUG=False
ALLOWED_HOSTS=['127.0.0.1','localhost']
# HTTP is intentionally limited to the loopback-only local demonstration server.
SECURE_SSL_REDIRECT=False
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False
SECURE_HSTS_SECONDS=0
SESSION_COOKIE_NAME='adsp_demo_session'
CSRF_COOKIE_NAME='adsp_demo_csrf'
WORKFLOW_ALLOWED_REPOSITORY_ROOTS=(BASE_DIR.parents[2]/'real-devops-integration-review/live-check',RUNTIME/'simulations')
# Demo-only feature. All model inference uses the validated Ubuntu/WSL Ollama
# loopback endpoint; no specialist process is created on Windows.
IDP_AGENTIC_ORCHESTRATOR=True
# After a CI import the Agent prepares a plan; a human still authorizes every backend request.
IDP_AGENTIC_AUTO_TRIGGER=True
# An external AI (Gemini by default) audits and may re-word agent explanations; guardrails re-check every
# correction. Inactive without the provider's key (GEMINI_API_KEY).
IDP_EXTERNAL_REVIEW=True
# DEBUG is off: without this, a "Server Error (500)" leaves no trace. Tracebacks only (no request body).
LOGGING={'version':1,'disable_existing_loggers':False,
    'handlers':{'errors':{'class':'logging.FileHandler','filename':str(RUNTIME/'portal-errors.log'),'encoding':'utf-8'}},
    'loggers':{'django.request':{'handlers':['errors'],'level':'ERROR','propagate':False}}}
