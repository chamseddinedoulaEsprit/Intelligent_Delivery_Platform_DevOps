"""Strict routing from the four business objectives to local Ollama profiles."""
from urllib.parse import urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError

from delivery.registry import SPECS


PROFILE_CAPABILITIES = {
    'developer': ('1.01', '1.02', '1.04', '1.07'),
    'investigation': ('2.01', '2.02', '2.03', '2.08'),
    'security': ('3.03', '3.04', '3.05', '3.06'),
    'delivery': ('4.02', '4.03', '4.04', '4.09'),
}

PROFILE_SYSTEM = {
    'developer': 'Prioritize developer-unblocking analyses only.',
    'investigation': 'Prioritize investigation and remediation-advice analyses only.',
    'security': 'Prioritize security and quality analyses only.',
    'delivery': 'Prioritize delivery-intelligence analyses only.',
}


def profile_models():
    models = getattr(settings, 'IDP_BO_MODELS', {})
    if not isinstance(models, dict) or set(models) != set(PROFILE_CAPABILITIES):
        raise ValidationError('invalid_bo_model_configuration')
    if any(not isinstance(value, str) or not value or len(value) > 160 for value in models.values()):
        raise ValidationError('invalid_bo_model_name')
    return dict(models)


def validate_local_ollama_endpoint():
    """The portal may contact only the Ubuntu Ollama loopback endpoint."""
    parsed = urlsplit(settings.IDP_OLLAMA)
    if (parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1', 'localhost', '::1')
            or parsed.username or parsed.password or parsed.query or parsed.fragment
            or parsed.path not in ('', '/') or parsed.port != 11434):
        raise ValidationError('ollama_endpoint_must_be_local_ubuntu_11434')
    return settings.IDP_OLLAMA.rstrip('/')


def grouped_capabilities(allowed):
    """Validate the selected catalogue and group identifiers without changing global order."""
    if len(allowed) > 10 or len(set(allowed)) != len(allowed):
        raise ValidationError('invalid_advice_allowlist')
    groups = {}
    for analyzer in allowed:
        spec = SPECS.get(analyzer)
        if spec is None or analyzer not in PROFILE_CAPABILITIES.get(spec.objective, ()):
            raise ValidationError('capability_profile_mismatch')
        groups.setdefault(spec.objective, []).append(analyzer)
    return groups
