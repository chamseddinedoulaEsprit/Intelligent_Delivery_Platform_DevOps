"""Offline source inventory and eligibility checks; no training corpus output."""
import argparse
import collections
import csv
import hashlib
import io
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',required=True)
    ap.add_argument('--output-name',default='counts-verified.json')
    args=ap.parse_args()
    p=Path(args.root)
    out=p/args.output_name
    if out.exists(): raise FileExistsError(out)
    s=p/'supplement-v2'
    evidence=json.loads((s/'evidence.json').read_text(encoding='utf-8'))
    z=zipfile.ZipFile(s/'LogChunks.zip')
    paths=[n for n in z.namelist() if not n.startswith('__MACOSX/') and not any(x.startswith('._') for x in n.split('/'))]
    logs=[n for n in paths if '/logs/' in n and n.endswith('.log')]
    seen=collections.Counter(); reasons=collections.Counter(); normalized_reasons=collections.Counter(); records=[]
    for name in paths:
        if 'build-failure-reason/' not in name or not name.endswith('.xml'): continue
        for e in ET.fromstring(z.read(name)).findall('Example'):
            relative=e.findtext('Log',''); chunk=e.findtext('Chunk','')
            logpath='LogChunks/logs/'+relative
            if logpath not in paths:
                state='missing_log'; matches=0
            elif not chunk:
                state='empty_chunk'; matches=0
            else:
                text=z.read(logpath).decode('utf-8',errors='strict')
                matches=text.count(chunk)
                state='literal_match_unique' if matches==1 else ('literal_match_multiple' if matches>1 else 'no_literal_match')
            seen[e.findtext('Category','')]+=1; reasons[state]+=1
            normalized_matches=0
            if logpath in paths and chunk:
                norm=lambda t:t.replace('\r\n','\n').replace('\r','\n')
                normalized_matches=norm(z.read(logpath).decode('utf-8')).count(norm(chunk))
            normalized_state='unique' if normalized_matches==1 else ('multiple' if normalized_matches>1 else 'absent')
            normalized_reasons[normalized_state]+=1
            records.append({'log':relative,'category':e.findtext('Category',''),'chunk_chars':len(chunk),'literal_occurrences':matches,'state':state,
                            'newline_normalized_occurrences':normalized_matches})
    log_hashes=collections.Counter(hashlib.sha256(z.read(n)).hexdigest() for n in logs)
    loginfo={'logs_counted':len(logs),'projects_counted':len(set(n.split('/')[3] for n in logs)),
             'languages_counted':len(set(n.split('/')[2] for n in logs)),
             'annotations_counted':len(records),'annotation_categories_counted':dict(seen),
             'literal_match_check':dict(reasons),'exact_duplicate_log_groups':sum(c>1 for c in log_hashes.values()),
             'newline_normalized_match_check':dict(normalized_reasons),
             'normalization':'CRLF -> LF; CR -> LF, applied to log and XML chunk; no whitespace stripping or ANSI removal',
             'exact_duplicate_extra_logs':sum(c-1 for c in log_hashes.values()),
             'annotation_audit':records,
             'csv_headers':{}, 'small_metadata_files':[n for n in paths if n.lower().endswith(('.csv','.txt')) and '/logs/' not in n][:40]}
    for name in paths:
        if name.endswith('.csv') and '/logs/' not in name:
            reader=csv.reader(io.StringIO(z.read(name).decode('utf-8-sig')))
            loginfo['csv_headers'][name]=next(reader,None)
    flaky={}
    for name in ('test_results.csv','Project_Info.csv'):
        reader=csv.DictReader(io.StringIO((s/name).read_text(encoding='utf-8-sig'))); rows=list(reader)
        flaky[name]={'rows_counted':len(rows),'columns':reader.fieldnames}
        if name=='test_results.csv':
            flaky[name].update(projects_counted=len(set(r['Project'] for r in rows)),
                               label_counts=dict(collections.Counter(r['IsFlaky'] for r in rows)),
                               projects=sorted(set(r['Project'] for r in rows)))
        else:
            flaky[name].update(full_sha40=sum(bool(re.fullmatch('[0-9a-fA-F]{40}',r['SHA'])) for r in rows),
                               shortened_shas=[r for r in rows if not re.fullmatch('[0-9a-fA-F]{40}',r['SHA'])])
    catpaths=[n for n in evidence['repositories']['Amal-AK/FLAKYCAT']['paths'] if n.startswith('data/test_files_v0/') and n.endswith('.txt')]
    cat={'original_files_counted':len(catpaths),'filename_label_counts_raw':dict(collections.Counter(n.rsplit('@',1)[-1][:-4] for n in catpaths)),
         'filename_label_counts_casefold_trim_only':dict(collections.Counter(n.rsplit('@',1)[-1][:-4].strip().casefold() for n in catpaths)),
         'project_count':'not certified: filename prefixes are not canonical repository URLs',
         'filtered_train':'not measured'}
    workbook=zipfile.ZipFile(s/'zhengly1__workflow_failure/replication-labeling.xlsx')
    ns={'x':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
    strings=[''.join(e.itertext()) for e in ET.fromstring(workbook.read('xl/sharedStrings.xml')).findall('x:si',ns)]
    table=[]
    for r in ET.fromstring(workbook.read('xl/worksheets/sheet1.xml')).findall('x:sheetData/x:row',ns):
        values={}
        for c in r.findall('x:c',ns):
            v=c.findtext('x:v',default='',namespaces=ns)
            values[re.sub('[0-9]','',c.get('r'))]=strings[int(v)] if c.get('t')=='s' and v else v
        table.append(values)
    headers=table[0]
    rows=[{headers.get(k,k):v for k,v in r.items()} for r in table[1:] if r.get('A')]
    wf={'nonempty_job_id_rows_counted':len(rows),'projects_counted':len(set(r.get('project_name') for r in rows)),
        'category_counts':dict(collections.Counter(r.get('category') for r in rows)),
        'sub_category_counts':dict(collections.Counter(r.get('sub-category-tag') for r in rows)),
        'columns':[v for v in headers.values() if v]}
    result={'logchunks':loginfo,'flakeflagger_zenodo':flaky,'flakycat':cat,'workflow_failure':wf,
            'no_train_val_test_partitions_created':True,'no_llm_used':True}
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'logchunks':{k:v for k,v in loginfo.items() if k not in ('annotation_audit','small_metadata_files')},
                      'flakeflagger':flaky,'flakycat':cat},ensure_ascii=True,indent=2))

if __name__=='__main__': main()
