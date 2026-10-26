"""Django identity only. Backend credentials never determine ownership."""
from django.core.exceptions import PermissionDenied


def require_user(user):
    if not user.is_authenticated or not user.is_active:
        raise PermissionDenied('Django authentication required.')
    return user


def owner_for_user(user):
    require_user(user)
    value = 'django:' + str(user.pk)
    if len(value) > 64:
        raise PermissionDenied('Unsupported Django identity length.')
    return value
