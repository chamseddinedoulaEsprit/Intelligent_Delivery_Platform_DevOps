"""OSV is the authority for version matching; no LLM or home-made range engine."""
from collections import deque
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import time
import requests
from .common import result, save, sha


class OSVClient:
    def __init__(self, cache='artifacts/seven-prototypes-20261013/osv-cache', timeout=15):
        self.cache = Path(cache); self.timeout = timeout
        self.deadline = time.monotonic() + 60

    def query(self, ecosystem, name, version):
        payload = {'package': {'ecosystem': ecosystem, 'name': name}, 'version': version}
        key = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
        path = self.cache / (key + '.json')
        if path.exists():
            row = json.loads(path.read_text(encoding='utf-8'))
            if hashlib.sha256(json.dumps(row['response'], sort_keys=True).encode()).hexdigest() != row['sha256']:
                raise ValueError('osv_cache_integrity_failed')
            if time.time() - row['fetched_at_epoch'] <= 86400:
                return row['response']
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError('osv_scan_deadline_reached')
        response = requests.post('https://api.osv.dev/v1/query', json=payload, timeout=(3, min(self.timeout, remaining)))
        response.raise_for_status(); data = response.json()
        row = {'query': payload, 'response': data, 'fetched_at_epoch': time.time(),
               'sha256': hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()}
        self.cache.mkdir(parents=True, exist_ok=True)
        # Each fresh snapshot is kept; expired files are never overwritten.
        destination = path if not path.exists() else self.cache / (key + '-' + str(time.time_ns()) + '.json')
        save(destination, row)
        return data


def parse_manifest(kind, text):
    """Return locked packages + declared graph. No guessed transitive resolution."""
    if kind == 'requirements.txt':
        packages = []; missing = []
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            match = re.fullmatch(r'([A-Za-z0-9_.-]+)==([^\s;]+)(?:\s*#.*)?', line)
            if not match:
                missing.append('unresolved_requirement:' + line[:100]); continue
            name, version = match.groups(); identifier = 'PyPI:' + name + '@' + version
            packages.append({'id': identifier, 'ecosystem': 'PyPI', 'name': name, 'version': version})
        return {'packages': packages, 'roots': [p['id'] for p in packages], 'dependencies': [],
                'transitives_complete': False, 'missing': missing + ['requirements_without_lock_has_no_transitive_graph']}
    if kind == 'package-lock.json':
        raw = json.loads(text)
        if raw.get('lockfileVersion') not in (2, 3) or 'packages' not in raw:
            raise ValueError('npm_lockfile_v2_v3_required')
        entries = raw['packages']; packages = []; by_path = {}; missing = []
        for path, body in sorted(entries.items()):
            if not path:
                continue
            if body.get('link'):
                missing.append('workspace_link_requires_resolution:' + path); continue
            if not body.get('version'):
                missing.append('unversioned_package:' + path); continue
            name = body.get('name') or path.rsplit('node_modules/', 1)[-1]
            identifier = 'npm:' + path + '@' + body['version']; by_path[path] = identifier
            packages.append({'id': identifier, 'ecosystem': 'npm', 'name': name, 'version': body['version']})
        edges, roots = [], []
        for path, body in entries.items():
            dependencies = {**body.get('dependencies', {}), **body.get('optionalDependencies', {})}
            if path == '':
                dependencies.update(body.get('devDependencies', {}))
            for name in dependencies:
                ancestors = path.split('/node_modules/')[0].split('/') if path else []
                options = [path + '/node_modules/' + name] if path else []
                parent = path
                while '/node_modules/' in parent:
                    parent = parent.rsplit('/node_modules/', 1)[0]
                    options.append(parent + '/node_modules/' + name)
                options.append('node_modules/' + name)
                resolved = next((by_path[p] for p in options if p in by_path), None)
                if resolved is None:
                    missing.append('unresolved_dependency:' + name); continue
                if not path:
                    roots.append(resolved)
                elif path in by_path:
                    edges.append([by_path[path], resolved])
        return {'packages': packages, 'roots': sorted(set(roots)), 'dependencies': edges,
                'transitives_complete': not missing, 'missing': missing}
    if kind == 'pom.xml':
        raise ValueError('pom_requires_resolved_maven_dependency_tree_no_version_guessing')
    raise ValueError('unsupported_manifest')


