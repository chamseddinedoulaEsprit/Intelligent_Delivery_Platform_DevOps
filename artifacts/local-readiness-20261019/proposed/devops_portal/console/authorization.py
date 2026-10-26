"""Exact per-run authorization using the existing DB session table, no migration.

Tokens live only in the issuer's server session. A separate, short-lived session
record holds the issuer session key; it is not a Django login session. Its key
is derived by HMAC and is never written to a run, artifact, response or log.
The run stores only a public nonce, actor ID, version and run ID.
"""
from datetime import timedelta
import json
import secrets
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model, SESSION_KEY, HASH_SESSION_KEY, BACKEND_SESSION_KEY
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.utils import timezone
from django.utils.crypto import salted_hmac, constant_time_compare

from .identity import require_user, owner_for_user

GRANT_TTL_SECONDS = 900
MAX_SESSION_GRANTS = 100


class AuthorizationUnavailable(ValueError):
    pass


def validate_token(token):
    if not isinstance(token, str) or not 32 <= len(token) <= 512 or any(ord(c) <= 32 or ord(c) >= 127 for c in token):
        raise AuthorizationUnavailable('backend_token_invalid')
    return token


def _check_backend():
    if settings.SESSION_ENGINE != 'django.contrib.sessions.backends.db':
        raise AuthorizationUnavailable('database_session_backend_required')


def _grant_key(binding):
    message = '|'.join(str(binding[k]) for k in ('version', 'run_id', 'user_id', 'nonce'))
    return salted_hmac('portal.backend.run-grant.v1', message, algorithm='sha256').hexdigest()[:32]


def disconnect_backend(session):
    _check_backend()
    keys = session.pop('backend_grants', [])
    if isinstance(keys, list):
        Session.objects.filter(session_key__in=[k for k in keys if isinstance(k, str)][:MAX_SESSION_GRANTS]).delete()
    session.pop('backend_authorization', None)
    # Invalidate any credential left by the pre-Django-login prototype.
    session.pop('backend_token', None)
    session.pop('owner', None)
    session.save()


def connect_backend(user, session, token):
    require_user(user)
    _check_backend()
    from .services import Backend
    disconnect_backend(session)
    token = validate_token(token)
    Backend(token).catalog()  # Read access only, never a role-discovery or write probe.
    session['backend_authorization'] = {'token': token, 'generation': secrets.token_hex(16)}
    session.save()


def session_token(user, session):
    require_user(user)
    data = session.get('backend_authorization')
    if not isinstance(data, dict) or not data.get('generation'):
        raise AuthorizationUnavailable('backend_authorization_required')
    return validate_token(data.get('token'))


def bind_run(item, user, session):
    require_user(user)
    _check_backend()
    if item.owner != owner_for_user(user):
        raise AuthorizationUnavailable('run_owner_mismatch')
    session_token(user, session)
    session.save()
    source = Session.objects.filter(session_key=session.session_key, expire_date__gt=timezone.now()).first()
    if source is None:
        raise AuthorizationUnavailable('issuing_session_expired')
    binding = {'version': 1, 'run_id': str(item.pk), 'user_id': str(user.pk), 'nonce': uuid.uuid4().hex}
    key = _grant_key(binding)
    previous = item.plan.get('access_context') if isinstance(item.plan, dict) else None
    if isinstance(previous, dict) and previous.get('run_id') == str(item.pk):
        try:
            Session.objects.filter(session_key=_grant_key(previous)).delete()
        except KeyError:
            pass
    keys = session.get('backend_grants', [])
    if not isinstance(keys, list):
        raise AuthorizationUnavailable('invalid_grant_index')
    keys = list(Session.objects.filter(session_key__in=keys, expire_date__gt=timezone.now()).values_list('session_key', flat=True))
    if len(keys) >= MAX_SESSION_GRANTS:
        raise AuthorizationUnavailable('session_authorization_limit')
    data = {'kind': 'portal_run_grant_v1', 'origin_session': session.session_key,
            'generation': session['backend_authorization']['generation'],
            'user_id': str(user.pk), 'run_id': str(item.pk)}
    expiry = min(source.expire_date, timezone.now() + timedelta(seconds=GRANT_TTL_SECONDS))
    Session.objects.create(session_key=key, session_data=SessionStore().encode(data), expire_date=expiry)
    session['backend_grants'] = [*keys, key]
    session.save()
    return binding


def run_token(item):
    _check_backend()
    try:
        binding = item.plan['access_context']
        if binding['version'] != 1 or binding['run_id'] != str(item.pk) or not isinstance(binding['nonce'], str) or len(binding['nonce']) != 32:
            raise AuthorizationUnavailable('invalid_run_authorization')
        grant = Session.objects.filter(session_key=_grant_key(binding), expire_date__gt=timezone.now()).first()
        if grant is None:
            raise AuthorizationUnavailable('run_authorization_expired_or_revoked')
        data = grant.get_decoded()
        if data.get('kind') != 'portal_run_grant_v1' or data.get('run_id') != str(item.pk) or data.get('user_id') != binding['user_id']:
            raise AuthorizationUnavailable('run_authorization_mismatch')
        origin = Session.objects.filter(session_key=data['origin_session'], expire_date__gt=timezone.now()).first()
        if origin is None:
            raise AuthorizationUnavailable('issuing_session_expired')
        source = origin.get_decoded()
        user = get_user_model().objects.get(pk=binding['user_id'], is_active=True)
        if item.owner != owner_for_user(user) or str(source.get(SESSION_KEY)) != str(user.pk):
            raise AuthorizationUnavailable('run_owner_mismatch')
        if source.get(BACKEND_SESSION_KEY) not in settings.AUTHENTICATION_BACKENDS or not constant_time_compare(source.get(HASH_SESSION_KEY, ''), user.get_session_auth_hash()):
            raise AuthorizationUnavailable('issuing_login_invalidated')
        authorization = source.get('backend_authorization') or {}
        if authorization.get('generation') != data['generation']:
            raise AuthorizationUnavailable('backend_authorization_replaced')
        return validate_token(authorization.get('token'))
    except AuthorizationUnavailable:
        raise
    except (KeyError, TypeError, ValueError, get_user_model().DoesNotExist) as exc:
        raise AuthorizationUnavailable('invalid_run_authorization') from exc


def release_run(item):
    binding = item.plan.get('access_context') if isinstance(item.plan, dict) else None
    if isinstance(binding, dict):
        try:
            Session.objects.filter(session_key=_grant_key(binding)).delete()
        except KeyError:
            pass


def safe_payload(value, token=None):
    from platform_lab.store import clean
    text = json.dumps(clean(value), ensure_ascii=False)
    if token:
        text = text.replace(token, '[REDACTED]')
    return json.loads(text)


def check_business_input(value, token):
    if safe_payload(value, token) != value:
        raise ValueError('sensitive_input_rejected')
