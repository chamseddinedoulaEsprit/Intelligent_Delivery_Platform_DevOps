"""Technical review packets and HTML; no inferred human approval."""
import argparse
import hashlib
import html
import json
import re
from pathlib import Path
from training_kaggle.review_annotation_evidence import errors
from training_kaggle.evaluate_frozen_localization import validate


def audit(queue, official, reproductions, out):
    rows=[json.loads(x) for x in Path(queue).read_text(encoding='utf-8').splitlines() if x.strip()]
    refs={r['sample_id']:r for r in map(json.loads,Path(official).read_text(encoding='utf-8').splitlines())}
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    checks=[];panels=[]
    for row in rows:
        request=row['input'];bug=request['incident_id'];original=refs[row['sample_id']]
        work=Path(reproductions)/'artifacts'/bug/'worktree'
        traces=[e for e in request['evidence'] if e['source']=='local_reproduction']
        trace=traces[0]['content'] if traces else ''
        old=original['input']['evidence'][0]['content']
        candidates=request['tool_outputs']['candidates']
        ids=[e['id'] for e in request['evidence']]
        source_checks=[]
        for c in candidates:
            p=work/c['file']
            source_checks.append({'file':c['file'],'sha256_matches':p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==c['source_sha256'],
                'excerpt_found':p.is_file() and c['code_excerpt'] in p.read_text(errors='replace')})
        licenses=[p for p in work.iterdir() if p.is_file() and p.name.lower().startswith(('license','licence','notice','copying'))]
        # Project resource notices, excluding build outputs and vendored libs.
        resources=work/'src/main/resources/META-INF'
        if resources.exists():
            licenses.extend(p for p in resources.iterdir() if p.is_file() and p.name.lower().startswith(('license','licence','notice','copying')))
        if (work/'gson/LICENSE').is_file():
            licenses.append(work/'gson/LICENSE')
        license_records=[]
        for p in licenses:
            target=out/'notices'/bug/p.relative_to(work);target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(p.read_bytes())
            license_records.append({'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
        secret_pattern=r'(?:hf_[A-Za-z0-9]{20,}|KGAT_[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----)'
        findings={'trigger_tests_match':set(re.findall(r'^--- (.+)$',trace,re.M))==set(original['input']['context']['failing_tests']),
            'exception_types_match':[x.split(':',1)[0] for x in errors(trace)]==[x.split(':',1)[0] for x in errors(old)],
            'error_messages_exact_match':errors(trace)==errors(old),
            'source_hashes_match':all(c['sha256_matches'] for c in source_checks),
            'source_excerpts_match':all(c['excerpt_found'] for c in source_checks),
            'trace_hash_matches':bool(traces) and hashlib.sha256((Path(reproductions)/'artifacts'/bug/'stack_trace.txt').read_bytes()).hexdigest()==traces[0]['sha256'],
            'evidence_ids_unique':len(ids)==len(set(ids)),
            'schema_valid':not validate(json.dumps(row['proposed_response']),request)[1],
            'project_notices_found':bool(licenses),
            'targeted_secret_screen_passed':not bool(re.search(secret_pattern,json.dumps(request)))}
        record={'sample_id':row['sample_id'],'incident_id':bug,'checks':findings,'source_checks':source_checks,
            'licenses':license_records,'semantic_review':'pending','training_approved':False,
            'limitations':['Technical matches do not prove causality','License identification is not final admission',
                'Empty candidate sets make source checks vacuously true','Secret screening is targeted, not exhaustive']}
        checks.append(record)
        esc=lambda value:html.escape(json.dumps(value,ensure_ascii=False,indent=2))
        panels.append('<details><summary>'+html.escape(bug)+'</summary><h3>Contrôles techniques</h3><pre>'+esc(findings)+
            '</pre><h3>Proposition à examiner</h3><pre>'+esc(row['proposed_response'])+
            '</pre><h3>Preuves et candidats</h3><pre>'+esc(request)+
            '</pre><h3>Référence séparée — hors entrée modèle</h3><pre>'+esc(row['reference'])+
            '</pre><p>Vérifier : signature, fichiers admissibles, citations, explication, couverture, abstention, licence et confidentialité. Aucune approbation automatique.</p></details>')
    (out/'technical_audit.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in checks),encoding='utf-8')
    (out/'review.html').write_text('<!doctype html><meta charset="utf-8"><title>Revue localisation train</title><style>body{font:16px system-ui;margin:2rem}pre{white-space:pre-wrap;background:#f3f4f6;padding:1rem}details{margin:1rem 0}</style><h1>Revue des dossiers train</h1><p>Revue humaine pending. Les propositions et références ne prouvent pas la causalité.</p>'+''.join(panels),encoding='utf-8')
    summary={'rows':len(checks),'checks_passed':{k:sum(r['checks'][k] for r in checks) for k in checks[0]['checks']},
        'human_approved_rows':0,'training_executed':False,'queue_sha256':hashlib.sha256(Path(queue).read_bytes()).hexdigest()}
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    return summary


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('queue','official','reproductions','out'):p.add_argument('--'+key,required=True)
    a=p.parse_args();print(json.dumps(audit(a.queue,a.official,a.reproductions,a.out),indent=2))
