from portal.demo_settings import *
DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':':memory:'}}
WORKFLOW_ALLOWED_REPOSITORY_ROOTS=()
PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher']
ALLOWED_HOSTS=['localhost','127.0.0.1','testserver']
SESSION_COOKIE_NAME='sessionid'
CSRF_COOKIE_NAME='csrftoken'
# Tests enable the automatic trigger explicitly, with a simulated Ollama client.
IDP_AGENTIC_AUTO_TRIGGER=False
IDP_EXTERNAL_REVIEW=False   # tests enable it explicitly with a fake transport; never a real API call
