import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RUNTIME = BASE_DIR / 'runtime'
RUNTIME.mkdir(exist_ok=True)
DEBUG = os.environ.get('PORTAL_PRODUCTION') != '1'
SECRET_KEY = os.environ.get('PORTAL_SECRET_KEY', '')
if not SECRET_KEY:
    if not DEBUG:
        raise RuntimeError('PORTAL_SECRET_KEY required in production')
    import secrets
    keyfile = RUNTIME / 'development-secret'
    if not keyfile.exists():
        keyfile.write_text(secrets.token_urlsafe(48))
    SECRET_KEY = keyfile.read_text()
ALLOWED_HOSTS = os.environ.get('PORTAL_ALLOWED_HOSTS', '127.0.0.1,localhost').split(',')
INSTALLED_APPS = ['django.contrib.auth', 'django.contrib.contenttypes', 'django.contrib.sessions', 'django.contrib.staticfiles', 'console', 'workflow.apps.WorkflowConfig']
MIDDLEWARE = ['django.middleware.security.SecurityMiddleware', 'django.contrib.sessions.middleware.SessionMiddleware', 'django.middleware.common.CommonMiddleware', 'django.middleware.csrf.CsrfViewMiddleware', 'django.contrib.auth.middleware.AuthenticationMiddleware', 'django.middleware.clickjacking.XFrameOptionsMiddleware']
ROOT_URLCONF = 'portal.urls'
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates', 'DIRS': [BASE_DIR / 'templates'], 'APP_DIRS': True, 'OPTIONS': {'context_processors': ['django.template.context_processors.request']}}]
DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': RUNTIME / 'portal.sqlite3', 'OPTIONS': {'timeout': 20}}}
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
USE_TZ = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Strict'
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SECURE_SSL_REDIRECT = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
X_FRAME_OPTIONS = 'DENY'
DATA_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024
IDP_API = os.environ.get('IDP_API', 'http://127.0.0.1:8005').rstrip('/')
IDP_OLLAMA = os.environ.get('IDP_OLLAMA', 'http://127.0.0.1:11434')
IDP_MODEL = os.environ.get('IDP_ORCHESTRATOR_MODEL', 'idp-qwen3-code-localization-base:q4_k_m')
IDP_AGENTIC_ORCHESTRATOR_MODEL = os.environ.get('IDP_AGENTIC_ORCHESTRATOR_MODEL', 'llama3.1:8b')
IDP_AGENTIC_ORCHESTRATOR = False
# Plan automatically (never submit) after a CI import; requires IDP_AGENTIC_ORCHESTRATOR.
IDP_AGENTIC_AUTO_TRIGGER = False
# External AI audit of agent explanations; active only if the provider's key is set in the environment
# (gemini: GEMINI_API_KEY, groq: GROQ_API_KEY, openrouter: OPENROUTER_API_KEY, openai: OPENAI_API_KEY).
IDP_EXTERNAL_REVIEW = False
IDP_EXTERNAL_REVIEW_PROVIDER = os.environ.get('IDP_REVIEW_PROVIDER', 'gemini')
IDP_EXTERNAL_REVIEW_MODEL = os.environ.get('IDP_REVIEW_MODEL', '')   # empty: the provider's default model
IDP_BO_MODELS = {
    'developer': os.environ.get('IDP_DEVELOPER_MODEL', 'idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m'),
    'investigation': os.environ.get('IDP_INVESTIGATION_MODEL', 'idp-qwen3-code-localization-base:q4_k_m'),
    'security': os.environ.get('IDP_SECURITY_MODEL', 'idp-qwen3-iac-305:contract-v2-q4_k_m'),
    'delivery': os.environ.get('IDP_DELIVERY_MODEL', 'idp-qwen3-anomaly-403:nab-v1-q4_k_m'),
}
IDP_TIMEOUT = int(os.environ.get('IDP_ORCHESTRATOR_TIMEOUT', '120'))
WORKFLOW_ALLOWED_REPOSITORY_ROOTS = (RUNTIME / 'simulations',)

# Evidence-driven workflow workspace; existing analyzers remain behind 8005.
INSTALLED_APPS = [*INSTALLED_APPS, 'delivery.apps.DeliveryConfig']
INSTALLED_APPS = [*INSTALLED_APPS, 'supervisor.apps.SupervisorConfig', 'ci_integration']
