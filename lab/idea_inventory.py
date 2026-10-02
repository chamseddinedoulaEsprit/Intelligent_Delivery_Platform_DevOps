"""Inspect the 31 requested ideas without treating fixtures as model validation."""
import json
import sys
from collections import Counter
from pathlib import Path

import model_lab
from examples import example
from .common import BATCH, RESULTS, ROOT, read, save, sha, utc

SELECTED = {
    '1.01', '1.02', '1.03', '1.04',
    '2.01', '2.02', '2.03', '2.08',
    '3.01', '3.02', '3.03', '3.04',
    '4.01', '4.02', '4.03', '4.04',
}
BACKUP = {
    '1.07', '1.08', '1.09',
    '2.07', '2.06', '2.11', '2.04', '2.09', '2.14',
    '3.05', '3.12', '3.06', '4.05', '4.09', '4.10',
}


def main():
    if not BATCH:
        raise ValueError('Set a new IDP_LAB_BATCH to preserve historical reports')
    destination = RESULTS / 'idea-inventory.json'
    if destination.exists():
        raise FileExistsError('Inventory already exists; use a new batch')
    catalog = {item['id']: item for item in model_lab.catalog()}
    rows = []
    for idea in sorted(SELECTED | BACKUP):
        record = dict(id=idea, selection='selected' if idea in SELECTED else 'backup',
                      in_catalog=idea in catalog, business_performance_validated=False)
        if idea not in catalog:
            try:
                model_lab.predict(idea, {})
            except ValueError as exc:
                record.update(state='absent_from_catalog', observed_error=str(exc))
            else:
                raise AssertionError(f'Unexpected support outside catalog: {idea}')
        elif idea in model_lab.SOURCE_IDS:
            payload = example(idea)
            output = model_lab.predict(idea, payload)
            record.update(state='partial_source_prototype', execution='software_fixture_only',
                          input=payload, output=output)
        elif idea in model_lab.SPECS:
            output = model_lab.predict(idea, {})
            record.update(state='supervised_trainer_contract', execution='missing_input_probe',
                          training_contract=model_lab.SPECS[idea], output=output)
        else:
            record.update(state='specialized_not_implemented', execution='interface_probe',
                          output=model_lab.predict(idea, {}))
        rows.append(record)
    registry = ROOT / 'models' / 'real' / 'latest.json'
    result = dict(generated_at=utc(), python=sys.executable, platform=sys.platform,
                  request_ideas=len(rows), requested_selected=len(SELECTED), requested_backup=len(BACKUP),
                  catalog_ideas=len(catalog), counts=dict(Counter(row['state'] for row in rows)),
                  real_registry_pointer=read(registry) if registry.exists() else None,
                  code_sha256={name: sha(ROOT / name) for name in
                               ('model_lab.py', 'capabilities.py', 'examples.py', 'lab/idea_inventory.py')},
                  rows=rows, limitations=[
                      'Fixture outputs test interfaces and algorithms, not production accuracy.',
                      'Local Docker and real Ollama evidence is documented separately in the audit.',
                      'No new model training, scanner execution, action simulation or remediation is performed.',
                      'A trainer contract does not establish that labeled data or a trained model exists.',
                  ])
    save(destination, result)
    print(json.dumps({key: result[key] for key in
                      ('request_ideas', 'requested_selected', 'requested_backup', 'catalog_ideas',
                       'counts', 'real_registry_pointer')}, indent=2))
    print(f'Inventory: {destination}')


if __name__ == '__main__':
    main()
