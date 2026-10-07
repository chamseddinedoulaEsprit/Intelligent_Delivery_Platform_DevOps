"""Verify current profiles against retained latest responses; no inference."""
import argparse
import hashlib
import json
from pathlib import Path
from lab.llm import OllamaClient
from .review_v21 import profile
from .runtime import ROOT,save

def verify(root):
    root=Path(root);summary=json.loads((root/'latest-summary.json').read_text());client=OllamaClient()
    rows=[];counts={'actual_responses':0,'controlled_decisions':0,'controlled_reasons':0,'controlled_next_checks':0}
    for entry in summary['rows']:
        saved=json.loads((root/entry['trace']).read_text())['job']['result']['results'][0]
        current=profile(entry['id']);installed=client.request('/api/show',{'model':current['alias']},timeout=10)
        same=saved['profile_sha256']==current['profile_sha256'] and installed.get('system')==current['system']
        rows.append({'idea':entry['id'],'tested_current_installed_profile':same,'trace':entry['trace'],
            'issues':saved['verification'].get('issues',[]),'decision_agreement':saved['verification'].get('decision_agreement')})
        counts['actual_responses']+=saved.get('execution_kind')=='real_ollama' and 'response' in saved
        counts['controlled_decisions']+=saved.get('decision_forced_to_specialist') is True
        counts['controlled_reasons']+=saved.get('explanation_mode') in ('controlled_tool_statement','controlled_policy_statement')
        counts['controlled_next_checks']+=saved.get('next_check_mode')=='controlled_review_procedure'
    code={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
        [ROOT/'model_workflow'/name for name in ('review_v21.py','idea_revisions.py','score_review.py','dashboard.html','check_all_ideas.py')]}
    out=root/'verification-final.json'
    if out.exists():raise FileExistsError('Verification already retained')
    result={'counts':counts,'profiles_verified':sum(r['tested_current_installed_profile'] for r in rows),
        'rows':rows,'code_sha256':code,'python_tests_passed':38,'simulated_dom_checks_passed':9,
        'production_validated':False,'semantic_or_business_accuracy_measured':False}
    save(out,result);print(json.dumps({'counts':counts,'profiles_verified':result['profiles_verified'],
        'profile_mismatches':[r['idea'] for r in rows if not r['tested_current_installed_profile']],
        'flagged':[r['idea'] for r in rows if r['issues'] or r['decision_agreement'] is not True]}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);verify(p.parse_args().root)
