import hashlib
import json
import math
from datetime import datetime, timezone


def instant(value):
    if not isinstance(value, str):
        raise ValueError('Timestamp must be an ISO string with timezone')
    value = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError('Timestamp needs an explicit timezone')
    return value.astimezone(timezone.utc)


def number(value, name='value', minimum=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f'{name} must be a finite number')
    if minimum is not None and value < minimum:
        raise ValueError(f'{name} must be >= {minimum}')
    return float(value)


def records(value, name):
    if not isinstance(value, list) or len(value) > 10000 or any(not isinstance(x, dict) for x in value):
        raise ValueError(f'{name} must be a list of at most 10000 objects')
    return value


def eligible(rows, decision_at, timestamp='available_at'):
    now = instant(decision_at)
    accepted, excluded = [], []
    for i, row in enumerate(rows):
        if not row.get(timestamp):
            excluded.append({'index':i, 'reason':f'missing {timestamp}'})
        elif instant(row[timestamp]) > now:
            excluded.append({'index':i, 'reason':'not available at decision'})
        elif row.get('observed_at') and instant(row['observed_at']) > instant(row[timestamp]):
            raise ValueError('Observed event cannot occur after its availability')
        else:
            accepted.append(row)
    return accepted, excluded


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def outcome(decision, data=None, *, status='computed', limitations=None, required=None):
    return {'status':status, 'decision':decision, 'data':data or {},
            'limitations':limitations or [], 'required':required or [],
            'authorizes_execution':False}


def missing(*fields):
    return outcome('needs_data', status='needs_data', required=list(fields),
                   limitations=['No result inferred from absent data.'])


def lookup(value, pointer):
    if pointer == '':
        return True, value
    if not isinstance(pointer, str) or not pointer.startswith('/'):
        raise ValueError('Use JSON Pointer paths')
    node = value
    for segment in pointer[1:].split('/'):
        segment = segment.replace('~1', '/').replace('~0', '~')
        if not isinstance(node, dict) or segment not in node:
            return False, None
        node = node[segment]
    return True, node
