"""GET-only GitHub collection with bounded waits and response cache."""
import base64
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from .algorithm import MissingData, duration_statistics, instance_names, parse_workflow


class RateLimited(MissingData):
    pass


class GitHubClient:
    def __init__(self, cache='artifacts/cache', timeout=20, deadline_s=120, cache_ttl=300):
        self.cache = Path(cache)
        self.timeout = timeout
        self.deadline = time.monotonic() + deadline_s
        self.cache_ttl = cache_ttl

    def remaining(self):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise MissingData('GitHub collection timeout; cached responses retained')
        return remaining

    def get(self, path):
        if not path.startswith('/repos/') or '://' in path or '..' in path:
            raise ValueError('Only repository GET paths are supported')
        key = hashlib.sha256(path.encode()).hexdigest()
        cached = self.cache / (key + '.json')
        if cached.exists():
            record = json.loads(cached.read_text(encoding='utf-8'))
            canonical = json.dumps(record['response'], sort_keys=True, separators=(',', ':'))
            if hashlib.sha256(canonical.encode()).hexdigest() != record['sha256']:
                raise MissingData('GitHub cache checksum mismatch')
            if time.time() - record['saved_at'] <= self.cache_ttl:
                return record['response']
        headers = {'Accept': 'application/vnd.github+json', 'User-Agent': 'idp-read-only-analysis',
                   'X-GitHub-Api-Version': '2022-11-28'}
        token = os.environ.get('GITHUB_TOKEN', '')
        if token:
            headers['Authorization'] = 'Bearer ' + token
        for _ in range(3):
            try:
                with urlopen(Request('https://api.github.com' + path, headers=headers),
                             timeout=min(self.timeout, self.remaining())) as response:
                    value = json.loads(response.read().decode())
                self.cache.mkdir(parents=True, exist_ok=True)
                canonical = json.dumps(value, sort_keys=True, separators=(',', ':'))
                record = {'path': path, 'saved_at': time.time(), 'response': value,
                          'sha256': hashlib.sha256(canonical.encode()).hexdigest()}
                temporary = self.cache / (key + '-' + str(time.time_ns()) + '.tmp')
                temporary.write_text(json.dumps(record), encoding='utf-8')
                temporary.replace(cached)
                return value
            except HTTPError as exc:
                if exc.code not in (403, 429) or not (exc.headers.get('Retry-After') or exc.headers.get('X-RateLimit-Remaining') == '0'):
                    raise MissingData('GitHub API unavailable (HTTP ' + str(exc.code) + ')') from exc
                delay = float(exc.headers.get('Retry-After', '0')) or max(1, float(exc.headers.get('X-RateLimit-Reset', '0')) - time.time())
                if delay > min(30, self.remaining()):
                    raise RateLimited('GitHub rate limit; retry after ' + str(round(delay)) + ' seconds; cache retained') from exc
                time.sleep(delay)
            except (URLError, TimeoutError, OSError) as exc:
                raise MissingData('GitHub transport unavailable; cache retained') from exc
        raise RateLimited('GitHub rate limit persists; cache retained')

    def pages(self, path, key, limit=None):
        rows = []
        for page in range(1, 101):
            self.remaining()
            batch = self.get(path + ('&' if '?' in path else '?') + urlencode({'per_page': 100, 'page': page}))[key]
            rows.extend(batch)
            if limit and len(rows) >= limit:
                return rows[:limit]
            if len(batch) < 100:
                return rows
        raise MissingData('GitHub pagination budget exceeded')


def collect(repo, workflow, runs=10, client=None):
    if not re.fullmatch(r'[\w.-]+/[\w.-]+', repo) or '..' in repo:
        raise ValueError('repo must be owner/name')
    if not re.fullmatch(r'[\w.-]+\.ya?ml', workflow) or '..' in workflow:
        raise ValueError('workflow must be a YAML filename')
    if type(runs) is not int or not 1 <= runs <= 100:
        raise ValueError('runs must be an integer from 1 to 100')
    client = client or GitHubClient()
    prefix = '/repos/' + repo
    history = client.pages(prefix + '/actions/workflows/' + quote(workflow) + '/runs?status=success', 'workflow_runs', runs)
    history = [run for run in history if run.get('conclusion') == 'success' and run.get('head_repository', {}).get('full_name', repo) == repo]
    if not history:
        raise MissingData('No successful workflow runs')
    sha = history[0]['head_sha']
    content_path = prefix + '/contents/.github/workflows/' + quote(workflow)
    def source(commit):
        data = client.get(content_path + '?ref=' + quote(commit))
        if data.get('encoding') != 'base64':
            raise MissingData('Workflow source unavailable')
        return base64.b64decode(data['content']).decode()
    yaml_text = source(sha)
    jobs = parse_workflow(yaml_text)
    expected = {j: instance_names(j, body) for j, body in jobs.items()}
    if len({name for names in expected.values() for name in names}) < len([name for names in expected.values() for name in set(names)]):
        raise MissingData('Ambiguous duplicate job display names')
    samples = defaultdict(list)
    excluded = []
    sampled_runs = []
    for run in history:
        if source(run['head_sha']) != yaml_text:
            excluded.append({'run_id': run['id'], 'reason': 'workflow_revision_changed'})
            continue
        recorded = client.pages(prefix + '/actions/runs/' + str(run['id']) + '/jobs?filter=latest', 'jobs')
        by_name = defaultdict(list)
        for row in recorded:
            if row.get('conclusion') != 'success' or not row.get('started_at') or not row.get('completed_at'):
                continue
            delta = (datetime.fromisoformat(row['completed_at'].replace('Z', '+00:00')) -
                     datetime.fromisoformat(row['started_at'].replace('Z', '+00:00'))).total_seconds()
            if delta < 0:
                raise MissingData('Negative job duration')
            by_name[row['name']].append(delta)
        matched = {}
        for job_id, names in expected.items():
            counts = Counter(names)
            if any(len(by_name[name]) != count for name, count in counts.items()):
                continue
            matched[job_id] = max(duration for name in counts for duration in by_name[name])
        if len(matched) != len(jobs):
            excluded.append({'run_id': run['id'], 'reason': 'job_missing_skipped_or_ambiguous'})
            continue
        for job_id, duration in matched.items():
            samples[job_id].append(duration)
        sampled_runs.append({'run_id': run['id'], 'commit_sha': run['head_sha']})
    if any(not samples[j] for j in jobs):
        raise MissingData('No complete comparable duration sample for each job')
    return jobs, {j: duration_statistics(samples[j]) for j in jobs}, {
        'repo': repo, 'workflow_id': workflow, 'commit_sha': sha, 'sampled_runs': sampled_runs,
        'excluded_runs': excluded, 'matrix_policy': 'max instance duration per successful complete run; then median',
        'workflow_sha256': hashlib.sha256(yaml_text.encode()).hexdigest()}