def dependency_paths(packages, roots, edges):
    ids = {p['id'] for p in packages}; children = {key: [] for key in ids}
    if len(ids) != len(packages) or not set(roots) <= ids:
        raise ValueError('duplicate_or_unknown_package_id')
    for a, b in edges:
        if a not in ids or b not in ids:
            raise ValueError('unknown_dependency_node')
        children[a].append(b)
    paths = {root: [root] for root in sorted(roots)}; queue = deque(sorted(roots))
    while queue:
        node = queue.popleft()
        for child in sorted(children[node]):
            if child not in paths:
                paths[child] = paths[node] + [child]; queue.append(child)
    return paths


def scan(inputs, client=None):
    if 'manifest_type' in inputs:
        graph = parse_manifest(inputs['manifest_type'], inputs.get('manifest_text', ''))
    else:
        graph = inputs
    packages = graph.get('packages')
    if not isinstance(packages, list) or not packages or len(packages) > 200:
        return result('3.03', status='needs_data', missing=['1_to_200_exact_version_packages'])
    if any(not all(p.get(k) for k in ('id', 'ecosystem', 'name', 'version')) for p in packages):
        return result('3.03', status='needs_data', missing=['exact_ecosystem_name_version_for_every_package'])
    paths = dependency_paths(packages, graph.get('roots', []), graph.get('dependencies', []))
    client = client or OSVClient(); findings = []; failures = []
    for package in packages:
        try:
            data = client.query(package['ecosystem'], package['name'], package['version'])
        except Exception as exc:
            failures.append({'package_id': package['id'], 'error_type': type(exc).__name__}); continue
        for advisory in data.get('vulns', []):
            if advisory.get('withdrawn'):
                continue
            affected = [a for a in advisory.get('affected', []) if a.get('package', {}).get('ecosystem') == package['ecosystem']
                        and a.get('package', {}).get('name') == package['name']]
            fixed = sorted({e['fixed'] for a in affected for r in a.get('ranges', []) for e in r.get('events', []) if 'fixed' in e})
            severity = advisory.get('database_specific', {}).get('severity', 'UNKNOWN')
            path = paths.get(package['id'])
            findings.append({'package_id': package['id'], 'package': package['name'], 'version': package['version'],
                             'vulnerability': advisory['id'], 'aliases': advisory.get('aliases', []),
                             'severity': severity, 'severity_vectors': advisory.get('severity', []),
                             'dependency_type': 'DIRECT' if package['id'] in graph.get('roots', []) else 'TRANSITIVE' if path else 'UNREACHABLE_OR_UNKNOWN',
                             'dependency_path': path, 'fixed_versions_declared': fixed,
                             'fixed_version': None, 'exploit_available': None, 'exposure': None,
                             'risk_score': None, 'evidence_id': advisory['id'],
                             'limitation': 'Fixed events are ecosystem ranges, not a tested upgrade recommendation.'})
    facts = {'findings': findings, 'packages_queried': len(packages) - len(failures), 'query_failures': failures,
             'transitives_complete': graph.get('transitives_complete') is True, 'missing': graph.get('missing', []),
             'unreachable_package_ids': sorted({p['id'] for p in packages} - set(paths)),
             'database_as_of': datetime.now(timezone.utc).isoformat(),
             'evidence_ids': sorted({f['evidence_id'] for f in findings})}
    incomplete = failures or not facts['transitives_complete'] or facts['unreachable_package_ids']
    return result('3.03', facts, status='needs_data' if incomplete else 'ok',
                  analysis={'summary': 'OSV version queries; partial results remain visible.',
                            'no_known_match_is_not_security_guarantee': True})
