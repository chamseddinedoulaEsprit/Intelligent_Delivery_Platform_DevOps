"""Acquire bounded official snapshots and prepare an annotation inventory.

Raw files are immutable. This does not infer root causes from error keywords,
nor mark upstream project licenses or prose annotations as reviewed.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import requests

REPOS = {
    'Defects4J': 'rjust/defects4j',
    'IDoFT': 'TestingResearchIllinois/idoft',
    'LogHub': 'logpai/loghub',
    'GHALogs': 'D2KLab/gha-dataset',
    'BugSwarm': 'BugSwarm/bugswarm',
}


def get(url):
    response = requests.get(url, timeout=60, stream=True)
    response.raise_for_status()
    content = bytearray()
    for chunk in response.iter_content(65536):
        content.extend(chunk)
        if len(content) > 12_000_000:
            raise ValueError('Bounded acquisition exceeded 12 MB: ' + url)
    return bytes(content)


def acquire(out, bugs_per_project=8):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    inventory, queue, errors = [], [], []
    for name, repo in REPOS.items():
        folder = out / name
        folder.mkdir()
        try:
            info = json.loads(get('https://api.github.com/repos/' + repo))
            tree = json.loads(get('https://api.github.com/repos/' + repo + '/git/trees/' + info['default_branch'] + '?recursive=1'))
            if tree.get('truncated'):
                raise ValueError('Incomplete GitHub tree')
            revision = tree['sha']
            paths = {r['path'] for r in tree['tree'] if r['type'] == 'blob'}
            files = []

            def save(path):
                target = folder / path
                if target.exists():
                    return target.read_bytes()
                url = 'https://raw.githubusercontent.com/' + repo + '/' + revision + '/' + path
                data = get(url)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
                files.append({'path': path, 'url': url, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)})
                return data

            for path in sorted(paths):
                if '/' not in path and (path.lower().startswith(('readme', 'license', 'copying'))):
                    save(path)
            if name == 'Defects4J':
                for path in sorted(p for p in paths if p.endswith('/active-bugs.csv')):
                    records = list(csv.DictReader(io.StringIO(save(path).decode('utf-8'))))
                    project = path.split('/')[2]
                    required = {'bug.id', 'revision.id.buggy', 'revision.id.fixed', 'report.url'}
                    if not records or not required.issubset(records[0]):
                        raise ValueError('Unexpected Defects4J schema')
                    for row in records[:bugs_per_project]:
                        bug = row['bug.id']
                        prefix = 'framework/projects/' + project
                        patch = prefix + '/patches/' + bug + '.src.patch'
                        triggers = prefix + '/trigger_tests/' + bug
                        artifacts = []
                        for candidate in (patch, triggers):
                            if candidate in paths:
                                save(candidate)
                                artifacts.append(candidate)
                        queue.append({'sample_id': 'defects4j-' + project + '-' + bug,
                            'source_dataset': name, 'source_revision': revision,
                            'repository_id': project, 'family_id': project + ':' + bug,
                            'upstream_record': row, 'artifacts': artifacts,
                            'candidate_tasks': ['fault_localization', 'remediation_analysis'],
                            'review_status': 'pending', 'training_approved': False,
                            'blockers': ['Retrieve buggy source and failure trace',
                                'Review project code license', 'Annotate grounded response',
                                'Keep fixed patch out of diagnostic input']})
            elif name == 'IDoFT':
                for path in sorted(p for p in paths if p.endswith('.csv') and '/' not in p):
                    data = save(path).decode('utf-8-sig')
                    records = list(csv.DictReader(io.StringIO(data)))
                    inventory.append({'source': name, 'file': path, 'rows': len(records),
                                      'columns': list(records[0]) if records else []})
            elif name == 'LogHub':
                for path in sorted(p for p in paths if p.startswith(('HDFS/', 'BGL/')) and
                                   (p.endswith('_2k.log') or p.endswith('_2k.log_structured.csv') or p.endswith('README.md'))):
                    save(path)
            (folder / 'source.json').write_text(json.dumps({'repository': repo,
                'revision': revision, 'files': files, 'training_approved': False,
                'license_scope': 'Repository notice does not automatically cover all upstream artifacts'}, indent=2), encoding='utf-8')
            inventory.append({'source': name, 'revision': revision, 'downloaded_files': len(files),
                              'downloaded_bytes': sum(f['bytes'] for f in files)})
        except Exception as exc:
            errors.append({'source': name, 'error': str(exc)})
    (out / 'annotation_queue.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in queue), encoding='utf-8')
    report = {'sources': inventory, 'pending_annotations': len(queue), 'errors': errors,
              'training_executed': False, 'expert_validated': False}
    (out / 'inventory.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    parser.add_argument('--bugs-per-project', type=int, default=8)
    args = parser.parse_args()
    if not 1 <= args.bugs_per_project <= 100:
        parser.error('bugs-per-project must be between 1 and 100')
    print(json.dumps(acquire(args.out, args.bugs_per_project), indent=2))
