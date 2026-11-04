"""Independent, deterministic gate for Supervisor analysis references.

This gate validates stored references and contracts. It deliberately does not
claim to certify the semantic truth of a backend or LLM explanation.
"""
import hashlib

from delivery.models import Artifact, encoded
from delivery.services.provenance import inspect_artifact
from .guardrails import check_text, facts_without_texts, generated_texts


def evidence_matrix(run):
    """Classify stored evidence without changing its provenance or contents."""
    matrix = []
    for item in Artifact.objects.filter(pipeline=run).select_related('job').order_by('created_at', 'pk')[:128]:
        report = inspect_artifact(item, run)
        matrix.append({
            'id': str(item.pk), 'kind': item.kind, 'sha256': item.sha256,
            'origin': item.origin, 'admissible': report['admissible'],
            'reason_codes': [reason['code'] for reason in report['reasons']],
        })
    return matrix


def evaluate_step(step, run, evidence_by_id):
    """Accept only a completed, currently usable result with exact citations."""
    ids = [str(value) for value in step.evidence_ids]
    result = step.result if isinstance(step.result, dict) else {}
    reported = [str(value) for value in result.get('evidence_ids', [])]
    checks = {
        'analysis_succeeded': step.status == 'SUCCEEDED' and result.get('usable') is True,
        'analysis_identity': bool(step.analysis_id) and result.get('analysis_id') == str(step.analysis_id)
            and result.get('analyzer') == step.analyzer,
        'citation_scope': bool(ids) and len(ids) == len(set(ids)) and set(ids) == set(reported)
            and all(evidence_by_id.get(value, {}).get('admissible') is True for value in ids),
        'result_digest': isinstance(result.get('result'), dict)
            and result.get('result_sha256') == hashlib.sha256(encoded(result['result'])).hexdigest(),
        'advisory_only': result.get('authorizes_execution') is not True
            and isinstance(result.get('result'), dict)
            and result['result'].get('authorizes_execution') is False,
    }
    # Text gate (spec 11.4, 11.5, 11.7): numbers, causal over-claims, commands, secrets.
    payload = result.get('result') if isinstance(result.get('result'), dict) else {}
    facts = facts_without_texts(payload)
    violations = sorted({v for text in generated_texts(payload) for v in check_text(text, facts)})
    checks['text_guardrails'] = not violations
    # A collection refusal is an explicit limitation, never a substitute for a log.
    accepted = all(checks.values())
    return {
        'step': step.ordinal, 'agent_role': step.agent_role, 'capability_id': step.analyzer,
        'status': 'ACCEPTED' if accepted else 'NEEDS_DATA' if step.status in
            ('PENDING', 'WAITING_APPROVAL', 'WAITING_RESULTS', 'REQUESTING') else 'BLOCKED',
        'checks': checks, 'violations': violations,
        # Backend results are frozen: no automatic re-request, so a text violation blocks promotion.
        'revision': 'not_available_for_frozen_backend_result' if violations else None,
        'evidence_ids': ids if accepted else [],
        'analysis_id': str(step.analysis_id) if accepted else None,
        'result_sha256': result.get('result_sha256') if accepted else None,
        'semantic_review_required': True, 'authorizes_execution': False,
    }


def evaluate_investigation(inv, steps, collection):
    """Build the review gate from owner-scoped investigation and pipeline rows."""
    matrix = evidence_matrix(inv.pipeline)
    by_id = {item['id']: item for item in matrix}
    reviews = [evaluate_step(step, inv.pipeline, by_id) for step in steps if step.analyzer]
    accepted = [review for review in reviews if review['status'] == 'ACCEPTED']
    refused = collection.get('access_refused', [])
    missing = collection.get('missing', [])
    errors = collection.get('other_errors', [])
    has_gaps = bool(refused or missing or errors)
    has_pending = any(review['status'] == 'NEEDS_DATA' for review in reviews)
    conclusion = ('PARTIAL' if accepted else 'WAITING_DATA') if has_gaps or has_pending else (
        'PARTIAL' if accepted else 'BLOCKED') if len(accepted) != len(reviews) else (
        'COMPLETED' if accepted else 'BLOCKED')
    return {
        'evidence_matrix': matrix, 'agent_results': reviews,
        'evaluation_summary': {
            'accepted': len(accepted), 'needs_data': sum(r['status'] == 'NEEDS_DATA' for r in reviews),
            'blocked': sum(r['status'] == 'BLOCKED' for r in reviews),
            'reference_checks_passed': all(all(r['checks'].values()) for r in accepted),
            'semantic_accuracy': 'NOT_EVALUATED',
            'authorizes_execution': False,
        },
        'collection_gaps': {
            'forbidden': refused, 'missing': missing, 'other_errors': errors,
        },
        'investigation_conclusion': conclusion,
    }
