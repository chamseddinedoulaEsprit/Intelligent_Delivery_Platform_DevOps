"""Evaluate only human-labelled CI logs; never create ground-truth annotations."""
import argparse
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HOLDOUT = ROOT / 'artifacts/gold-set-holdout'
FROZEN_FILES = (
    'artifacts/agentic-orchestrator-production-review/isolated-copy/devops_portal/ci_integration/hybrid_excerpt.py',
    'artifacts/agentic-orchestrator-production-review/isolated-copy/devops_portal/ci_integration/log_windows.py',
    'artifacts/gold-set/measure.py',
)
PORTAL = ROOT / 'artifacts/agentic-orchestrator-production-review/isolated-copy/devops_portal'
sys.path[:0] = [str(PORTAL), str(ROOT)]
from ci_integration.log_windows import decisive_windows, MARKER, BEFORE, AFTER, LIMIT  # noqa: E402
from ci_integration.hybrid_excerpt import rank_decisive  # noqa: E402

CATEGORIES = frozenset(('test_failure', 'dependency', 'build', 'infra_network', 'timeout', 'config', 'lint', 'other'))


def hit_at_k(candidates, decisive_line, k):
    """Candidate spans and human line numbers are both one-based and inclusive."""
    for candidate in candidates[:k]:
        if 'source_lines' in candidate:
            if decisive_line in candidate['source_lines']:
                return 1
            continue
        start, end = candidate.get('start_line'), candidate.get('end_line')
        if type(start) is int and type(end) is int and start <= decisive_line <= end:
            return 1
    return 0


def naive_error_line(log):
    return next((index for index, line in enumerate(log.splitlines(), 1)
                 if re.search('error', line, re.IGNORECASE)), None)


def window_mapping(log):
    """Map each emitted window line back to its original one-based line number.

    Mirrors the published window selection and asserts exact equality with decisive_windows;
    if the helper changes, measurement fails closed instead of reporting shifted labels.
    """
    excerpt, _ = decisive_windows(log)
    if excerpt is None:
        return None, []
    lines = log.splitlines()
    hits = [i for i, line in enumerate(lines) if MARKER.search(line)]
    selected, size = set(), 0
    for i in reversed(hits):
        window = [j for j in range(max(0, i - BEFORE), min(len(lines), i + AFTER + 1)) if j not in selected]
        cost = sum(len(lines[j]) + 1 for j in window) + 40
        if size + cost > LIMIT:
            continue
        selected.update(window)
        size += cost
    emitted, mapping, previous = [], [], None
    for j in sorted(selected):
        if previous is not None and j != previous + 1:
            emitted.append('[... lignes omises ...]')
            mapping.append(None)
        emitted.append(lines[j])
        mapping.append(j + 1)
        previous = j
    rebuilt = '\n'.join(emitted)
    while len(rebuilt) > LIMIT:
        rebuilt = rebuilt[rebuilt.find('\n') + 1:]
        mapping.pop(0)
    if rebuilt != excerpt or len(mapping) != len(excerpt.split('\n')):
        raise ValueError('window_mapping_mismatch')
    return excerpt, mapping


def _engine(log, output_dir):
    from hybrid_analyzers.service import analyze
    return analyze('1.01', {'log': log}, use_llm=False, out=output_dir)


def _candidates(result):
    facts = result.get('facts', {}) if isinstance(result, dict) else {}
    rows = facts.get('candidates', []) if isinstance(facts, dict) else []
    if not isinstance(rows, list):
        raise ValueError('invalid_candidates')
    def rank(row):
        score = row.get('score') if isinstance(row, dict) else None
        if isinstance(score, (int, float)) and not isinstance(score, bool) and math.isfinite(score):
            return (0, -score)
        return (1, 0)
    return sorted(rows, key=rank)


def _rate(hits, n):
    return round(hits / n, 4) if n else None


