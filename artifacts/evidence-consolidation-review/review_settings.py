"""Review harness only; never proposed for application."""
from workflow.test_settings import *
DATABASES={'default':{'ENGINE':'django.db.backends.sqlite3','NAME':':memory:'}}
SECRET_KEY='isolated-review-no-live-secrets'
PASSWORD_HASHERS=['django.contrib.auth.hashers.MD5PasswordHasher']
IDP_API='http://127.0.0.1:1'
IDP_OLLAMA='http://127.0.0.1:1'

