"""Measure an independent consultative judge only after human labels exist."""
import csv
import json
import os
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PORTAL = ROOT / 'artifacts/agentic-orchestrator-production-review/isolated-copy/devops_portal'
LABELS = ('FAITHFUL', 'MINOR_ERROR', 'UNFAITHFUL')


def labelled_cases(csv_path, facts_path, *, minimum=15):
    cases = json.loads(Path(facts_path).read_text(encoding='utf-8'))
    by_id = {case['id']: case for case in cases}
    if len(by_id) != len(cases):
        raise ValueError('duplicate_calibration_id')
    selected = []
    seen = set()
    with Path(csv_path).open(newline='', encoding='utf-8') as source:
        for row in csv.DictReader(source):
            verdict = row['human_verdict'].strip()
            if not verdict:
                continue
            if verdict not in LABELS or row['id'] in seen or row['id'] not in by_id:
                raise ValueError('invalid_human_annotation')
            case = by_id[row['id']]
            if row['idea'] != case['idea'] or row['explanation'] != case['explanation']:
                raise ValueError('calibration_source_changed')
            selected.append((case, verdict))
            seen.add(row['id'])
    if len(selected) < minimum:
        raise ValueError(f'insufficient_human_annotations: N={len(selected)} < {minimum}')
    return selected


def score_pairs(pairs):
    """Cohen's kappa and raw agreement over judged pairs; count abstentions separately."""
    matrix = {human: {judge: 0 for judge in LABELS} for human in LABELS}
    not_judged = 0
    for human, judge in pairs:
        if human not in LABELS:
            raise ValueError('invalid_human_verdict')
        if judge == 'NOT_JUDGED':
            not_judged += 1
        elif judge in LABELS:
            matrix[human][judge] += 1
        else:
            raise ValueError('invalid_judge_verdict')
    n = len(pairs)
    judged = n - not_judged
    agreement = sum(matrix[label][label] for label in LABELS) / judged if judged else None
    if judged:
        expected = sum(
            sum(matrix[label].values()) * sum(matrix[h][label] for h in LABELS)
            for label in LABELS
        ) / (judged * judged)
        kappa = (agreement - expected) / (1 - expected) if expected < 1 else (1.0 if agreement == 1 else 0.0)
    else:
        kappa = None
    false_faithful = matrix['UNFAITHFUL']['FAITHFUL']
    reliable = kappa is not None and kappa >= 0.6 and false_faithful == 0
    return {'N': n, 'judged': judged, 'not_judged': not_judged,
            'not_judged_rate': not_judged / n if n else None,
            'raw_agreement': agreement, 'cohen_kappa': kappa, 'matrix': matrix,
            'human_unfaithful_judged_faithful': false_faithful,
            'decision': 'judge_usable' if reliable else 'judge_unreliable'}


def render_markdown(metrics):
    fmt = lambda value: 'not measured' if value is None else f'{value:.4f}'
    lines = [
        '# Judge calibration', '',
        f"Human-labelled N={metrics['N']}; judged N={metrics['judged']}; NOT_JUDGED N={metrics['not_judged']}.",
        f"Raw agreement: {fmt(metrics['raw_agreement'])} (judged N={metrics['judged']}).",
        f"Cohen kappa: {fmt(metrics['cohen_kappa'])} (judged N={metrics['judged']}).",
        f"NOT_JUDGED rate: {fmt(metrics['not_judged_rate'])} (labelled N={metrics['N']}).",
        f"Human UNFAITHFUL judged FAITHFUL: {metrics['human_unfaithful_judged_faithful']} (labelled N={metrics['N']}).",
        '', '| Human \\ Judge | FAITHFUL | MINOR_ERROR | UNFAITHFUL |',
        '|---|---:|---:|---:|',
    ]
    for human in LABELS:
        lines.append('| ' + human + ' | ' + ' | '.join(str(metrics['matrix'][human][judge]) for judge in LABELS) + ' |')
    lines += ['', 'Predeclared rule: usable only if kappa >= 0.6 and no human UNFAITHFUL explanation is judged FAITHFUL.',
              f"Decision: {metrics['decision']}."]
    return '\n'.join(lines) + '\n'


def main():
    # This gate runs before importing Django, constructing a client or contacting Ollama.
    selected = labelled_cases(HERE / 'calibration.csv', HERE / 'calibration-facts.json')
    sys.path.insert(0, str(PORTAL))
    os.environ['DJANGO_SETTINGS_MODULE'] = 'portal.demo_settings'
    import django
    django.setup()
    from supervisor.judge import judge_explanation
    pairs = []
    for case, human in selected:
        response = judge_explanation(case['explanation'], case['facts'], case['author_model'])
        pairs.append((human, response['verdict']))
    metrics = score_pairs(pairs)
    (HERE / 'judge-calibration.md').write_text(render_markdown(metrics), encoding='utf-8')
    print(f"Judge calibration: labelled N={metrics['N']}, judged N={metrics['judged']}, decision={metrics['decision']}")


if __name__ == '__main__':
    main()
