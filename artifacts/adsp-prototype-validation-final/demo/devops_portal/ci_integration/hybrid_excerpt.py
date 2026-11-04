"""Generic, fixed-priority CI excerpt rules followed by the existing 1.01 ranker.

These rules recognize common CI *syntax*, never repository names or messages from
the evaluation set. They were fixed before the Sprint 3a measurement. A separate,
unseen validation set is still required because the baseline corpus was known.
Rules are suggestions, not verified diagnoses.
"""

import math
import re
from tempfile import TemporaryDirectory

from .log_windows import AFTER, BEFORE, LIMIT, MARKER, decisive_windows


TIMESTAMP = r'(?:\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z[ \t]+)?'
PYTEST_E = re.compile(r'^' + TIMESTAMP + r'E[ \t]{3,}\S')
GH_ERROR = re.compile(r'##\[error\]', re.IGNORECASE)
MESSAGE_ERROR = re.compile(r'^' + TIMESTAMP + r'(?:Error|Exception):\s*\S', re.IGNORECASE)
PRECOMMIT_FAILED = re.compile(r'^' + TIMESTAMP + r'[^\n]+\.{3,}Failed\s*$', re.IGNORECASE)
FAILED_TEST = re.compile(r'^' + TIMESTAMP + r'FAILED[ \t]+\S', re.IGNORECASE)
TRACEBACK = re.compile(r'^' + TIMESTAMP + r'Traceback \(most recent call last\):')
EXCEPTION = re.compile(r'^' + TIMESTAMP + r'[\w.]+(?:Error|Exception):\s*\S', re.IGNORECASE)
SUMMARY = re.compile(r'\b\d+\s+failed(?:,|\s|$)|process completed with exit code|\bexit code\s+1\b', re.IGNORECASE)


def _rule_candidates(lines):
    """Priorities are fixed by syntax strength; ties retain source order."""
    found = {}
    for index, line in enumerate(lines):
        if SUMMARY.search(line):
            continue
        priority = None
        if GH_ERROR.search(line):
            priority = 100
        elif PYTEST_E.search(line):
            priority = 95
        elif MESSAGE_ERROR.search(line):
            priority = 90
        elif PRECOMMIT_FAILED.search(line):
            priority = 85
        elif FAILED_TEST.search(line):
            priority = 80
        if priority is not None:
            found[index + 1] = {'start_line': index + 1, 'end_line': index + 1,
                                'score': float(priority), 'source': 'generic_rule'}
        if TRACEBACK.search(line):
            # Python's final exception line is more informative than the header.
            last_exception = None
            for later in range(index + 1, min(len(lines), index + 41)):
                if EXCEPTION.search(lines[later]) and not SUMMARY.search(lines[later]):
                    last_exception = later
                if later > index + 1 and lines[later].startswith('During handling of the above exception'):
                    break
            if last_exception is not None:
                found[last_exception + 1] = {'start_line': last_exception + 1, 'end_line': last_exception + 1,
                                             'score': 88.0, 'source': 'generic_traceback'}
    return sorted(found.values(), key=lambda row: (-row['score'], row['start_line']))


def _window_map(log):
    """Verify the source map against the existing bounded excerpt, failing closed."""
    excerpt, _ = decisive_windows(log)
    if excerpt is None:
        return None, []
    lines = log.splitlines()
    hits = [i for i, line in enumerate(lines) if MARKER.search(line)]
    selected, size = set(), 0
    for index in reversed(hits):
        window = [j for j in range(max(0, index - BEFORE), min(len(lines), index + AFTER + 1))
                  if j not in selected]
        cost = sum(len(lines[j]) + 1 for j in window) + 40
        if size + cost <= LIMIT:
            selected.update(window)
            size += cost
    emitted, mapping, previous = [], [], None
    for index in sorted(selected):
        if previous is not None and index != previous + 1:
            emitted.append('[... lignes omises ...]')
            mapping.append(None)
        emitted.append(lines[index])
        mapping.append(index + 1)
        previous = index
    rebuilt = '\n'.join(emitted)
    while len(rebuilt) > LIMIT:
        rebuilt = rebuilt[rebuilt.find('\n') + 1:]
        mapping.pop(0)
    if rebuilt != excerpt or len(mapping) != len(excerpt.split('\n')):
        raise ValueError('hybrid_window_mapping_mismatch')
    return excerpt, mapping


def _engine(log, output_dir):
    from hybrid_analyzers.service import analyze

    return analyze('1.01', {'log': log}, use_llm=False, out=output_dir)


def rank_decisive(log, *, analyzer=None):
    """Return one-based, inclusive spans: generic rules first, then 1.01 windows."""
    rules = _rule_candidates(log.splitlines())
    excerpt, mapping = _window_map(log)
    if excerpt is None:
        return rules
    with TemporaryDirectory(prefix='idp-hybrid-') as output_dir:
        result = (analyzer or _engine)(excerpt, output_dir)
    facts = result.get('facts', {}) if isinstance(result, dict) else {}
    candidates = facts.get('candidates', []) if isinstance(facts, dict) else []
    if not isinstance(candidates, list):
        return rules

    def rank(row):
        value = row.get('score') if isinstance(row, dict) else None
        return (0, -value) if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) else (1, 0)

    seen = {(row['start_line'], row['end_line']) for row in rules}
    for item in sorted(candidates, key=rank):
        if not isinstance(item, dict):
            continue
        start, end = item.get('start_line'), item.get('end_line')
        if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(mapping):
            continue
        original = mapping[start - 1:end]
        if not original or any(line is None for line in original):
            continue
        if original != list(range(original[0], original[-1] + 1)):
            continue
        span = (original[0], original[-1])
        if span in seen:
            continue
        seen.add(span)
        score = item.get('score')
        rules.append({'start_line': span[0], 'end_line': span[1],
                      'score': float(score) if isinstance(score, (int, float)) and not isinstance(score, bool) and math.isfinite(score) else 0.0,
                      'source': 'engine_1_01_window'})
    return rules
