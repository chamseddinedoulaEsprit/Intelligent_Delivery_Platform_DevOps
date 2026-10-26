"""Two bounded pilots from pinned upstream sources; never fabricated incidents."""
import argparse
import hashlib
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
from delivery_agents.operations import compute
from training_kaggle.build_tool_corpus import SYSTEM
from training_kaggle.public_tool_contract import sha, normalize_security_groups, normalize_runs, result_iac, result_ci
from training_kaggle.profile_campaign import admit

CHECKOV_REV = '0f2f7cdf16dc0b71f06e2d33bef097ae1f960446'
CI_PROJECTS = {'train': 'scikit-learn/scikit-learn', 'validation': 'pallets/flask', 'test': 'fastapi/fastapi'}
IAC_GROUPS = {'train': ['SecurityGroupUnrestrictedIngress22', 'SecurityGroupUnrestrictedIngress3389'],
              'validation': ['SecurityGroupUnrestrictedIngress80'], 'test': ['SecurityGroupUnrestrictedIngressAny']}


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')


def acquire(url, path):
    reply = requests.get(url, timeout=90)
    reply.raise_for_status()
    if len(reply.content) > 12_000_000:
        raise ValueError('Source exceeds bound')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(reply.content)
    return reply


def row(profile, split, source, root, repo, revision, expected, extra, synthetic, license_id):
    fingerprint = sha(source)
    identity = fingerprint + ':' + json.dumps(extra, sort_keys=True)
    eid = 'E' + hashlib.sha256(identity.encode()).hexdigest()[:16]
    context = {'task': profile, 'evidence_id': eid, 'computed': expected,
               'source': 'published_authored_iac_fixture' if synthetic else 'observed_public_workflow_metadata',
               'objective': 'Expliquer le calcul borné fourni, sans prédiction ni cause confirmée.'}
    answer = {'task': profile, 'decision': expected['decision'], 'evidence_ids': [eid],
              'explanation': 'Le calcul retourne ' + expected['decision'] + '. Ce résultat décrit uniquement les éléments fournis et la portée de l’outil.',
              'next_check': 'Vérifier les preuves et les limites du calcul avec un opérateur avant toute action.',
              'authorizes_execution': False}
    now = datetime.now(timezone.utc).isoformat()
    return {'sample_id': identity, 'family_id': str(source.relative_to(root)),
            'repository_id': repo, 'partition_group_id': split,
            'source_dataset': 'Checkov_public_authored_fixtures' if synthetic else 'GitHub_public_workflow_runs',
            'source_artifact': source.relative_to(root).as_posix(), 'source_sha256': fingerprint,
            'source_revision': revision, 'license_spdx': license_id, 'synthetic': synthetic,
            'training_approved': False, 'annotation_provenance': 'replayed_tool_on_public_source',
            'explanation_provenance': 'template_not_human_annotation', 'task': profile,
            'idea_id': profile, 'split': split, 'decision_at': now, 'available_at': now,
            'messages': [{'role': 'system', 'content': SYSTEM},
                         {'role': 'user', 'content': json.dumps(context, ensure_ascii=False)},
                         {'role': 'assistant', 'content': json.dumps(answer, ensure_ascii=False)}], **extra}


