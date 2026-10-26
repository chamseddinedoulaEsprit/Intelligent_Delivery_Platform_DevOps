"""Read reported execution metadata; never infer an LLM call from configuration."""
import math


def legacy_rows(payload, analyzer):
    rows = payload.get('results')
    if not isinstance(rows, list):
        return []
    return [r for r in rows if isinstance(r, dict) and r.get('idea') == analyzer]


def engine_details(payload, analyzer):
    payload = payload if isinstance(payload, dict) else {}
    validation = payload.get('validation')
    validation = validation if isinstance(validation, dict) else {}
    facts = payload.get('facts')
    facts = facts if isinstance(facts, dict) else {}
    rows = legacy_rows(payload, analyzer)
    row = rows[0] if len(rows) == 1 else {}
    response = row.get('response')
    response = response if isinstance(response, dict) else {}
    source = validation.get('source')
    if row.get('execution_kind') == 'real_ollama' and row.get('model_called') is not False:
        source = 'llm'
    fallback = source == 'template_fallback' or row.get('rejected_by_guard') is True
    label = ('Règles automatiques — repli' if fallback else
             'Explication IA' if source == 'llm' else
             'Règles / calcul / gabarit' if source == 'rules' else
             'Moteur non communiqué par le backend')
    model = response.get('model') or row.get('profile') or payload.get('model') or validation.get('model')
    model = model[:160] if isinstance(model, str) else ''
    if analyzer == '1.01' and facts.get('model_sha256') and not facts.get('fallback_reason'):
        model = model or 'TF-IDF-lignes + régression logistique'
        if source == 'rules':
            label = 'Modèle classique — sans explication LLM'
    latency = row.get('duration_seconds', payload.get('duration_seconds'))
    if isinstance(latency, bool) or not isinstance(latency, (int, float)) or not math.isfinite(latency) or latency < 0:
        latency = None
    review = bool(row.get('human_review_required') or row.get('status') == 'review_required')
    return {'source': label, 'model': model, 'latency_s': latency,
            'review_required': review, 'engine': (label + ' · ' + (model or 'modèle non communiqué par le backend'))[:160]}


def result_error(payload, analyzer):
    """Reject explicit failed controls, including the legacy nested contract."""
    if payload.get('authorizes_execution') is True:
        return 'execution_contract_refused'
    if 'validation' in payload:
        validation = payload['validation']
        if not isinstance(validation, dict) or any(validation.get(k) is False for k in ('schema_ok', 'references_ok', 'numbers_ok')):
            return 'backend_validation_failed'
    if 'results' in payload:
        rows = legacy_rows(payload, analyzer)
        if len(rows) != 1 or not isinstance(payload['results'], list) or len(payload['results']) != 1:
            return 'backend_contract_missing'
        row = rows[0]
        if row.get('authorizes_execution') is True:
            return 'execution_contract_refused'
        if row.get('status') not in ('review_required', 'completed', 'ok', 'needs_data'):
            return 'backend_result_rejected'
        verification = row.get('verification', {})
        if not isinstance(verification, dict) or any(verification.get(k) is False for k in (
                'format_valid', 'reference_valid', 'decision_agreement')) or row.get('rejected_by_guard') is True:
            return 'backend_validation_failed'
    elif payload.get('status') not in ('ok', 'needs_data', 'error'):
        return 'backend_contract_missing'
    return ''
