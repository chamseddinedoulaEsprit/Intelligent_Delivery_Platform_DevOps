"""Plan the 16 selected adapters; backups require a documented replacement.

No credentials, application changes, synthetic labels or automatic submissions.
The inventory reads manifests only: reserved evaluation labels stay closed.
"""
import argparse
import ast
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from delivery_agents.catalog import SPECS
from training_kaggle.train_qlora import inspect_splits

HERE = Path(__file__).resolve().parent
MODEL = 'Qwen/Qwen3-4B-Instruct-2507'
REVISION = 'cdbee75f17c01a7cc42f958dc650907174af0554'
SPLITS = ('train', 'validation', 'test')
SELECTED = tuple(sorted(p for p, spec in SPECS.items() if spec.selection == 'selected'))
FIELDS = {'task', 'decision', 'evidence_ids', 'explanation', 'next_check', 'authorizes_execution'}

# Recommendations, not admissions: upstream dataset/tool licenses are separate.
SOURCES = {
    '1.01': ['LRTS', 'CI-Repair-Bench'], '1.02': ['LRTS', 'CI-Datasets'],
    '1.03': ['internal incident timestamps and censored outcomes'],
    '1.04': ['FlakeFlagger', 'IDoFT'], '1.07': ['postmortems.app', 'internal incidents'],
    '1.08': ['approved internal runbooks'], '1.09': ['Defects4J', 'BugsInPy', 'verified introducing commits'],
    '2.01': ['internal action checks and policies'], '2.02': ['RCAEval', 'reviewed incident evidence'],
    '2.03': ['reviewed component/configuration evidence; RCAEval only for service task'],
    '2.04': ['internal approval-policy test cases'], '2.06': ['internal rollback outcomes'],
    '2.07': ['recorded isolated-state simulations'], '2.08': ['internal admissible actions and outcomes'],
    '2.09': ['versioned policy test cases'], '2.11': ['internal overrides and verified outcomes'],
    '2.14': ['recorded append-only audit checks'], '3.01': ['internal deployments and later incidents'],
    '3.02': ['ApacheJIT', 'verified module-change labels'], '3.03': ['OSV', 'NVD', 'dated SBOM/scanner reports'],
    '3.04': ['versioned expected/observed configuration pairs'], '3.05': ['IaCSecBench', 'verified IaC fixtures'],
    '3.06': ['Defects4J coverage', 'same-revision changed/covered executable lines'],
    '3.12': ['internal rollback-readiness evidence'], '4.01': ['LRTS', 'CI-Datasets', 'internal DAG durations'],
    '4.02': ['actual versioned pipeline dependency graphs'], '4.03': ['NAB', 'internal CI metric histories'],
    '4.04': ['LRTS', 'CI-Datasets'], '4.05': ['internal DAG durations and SLA deadlines'],
    '4.09': ['actual DAGs and measured job durations'], '4.10': ['internal service/dependency/ownership graphs'],
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def decisions():
    # Read a literal without importing or executing runtime contracts.
    tree = ast.parse((HERE.parent / 'platform_lab/contracts.py').read_text(encoding='utf-8'))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'DECISIONS' for t in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError('Runtime decisions literal missing')


def evidence_ids(value):
    found = set()
    if isinstance(value, dict):
        for key, item in value.items():
            if key in ('id', 'evidence_id') and isinstance(item, str):
                found.add(item)
            elif key == 'evidence_ids' and isinstance(item, list):
                found.update(x for x in item if isinstance(x, str))
            found.update(evidence_ids(item))
    elif isinstance(value, list):
        for item in value:
            found.update(evidence_ids(item))
    return found


def admit(directory, profile_id, tool_distillation=False, benchmark=False):
    if profile_id not in SPECS:
        raise ValueError('Unknown profile')
    # Requires real reviewed data, temporal checks, three nonempty splits.
    parts = inspect_splits(directory, tool_distillation=tool_distillation, benchmark=benchmark)
    repositories, prompts = {}, {}
    allowed = {'needs_data', *decisions()[profile_id].split()}
    for split, rows in parts.items():
        for row in rows:
            if row.get('idea_id') != profile_id or row['task'] != profile_id:
                raise ValueError('Profile/task mismatch; code-file localization is a separate contract')
            if row.get('split') != split:
                raise ValueError('Explicit split mismatch')
            if benchmark == 'public_tool_source':
                if profile_id not in ('3.05', '4.04'):
                    raise ValueError('Public tool source is specific to IaC and CI descriptive profiles')
            elif benchmark == 'nab_observed_tool':
                if profile_id != '4.03':
                    raise ValueError('NAB observed metric interpretation is specific to 4.03')
            elif benchmark == 'gitbugs_duplicate_links':
                if profile_id != '1.07' or row.get('automated_privacy_screen') != 'passed':
                    raise ValueError('Screened GitBugs corpus is specific to profile 1.07')
                artifact = Path(row['source_artifact'])
                if sha(artifact) != row['source_sha256']:
                    raise ValueError('GitBugs link source changed')
                import csv
                with artifact.open(encoding='utf-8-sig', newline='') as source:
                    links = {(r['Issue id'].strip(), d.strip()) for r in csv.DictReader(source)
                             for d in r['Duplicate id'].split(',')}
                query = row['sample_id'].split(':', 1)[1]
                for cited in row['duplicate_candidate_ids']:
                    other = cited.split(':', 1)[1]
                    if (query, other) not in links and (other, query) not in links:
                        raise ValueError('Target not supported by published duplicate link')
            elif tool_distillation:
                if not row.get('license_spdx') or row.get('automated_privacy_screen') != 'passed':
                    raise ValueError('Public-source license and automated screening required')
                context = json.loads(row['messages'][1]['content'])
                measured = hashlib.sha256(json.dumps(context['computed'], sort_keys=True, ensure_ascii=False).encode()).hexdigest()
                if row.get('tool_result_sha256') != measured:
                    raise ValueError('Tool result fingerprint mismatch')
            else:
                if row.get('review_status') != 'approved' or not row.get('reviewer'):
                    raise ValueError('Pending review')
                if row.get('data_license_review') != 'approved' or row.get('privacy_review') != 'approved':
                    raise ValueError('License/privacy admission missing')
            if not row.get('source_revision') or not re.fullmatch(r'[0-9a-f]{64}', row.get('source_sha256', '')):
                raise ValueError('Pinned source revision and SHA256 required')
            # NAB has one hosting repository. Its explicit split unit is the
            # source metric family, never a fabricated independent repository.
            repo = row['partition_group_id'] if benchmark == 'nab_observed_tool' or (benchmark == 'public_tool_source' and profile_id == '3.05') else row['repository_id']
            if repo in repositories and repositories[repo] != split:
                raise ValueError('Repository leakage')
            repositories[repo] = split
            prompt = json.dumps(row['messages'][:-1], sort_keys=True, ensure_ascii=False)
            fingerprint = hashlib.sha256(prompt.encode()).hexdigest()
            if fingerprint in prompts:
                raise ValueError('Duplicate prompt')
            prompts[fingerprint] = split
            context = json.loads(row['messages'][1]['content'])
            answer = json.loads(row['messages'][-1]['content'])
            if set(answer) != FIELDS or answer.get('decision') not in allowed:
                raise ValueError('Profile response schema/decision mismatch')
            if answer.get('authorizes_execution') is not False:
                raise ValueError('Execution forbidden')
            cites = answer.get('evidence_ids')
            if not isinstance(cites, list) or not all(isinstance(x, str) for x in cites):
                raise ValueError('Evidence identifiers must be strings')
            if len(set(cites)) != len(cites) or set(cites) - evidence_ids(context):
                raise ValueError('Unknown or duplicate evidence reference')
            if answer['decision'] != 'needs_data' and not cites:
                raise ValueError('A substantive answer requires evidence')
            if not all(isinstance(answer.get(k), str) and answer[k].strip() for k in ('explanation', 'next_check')):
                raise ValueError('Explanation and next check required')
            # Only explicit label-bearing fields are forbidden here. Free-text
            # semantic leakage remains a corpus audit obligation, not certified.
            def label_fields(value):
                if isinstance(value, dict):
                    return any(k in {'patch', 'patch_files', 'ground_truth', 'gold_answer', 'target_label'}
                               or label_fields(v) for k, v in value.items())
                return isinstance(value, list) and any(label_fields(v) for v in value)
            if label_fields(context):
                raise ValueError('Reference label field in user input')
    return parts


def config(profile_id):
    spec = SPECS[profile_id]
    return {'profile_id': profile_id, 'name': spec.name, 'specialist_method': spec.method,
            'model': MODEL, 'revision': REVISION, 'seed': 42, 'max_length': 2048,
            'max_new_tokens': 512, 'rank': 8, 'alpha': 16, 'epochs': 2,
            'learning_rate': 0.0001, 'smoke_steps': 2, 'quantization': 'NF4 double quantization',
            'compute_dtype': 'float16', 'source_candidates': SOURCES[profile_id],
            'status': 'awaiting_admitted_corpus', 'expert_validated': False,
            'training_role': 'French evidence-grounded advisory response; specialist calculation remains external',
            'allowed_decisions': ['needs_data', *decisions()[profile_id].split()]}


def inventory():
    known = {}
    for name in ('tool-distillation-v1', 'rcaeval-re2ss-v1'):
        path = HERE / 'datasets' / name / 'corpus_manifest.json'
        if path.exists():
            known[name] = {'manifest_sha256': sha(path), 'manifest': json.loads(path.read_text(encoding='utf-8'))}
    for name in ('localization-reviewed-v1', 'localization-reviewed-v2'):
        directory = HERE / 'datasets' / name
        if directory.exists():
            known[name] = {'split_line_counts': {p.stem: sum(bool(s.strip()) for s in p.read_text(encoding='utf-8').splitlines())
                                               for p in directory.glob('*.jsonl') if p.stem in SPLITS}}
    return known


def plan(out, include_backups=False):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    profiles = [config(p) for p in (sorted(SPECS) if include_backups else SELECTED)]
    result = {'created_at': datetime.now(timezone.utc).isoformat(), 'profiles': profiles,
              'profile_count': len(profiles), 'training_executed': False,
              'scope': 'all_catalog_historical_option' if include_backups else 'selected_only',
              'backup_policy': 'Not trained by default; requires an explicit selected-profile replacement and reason',
              'inventory': inventory(), 'inventory_scope': 'named historical manifests and empty reviewed exports only; not exhaustive admission scan',
              'notebook_packaging': 'one private notebook per admitted profile; no dataset placeholders submitted',
              'expert_validated': False}
    for p in profiles:
        folder = out / p['profile_id']
        folder.mkdir()
        (folder / 'config.json').write_text(json.dumps(p, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'campaign.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    (out / 'SHA256.json').write_text(json.dumps({str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*.json'))}, indent=2), encoding='utf-8')
    return result


