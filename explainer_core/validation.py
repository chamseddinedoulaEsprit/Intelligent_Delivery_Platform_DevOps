"""Mechanical validation, not a claim of semantic or causal correctness."""

import math
import re

NUMBER = re.compile(r'(?<![\w./-])[-+]?\d+(?:[.,]\d+)?(?:[eE][-+]?\d+)?(?![\w./-])')
# Identifier digits are not quantitative claims. Domain validators check IDs.
IDENTIFIER_FIELDS = {'evidence_ids', 'job_id', 'action_id', 'gap_id', 'file',
                     'target_file', 'test_name', 'workflow_id', 'repo', 'commit_sha'}


def schema_errors(value, schema):
    try:
        from jsonschema import Draft202012Validator
    except ImportError as exc:
        raise RuntimeError('jsonschema_required_no_unvalidated_output') from exc
    Draft202012Validator.check_schema(schema)
    return [{'type': 'schema', 'path': list(error.path), 'reason': error.validator}
            for error in Draft202012Validator(schema).iter_errors(value)]


def walk(value, path=()):
    yield path, value
    if isinstance(value, dict):
        for key, child in value.items():
            yield from walk(child, path + (key,))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from walk(child, path + (index,))


def validate_evidence(value, facts):
    allowed = set(facts.get('evidence_ids', []))
    for path, node in walk(facts):
        if path and path[-1] == 'evidence_id' and isinstance(node, str):
            allowed.add(node)
    errors = []
    cited = set()
    for path, node in walk(value):
        if path and path[-1] == 'evidence_ids' and isinstance(node, list):
            for reference in node:
                if not isinstance(reference, str) or reference not in allowed:
                    errors.append({'type': 'reference', 'path': list(path), 'reason': 'unknown_evidence_id'})
                else:
                    cited.add(reference)
    if value.get('status') == 'ok' and not cited:
        errors.append({'type': 'reference', 'path': [], 'reason': 'evidence_required'})
    return errors


def validate_numbers(value, facts, rounding_tolerance=0.005):
    # Only actual numerical fact values are admissible, never digits in IDs/code.
    allowed = [float(node) for _, node in walk(facts)
               if isinstance(node, (int, float)) and not isinstance(node, bool) and math.isfinite(node)]
    errors = []
    for path, text in walk(value):
        if not isinstance(text, str) or any(part in IDENTIFIER_FIELDS for part in path):
            continue
        for match in NUMBER.finditer(text):
            number = float(match.group().replace(',', '.'))
            if not any(abs(number - original) <= rounding_tolerance for original in allowed):
                errors.append({'type': 'number', 'path': list(path), 'reason': 'number_not_in_facts', 'value': match.group()})
    return errors


def validate(value, schema, facts, validators=()):
    errors = schema_errors(value, schema)
    if errors:
        return {'schema_ok': False, 'references_ok': False, 'errors': errors}
    errors = validate_evidence(value, facts) + validate_numbers(value, facts)
    for validator in validators:
        errors.extend(validator(value, facts))
    return {'schema_ok': True, 'references_ok': not errors, 'errors': errors}