def build(out):
    root = Path(out)
    root.mkdir(parents=True, exist_ok=False)
    write(root / 'PROTOCOL.json', {'created_at': datetime.now(timezone.utc).isoformat(),
          'profiles': ['3.05', '4.04'], 'checkov_revision': CHECKOV_REV, 'iac_split': IAC_GROUPS,
          'iac_selection': 'One source resource per example, aws_security_group only. No mutation; no pass/fail names in prompts.',
          'ci_split': CI_PROJECTS, 'ci_selection': 'First three API pages of 100 completed runs per repository; chronological disjoint five-run windows.',
          'ci_duration': 'Observed updated_at minus run_started_at; NOT exact execution or billing duration.',
          'supervision': 'Replay project tools on published sources; templated explanation, no human review.',
          'training': 'Pinned Qwen4B NF4, seed42, rank8 alpha16 lr1e-4 epochs2 smoke2; 2048 context, 512 output.',
          'limits': ['Authored Checkov fixtures are not real incidents.', 'One repository per CI partition; narrow domain.',
                     'IaC split by fixture family, not independent repositories.', 'Possible pretraining contamination.',
                     'No historical ingestion timestamps; no causal or production-performance claim.']})
    sys.path.insert(0, str(Path('training_kaggle/local-tools/iac-parser').resolve()))
    import hcl2
    for profile in ('3.05', '4.04'):
        directory = root / profile
        directory.mkdir()
        partitions = {split: [] for split in CI_PROJECTS}
        excluded = []
        if profile == '3.05':
            acquire(f'https://raw.githubusercontent.com/bridgecrewio/checkov/{CHECKOV_REV}/LICENSE', directory / 'upstream/LICENSE')
            for split, groups in IAC_GROUPS.items():
                for group in groups:
                    name = f'tests/terraform/checks/resource/aws/example_{group}/main.tf'
                    source = directory / 'upstream' / name
                    acquire(f'https://raw.githubusercontent.com/bridgecrewio/checkov/{CHECKOV_REV}/{name}', source)
                    with source.open(encoding='utf-8') as stream:
                        resources = normalize_security_groups(hcl2.load(stream))
                    for index, resource in enumerate(resources):
                        expected = result_iac([resource])
                        if compute(profile, {'iac_resources': [resource], 'decision_at': datetime.now(timezone.utc).isoformat()}) != expected:
                            raise ValueError('IaC replay differs from existing project tool')
                        partitions[split].append(row(profile, split, source, directory, 'bridgecrewio/checkov',
                                                     CHECKOV_REV, expected, {'resource_index': index}, True, 'Apache-2.0'))
        else:
            for split, repo in CI_PROJECTS.items():
                meta = requests.get(f'https://api.github.com/repos/{repo}/commits/HEAD', timeout=60)
                meta.raise_for_status()
                revision = meta.json()['sha']
                licensing = requests.get(f'https://api.github.com/repos/{repo}/license', timeout=60)
                licensing.raise_for_status()
                license_id = licensing.json()['license']['spdx_id']
                if license_id in ('NOASSERTION', None):
                    raise ValueError('Source license unidentified')
                # Preserve the pinned project license; do not imply it grants rights to private runs.
                acquire(f'https://raw.githubusercontent.com/{repo}/{revision}/' + licensing.json()['path'],
                        directory / 'upstream' / repo / 'LICENSE')
                for page in range(1, 4):
                    source = directory / 'upstream' / repo / f'runs-page-{page}.json'
                    acquire(f'https://api.github.com/repos/{repo}/actions/runs?status=completed&per_page=100&page={page}', source)
                    runs, rejects = normalize_runs(json.loads(source.read_text(encoding='utf-8')))
                    excluded.extend({'repository': repo, 'page': page, **reject} for reject in rejects)
                    for index in range(0, len(runs) - 4, 5):
                        window = runs[index:index+5]
                        expected = result_ci(window)
                        begin = min(instant_row['finished_at'] for instant_row in window)
                        end = max(instant_row['finished_at'] for instant_row in window)
                        period_end = (datetime.fromisoformat(end.replace('Z', '+00:00')) + timedelta(seconds=1)).isoformat()
                        replay = compute(profile, {'runs': window, 'period_start': begin, 'period_end': period_end,
                                                   'decision_at': period_end})
                        if replay != expected:
                            raise ValueError('CI replay differs from existing project tool')
                        partitions[split].append(row(profile, split, source, directory, repo, revision,
                                                     expected, {'window_start': index}, False, license_id))
        for split, rows in partitions.items():
            (directory / (split + '.jsonl')).write_text(''.join(json.dumps(item, ensure_ascii=False) + '\n' for item in rows), encoding='utf-8')
        write(directory / 'excluded-source-records.json', excluded)
        manifest = {'rows': {split: len(rows) for split, rows in partitions.items()},
                    'profile_id': profile, 'supervision': 'public_source_tool_interpretation', 'expert_validated': False,
                    'synthetic_observations': profile == '3.05', 'license_scope': 'Published upstream license retained; API metadata restricted to public runs.',
                    'protocol_sha256': sha(root / 'PROTOCOL.json'),
                    'limitations': json.loads((root / 'PROTOCOL.json').read_text(encoding='utf-8'))['limits']}
        write(directory / 'corpus_manifest.json', manifest)
        admit(directory, profile, benchmark='public_tool_source')
        print(profile, manifest['rows'], flush=True)
    write(root / 'SHA256.json', {p.relative_to(root).as_posix(): sha(p) for p in root.rglob('*') if p.is_file()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    build(parser.parse_args().out)
