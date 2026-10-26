"""Explicit synthetic contract curriculum, NOT real incident/domain training.

Targets are executed specialist-tool decisions; no human approvals are invented.
Original scenario inputs and full tool outputs are retained outside model prompts.
"""
import argparse
import hashlib
import json
import random
from pathlib import Path

from delivery_agents.catalog import SPECS
from delivery_agents.operations import compute
from delivery_agents.presentation import ROWS
from training_kaggle.build_tool_corpus import payload, compact, SYSTEM
from training_kaggle.profile_campaign import SELECTED, admit


def dump(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def scenario(profile, index):
    value, variant = payload(profile, index)
    rng = random.Random(42 + index)
    # Explicit fictional inputs; never rebrand fixture observations as incidents.
    value['provenance'] = 'synthetic_contract_scenario_not_observed_incident'
    value['_fixture'] = True
    if variant != 'missing':
        if profile == '3.05':
            mode = index % 4
            value['iac_resources'] = [{'id': f'synthetic-resource-{index}',
                'type': 'security_group' if mode != 3 else 'unsupported_synthetic_type',
                'properties': {'ingress': [{'cidr': '0.0.0.0/0' if mode == 0 else '10.0.0.0/8',
                    'from_port': 22, 'to_port': 22}]}}]
        elif profile == '3.06':
            value['commit_id'] = f'synthetic-revision-{index}'
            value['coverage_commit_id'] = value['commit_id'] if index % 4 != 3 else 'synthetic-other-revision'
            lines = sorted(rng.sample(range(1, 200), 6))
            value['changed_lines'] = {f'synthetic-module-{index}.py': lines}
            value['covered_lines'] = {f'synthetic-module-{index}.py': lines if index % 4 == 2 else lines[:3]}
        elif profile == '4.09':
            for node in value['pipeline_graph']['nodes'].values():
                node['duration_min'] = rng.randint(1, 50)
            if index % 4 == 3:
                value['pipeline_graph']['nodes']['lint'] = {'duration_min': rng.randint(1, 50), 'state': 'pending', 'owner': 'synthetic-team'}
                value['pipeline_graph']['edges'].extend([{'from': 'build', 'to': 'lint', 'kind': 'hard'},
                                                        {'from': 'lint', 'to': 'release', 'kind': 'hard'}])
    return value, variant


def build(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    snapshot = out / 'source-snapshot'
    snapshot.mkdir()
    workspace = Path(__file__).resolve().parent.parent
    sources = ['delivery_agents/catalog.py', 'delivery_agents/examples.py', 'delivery_agents/operations.py',
               'delivery_agents/validation.py', 'delivery_agents/presentation.py',
               'training_kaggle/build_tool_corpus.py', 'training_kaggle/build_remaining_contract_corpora.py']
    fingerprints = {}
    for relative in sources:
        target = snapshot / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((workspace / relative).read_bytes())
        fingerprints[relative] = sha(target)
    artifact = snapshot / 'manifest.json'
    artifact.write_text(dump(fingerprints), encoding='utf-8')
    revision = 'workspace-sha256:' + sha(artifact)
    profiles = []
    for profile in SELECTED:
        if profile == '1.07':
            continue
        folder = out / profile
        folder.mkdir()
        audits, counts = [], {}
        for split, indices in [('train', range(32)), ('validation', range(32, 40)), ('test', range(40, 48))]:
            rows, seen = [], set()
            for index in indices:
                value, variant = scenario(profile, index)
                full = compute(profile, value)
                result = compact(full)
                result_hash = hashlib.sha256(json.dumps(result, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
                eid = 'E' + result_hash[:16]
                context = {'task': profile, 'evidence_id': eid, 'computed': result,
                    'source': 'synthetic_contract_scenario_not_observed_incident',
                    'scenario_id': f'synthetic-{profile}-{index}',
                    'objective': ROWS[profile][2]}
                answer = {'task': profile, 'decision': result['decision'], 'evidence_ids': [eid],
                    'explanation': f"Le calcul fourni retourne {result['decision']}. " + ROWS[profile][5],
                    'next_check': 'Vérifier les données et les limites du calcul avec un opérateur ; aucune modification automatique.',
                    'authorizes_execution': False}
                row = {'sample_id': f'synthetic-{profile}-{index}',
                    'family_id': f'synthetic-{profile}-{index}',
                    'repository_id': f'synthetic-scenario-partition:{profile}:{split}',
                    'repository_semantics': 'Scenario partition identifier, NOT a real independent repository.',
                    'source_dataset': 'idp-contract-curriculum-v2', 'source_artifact': str(artifact.resolve()),
                    'source_revision': revision, 'source_sha256': sha(artifact),
                    'license_spdx': 'LicenseRef-Local-Project-Internal-Experiment',
                    'license_basis': 'User-requested private experiment on project code; no redistribution license asserted.',
                    'automated_privacy_screen': 'passed',
                    'screening_limit': 'Generated fictional scenarios, no local authentication or production input accessed.',
                    'template_family': f'contract-{profile}', 'related_templates_across_splits': True,
                    'synthetic': True, 'training_approved': False,
                    'annotation_provenance': 'specialist_tool_generated',
                    'tool_result_sha256': result_hash,
                    'task': profile, 'idea_id': profile, 'split': split, 'variant': variant,
                    'decision_at': value['decision_at'], 'available_at': value['decision_at'],
                    'messages': [{'role': 'system', 'content': SYSTEM},
                        {'role': 'user', 'content': dump(context)},
                        {'role': 'assistant', 'content': dump(answer)}]}
                prompt_hash = hashlib.sha256(dump(row['messages'][:-1]).encode()).hexdigest()
                if prompt_hash in seen:
                    raise ValueError('Duplicate prompt')
                seen.add(prompt_hash)
                rows.append(row)
                audits.append({'sample_id': row['sample_id'], 'input': value, 'full_tool_output': full,
                               'model_visible_tool_output': result, 'input_sha256': hashlib.sha256(dump(value).encode()).hexdigest()})
            (folder / (split + '.jsonl')).write_text(''.join(dump(r) + '\n' for r in rows), encoding='utf-8')
            counts[split] = len(rows)
        (folder / 'scenario_inputs_and_tool_outputs.jsonl').write_text(''.join(dump(r) + '\n' for r in audits), encoding='utf-8')
        admitted = admit(folder, profile, tool_distillation=True)
        manifest = {'profile_id': profile, 'rows': counts, 'supervision': 'synthetic_contract_curriculum',
                    'source_revision': revision, 'source_sha256': sha(artifact),
                    'expert_validated': False, 'human_review': 'not_performed', 'independent_real_test': False,
                    'limitations': ['Shared fictional scenario templates across splits.',
                        'Teaches supplied-tool-output interpretation, not prediction or causal diagnosis.',
                        '32 training rows: small technical pilot, no domain-performance claim.',
                        'Synthetic partition identifiers do not represent independent real repositories.'],
                    'data_sha256': {s: sha(folder / (s + '.jsonl')) for s in admitted}}
        (folder / 'corpus_manifest.json').write_text(dump(manifest), encoding='utf-8')
        profiles.append(manifest)
    result = {'profiles': profiles, 'profile_count': len(profiles), 'expert_validated': False,
              'scope': '15 selected profiles except separately submitted 1.07',
              'source_sha256': sha(artifact), 'training_executed': False}
    (out / 'campaign.json').write_text(dump(result), encoding='utf-8')
    (out / 'SHA256.json').write_text(dump({str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*')) if p.is_file()}), encoding='utf-8')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    result = build(args.out)
    print(json.dumps({'profiles': result['profile_count'], 'training_executed': False}))
