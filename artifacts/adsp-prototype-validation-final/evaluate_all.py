"""Full evaluation: 16 ideas x all scenarios, deterministic engines + BO model explanations.
Writes only to the isolated demo database and to evidence/full-evaluation.{json,md}.
Usage: python -B evaluate_all.py [--no-llm]"""
import os,sys,json,uuid,statistics
from datetime import datetime,timezone
from launch import ROOT,OUT,PORTAL
sys.path[:0]=[str(PORTAL),str(ROOT)]
os.environ['DJANGO_SETTINGS_MODULE']='portal.demo_settings'
import django
django.setup()
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from prototype_lab.catalog import IDEAS,profiles
from prototype_lab.adapters import choices
from prototype_lab.services import run_fixture
from prototype_lab.llm_probe import generate_explanation

def main():
    use_llm='--no-llm' not in sys.argv
    user=get_user_model().objects.get(username='isolated-ci-owner')
    user.user_permissions.add(Permission.objects.get(codename='run_fixture'))
    user=get_user_model().objects.get(pk=user.pk)  # reload permission cache
    rows=[]
    for idea,meta in IDEAS.items():
        for key,label,_,purpose in choices(idea):
            run=run_fixture(user,idea,key,uuid.uuid5(uuid.NAMESPACE_URL,'adsp-full-eval-v1:'+idea+':'+key))
            llm=next((s for s in run.trace if s.get('stage')=='LLM EXPLANATION'),None)
            if use_llm and run.state in ('COMPLETED','PARTIAL','WAITING_DATA') and not (llm and llm['status']=='SUCCEEDED'):
                llm=generate_explanation(idea,label,run.state,run.result)
                run.trace=[s for s in run.trace if s.get('stage')!='LLM EXPLANATION']+[llm];run.save()
            r=run.result or {}
            rows.append({'idea':idea,'title':meta['title'],'role':meta['role'],'engine':meta['engine'],'scenario':key,
                'label':label,'purpose':purpose,'state':run.state,'decision':r.get('decision') or r.get('status'),
                'engine_ms':run.duration_ms,'run_id':str(run.pk),'result_sha256':run.result_sha256,
                'model':(llm or {}).get('model'),'llm_status':(llm or {}).get('status','NOT_RUN'),
                'llm_latency_s':(llm or {}).get('latency_s'),'explanation':(llm or {}).get('detail','')})
            print(idea,key,run.state,rows[-1]['decision'],rows[-1]['llm_status'],rows[-1]['llm_latency_s'],flush=True)
    summary={'generated_at':datetime.now(timezone.utc).isoformat(),'scenarios':len(rows),
        'states':{s:sum(r['state']==s for r in rows) for s in sorted({r['state'] for r in rows})},'profiles':{}}
    for role,p in profiles().items():
        mine=[r for r in rows if r['role']==role];ok=[r for r in mine if r['llm_status']=='SUCCEEDED']
        lat=[r['llm_latency_s'] for r in ok]
        summary['profiles'][role]={'model':p['model'],'scenarios':len(mine),'explanations_accepted':len(ok),
            'explanations_refused':sum(r['llm_status']=='BLOCKED' for r in mine),
            'median_latency_s':round(statistics.median(lat),1) if lat else None}
    summary['scope']=('Synthetic DEMO_FIXTURE scenarios. States measure execution and evidence handling, '
        'not predictive accuracy. Explanations passed automatic checks (schema, no invented number, no command); '
        'their semantic correctness must be judged by a human reviewer.')
    (OUT/'evidence/full-evaluation.json').write_text(json.dumps({'summary':summary,'rows':rows},indent=2,ensure_ascii=False),encoding='utf-8')
    md=['# Évaluation complète — 16 idées, tous les scénarios','',f"Générée le {summary['generated_at']} · {len(rows)} scénarios",'',
        '## Synthèse','','| État | Nombre |','|---|---|',*[f'| {k} | {v} |' for k,v in summary['states'].items()],'',
        '| Profil | Modèle | Explications acceptées | Refusées | Latence médiane (s) |','|---|---|---|---|---|',
        *[f"| {k} | `{v['model']}` | {v['explanations_accepted']}/{v['scenarios']} | {v['explanations_refused']} | {v['median_latency_s']} |" for k,v in summary['profiles'].items()],
        '',f"> {summary['scope']}",'','## Détail','','| Idée | Scénario | État | Décision du moteur | LLM | Explication du modèle |','|---|---|---|---|---|---|']
    for r in rows:
        text=r['explanation'].replace('|','/').replace('\n',' ')
        md.append(f"| {r['idea']} {r['title']} | {r['label']} | {r['state']} | {r['decision']} | {r['llm_status']} | {text} |")
    (OUT/'evidence/full-evaluation.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    print(json.dumps(summary,indent=2,ensure_ascii=False))

if __name__=='__main__':main()
