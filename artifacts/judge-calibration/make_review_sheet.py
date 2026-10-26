"""Read-only helper: write CALIBRATION_REVIEW.md, each explanation next to its engine facts.
It does not label anything and never calls a model. Usage: python -B make_review_sheet.py"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
rows = json.loads((HERE / 'calibration-facts.json').read_text(encoding='utf-8'))
out = ['# Calibration review sheet', '',
       'For each item, compare the **explanation** with the **engine facts**, then write in `calibration.csv`',
       '`human_verdict` = FAITHFUL / MINOR_ERROR / UNFAITHFUL (empty if unsure) and your initials in `annotator`.',
       'See CALIBRATION_GUIDE.md. Do not look at any judge output before labelling.', '']
for number, row in enumerate(rows, 1):
    facts = json.dumps(row['facts'], ensure_ascii=False, indent=1, sort_keys=True)
    if len(facts) > 2500:
        facts = facts[:2500] + '\n… (truncated for reading; full facts in calibration-facts.json)'
    out += [f'## {number}. {row["idea"]} · {row.get("scenario", "")} · id `{row["id"]}`', '',
            f'**Explanation** ({row.get("author_model", "")}):', '', f'> {row["explanation"]}', '',
            '<details><summary>Engine facts</summary>', '', '```json', facts, '```', '', '</details>', '']
(HERE / 'CALIBRATION_REVIEW.md').write_text('\n'.join(out) + '\n', encoding='utf-8')
print(f'{len(rows)} items written to CALIBRATION_REVIEW.md')
