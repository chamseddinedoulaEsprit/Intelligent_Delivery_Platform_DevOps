"""Count actual public corpus; never use tool severity as independent ML labels."""
from collections import Counter, defaultdict
import argparse
import json
from pathlib import Path
from .common import save, sha
from .drift import detect

REVISION = '3a9345ec2f0d251b6eaaacbdd2976cd512452b06'


def audit(source, out):
    source, out = Path(source), Path(out); out.mkdir(parents=True, exist_ok=False)
    instances = [json.loads(line) for line in (source / 'instances.jsonl').read_text(encoding='utf-8').splitlines()]
    annotations = [json.loads(line) for line in (source / 'annotations.jsonl').read_text(encoding='utf-8').splitlines()]
    by_id = defaultdict(list)
    for row in annotations: by_id[row['instance_id']].append(row['annotation'])
    retained = []; excluded = []; outputs = []
    for row in instances:
        meta = row['metadata']; repo = meta['owner'] + '/' + meta['repo']
        if repo in ('hashicorp/terraform', 'hashicorp/vault'):
            excluded.append({'id': row['instance_id'], 'reason': 'underlying_BSL_source_not_used_for_training'}); continue
        if not row['before'].get('parse_ok') or not row['after'].get('parse_ok'):
            excluded.append({'id': row['instance_id'], 'reason': 'parse_failed_in_source'}); continue
        if not isinstance(row['before'].get('tree'), (dict, list)) or not isinstance(row['after'].get('tree'), (dict, list)):
            excluded.append({'id': row['instance_id'], 'reason': 'missing_or_scalar_semantic_tree_outside_adapter_scope'}); continue
        retained.append(row)
        output = detect({'expected_config': row['before']['tree'], 'current_config': row['after']['tree'],
                         'reference_version': meta['commit']})
        outputs.append({'id': row['instance_id'], 'project': repo, 'source_commit': meta['commit'],
                        'changes_detected': output['facts']['drift_detected'],
                        'changes_count': len(output['facts']['changes']),
                        'human_annotations': by_id.get(row['instance_id'], []),
                        'human_consensus': len(set(by_id.get(row['instance_id'], []))) == 1 and bool(by_id.get(row['instance_id']))})
    consensus = [r for r in outputs if r['human_consensus']]
    summary = {'source': 'https://github.com/Dongzhiyu0402/cfgdrift/tree/' + REVISION + '/benchmark/corpus-v1',
               'revision': REVISION, 'annotation_layer_license': 'CC-BY-4.0',
               'underlying_source_licenses': 'MIT/Apache-2.0/BSD; BSL cases excluded',
               'raw_instances_counted': len(instances), 'annotation_records_counted': len(annotations),
               'retained_instances': len(retained), 'excluded': excluded,
               'human_consensus_retained': len(consensus), 'unambiguous_train_cap_before_split': len(consensus),
               'by_project': dict(Counter(r['project'] for r in outputs)),
               'consensus_label_counts': dict(Counter(r['human_annotations'][0] for r in consensus)),
               'ml_status': 'not_trained_below_200_and_target_alignment_not_validated',
               'independent_severity_metrics': None,
               'reason': 'normal/minor/severe annotations are not unauthorized-change ground truth; automatic severity non-independent',
               'instances': outputs}
    save(out / 'audit.json', summary)
    save(out / 'manifest.json', {'source_files': {p.name: sha(p) for p in source.iterdir() if p.is_file()},
                               'audit_sha256': sha(out / 'audit.json')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--source', required=True); parser.add_argument('--out', required=True)
    a = parser.parse_args(); audit(a.source, a.out)
