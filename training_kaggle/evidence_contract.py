"""Evidence-grounded response validation, independent of model inference.

Version 1 is a new review contract; legacy training schemas stay unchanged.
This validates structure and references, not factual correctness of prose.
"""
import math


def validate_response(request, response):
    errors = []
    ids = [e['id'] for e in request.get('evidence', [])]
    if len(ids) != len(set(ids)):
        errors.append('duplicate_evidence_ids')
    if response.get('task') != request.get('task'):
        errors.append('task_mismatch')
    if response.get('authorizes_execution') is not False:
        errors.append('execution_not_disabled')
    status = response.get('status')
    cited = response.get('evidence_ids')
    if not isinstance(cited, list) or any(not isinstance(e, str) or e not in ids for e in cited):
        errors.append('invalid_evidence_reference')
    if status == 'insufficient_evidence':
        if response.get('decision') is not None or response.get('confidence') is not None:
            errors.append('abstention_requires_null_decision_and_confidence')
        required = response.get('required_evidence')
        if not isinstance(required, list) or not required or any(not isinstance(e, str) or not e.strip() for e in required):
            errors.append('missing_required_evidence')
    elif status == 'candidate':
        if not isinstance(response.get('decision'), dict) or not response['decision']:
            errors.append('missing_candidate_decision')
        if not cited:
            errors.append('candidate_requires_evidence')
        provided = request.get('tool_outputs', {}).get('confidence')
        confidence = response.get('confidence')
        if confidence != provided or isinstance(confidence, bool):
            errors.append('confidence_not_from_tool')
        if confidence is not None and (not isinstance(confidence, (int, float)) or
                                       not math.isfinite(confidence) or not 0 <= confidence <= 1):
            errors.append('invalid_confidence')
    else:
        errors.append('invalid_status')
    for key in ('explanation', 'limitations'):
        if not isinstance(response.get(key), str) or not response[key].strip():
            errors.append('missing_' + key)
    return {'schema_version': 'evidence-review-v1',
            'status': 'invalid' if errors else 'review_required',
            'errors': errors, 'semantic_review': 'pending',
            'authorizes_execution': False}
