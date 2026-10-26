"""Collect bounded, read-only GitHub Actions failure logs for human annotation."""
import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
HOLDOUT = ROOT / 'artifacts/gold-set-holdout'
PORTAL = ROOT / 'artifacts/agentic-orchestrator-production-review/isolated-copy/devops_portal'
sys.path[:0] = [str(PORTAL), str(ROOT)]
from ci_integration.client import GitHub, repository_name  # noqa: E402

DEFAULT_REPOS = ('encode/httpx', 'pallets/click', 'pytest-dev/pluggy', 'psf/requests')
MAX_RUNS, MAX_REPOS, MAX_LOG_BYTES = 30, 6, 128 * 1024


def _write_json(path, value):
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)


def _validate_holdout_repositories(directory, repositories, baseline_manifest=HERE / 'manifest.json'):
    """Prevent any baseline repository from entering the designated hold-out."""
    if Path(directory).resolve() != HOLDOUT.resolve():
        return
    baseline_manifest = Path(baseline_manifest)
    if not baseline_manifest.exists():
        raise ValueError('baseline_manifest_missing')
    baseline = json.loads(baseline_manifest.read_text(encoding='utf-8'))
    old = {row['repository'] for row in baseline['logs']}
    if old.intersection(repositories):
        raise ValueError('holdout_repository_seen_before')


def collect_candidates(directory=HERE, *, token, repositories=DEFAULT_REPOS, max_runs=MAX_RUNS,
                       client_factory=GitHub):
    if not token:
        return {'status': 'not_collected', 'reason': 'GH_T absent', 'logs_collected': 0, 'runs_checked': 0}
    if not 1 <= max_runs <= MAX_RUNS or not 1 <= len(repositories) <= MAX_REPOS:
        raise ValueError('collection_limits_invalid')
    repositories = tuple(repository_name(name) for name in repositories)
    if len(set(repositories)) != len(repositories):
        raise ValueError('duplicate_repository')
    directory = Path(directory)
    _validate_holdout_repositories(directory, repositories)
    candidates = directory / 'candidates'
    candidates.mkdir(parents=True, exist_ok=True)
    manifest_path = directory / 'manifest.json'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.exists() else {'schema_version': 1, 'logs': []}
    if manifest.get('schema_version') != 1 or not isinstance(manifest.get('logs'), list):
        raise ValueError('invalid_manifest')
    if not manifest_path.exists():
        _write_json(manifest_path, manifest)
    known = {row['file']: row for row in manifest['logs']}
    if len(known) != len(manifest['logs']):
        raise ValueError('duplicate_manifest_log')
    collected = checked = 0
    used_runs = []
    errors = []
    for repo in repositories:
        if checked >= max_runs:
            break
        try:
            listing = client_factory(repo, token=token)
            runs = []
            for page in (1, 2):
                batch = listing.get(f'/actions/runs?per_page=30&page={page}').get('workflow_runs', [])
                if not isinstance(batch, list):
                    raise ValueError('invalid_run_listing')
                runs.extend(batch)
                if len(batch) < 30:
                    break
        except Exception as exc:
            errors.append({'repository': repo, 'code': type(exc).__name__})
            continue
        for run in runs:
            if checked >= max_runs:
                break
            if run.get('status') != 'completed' or run.get('conclusion') != 'failure':
                continue
            run_id, attempt, sha = run.get('id'), run.get('run_attempt'), run.get('head_sha')
            if type(run_id) is not int or type(attempt) is not int or run_id < 1 or attempt < 1 or not isinstance(sha, str) or not re.fullmatch(r'[0-9a-f]{40}', sha):
                errors.append({'repository': repo, 'code': 'invalid_run_identity'})
                continue
            checked += 1
            used_runs.append({'repository': repo, 'run_id': run_id, 'attempt': attempt})
            try:
                api = client_factory(repo, token=token)  # Per-run budget: 32 calls / 90 seconds.
                exact = api.get(f'/actions/runs/{run_id}/attempts/{attempt}')
                if (exact.get('id'), exact.get('run_attempt'), exact.get('head_sha'), exact.get('conclusion')) != (run_id, attempt, sha, 'failure'):
                    raise ValueError('run_scope_mismatch')
                jobs = api.listing(f'/actions/runs/{run_id}/attempts/{attempt}/jobs', 'jobs', maximum=20)
                for job in jobs:
                    if job.get('conclusion') != 'failure':
                        continue
                    job_id = job.get('id')
                    if (type(job_id) is not int or job_id < 1 or job.get('run_id') != run_id or
                            job.get('run_attempt') != attempt or job.get('head_sha') != sha):
                        errors.append({'repository': repo, 'run_id': run_id, 'code': 'job_scope_mismatch'})
                        continue
                    filename = f"{repo.replace('/', '_')}__{run_id}__{job_id}.log"
                    path = candidates / filename
                    if filename in known:
                        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != known[filename]['sha256']:
                            errors.append({'repository': repo, 'run_id': run_id, 'code': 'existing_log_hash_mismatch'})
                        continue
                    if path.exists():
                        errors.append({'repository': repo, 'run_id': run_id, 'code': 'existing_log_unmanifested'})
                        continue  # Never recollect or overwrite an existing log.
                    try:
                        raw = api.get(f'/actions/jobs/{job_id}/logs', binary=True)
                        if not raw or len(raw) > MAX_LOG_BYTES or token.encode() in raw:
                            raise ValueError('log_refused')
                        digest = hashlib.sha256(raw).hexdigest()
                        path.write_bytes(raw)
                        record = {'file': filename, 'repository': repo, 'run_id': run_id, 'attempt': attempt,
                                  'job_id': job_id, 'head_sha': sha,
                                  'url': f'https://github.com/{repo}/actions/runs/{run_id}/job/{job_id}',
                                  'sha256': digest, 'bytes': len(raw),
                                  'completed_at': job.get('completed_at'),
                                  'collected_at': datetime.now(timezone.utc).isoformat()}
                        manifest['logs'].append(record)
                        known[filename] = record
                        _write_json(manifest_path, manifest)
                        collected += 1
                    except Exception as exc:
                        errors.append({'repository': repo, 'run_id': run_id, 'job_id': job_id,
                                       'code': type(exc).__name__})
            except Exception as exc:
                errors.append({'repository': repo, 'run_id': run_id, 'code': type(exc).__name__})
    return {'status': 'collected', 'logs_collected': collected, 'total_logs': len(manifest['logs']),
            'runs_checked': checked, 'runs': used_runs, 'errors': errors}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repository', action='append', help='owner/repo; repeat up to six times')
    parser.add_argument('--max-runs', type=int, default=MAX_RUNS)
    parser.add_argument('--directory', type=Path, default=HERE, help='output dataset directory')
    args = parser.parse_args(argv)
    token = os.environ.get('GH_T', '')
    if not token:
        print('Collecte non exécutée (GH_T absent).')
        return 0
    try:
        result = collect_candidates(directory=args.directory, token=token, repositories=args.repository or DEFAULT_REPOS,
                                    max_runs=args.max_runs)
    except Exception as exc:
        print('Collecte arrêtée : ' + type(exc).__name__)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
