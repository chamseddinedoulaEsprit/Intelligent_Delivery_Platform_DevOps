"""Inspect the official sample without extracting its tar or inventing labels."""
import argparse
import hashlib
import json
import re
import tarfile
from pathlib import Path


def inspect(raw, out):
    raw, out = Path(raw), Path(out)
    if out.exists():
        raise FileExistsError('Preserve previous inspections')
    run = json.loads((raw/'run.json').read_text(encoding='utf-8'))
    source = json.loads((raw/'source.json').read_text(encoding='utf-8-sig'))
    meta = run['metadata']
    family = str(meta['id']) + ':' + str(meta['run_attempt'])
    queue, files, skipped = [], 0, 0
    with tarfile.open(raw/'log.tar.gz') as archive:
        for member in archive:
            if not member.isfile():
                continue
            files += 1
            if member.size > 2_000_000 or not member.name.endswith('.txt'):
                skipped += 1
                continue
            stream = archive.extractfile(member)
            text = stream.read(2_000_001).decode('utf-8', errors='replace')
            # Screening only: automatic redaction is not a full privacy audit.
            text = re.sub(r'\b(?:hf_|KGAT_|ghp_)[A-Za-z0-9_]+', '[REDACTED]', text)
            text = re.sub(r'(?i)(authorization\s*:\s*bearer\s+)\S+', r'\1[REDACTED]', text)
            hits = [line for line in text.splitlines() if re.search(r'error|failed|exception', line, re.I)]
            if not hits:
                continue
            queue.append({'sample_id': 'ghalogs-'+hashlib.sha256(member.name.encode()).hexdigest()[:16],
                'family_id': family, 'repository_id': run['repository_name'],
                'source_dataset': 'GHALogs-official-sample', 'source_revision': source['revision'],
                'source_artifact': 'log.tar.gz#'+member.name,
                'artifact_sha256': hashlib.sha256(text.encode()).hexdigest(),
                'candidate_tasks': ['failure_classification', 'root_cause_analysis', 'fault_localization'],
                'observed_run_conclusion': meta['conclusion'],
                'snapshot_updated_at': meta['updated_at'],
                'decision_at': None, 'available_at': None,
                'context_excerpt': '\n'.join(hits)[:8000],
                'review_status': 'pending', 'training_approved': False,
                'human_answer': None,
                'limitations': ['Error text in a successful run is not a failure label.',
                    'Step-level availability and decision horizon require inspection.',
                    'Excerpt may omit decisive context; inspect original artifact.',
                    'License and privacy review required before upload.']})
    out.mkdir(parents=True)
    (out/'annotation_queue.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in queue), encoding='utf-8')
    report = {'source': source, 'files': files, 'skipped_files': skipped,
              'candidate_excerpts': len(queue), 'independent_run_families': 1,
              'approved_training_rows': 0, 'observed_run_conclusion': meta['conclusion'],
              'sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in raw.iterdir() if p.is_file()}}
    (out/'inspection.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw', required=True)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    print(json.dumps(inspect(args.raw, args.out), indent=2))