def verify_frozen(directory, *, root=ROOT, holdout=HOLDOUT):
    """Refuse hold-out evaluation unless all pre-collection method hashes match."""
    if Path(directory).resolve() != Path(holdout).resolve():
        return
    frozen_path = Path(holdout) / 'FROZEN.json'
    if not frozen_path.is_file():
        raise ValueError('holdout_freeze_missing')
    frozen = json.loads(frozen_path.read_text(encoding='utf-8'))
    expected = frozen.get('sha256')
    if not isinstance(expected, dict) or set(expected) != set(FROZEN_FILES):
        raise ValueError('holdout_freeze_invalid')
    for relative in FROZEN_FILES:
        digest = hashlib.sha256((Path(root) / relative).read_bytes()).hexdigest()
        if digest != expected[relative]:
            raise ValueError('holdout_method_changed')


DATE_PREFIX = re.compile(r'^(?:\d{4}-\d\d-\d\d[T ]\d\d:\d\d:\d\d(?:\.\d+)?(?:Z|[+-]\d\d:?\d\d)?[ \t]+)+')
ANSI = re.compile(r'\x1b\[[0-9;]*m')


def failure_group(example):
    """Group by human category and exact decisive wording after timestamp removal.

Numbers and issue IDs remain significant. Thus the resulting group count need not
    equal a human's broader count of failure *types*.
    """
    line = example['log'].splitlines()[example['decisive_line'] - 1]
    line = DATE_PREFIX.sub('', ANSI.sub('', line)).strip()
    return (example.get('cause_category', ''), ' '.join(line.split()).casefold())


def deduplicated_scores(rows):
    """Average each method's per-log hits within a group, then average groups."""
    if not rows:
        raise ValueError('annotations_missing')
    methods = ('full', 'windows', 'naive_error', 'hybrid')
    grouped = {}
    for row in rows:
        grouped.setdefault(row['group'], []).append(row)
    result = {'n_groups': len(grouped)}
    for method in methods:
        result[method] = {}
        for k in (1, 3):
            if method == 'naive_error' and k == 3:
                result[method]['hit_at_3'] = None
                continue
            per_group = [sum(row[method][k] for row in members) / len(members)
                         for members in grouped.values()]
            result[method][f'hit_at_{k}'] = round(sum(per_group) / len(per_group), 4)
    return result


def evaluate_hybrid_and_groups(examples, *, analyzer=_engine):
    """Add hybrid and group metrics without changing the published baseline paths."""
    if not examples:
        raise ValueError('annotations_missing')
    rows = []
    with TemporaryDirectory(prefix='idp-gold-groups-') as scratch:
        for number, example in enumerate(examples):
            log, label = example['log'], example['decisive_line']
            full = _candidates(analyzer(log, str(Path(scratch) / f'full-{number}')))
            excerpt, line_map = window_mapping(log)
            mapped = []
            if excerpt is not None:
                for item in _candidates(analyzer(excerpt, str(Path(scratch) / f'window-{number}'))):
                    start, end = item.get('start_line'), item.get('end_line')
                    if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(line_map):
                        continue
                    source_lines = [line for line in line_map[start - 1:end] if line is not None]
                    if source_lines:
                        mapped.append({'source_lines': source_lines})
            hybrid = rank_decisive(log, analyzer=analyzer)
            rows.append({'group': failure_group(example),
                         'full': {k: hit_at_k(full, label, k) for k in (1, 3)},
                         'windows': {k: hit_at_k(mapped, label, k) for k in (1, 3)},
                         'naive_error': {1: int(naive_error_line(log) == label)},
                         'hybrid': {k: hit_at_k(hybrid, label, k) for k in (1, 3)}})
    n = len(rows)
    hybrid_raw = {f'hit_at_{k}': _rate(sum(row['hybrid'][k] for row in rows), n) for k in (1, 3)}
    return hybrid_raw, deduplicated_scores(rows)


