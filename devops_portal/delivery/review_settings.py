"""Explicit isolated review configuration, never used for production."""
from workflow.test_settings import *
if 'delivery.apps.DeliveryConfig' not in INSTALLED_APPS:
    INSTALLED_APPS = [*INSTALLED_APPS, 'delivery.apps.DeliveryConfig']
ROOT_URLCONF = 'delivery.review_urls'
PASSWORD_HASHERS = ['django.contrib.auth.hashers.MD5PasswordHasher']
