"""Export factual per-idea table from preserved executions, never invented metrics."""
import argparse
import csv
import json
from pathlib import Path
from .profiles import profile
from .runtime import ORDER

def export(out):
    out=Path(out);report=json.loads((out/'report.json').read_text());byid={r['idea']:r for r in report['results']}
    rows=[]
    for aid in ORDER:
        p=profile(aid);r=byid.get(aid,{})
        rows.append({'id':aid,'name':p['name'],'selection':p['selection'],'model':p['alias'],
            'phase':r.get('phase','not_executed'),'source':r.get('source_scope','not_executed'),
            'model_status':r.get('status','not_executed'),'model_decision':r.get('proposal',{}).get('decision',''),
            'specialist_decision':r.get('specialist',{}).get('computed',{}).get('decision',''),
            'seconds':r.get('duration_seconds',''),'fine_tuning':False,'authorizes_execution':False,
            'trace':'models_results/'+aid+'.json'})
    with (out/'MODELS_31.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    md=['# Modèles personnalisés : exécution du laboratoire','',
        '31 profils configurés avec des poids Llama partagés ; aucun fine-tuning. Propositions propres du modèle, calculs spécialisés séparés.','',
        f"Campagne `{report['workflow_id']}` : {report['completed']}/{report['total']} idées traitées ; "
        f"{report['actual_model_attempts']} appels tentés, {report['actual_model_responses']} réponses Ollama reçues ; "
        f"{report['protocol_valid']} réponses structurées, {report['agrees']} concordances, {report['blocked']} blocages.",'',
        'Ces nombres décrivent une exécution, pas une précision statistique ni une performance métier. Les désaccords sont conservés.','',
        f"Docker : trajet applicatif `{report['pipeline']['journey']}` ; Redis jetable `{report['pipeline']['isolated_restart']}` ; scanner `{report['pipeline']['vulnerability_scan']}`.",'',
        'Phases CI rejouées après collecte ; pas de connecteur CI installé. Les historiques de prévision et certains contrôles restent fictifs. '
        'La couverture réelle du handler ne fournit pas le diff modifié ; le scanner réel manque. '
        'Une concordance ou un JSON valide ne vérifie pas la causalité ou la qualité du texte. '
        'Aucun score ne déclenche une action.','',
        '| Idée | Modèle nommé | Source | État | Proposition LLM | Contrôle | Trace |',
        '|---|---|---|---|---|---|---|']
    for row in rows:
        md.append(f"| {row['id']} — {row['name']} | `{row['model']}` | {row['source']} | {row['model_status']} | {row['model_decision']} | {row['specialist_decision']} | [JSON]({row['trace']}) |")
    md.extend(['','## Limites observées',''])
    for row in rows:
        if row['model_status']!='protocol_valid':
            r=byid.get(row['id'],{});md.append('- '+row['id']+' : '+row['model_status']+' ; '+r.get('error',r.get('proposal',{}).get('reason','aucune réponse')))
    observations={
        '2.01':'Contrôler les booléens de l’action : la proposition peut décrire une action destructive alors que destructive=false. Une phrase plausible ne remplace pas la lecture des valeurs.',
        '3.06':'Le diff changed_lines absent interdit de conclure à des lacunes observées. needs_data est distinct de coverage_gaps.',
        '3.12':'Une preuve absente ou périmée est inconnue, distincte d’un contrôle explicitement échoué ; unknown est distinct de not_ready.',
        '4.03':'Vérifier le calcul Python : |30−10|=20 dépasse le seuil 4,4478. La proposition within_baseline ne respecte pas cette comparaison numérique.'}
    for aid,note in observations.items():
        if byid.get(aid,{}).get('status')=='disagrees':md.append('- Revue humaine '+aid+' : '+note)
    md.extend(['','Les réponses originales sont conservées, y compris les explications en anglais malgré la consigne française. '
        'Les modèles ne sont pas des experts validés : validation humaine et données pertinentes restent nécessaires.','',
        'Voir [le guide de présentation](../../../../docs/PERSONALIZED_MODELS_WORKFLOW.md), `plan.json`, `provenance.json`, '
        '`offline-models.json` et les traces Docker dans `docker/`. Les anciens rapports restent conservés.'])
    (out/'REPORT.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    return {'rows':len(rows),'report':str(out/'REPORT.md')}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);args=parser.parse_args();print(json.dumps(export(args.out)))