def evaluate_101(examples, *, analyzer=_engine):
    if not examples:
        raise ValueError('annotations_missing')
    totals = {'full_hit1': 0, 'full_hit3': 0, 'window_hit1': 0, 'window_hit3': 0,
              'naive_hit1': 0, 'full_unavailable_over_limit': 0, 'window_unavailable': 0}
    with TemporaryDirectory(prefix='idp-gold-eval-') as scratch:
        for number, example in enumerate(examples):
            log, label = example['log'], example['decisive_line']
            if naive_error_line(log) == label:
                totals['naive_hit1'] += 1
            full = analyzer(log, str(Path(scratch) / f'full-{number}'))
            if len(log) > LIMIT and not _candidates(full):
                totals['full_unavailable_over_limit'] += 1
            candidates = _candidates(full)
            totals['full_hit1'] += hit_at_k(candidates, label, 1)
            totals['full_hit3'] += hit_at_k(candidates, label, 3)
            excerpt, line_map = window_mapping(log)
            if excerpt is None:
                totals['window_unavailable'] += 1
                continue
            result = analyzer(excerpt, str(Path(scratch) / f'window-{number}'))
            mapped = []
            for item in _candidates(result):
                start, end = item.get('start_line'), item.get('end_line')
                if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(line_map):
                    continue
                original = [line for line in line_map[start - 1:end] if line is not None]
                if original:
                    mapped.append({'source_lines': original})
            totals['window_hit1'] += hit_at_k(mapped, label, 1)
            totals['window_hit3'] += hit_at_k(mapped, label, 3)
    n = len(examples)
    return {'n': n, 'full': {'hit_at_1': _rate(totals['full_hit1'], n), 'hit_at_3': _rate(totals['full_hit3'], n)},
            'windows': {'hit_at_1': _rate(totals['window_hit1'], n), 'hit_at_3': _rate(totals['window_hit3'], n)},
            'naive_error': {'hit_at_1': _rate(totals['naive_hit1'], n), 'hit_at_3': None},
            'limits': {'full_rejected_over_12000_chars': totals['full_unavailable_over_limit'],
                       'windows_unavailable': totals['window_unavailable']},
            'significance': f'résultats non significatifs (N={n})' if n < 10 else 'évaluation descriptive ; aucune causalité établie'}


def evaluate_101_strict(examples, *, analyzer=_engine):
    """Count a per-log method exception as misses while retaining its denominator."""
    if not examples:
        raise ValueError('annotations_missing')
    methods = ('full', 'windows', 'naive_error', 'hybrid')
    crashes = {method: 0 for method in methods}
    unavailable = {'full_rejected_over_12000_chars': 0, 'windows_unavailable': 0}
    rows = []
    with TemporaryDirectory(prefix='idp-gold-strict-') as scratch:
        for number, example in enumerate(examples):
            log, label = example['log'], example['decisive_line']
            scores = {method: {1: 0, 3: 0} for method in methods}
            try:
                full = _candidates(analyzer(log, str(Path(scratch) / f'full-{number}')))
                if len(log) > LIMIT and not full:
                    unavailable['full_rejected_over_12000_chars'] += 1
                scores['full'] = {k: hit_at_k(full, label, k) for k in (1, 3)}
            except Exception:
                crashes['full'] += 1
            try:
                excerpt, line_map = window_mapping(log)
                if excerpt is None:
                    unavailable['windows_unavailable'] += 1
                else:
                    mapped = []
                    for item in _candidates(analyzer(excerpt, str(Path(scratch) / f'window-{number}'))):
                        start, end = item.get('start_line'), item.get('end_line')
                        if type(start) is not int or type(end) is not int or not 1 <= start <= end <= len(line_map):
                            continue
                        source_lines = [line for line in line_map[start - 1:end] if line is not None]
                        if source_lines:
                            mapped.append({'source_lines': source_lines})
                    scores['windows'] = {k: hit_at_k(mapped, label, k) for k in (1, 3)}
            except Exception:
                crashes['windows'] += 1
            try:
                scores['naive_error'][1] = int(naive_error_line(log) == label)
            except Exception:
                crashes['naive_error'] += 1
            try:
                hybrid = rank_decisive(log, analyzer=analyzer)
                scores['hybrid'] = {k: hit_at_k(hybrid, label, k) for k in (1, 3)}
            except Exception:
                crashes['hybrid'] += 1
            rows.append({'group': failure_group(example), **scores})
    n = len(rows)
    result = {'n': n}
    for method in methods:
        result[method] = {'hit_at_1': _rate(sum(row[method][1] for row in rows), n),
                          'hit_at_3': None if method == 'naive_error' else
                          _rate(sum(row[method][3] for row in rows), n)}
    result['limits'] = unavailable
    result['significance'] = f'résultats non significatifs (N={n})' if n < 10 else 'évaluation descriptive ; aucune causalité établie'
    result['deduplicated'] = deduplicated_scores(rows)
    result['crashes'] = crashes
    return result