def package(directory, profile_id, out, owner, replacement_for=None, replacement_reason=None, tool_distillation=False, benchmark=False):
    if profile_id not in SPECS:
        raise ValueError('Unknown profile')
    if profile_id not in SELECTED:
        if replacement_for not in SELECTED or not replacement_reason or not replacement_reason.strip():
            raise ValueError('Backup excluded: specify selected replacement and documented reason')
        if profile_id[0] != replacement_for[0]:
            raise ValueError('Backup must belong to the same BO as the replaced profile')
    elif replacement_for or replacement_reason:
        raise ValueError('Replacement fields are only for backups')
    parts = admit(directory, profile_id, tool_distillation=tool_distillation, benchmark=benchmark)
    if not re.fullmatch(r'[A-Za-z0-9_-]+', owner):
        raise ValueError('Invalid Kaggle owner')
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    cfg = config(profile_id)
    cfg.update(replacement_for=replacement_for, replacement_reason=replacement_reason)
    cfg['tool_distillation'] = tool_distillation
    cfg['benchmark'] = benchmark
    cfg['trainer_amp_fp16'] = False
    cfg['supervision'] = 'public_source_tool_interpretation_not_human_review' if tool_distillation else 'human_reviewed'
    if benchmark == 'gitbugs_duplicate_links':
        cfg['supervision'] = 'real_bug_reports_with_dataset_duplicate_links_templated_explanations'
    if benchmark == 'nab_observed_tool':
        cfg['supervision'] = 'real_metric_observations_tool_interpretation_not_human_anomaly_labels'
        cfg['split_unit'] = 'metric_family'
    if benchmark == 'public_tool_source':
        cfg['supervision'] = 'published_authored_iac_fixtures_tool_interpretation' if profile_id == '3.05' else 'observed_public_ci_metadata_tool_interpretation'
        cfg['split_unit'] = 'upstream_fixture_family' if profile_id == '3.05' else 'repository'
    if tool_distillation and all(r.get('source_dataset') == 'idp-contract-curriculum-v2' for rows in parts.values() for r in rows):
        cfg['supervision'] = 'synthetic_contract_curriculum_not_domain_training'
        cfg['independent_real_test'] = False
        cfg['related_templates_across_splits'] = True
    cfg.update(status='prepared_not_submitted', data_sha256={s: sha(Path(directory) / (s + '.jsonl')) for s in SPLITS})
    # Self-contained notebook: excludes unrelated data, credentials and runtime.
    import base64
    import zlib
    # Transport exact bytes: Windows CRLF must not become LF on Kaggle.
    embedded = {
        name: base64.b64encode(content).decode() for name, content in {
            'train_qlora.py': (HERE / 'train_qlora.py').read_bytes(),
            'train_profile_qlora.py': (HERE / 'train_profile_qlora.py').read_bytes(),
            **{s + '.jsonl': (Path(directory) / (s + '.jsonl')).read_bytes() for s in SPLITS},
            'config.json': json.dumps(cfg, ensure_ascii=False).encode('utf-8'),
        }.items()
    }
    if (Path(directory) / 'corpus_manifest.json').exists():
        embedded['corpus_manifest.json'] = base64.b64encode((Path(directory) / 'corpus_manifest.json').read_bytes()).decode()
    if benchmark == 'nab_observed_tool':
        embedded['nab_corpus_contract.py'] = base64.b64encode((HERE / 'nab_corpus_contract.py').read_bytes()).decode()
        for source in (Path(directory) / 'upstream').rglob('*'):
            if source.is_file():
                embedded[source.relative_to(directory).as_posix()] = base64.b64encode(source.read_bytes()).decode()
    if benchmark == 'public_tool_source':
        embedded['public_tool_contract.py'] = base64.b64encode((HERE / 'public_tool_contract.py').read_bytes()).decode()
        for source in (Path(directory) / 'upstream').rglob('*'):
            if source.is_file():
                embedded[source.relative_to(directory).as_posix()] = base64.b64encode(source.read_bytes()).decode()
    blob = base64.b64encode(zlib.compress(json.dumps(embedded, ensure_ascii=False).encode())).decode()
    cells = []
    def add(kind, text):
        cell = {'cell_type': kind, 'metadata': {}, 'id': 'cell-' + str(len(cells)), 'source': text.splitlines(keepends=True)}
        if kind == 'code':
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)
    add('markdown', f'# IDP profil {profile_id} — adaptateur candidat\nCorpus admis séparé. Base exacte Qwen 4B. Aucun déploiement, aucune expertise attestée.\n')
    add('code', 'import os,sys,json,base64,zlib,subprocess\nfrom pathlib import Path\nos.environ["CUDA_VISIBLE_DEVICES"]="0"\nROOT=Path("/kaggle/working/profile-run")\nROOT.mkdir(exist_ok=False)\n'
        + f'bundle=json.loads(zlib.decompress(base64.b64decode({blob!r})))\n'
        + 'for name,content in bundle.items():\n    path=ROOT/name\n    path.parent.mkdir(parents=True,exist_ok=True)\n    path.write_bytes(base64.b64decode(content))\n'
        + '(ROOT/"requirements.txt").write_text(' + repr((HERE / 'requirements.txt').read_text(encoding='utf-8')) + ',encoding="utf-8")\n'
        + 'subprocess.run([sys.executable,"-m","pip","install","-r",str(ROOT/"requirements.txt")],check=True)\n')
    add('code', 'from datetime import datetime,timezone\nOUT=Path("/kaggle/working")/("idp-profile-' + profile_id.replace('.', '-')
        + '-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))\n'
        + 'command=[sys.executable,str(ROOT/"train_profile_qlora.py"),"--data",str(ROOT),"--out",str(OUT)]\n'
        + 'with (ROOT/"training.log").open("w",encoding="utf-8") as log:\n'
        + '    run=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)\n'
        + '    for line in run.stdout: log.write(line); log.flush(); print(line,end="",flush=True)\n'
        + '    code=run.wait()\n'
        + 'errors=[line for line in (ROOT/"training.log").read_text(encoding="utf-8").splitlines() if "Error:" in line]\n'
        + 'failure=errors[-3:] if code else []\n'
        + '(ROOT/"process_result.json").write_text(json.dumps({"returncode":code,"failure_details":failure,"expert_validated":False}))\n'
        + 'if code: raise RuntimeError("Profile training failed; training.log and partial artifacts preserved: " + " | ".join(failure))\n'
        + 'print((OUT/"comparison.json").read_text())\n')
    notebook = {'nbformat': 4, 'nbformat_minor': 5, 'cells': cells,
                'metadata': {'kernelspec': {'name': 'python3', 'display_name': 'Python 3', 'language': 'python'}}}
    (out / 'training.ipynb').write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding='utf-8')
    if benchmark == 'public_tool_source':
        # Parser is needed only for source replay in this standalone package.
        setup = ''.join(notebook['cells'][1]['source'])
        setup += 'subprocess.run([sys.executable,"-m","pip","install","python-hcl2==7.3.1"],check=True)\n'
        notebook['cells'][1]['source'] = setup.splitlines(keepends=True)
        compile(setup, '<public source setup>', 'exec')
        (out / 'training.ipynb').write_text(json.dumps(notebook, ensure_ascii=False, indent=1), encoding='utf-8')
    slug = 'idp-profile-' + profile_id.replace('.', '-') + '-qlora-v1'
    (out / 'kernel-metadata.json').write_text(json.dumps({'id': owner + '/' + slug,
        'title': 'IDP Profile ' + profile_id + ' QLoRA', 'code_file': 'training.ipynb',
        'language': 'python', 'kernel_type': 'notebook', 'is_private': True,
        'enable_gpu': True, 'enable_internet': True, 'dataset_sources': [],
        'competition_sources': [], 'kernel_sources': []}, indent=2), encoding='utf-8')
    (out / 'PREPARATION.json').write_text(json.dumps({**cfg, 'rows': {s: len(v) for s, v in parts.items()},
        'training_executed': False, 'notebook_sha256': sha(out / 'training.ipynb')}, indent=2), encoding='utf-8')
    return {'prepared': str(out), 'profile_id': profile_id, 'training_executed': False}


