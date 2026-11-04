"""Bounded windows around explicit failure markers, replacing the blind log tail.

The derived text is a labelled excerpt of an observed log; the full log stays stored separately.
"""
import re

LIMIT = 12000  # Backend 8005 input limit for 1.01 (not modified here).
MARKER = re.compile(r'##\[error\]|\bFAILED\b|Traceback \(most recent call last\)|^(?:\S+[ \t]+)?E {3,}\S|\b\d+ failed\b',
                    re.MULTILINE)
BEFORE, AFTER = 6, 3


def decisive_windows(log, limit=LIMIT):
    """Return (excerpt, info). Windows keep whole lines, in original order, with gap markers."""
    lines = log.splitlines()
    hits = [i for i, line in enumerate(lines) if MARKER.search(line)]
    if not hits:
        return None, {'markers': 0, 'reason': 'no_failure_marker'}
    # Latest failures first: the end of a CI log usually holds the summary and the error.
    selected = set()
    size = 0
    for i in reversed(hits):
        window = [j for j in range(max(0, i - BEFORE), min(len(lines), i + AFTER + 1)) if j not in selected]
        cost = sum(len(lines[j]) + 1 for j in window) + 40
        if size + cost > limit:
            continue
        selected.update(window)
        size += cost
    if not selected:
        return None, {'markers': len(hits), 'reason': 'windows_exceed_limit'}
    parts, previous = [], None
    for j in sorted(selected):
        if previous is not None and j != previous + 1:
            parts.append('[... lignes omises ...]')
        parts.append(lines[j])
        previous = j
    excerpt = '\n'.join(parts)
    while len(excerpt) > limit:  # Defensive: never exceed the backend limit.
        excerpt = excerpt[excerpt.find('\n') + 1:]
    return excerpt, {'markers': len(hits), 'selected_lines': len(selected), 'source_lines': len(lines),
                     'chars': len(excerpt)}
