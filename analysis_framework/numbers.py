"""Unit-aware extension of explainer_core's numeric validator, not a calculator."""
import math
import re
from explainer_core.validation import IDENTIFIER_FIELDS, NUMBER, validate_numbers, walk

IGNORED_FIELDS = IDENTIFIER_FIELDS | {'id', 'line', 'lines', 'start_line', 'end_line',
    'date', 'timestamp', 'step', 'step_number', 'code', 'code_excerpt', 'quote', 'excerpt'}
DATE = re.compile(r'\b\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:\d{2})?)?\b')
STEP = re.compile(r'\b(?:étape|step)\s*\d+\b', re.I)
UNIT = re.compile(r'^\s*(%|pour\s+cent\b|percent\b|minutes?\b|min\b|secondes?\b|seconds?\b|sec\b|s\b)', re.I)


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def values(facts):
    """Units must be explicit: *_s, *_seconds, *_min, *_minutes, *_pct, *_percent.

    Ratios are not implicitly percentages. IDs, code and quotes are not numbers.
    """
    result = {'seconds': [], 'percent': [], 'bare': []}
    for path, value in walk(facts):
        if not finite(value) or any(key in IGNORED_FIELDS for key in path):
            continue
        key = str(path[-1]) if path else ''
        if key.endswith(('_s', '_seconds')):
            result['seconds'].append(float(value))
        elif key.endswith(('_min', '_minutes')):
            result['seconds'].append(float(value) * 60)
        elif key.endswith(('_pct', '_percent')):
            result['percent'].append(float(value))
        else:
            result['bare'].append(float(value))
    return result


def validate_quantities(analysis, facts):
    allowed = values(facts)
    errors = []
    for path, node in walk(analysis):
        if any(key in IGNORED_FIELDS for key in path):
            continue
        if finite(node):
            # Structured numerical output is checked too, unlike string-only core.
            claims = [(str(node), '', str(path[-1]) if path else '')]
        elif isinstance(node, str):
            cleaned = STEP.sub(' ', DATE.sub(' ', node))
            claims = []
            for match in NUMBER.finditer(cleaned):
                unit = UNIT.match(cleaned[match.end():])
                claims.append((match.group(), unit.group(1).lower() if unit else '', ''))
        else:
            continue
        for text, unit, key in claims:
            unit = ' '.join(unit.split())
            number = float(text.replace(',', '.'))
            if unit in ('%', 'percent', 'pour cent') or key.endswith(('_pct', '_percent')):
                decimals = len(text.replace(',', '.').split('.')[1]) if '.' in text.replace(',', '.') else 0
                tolerance = 0.5 * 10 ** -decimals + 1e-9
                candidates = allowed['percent']
            elif unit.startswith('min') or key.endswith(('_min', '_minutes')):
                number *= 60
                tolerance, candidates = 0.3, allowed['seconds']
            elif unit or key.endswith(('_s', '_seconds')):
                tolerance, candidates = 0.005, allowed['seconds']
            else:
                # Reuse core for exact/untyped numbers, excluding ignored fields.
                core = validate_numbers({'claim': text}, {'values': sum(allowed.values(), [])})
                if core:
                    errors.append({'type': 'number', 'path': list(path), 'reason': 'number_not_in_facts', 'value': text})
                continue
            if not any(abs(number - original) <= tolerance for original in candidates):
                errors.append({'type': 'number', 'path': list(path), 'reason': 'quantity_not_in_facts', 'value': text})
    return errors