def submit(directory):
    """Explicit CLI action; never invoked by planning or packaging."""
    directory = Path(directory)
    preparation = json.loads((directory / 'PREPARATION.json').read_text(encoding='utf-8'))
    metadata = json.loads((directory / 'kernel-metadata.json').read_text(encoding='utf-8'))
    if preparation.get('status') != 'prepared_not_submitted':
        raise ValueError('No admitted prepared corpus')
    profile_id = preparation.get('profile_id')
    if profile_id not in SPECS:
        raise ValueError('Unknown profile in prepared package')
    if profile_id not in SELECTED:
        replacement = preparation.get('replacement_for')
        if replacement not in SELECTED or not preparation.get('replacement_reason') or replacement[0] != profile_id[0]:
            raise ValueError('Backup submission lacks a documented same-BO replacement')
    if preparation['notebook_sha256'] != sha(directory / 'training.ipynb'):
        raise ValueError('Notebook changed after preparation')
    if (directory / 'training.ipynb').stat().st_size >= 1_000_000:
        raise ValueError('Kaggle source limit: attach the frozen bundle as a private dataset before submission')
    if metadata.get('is_private') is not True or metadata.get('code_file') != 'training.ipynb':
        raise ValueError('Private training notebook required')
    if (directory / 'SUBMISSION.json').exists():
        raise FileExistsError('Submission already recorded; inspect Kaggle before any retry')
    import subprocess
    command = ['kaggle', 'kernels', 'push', '-p', str(directory), '--accelerator', 'NvidiaTeslaT4']
    record = {'submitted_at': datetime.now(timezone.utc).isoformat(),
              'kernel_id': metadata['id'], 'command': command, 'status': 'submission_started_not_verified',
              'training_executed': 'unknown', 'expert_validated': False}
    # Record intent before network contact to prevent an accidental duplicate.
    (directory / 'SUBMISSION.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    run = subprocess.run(command, capture_output=True, text=True, timeout=180)
    record.update(returncode=run.returncode, stdout=run.stdout, stderr=run.stderr,
                  status='push_returned_success_execution_not_verified' if not run.returncode else 'push_failed_inspect_before_retry')
    (directory / 'SUBMISSION.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    if run.returncode:
        raise RuntimeError('Kaggle submission failed; inspect SUBMISSION.json')
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('plan'); p.add_argument('--out', required=True)
    p.add_argument('--include-backups', action='store_true', help='Historical all-catalog planning only')
    p = sub.add_parser('package')
    p.add_argument('--data', required=True); p.add_argument('--profile', required=True)
    p.add_argument('--out', required=True); p.add_argument('--owner', default='chamsdl')
    p.add_argument('--replacement-for'); p.add_argument('--replacement-reason')
    p.add_argument('--tool-distillation', action='store_true', help='Explicit public-source tool supervision, not human annotations')
    p.add_argument('--benchmark', choices=['gitbugs_duplicate_links', 'nab_observed_tool', 'public_tool_source'], default=False)
    p = sub.add_parser('submit'); p.add_argument('--package', required=True)
    args = parser.parse_args()
    if args.command == 'plan':
        result = plan(args.out, include_backups=args.include_backups)
    elif args.command == 'submit':
        result = submit(args.package)
    else:
        result = package(args.data, args.profile, args.out, args.owner,
                         args.replacement_for, args.replacement_reason, args.tool_distillation, args.benchmark)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
