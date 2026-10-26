"""Set only the isolated demonstration user's password interactively."""
import os,sys,getpass
from launch import PORTAL,ROOT
sys.path[:0]=[str(PORTAL),str(ROOT)]
os.environ['DJANGO_SETTINGS_MODULE']='portal.demo_settings'
import django
django.setup()
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
user=get_user_model().objects.get(username='isolated-ci-owner')
secret=getpass.getpass('New local demo password: ')
if secret!=getpass.getpass('Confirm local demo password: '):raise SystemExit('Passwords do not match')
if len(secret)<12:raise SystemExit('Use at least 12 characters')
validate_password(secret,user)
user.set_password(secret);user.save(update_fields=['password'])
print('Password set for isolated-ci-owner in the isolated demo database only.')
