"""Automatic agentic planning after a CI import (feature flag IDP_AGENTIC_AUTO_TRIGGER).

Only PLANS: no session exists at import time, so nothing is submitted to the backend. The plan waits
for a human to open the Agent page and authorize it (existing request_step path, exact session).
Idempotent: one plan per imported pipeline (uuid5 of the pipeline id). Never breaks an import.
"""
import uuid

from django.conf import settings

from .orchestrator import admissible_capabilities, run_agentic

FAILED_QUESTION = 'Pourquoi ce pipeline a-t-il échoué et quelles analyses le confirment ?'
SUCCESS_QUESTION = ('Comment se comporte la CI et quel enchaînement de jobs détermine '
                    'la durée de ce workflow ?')
SUCCESS_CAPABILITIES = ('4.04', '4.09')


def auto_key(pipeline_id):
    return uuid.uuid5(uuid.NAMESPACE_URL, 'idp-agent-auto:' + str(pipeline_id))


def enabled():
    return bool(getattr(settings, 'IDP_AGENTIC_AUTO_TRIGGER', False)
                and getattr(settings, 'IDP_AGENTIC_ORCHESTRATOR', False))


def trigger_after_import(user, pipeline, *, client=None):
    """Return the prepared Investigation, or None when disabled, not applicable or refused."""
    if not enabled():
        return None
    try:
        if pipeline.status == 'FAILED':
            question, only = FAILED_QUESTION, None
        elif pipeline.status == 'SUCCEEDED':
            question, only = SUCCESS_QUESTION, SUCCESS_CAPABILITIES
            _, admissible = admissible_capabilities(user, pipeline.pk)
            if not any(item in admissible for item in only):
                return None   # BO4 evidence absent: nothing useful to plan for a green run
        else:
            return None
        return run_agentic(user, {}, pipeline.pk, question, auto_key(pipeline.pk), client=client,
                           delegate=False, only=only, trigger='auto_import')
    except Exception:
        return None   # Planning is advisory: an import never fails because of it.