def evaluate_107(examples, corpus, *, retriever=None, k=5):
    labelled = [row for row in examples if row.get('similar_incident')]
    n = len(labelled)
    if n < 10:
        return {'status': f'non mesuré (N={n}<10)', 'n': n, 'recall_at_5': None}
    if retriever is None:
        from capabilities import search
        retriever = search
    hits = 0
    for row in labelled:
        if row['similar_incident'] not in corpus:
            raise ValueError('similar_incident_outside_corpus')
        documents = [{'id': key, 'text': item['log'], 'available_at': item['completed_at']}
                     for key, item in corpus.items() if key != row['file'] and item.get('completed_at')]
        query_at = row['completed_at']
        if not query_at:
            raise ValueError('completion_time_missing')
        result = retriever({'documents': documents, 'query_text': row['log'],
                            'decision_at': query_at, 'incident_id': row['file']})
        matches = result.get('output', {}).get('matches', [])
        hits += int(row['similar_incident'] in [item.get('id') for item in matches[:k]])
    return {'status': 'mesuré', 'n': n, 'recall_at_5': _rate(hits, n)}


def load_annotated(directory=HERE):
    directory = Path(directory)
    sheet = directory / 'annotations.csv'
    manifest_path = directory / 'manifest.json'
    if not sheet.exists() or not manifest_path.exists():
        raise ValueError('annotations_missing')
    records = json.loads(manifest_path.read_text(encoding='utf-8')).get('logs', [])
    corpus = {}
    for item in records:
        filename = item['file']
        if Path(filename).name != filename or not filename.endswith('.log'):
            raise ValueError('invalid_log_path')
        raw = (directory / 'candidates' / filename).read_bytes()
        if hashlib.sha256(raw).hexdigest() != item['sha256']:
            raise ValueError('log_sha256_mismatch')
        corpus[filename] = {'log': raw.decode('utf-8', errors='replace'), 'completed_at': item.get('completed_at')}
    examples = []
    with sheet.open(newline='', encoding='utf-8-sig') as stream:
        rows = csv.DictReader(stream)
        if not rows.fieldnames or not {'file', 'decisive_line', 'similar_incident', 'cause_category'} <= set(rows.fieldnames):
            raise ValueError('invalid_annotation_sheet')
        seen = set()
        for row in rows:
            filename = row['file']
            if filename in seen or filename not in corpus:
                raise ValueError('invalid_annotation_row')
            seen.add(filename)
            value = (row.get('decisive_line') or '').strip()
            if not value:
                continue
            if not value.isdecimal():
                raise ValueError('invalid_decisive_line')
            label = int(value)
            if not 1 <= label <= len(corpus[filename]['log'].splitlines()):
                raise ValueError('decisive_line_out_of_range')
            category = (row.get('cause_category') or '').strip()
            if category and category not in CATEGORIES:
                raise ValueError('invalid_cause_category')
            examples.append({'file': filename, 'log': corpus[filename]['log'],
                             'decisive_line': label, 'cause_category': category,
                             'similar_incident': (row.get('similar_incident') or '').strip(),
                             'completed_at': corpus[filename]['completed_at']})
    if not examples:
        raise ValueError('annotations_missing')
    return examples, corpus


