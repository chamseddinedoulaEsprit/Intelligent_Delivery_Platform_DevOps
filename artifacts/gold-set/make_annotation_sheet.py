"""Prepare a human annotation sheet without inventing or replacing labels."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = ('file', 'run', 'job', 'decisive_line', 'cause_category', 'similar_incident', 'annotator')


def make_sheet(directory=HERE):
    directory = Path(directory)
    manifest_path = directory / 'manifest.json'
    if not manifest_path.exists():
        raise ValueError('manifest_missing')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    existing = {}
    sheet = directory / 'annotations.csv'
    if sheet.exists():
        with sheet.open(newline='', encoding='utf-8-sig') as stream:
            for row in csv.DictReader(stream):
                if row.get('file'):
                    existing[row['file']] = row
    rows = []
    for record in manifest.get('logs', []):
        filename = record['file']
        if Path(filename).name != filename or not filename.endswith('.log'):
            raise ValueError('invalid_log_path')
        source = directory / 'candidates' / filename
        raw = source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != record['sha256']:
            raise ValueError('log_sha256_mismatch')
        lines = raw.decode('utf-8', errors='replace').splitlines()
        numbered = source.with_suffix('.numbered.txt')
        numbered.write_text(''.join(f'{index:>6} | {line}\n' for index, line in enumerate(lines, 1)), encoding='utf-8')
        row = {'file': filename, 'run': str(record['run_id']), 'job': str(record['job_id']),
               'decisive_line': '', 'cause_category': '', 'similar_incident': '', 'annotator': ''}
        for field in ('decisive_line', 'cause_category', 'similar_incident', 'annotator'):
            row[field] = existing.get(filename, {}).get(field, '')
        rows.append(row)
    with sheet.open('w', newline='', encoding='utf-8') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory', type=Path, default=HERE, help='dataset directory')
    args = parser.parse_args(argv)
    try:
        count = make_sheet(args.directory)
    except Exception as exc:
        print('Feuille non créée : ' + type(exc).__name__)
        return 1
    print(f'Feuille créée : {count} log(s) ; annotations existantes préservées.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
