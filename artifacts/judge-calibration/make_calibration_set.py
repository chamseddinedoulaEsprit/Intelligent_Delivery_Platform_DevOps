"""Build a human-label sheet from accepted demo explanations and engine facts.

The demo SQLite file is copied before read-only access. No judge inference occurs.
"""
import csv
import json
import shutil
import sqlite3
import tempfile
import uuid
from collections import defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
EVALUATION = ROOT / 'artifacts/adsp-prototype-validation-final/evidence/full-evaluation.json'
DEMO_DB = ROOT / 'artifacts/adsp-prototype-validation-final/demo/devops_portal/runtime/portal.sqlite3'
TARGETS = {'developer': 8, 'investigation': 8, 'security': 7, 'delivery': 7}


def _read_engine_results(db_path):
    with tempfile.TemporaryDirectory(prefix='idp-judge-calibration-') as scratch:
        copied = Path(scratch) / 'demo-copy.sqlite3'
        shutil.copy2(db_path, copied)
        connection = sqlite3.connect(f'file:{copied.as_posix()}?mode=ro', uri=True)
        try:
            rows = connection.execute(
                'SELECT id, idea, scenario, state, result_sha256, result '
                'FROM prototype_lab_prototyperun').fetchall()
        finally:
            connection.close()
    return {str(uuid.UUID(row[0])): row for row in rows}


def select_cases(evaluation, engine_rows, targets=TARGETS):
    """Round-robin across ideas within each BO, with a stable report order."""
    groups = defaultdict(lambda: defaultdict(list))
    for row in evaluation['rows']:
        if row.get('llm_status') != 'SUCCEEDED' or not row.get('explanation'):
            continue
        engine = engine_rows.get(row.get('run_id'))
        if not engine or (str(uuid.UUID(engine[0])) != row.get('run_id') or
                          engine[1] != row.get('idea') or engine[2] != row.get('scenario') or
                          engine[4] != row.get('result_sha256')):
            continue
        groups[row['role']][row['idea']].append((row, engine))
    selected = []
    for role, target in targets.items():
        ideas = sorted(groups[role])
        if not ideas:
            raise ValueError(f'no_accepted_explanations_for_{role}')
        while len([case for case in selected if case['role'] == role]) < target:
            progressed = False
            for idea in ideas:
                if len([case for case in selected if case['role'] == role]) >= target:
                    break
                if not groups[role][idea]:
                    continue
                row, engine = groups[role][idea].pop(0)
                result = json.loads(engine[5])
                # Engine result contains deterministic facts. Free-form model
                # outputs, if any, must never become evidence for their judge.
                result.pop('model_output', None)
                result.pop('response', None)
                selected.append({
                    'id': row['run_id'], 'idea': row['idea'], 'scenario': row['scenario'],
                    'role': role, 'author_model': row['model'],
                    'facts': result, 'explanation': row['explanation'],
                })
                progressed = True
            if not progressed:
                raise ValueError(f'insufficient_accepted_explanations_for_{role}')
    return selected


def main():
    evaluation = json.loads(EVALUATION.read_text(encoding='utf-8'))
    cases = select_cases(evaluation, _read_engine_results(DEMO_DB))
    if len(cases) != 30 or len({case['id'] for case in cases}) != 30:
        raise ValueError('calibration_size_or_identity_mismatch')
    HERE.mkdir(exist_ok=True)
    (HERE / 'calibration-facts.json').write_text(
        json.dumps(cases, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    with (HERE / 'calibration.csv').open('w', newline='', encoding='utf-8') as output:
        writer = csv.DictWriter(output, fieldnames=['id', 'idea', 'explanation', 'human_verdict', 'annotator'])
        writer.writeheader()
        writer.writerows({'id': case['id'], 'idea': case['idea'],
                          'explanation': case['explanation'], 'human_verdict': '', 'annotator': ''}
                         for case in cases)
    print('Calibration sheet prepared: 30 accepted explanations; no judge inference.')


if __name__ == '__main__':
    main()