def render_markdown(result):
    one = result['idea_1_01']
    n = one['n']
    strict = 'crashes' in one
    def value(number):
        return '—' if number is None else f'{number:.4f}'
    lines = ['# Évaluation de référence', '', f'Annotations humaines évaluées : N={n}.', '',
             '| Méthode | Hit@1 | Hit@3 | N |', '|---|---:|---:|---:|']
    methods = (('1.01 log complet', 'full'), ('1.01 fenêtres', 'windows'),
               ('Première ligne contenant « error »', 'naive_error'), ('1.01 hybride', 'hybrid'))
    if strict:
        lines[-2:] = ['| Méthode | Hit@1 | Hit@3 | N | Crashes |', '|---|---:|---:|---:|---:|']
    for name, key in methods:
        row = one[key]
        lines.append(f"| {name} | {value(row['hit_at_1'])} | {value(row['hit_at_3'])} | {n} |" +
                     (f" {one['crashes'][key]} |" if strict else ''))
    groups = one['deduplicated']
    lines.extend(('', f"Déduplication par catégorie et texte de ligne décisive sans horodatage : N_groupes={groups['n_groups']}.", '',
                  '| Méthode | Hit@1 | Hit@3 | N_groupes |', '|---|---:|---:|---:|'))
    for name, key in methods:
        row = groups[key]
        lines.append(f"| {name} | {value(row['hit_at_1'])} | {value(row['hit_at_3'])} | {groups['n_groups']} |")
    lines.extend(('', f"1.07 Recall@5 : {result['idea_1_07']['status']}" +
                  (f" ; valeur={value(result['idea_1_07']['recall_at_5'])}" if result['idea_1_07']['recall_at_5'] is not None else ''),
                  '', one['significance'],
                  f"Logs complets refusés par la limite 12 000 caractères : {one['limits']['full_rejected_over_12000_chars']}.",
                  f"Fenêtres indisponibles : {one['limits']['windows_unavailable']}.",
                  'Les étiquettes proviennent uniquement de annotations.csv ; aucune cause n’est inférée par cette mesure.'))
    return '\n'.join(lines) + '\n'


def measure(directory=HERE, *, analyzer=_engine, retriever=None, strict_failures=False):
    verify_frozen(directory)
    examples, corpus = load_annotated(directory)
    result = {'schema_version': 1, 'idea_1_01': evaluate_101_strict(examples, analyzer=analyzer) if strict_failures else evaluate_101(examples, analyzer=analyzer),
              'idea_1_07': evaluate_107(examples, corpus, retriever=retriever)}
    if not strict_failures:
        hybrid, grouped = evaluate_hybrid_and_groups(examples, analyzer=analyzer)
        result['idea_1_01']['hybrid'] = hybrid
        result['idea_1_01']['deduplicated'] = grouped
    directory = Path(directory)
    (directory / 'evaluation-baseline.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (directory / 'evaluation-baseline.md').write_text(render_markdown(result), encoding='utf-8')
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=HERE, help='dataset directory')
    parser.add_argument('--strict-failures', action='store_true', help='count per-log method exceptions as misses')
    args = parser.parse_args(argv)
    try:
        result = measure(args.directory, strict_failures=True) if args.strict_failures else measure(args.directory)
    except Exception as exc:
        print('Mesure refusée : ' + type(exc).__name__)
        return 1
    print(f"Mesure terminée : N={result['idea_1_01']['n']} annotations humaines.")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
