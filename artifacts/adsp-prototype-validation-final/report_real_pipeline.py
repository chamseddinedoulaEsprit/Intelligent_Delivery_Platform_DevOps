"""Read-only: write evidence/real-pipeline-httpx.md from the imported encode/httpx pipeline.
Usage: python -B report_real_pipeline.py [pipeline_id]"""
import os,sys,json
from collections import Counter
from launch import ROOT,OUT,PORTAL
sys.path[:0]=[str(PORTAL),str(ROOT)]
os.environ['DJANGO_SETTINGS_MODULE']='portal.demo_settings'
import django
django.setup()
from workflow.models import PipelineRun
from ci_integration.models import CIImport
from delivery.models import AnalysisRun,Artifact

PID=sys.argv[1] if len(sys.argv)>1 else '37d8091e-dd87-4ab8-a2d8-86cf9196c6f1'
run=PipelineRun.objects.get(pk=PID);imp=CIImport.objects.get(pipeline=run)
def text(v):return json.dumps(v,ensure_ascii=False) if not isinstance(v,str) else v
lines=['# Pipeline réel — '+imp.connection.remote_name,'',
 f"Run GitHub `{imp.remote_run_id}` · tentative {imp.remote_attempt} · commit `{run.commit.sha}` · statut **{run.status}**",
 f"Reçu d'import SHA-256 : `{imp.sha256}`",'','## Jobs observés','','| Job | Statut | Durée |','|---|---|---|']
for j in run.jobs.order_by('job_key'):
    lines.append(f"| {j.job_key} | {j.status} | {round((j.duration_ms or 0)/1000)} s |")
lines+=['','## Preuves enregistrées','','| Type | Origine | Producteur | SHA-256 |','|---|---|---|---|']
for a in Artifact.objects.filter(pipeline=run).order_by('kind'):
    lines.append(f"| {a.kind} | {a.origin} | {a.producer} | `{a.sha256[:16]}…` |")
lines+=['','## Analyses','','| Idée | État | Résultat |','|---|---|---|']
details=[]
for a in AnalysisRun.objects.filter(event__pipeline=run).order_by('analyzer'):
    r=a.result or {};summary=''
    if a.analyzer=='3.03' and r.get('facts',{}).get('findings'):
        f=r['facts']['findings'];summary=(f"{len(f)} avis OSV · paquets {dict(Counter(x['package'] for x in f))} · "
            f"gravités {dict(Counter(str(x.get('severity')) for x in f))} · graphe transitif absent (résultat partiel)")
    elif a.analyzer=='4.04' and r.get('results'):
        x=r['results'][0];data=x['specialist']['computed']['data']
        summary='Cohortes : '+text(data['cohorts'])
        details.append(('4.04 — explication du modèle '+str(x.get('profile','')),x.get('model_output') or x.get('response')))
    elif a.analyzer=='1.01' and a.status=='SUCCEEDED':
        c=r.get('facts',{}).get('candidates',[])
        summary=f"[{a.event.event_key}] {len(c)} passages candidats (TF-IDF), famille : {r.get('analysis',{}).get('family_hypothesis')}"
        details.append(('1.01 — passages candidats proposés (log réel, fin de 11 995 caractères)',
            '\n'.join(f"ligne {x['start_line']} · score {round(x['score'],3)} · {x['excerpt'].split('Z ',1)[-1].strip()}" for x in c)))
    elif a.status in ('WAITING_DATA','READY'):
        summary='; '.join(a.missing[:2])
    else:
        summary=a.error_code or (r.get('decision') or r.get('status') or '')
    lines.append(f"| {a.analyzer} | {a.status} | {str(summary).replace('|','/')[:400]} |")
for title,body in details:
    lines+=['',f'### {title}','','```',text(body)[:1500],'```']
lines+=['','## Limites','',
 '- Observation en lecture seule de GitHub Actions ; aucune exécution du dépôt.',
 '- 1.01 : la 1re tentative a été refusée par le 8005 (limite de 12 000 caractères ; log réel ≈ 65 700). La 2e porte sur une preuve dérivée et étiquetée (bounded_log_tail_v1) : les 11 995 derniers caractères du même log, le log complet restant stocké.',
 '- 1.01 est exploratoire (F1 caractère 0,507 en validation, 0,250 en CV projet) : le passage le mieux classé n’est pas forcément la ligne décisive ; revue humaine requise.',
 '- 3.03 interroge OSV à la date de l’analyse ; versions directes uniquement (pas de graphe transitif).',
 '- 4.04 porte sur un seul run : statistiques descriptives, aucune tendance.',
 '- Les idées en WAITING_DATA n’ont pas reçu la preuve requise ; aucune donnée n’a été inventée.']
(OUT/'evidence/real-pipeline-httpx.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print('\n'.join(lines))
