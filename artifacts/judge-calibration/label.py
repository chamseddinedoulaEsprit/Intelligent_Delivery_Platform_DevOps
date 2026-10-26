"""Interactive human labelling of calibration.csv. The human decides; nothing is pre-filled.
Usage (PowerShell, repository root): python -B artifacts/judge-calibration/label.py
Keys: f = FAITHFUL, m = MINOR_ERROR, u = UNFAITHFUL, s = skip (unsure), q = save and quit."""
import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CSV, FACTS = HERE / 'calibration.csv', HERE / 'calibration-facts.json'
VERDICTS = {'f': 'FAITHFUL', 'm': 'MINOR_ERROR', 'u': 'UNFAITHFUL'}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    annotator = input('Vos initiales (ex. CD) : ').strip().upper() or 'CD'
    facts = {row['id']: row for row in json.loads(FACTS.read_text(encoding='utf-8'))}
    with CSV.open(encoding='utf-8', newline='') as handle:
        reader = csv.DictReader(handle)
        fields, rows = reader.fieldnames, list(reader)
    todo = [r for r in rows if not r.get('human_verdict')]
    print(f'\n{len(todo)} explication(s) à étiqueter. f=FAITHFUL  m=MINOR_ERROR  u=UNFAITHFUL  s=passer  q=quitter\n')
    for number, row in enumerate(todo, 1):
        item = facts.get(row['id'], {})
        engine = json.dumps(item.get('facts', {}), ensure_ascii=False, sort_keys=True)
        print('=' * 90)
        print(f'[{number}/{len(todo)}] idée {row["idea"]}  ·  id {row["id"]}')
        print('\nEXPLICATION :\n  ' + row['explanation'])
        print('\nFAITS DU MOTEUR (extrait) :\n  ' + (engine[:1800] + (' …' if len(engine) > 1800 else '')))
        while True:
            key = input('\nVerdict [f/m/u/s/q] : ').strip().lower()
            if key in VERDICTS:
                row['human_verdict'], row['annotator'] = VERDICTS[key], annotator
                break
            if key in ('s', 'q'):
                break
        if key == 'q':
            break
    with CSV.open('w', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    done = sum(1 for r in rows if r.get('human_verdict'))
    print(f'\nEnregistré : {done} étiquette(s) au total dans calibration.csv (minimum 15 pour la mesure).')


if __name__ == '__main__':
    main()
