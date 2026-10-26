"""Read-only upstream checks, archived locally; no corpus or partition creation."""
import argparse
import collections
import csv
import hashlib
import io
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--evidence',required=True)
    ap.add_argument('--out',required=True)
    ap.add_argument('--lock')
    ap.add_argument('--cache', help='Reuse archived public responses from an earlier audit attempt')
    args=ap.parse_args()
    root=Path(__file__).resolve().parents[1]
    out=Path(args.out).resolve()
    if not out.is_relative_to(root): raise ValueError('Repository outputs only')
    out.mkdir(parents=True,exist_ok=False)
    evidence=json.loads(Path(args.evidence).read_text(encoding='utf-8'))
    lock=json.loads(Path(args.lock).read_text(encoding='utf-8')) if args.lock else None
    events=[]
    def fetch(url,name):
        event={'url':url,'file':name}
        try:
            cached=Path(args.cache)/name if args.cache else None
            if cached and cached.is_file():
                data=cached.read_bytes()
                event.update(cache_source=str(cached),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
            else:
                with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'IDP-dataset-audit/1'}),timeout=50) as r:
                    data=r.read()
                    event.update(status=r.status,final_url=r.url,bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
            p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
            return data
        except Exception as ex:
            event['error']=str(ex)
            return None
        finally: events.append(event)
    def getjson(url,name):
        d=fetch(url,name)
        return json.loads(d) if d else None
    repos={}
    for repo in ('Amal-AK/FLAKYCAT','zhengly1/workflow_failure','D2KLab/gha-dataset','RabeyaMuna/CI-REPAIR-BENCH'):
        slug=repo.replace('/','__')
        info=getjson(f'https://api.github.com/repos/{repo}',slug+'/repository.json')
        if not info: continue
        ref=lock['repositories'][repo]['sha'] if lock else info['default_branch']
        commit=getjson(f'https://api.github.com/repos/{repo}/commits/{ref}',slug+'/commit.json')
        if not commit: continue
        sha=commit['sha']
        tree=getjson(f'https://api.github.com/repos/{repo}/git/trees/{sha}?recursive=1',slug+'/tree.json')
        paths=[x['path'] for x in (tree or {}).get('tree',[]) if x['type']=='blob']
        repos[repo]={'sha':sha,'license_api':info.get('license'),'paths':paths,'tree_truncated':(tree or {}).get('truncated')}
        for p in paths:
            if '/' not in p and (p.lower().startswith(('readme','license','licence')) or p=='CATEGORIES.md' or 'replication-label' in p.lower()):
                fetch(f'https://raw.githubusercontent.com/{repo}/{sha}/{p}',slug+'/'+p)
    hf=getjson('https://huggingface.co/api/datasets/ci-benchmark-user/ci-repair-bench','ci-repair-hf-api.json')
    if hf:
        revision=lock['ci_repair_hf']['sha'] if lock else hf['sha']
        fetch(f'https://huggingface.co/datasets/ci-benchmark-user/ci-repair-bench/raw/{revision}/README.md','ci-repair-hf-README.md')
        hf={'sha':revision,'cardData':hf.get('cardData'),'siblings':hf.get('siblings')}
    gha=getjson('https://zenodo.org/api/records/10154920','ghalogs-zenodo.json')
    archive_url='https://zenodo.org/records/3632351/files/LogChunks.zip?download=1'
    data=fetch(archive_url,'LogChunks.zip')
    logchunks={}
    if data:
        z=zipfile.ZipFile(io.BytesIO(data)); names=z.namelist()
        (out/'logchunks-archive-inventory.json').write_text(json.dumps(names,indent=2),encoding='utf-8')
        names=[n for n in names if not n.startswith('__MACOSX/') and not any(p.startswith('._') for p in n.split('/'))]
        logchunks={'archive_sha256':hashlib.sha256(data).hexdigest(),'md5':hashlib.md5(data).hexdigest(),
                   'file_count':sum(not n.endswith('/') for n in names),
                   'log_directory_file_paths':[n for n in names if '/logs/' in n and not n.endswith('/')],
                   'log_paths':[n for n in names if '/logs/' in n and n.endswith('.log')],
                   'annotation_xml_paths':[n for n in names if 'build-failure-reason' in n and n.endswith('.xml')],
                   'documentation_paths':[n for n in names if n.lower().endswith(('readme.md','readme.txt','license','license.txt','license.md'))]}
        for i,n in enumerate(logchunks['documentation_paths']):
            (out/f'logchunks-doc-{i}.txt').write_bytes(z.read(n))
        xml_summary=[]
        for n in logchunks['annotation_xml_paths']:
            x=ET.fromstring(z.read(n))
            xml_summary.append({'path':n,'root_tag':x.tag,'root_attributes':x.attrib,
                                'element_counts':dict(collections.Counter(e.tag for e in x.iter())),
                                'sample':ET.tostring(x,encoding='unicode')[:4500]})
        (out/'logchunks-xml-summary.json').write_text(json.dumps(xml_summary,ensure_ascii=False,indent=2),encoding='utf-8')
    flake={}
    for name in ('Project_Info.csv','test_results.csv'):
        d=fetch(f'https://zenodo.org/records/4450723/files/{name}?download=1',name)
        if d:
            reader=csv.DictReader(io.StringIO(d.decode('utf-8-sig'))); rows=list(reader)
            flake[name]={'rows_counted':len(rows),'columns':reader.fieldnames,'first_rows':rows[:2]}
    # Inspect availability only, using the first row in each source table. This is
    # a diagnostic sample, never a filtering or admission decision.
    samples=[]
    inputdir=Path(args.evidence).parent
    for name in ('pr-data.csv','gr-data.csv','py-data.csv'):
        p=inputdir/'upstream/TestingResearchIllinois__idoft'/name
        if not p.exists(): continue
        rows=list(csv.DictReader(io.StringIO(p.read_text(encoding='utf-8-sig'))))
        row=rows[0];repo=row['Project URL'].removeprefix('https://github.com/').rstrip('/');sha=row['SHA Detected']
        tree=getjson(f'https://api.github.com/repos/{repo}/git/trees/{sha}?recursive=1',f'source-samples/{name}-tree.json')
        files=[x['path'] for x in (tree or {}).get('tree',[]) if x['type']=='blob']
        if name=='py-data.csv':
            test=row['Pytest Test Name (PathToFile::TestClass::TestMethod or PathToFile::TestMethod)']
            expected=test.split('::')[0];matches=[p for p in files if p==expected]
        else:
            test=row['Fully-Qualified Test Name (packageName.ClassName.methodName)']
            suffix='/'.join(test.split('.')[:-1])+'.java'
            matches=[p for p in files if p.endswith(suffix)]
        found=[]
        for i,p in enumerate(matches[:3]):
            d=fetch(f'https://raw.githubusercontent.com/{repo}/{sha}/{p}',f'source-samples/{name}-{i}-source.txt')
            found.append({'path':p,'available':d is not None})
        samples.append({'csv':name,'selection':'first CSV row; diagnostic only','repo':repo,'sha':sha,
                        'test':test,'tree_available':tree is not None,'tree_truncated':(tree or {}).get('truncated'),
                        'matching_paths':matches,'fetched':found})
    result={'timestamp_utc':datetime.now(timezone.utc).isoformat(),'repositories':repos,'ci_repair_hf':hf,
            'ghalogs_zenodo_metadata':None if not gha else {'id':gha['id'],'metadata':gha['metadata'],'files':gha['files']},
            'logchunks':logchunks,'flakeflagger_zenodo':flake,'source_availability_samples':samples,'fetches':events,
            'filtered_train':'not measured','corpora_constructed':0,'generations':0,'installations':0}
    (out/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'out':str(out),'pins':{k:v['sha'] for k,v in repos.items()},
                      'logchunks_logs_counted':len(logchunks.get('log_paths',[])),
                      'logchunks_xml_counted':len(logchunks.get('annotation_xml_paths',[])),
                      'flakeflagger':flake,'samples':samples,'errors':[e for e in events if 'error' in e]},ensure_ascii=False,indent=2))

if __name__=='__main__': main()
