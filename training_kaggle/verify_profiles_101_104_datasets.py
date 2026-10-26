"""Step 1: archive public upstream evidence; never construct training examples."""
import argparse
import csv
import hashlib
import io
import json
import re
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter

REPOS = ('TestingResearchIllinois/idoft', 'AlshammariA/FlakeFlagger',
         'UT-SE-Research/iDFlakies', 'logpai/loghub', 'lrtsuser/LRTS')

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out', required=True)
    ap.add_argument('--lock', help='Previous evidence.json: reuse pinned repository revisions')
    args = ap.parse_args()
    root = Path(__file__).resolve().parents[1]
    out = Path(args.out).resolve()
    if not out.is_relative_to(root):
        raise ValueError('Output must stay in repository')
    out.mkdir(parents=True, exist_ok=False)
    log = []
    def fetch(url, name):
        entry = {'url': url, 'file': name}
        try:
            request = urllib.request.Request(url, headers={'User-Agent': 'IDP-public-dataset-verification/1'})
            with urllib.request.urlopen(request, timeout=40) as response:
                data = response.read()
                entry.update(status=response.status, final_url=response.url,
                             bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            path = out/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            return data
        except Exception as ex:
            entry['error'] = str(ex)
            return None
        finally:
            log.append(entry)
    def getjson(url, name):
        data = fetch(url, name)
        return json.loads(data) if data else None
    lock = json.loads(Path(args.lock).read_text(encoding='utf-8')) if args.lock else None
    repos = {}
    def repo_evidence(repo):
        slug = repo.replace('/', '__')
        info = getjson('https://api.github.com/repos/'+repo, f'upstream/{slug}/repository.json')
        if not info: return repo, {'error': 'Repository metadata unavailable'}
        revision = lock['repositories'][repo]['sha'] if lock else info['default_branch']
        commit = getjson(f'https://api.github.com/repos/{repo}/commits/{revision}', f'upstream/{slug}/commit.json')
        if not commit: return repo, {'error': 'Commit unavailable'}
        sha = commit['sha']
        tree = getjson(f'https://api.github.com/repos/{repo}/git/trees/{sha}?recursive=1', f'upstream/{slug}/tree.json')
        paths = [x['path'] for x in (tree or {}).get('tree', []) if x['type']=='blob']
        readmes = [p for p in paths if '/' not in p and p.lower().startswith('readme')]
        licences = [p for p in paths if '/' not in p and re.match(r'(license|licence|copying)',p,re.I)]
        for p in readmes+licences:
            fetch(f'https://raw.githubusercontent.com/{repo}/{sha}/{p}', f'upstream/{slug}/{p}')
        return repo, {'sha':sha, 'commit_date':commit['commit']['committer']['date'],
                      'repository_license_api':info.get('license'), 'root_license_files':licences,
                      'paths':paths, 'tree_truncated':(tree or {}).get('truncated'), 'readmes':readmes}
    with ThreadPoolExecutor(max_workers=5) as pool:
        repos.update(pool.map(repo_evidence, REPOS))
    zenodo = {}
    for record in ('3632351','4450723'):
        d = getjson(f'https://zenodo.org/api/records/{record}', f'upstream/zenodo-{record}.json')
        if d:
            zenodo[record] = {'version':d['metadata'].get('version'), 'license':d['metadata'].get('license'),
                              'files':d.get('files'), 'links':d.get('links')}
    counts = {}
    datasets = [('TestingResearchIllinois/idoft',p) for p in ('pr-data.csv','gr-data.csv','py-data.csv')]
    datasets += [('AlshammariA/FlakeFlagger',p) for p in ('test-rerun-scripts/test_results.csv',
                                                           'test-rerun-scripts/Project_Info.csv')]
    for repo, path in datasets:
        if 'sha' not in repos[repo]: continue
        sha = repos[repo]['sha']
        data = fetch(f'https://raw.githubusercontent.com/{repo}/{sha}/{path}',
                     f'upstream/{repo.replace("/","__")}/{path}')
        if not data: continue
        reader = csv.DictReader(io.StringIO(data.decode('utf-8-sig')))
        rows = list(reader)
        summary = {'rows_counted':len(rows), 'columns':reader.fieldnames,
                   'null_by_column':{k:sum(not (r.get(k) or '').strip() for r in rows) for k in reader.fieldnames}}
        for col in reader.fieldnames:
            if any(t in col.lower() for t in ('category','project','status','flaky')):
                values = Counter((r.get(col) or '').strip() for r in rows)
                summary[col] = {'distinct':len(values), 'counts':dict(values)}
        if 'SHA Detected' in reader.fieldnames:
            summary['valid_40_hex_sha_counted'] = sum(bool(re.fullmatch('[0-9a-fA-F]{40}',r.get('SHA Detected',''))) for r in rows)
        counts[repo+'/'+path] = summary
    result = {'timestamp_utc':datetime.now(timezone.utc).isoformat(), 'repositories':repos,
              'zenodo':zenodo, 'counts':counts, 'fetches':log,
              'filtered_train_count':'not measured: no corpus construction or partition',
              'source_code_at_pinned_sha_full_audit':'not executed',
              'model_generations':0, 'installations':0, 'corpora_constructed':0}
    (out/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'out':str(out),'revisions':{k:v.get('sha') for k,v in repos.items()},
                      'counts':{k:v['rows_counted'] for k,v in counts.items()},
                      'zenodo_licenses':{k:v['license'] for k,v in zenodo.items()},
                      'errors':[x for x in log if 'error' in x]},ensure_ascii=False,indent=2))

if __name__ == '__main__':
    main()
