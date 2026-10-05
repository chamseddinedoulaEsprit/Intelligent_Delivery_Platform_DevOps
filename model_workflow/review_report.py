"""Evidence-based paired report and editable human review grid."""
import argparse
import csv
import json
from pathlib import Path
from statistics import median
from delivery_agents.catalog import SPECS
from delivery_agents.presentation import presentation
from .runtime import save,ROOT

def metrics(rows):
    valid=[r for r in rows if 'proposal' in r];claims=[c for r in rows for c in r.get('verification',{}).get('claims_checked',[])]
    return {'attempted':len(rows),'received':sum('response' in r for r in rows),'format_valid':len(valid),
        'reference_valid':sum(r.get('verification',{}).get('reference_valid') is True for r in rows),
        'decision_correct':sum(r.get('decision_correct') is True for r in rows),'blocked':sum(r.get('status')=='blocked' for r in rows),
        'abstention_cases':sum(r.get('expected') in ('unknown','needs_data','unresolved_tail') for r in rows),
        'correct_abstentions':sum(r.get('expected') in ('unknown','needs_data','unresolved_tail') and r.get('decision_correct') for r in rows),
        'claims_checked':len(claims),'claims_matching':sum(c.get('passed') is True for c in claims),
        'responses_with_semantic_issues':sum(bool(r.get('verification',{}).get('issues')) for r in rows),
        'language_likely_french':sum(r.get('verification',{}).get('language')=='likely_french' for r in rows),
        'median_seconds':median([r['duration_seconds'] for r in rows if 'duration_seconds' in r]) if rows else None,
        'human_utility_measured':False,'unstructured_text_truth_verified':False}

def export(out):
    out=Path(out);manifest=json.loads((out/'manifest.json').read_text());cases=json.loads((out/'cases.json').read_text())
    rows=[json.loads(p.read_text()) for p in sorted((out/'paired').glob('*.json'))];bycase={}
    for r in rows:bycase.setdefault(r['case'],{})[r['version']]=r
    regressions=[key for key,pair in bycase.items() if pair.get('v1',{}).get('decision_correct') and pair.get('v2',{}).get('decision_correct') is False]
    improvements=[key for key,pair in bycase.items() if pair.get('v1',{}).get('decision_correct') is False and pair.get('v2',{}).get('decision_correct')]
    summary={'planned_calls':manifest['paired_cases']*2,'executed_calls':len(rows),'versions':{v:metrics([r for r in rows if r['version']==v]) for v in ('v1','v2')},
       'by_split':{s:{v:metrics([r for r in rows if r['version']==v and r['split']==s]) for v in ('v1','v2')} for s in ('development','validation','final_test')},
       'by_family':{f:{v:metrics([r for r in rows if r['version']==v and r['family']==f]) for v in ('v1','v2')} for f in sorted({r['family'] for r in rows})},
       'regressions':regressions,'improvements':improvements,'production_validated':False}
    save(out/'comparison.json',summary)
    matrix=[]
    prior_path=ROOT/'lab/results/personalized-workflow-20261004/run01/provenance.json'
    prior_sources=json.loads(prior_path.read_text()) if prior_path.exists() else {}
    for aid in sorted(SPECS):
        functional=[json.loads(p.read_text()) for p in (out/'functional').glob(aid+'-*.json')]
        v1=[r for r in rows if r['idea']==aid and r['version']=='v1'];v2=[r for r in rows if r['idea']==aid and r['version']=='v2']
        failed=sum(r.get('decision_correct') is False or bool(r.get('verification',{}).get('issues')) for r in v2)
        card=presentation(aid)
        missing='Relevant real sources and human review; CI connector'
        if aid=='3.03':missing='Installed vulnerability scanner, fresh offline database and artifact-bound real report'
        elif aid=='3.06':missing='Actual executable changed-line diff and coverage bound to the same revision'
        elif aid in ('1.02','2.06','3.01','3.02'):missing='Relevant labeled real history, temporal external evaluation and calibration'
        elif aid in ('1.03','4.01','4.05','4.03'):missing='Comparable real history; forecast/signal validation and human thresholds'
        elif aid=='3.05':missing='Real IaC format/parser and imported scanner evidence; local rules have limited scope'
        elif aid in ('2.04','2.09'):missing='Authenticated policy/approval source; actuators remain outside lab scope'
        elif aid in ('4.02','4.09','4.10'):missing='Versioned real dependency graph, ownership and resource/calendar assumptions'
        matrix.append({'id':aid,'name':SPECS[aid].name,'BO':aid.split('.')[0],'selection':SPECS[aid].selection,
          'method':SPECS[aid].method,'objective':SPECS[aid].objective,'moment':card['trigger'],
          'inputs':','.join(SPECS[aid].required),'llm_role':'Independent advisory assessment and claims; no actuators',
          'paired_source':'fictional_evaluation_case',
          'workflow_source_previous_campaign':prior_sources.get(aid,{}).get('kind','source_missing'),
          'workflow_real_fields_previous_campaign':','.join(prior_sources.get(aid,{}).get('real_fields',[])),
          'workflow_simulated_fields_previous_campaign':','.join(prior_sources.get(aid,{}).get('simulated_fields',[])),
          'functional_executed':len(functional),
          'functional_passed':sum(r['passed'] for r in functional),'v1_executed':len(v1),'v2_executed':len(v2),
          'v1_decision_correct':sum(r['decision_correct'] for r in v1),'v2_decision_correct':sum(r['decision_correct'] for r in v2),
          'v2_responses_with_issues':failed,'maturity':'partially_evaluated_lab' if v2 else 'prototype_not_llm_evaluated_this_campaign',
          'recommendation':'reformuler' if failed else 'poursuivre_avec_revue' if v2 else 'evaluation_pending',
          'missing':missing,
          'evidence':'paired/'+aid+'-nominal-v2.json' if v2 else ''})
    with (out/'MATRICE_31.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(matrix[0]));writer.writeheader();writer.writerows(matrix)
    human=out/'HUMAN_REVIEW.csv'
    fields=['case','version','family','reviewer','factual_support_0_2','specific_next_check_0_2','uncertainty_0_2','french_confirmed','notes']
    existing=[]
    if human.exists():
        with human.open(encoding='utf-8-sig',newline='') as f:existing=list(csv.DictReader(f))
    keys={(r['case'],r['version']) for r in existing}
    additions=[{'case':r['case'],'version':r['version'],'family':r['family']} for r in rows if (r['case'],r['version']) not in keys]
    if additions or not human.exists():
        with human.open('w',newline='',encoding='utf-8-sig') as f:
            writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(existing+additions)
    functional=json.loads((out/'functional.json').read_text()) if (out/'functional.json').exists() else {}
    md=['# Comparaison des profils : contrôles sémantiques v2','',
        f"Exécutions conservées : **{len(rows)}/{manifest['paired_cases']*2} appels prévus**. Cas fictifs, familles apparentées regroupées. Aucun fine-tuning.",'',
        f"Contrôles spécialisés : {functional.get('passed','non exécuté')}/{functional.get('executed',0)} cas fonctionnels réussis.",'',
        '| Version | Appels | Réponses | Format valide | Décisions attendues | Contradictions détectées | Français probable | Médiane secondes |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for version,m in summary['versions'].items():md.append(f"| {version} | {m['attempted']} | {m['received']} | {m['format_valid']} | {m['decision_correct']}/{m['attempted']} | {m['responses_with_semantic_issues']} | {m['language_likely_french']}/{m['attempted']} | {m['median_seconds']} |")
    md+=['','Les contradictions v1 ne sont que partiellement détectables : pas de claims structurés. Ne pas comparer directement leur nombre à celui de v2 comme un taux de vérité. Le détecteur de langue est heuristique. L’utilité humaine et la qualité intégrale du texte ne sont pas mesurées.','',
      '## Régressions et corrections','', 'Régressions de décision : '+(', '.join(regressions) or 'aucune observée dans les paires terminées')+'.',
      'Corrections de décision : '+(', '.join(improvements) or 'aucune observée dans les paires terminées')+'.','',
      'Les labels attendus restent dans les fichiers d’évaluation et ne sont pas transmis au modèle. Budgets identiques : 320 tokens, contexte 4096, un appel sans réparation silencieuse. Les historiques des quatre modèles numériques sont fictifs et leur registre est séparé.','',
      '## Matrice des 31 idées','', '| ID | Cas outils | Appels v2 | Décisions attendues v2 | Réponses problématiques | Suite |','|---|---:|---:|---:|---:|---|']
    for row in matrix:md.append(f"| {row['id']} | {row['functional_passed']}/{row['functional_executed']} | {row['v2_executed']} | {row['v2_decision_correct']} | {row['v2_responses_with_issues']} | {row['recommendation']} |")
    md+=['','## Provenance par idée','',
      'Tous les cas de comparaison ci-dessus sont fictifs. La colonne ci-dessous décrit uniquement les sources du parcours précédent du 4 octobre conservé et chargé par défaut dans l’interface ; elle ne transforme pas la nouvelle comparaison en évaluation Docker des 31 idées.',
      '', '| ID | Source du parcours précédent | Champs observés | Champs simulés |','|---|---|---|---|']
    for row in matrix:md.append(f"| {row['id']} | {row['workflow_source_previous_campaign']} | {row['workflow_real_fields_previous_campaign']} | {row['workflow_simulated_fields_previous_campaign']} |")
    md+=['','## Revue humaine à effectuer','',
      'Compléter HUMAN_REVIEW.csv avec un responsable identifié : support factuel, contrôle suivant spécifique et incertitude, chacun de 0 à 2. Confirmer la langue et noter les conclusions non étayées. Aucun score humain n’est prérempli.','',
      '## Limites et sources manquantes','',
      'Données fictives liées aux fixtures précédentes : les variantes sont inédites en surface, pas un corpus indépendant de production. Les cinq familles d’erreurs connues restent en développement. Aucune sélection de paramètres sur le test final. '
      'Scanner Trivy absent ; diff réel des lignes modifiées absent ; couverture du handler avec double Redis. '
      'Contrôles de claims partiels : un claim exact ne garantit pas une explication correcte, une source pertinente ni une causalité. '
      'Les résultats peuvent régresser et restent consultatifs. Aucune métrique métier ou gain MTTR mesuré.','',
      'Voir comparison.json pour les partitions et familles, manifest.json pour le gel, offline_models.json pour les baselines séparées et paired/ pour les réponses originales.']
    (out/'REPORT.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    return summary

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);a=parser.parse_args();r=export(a.out);print(json.dumps({k:v for k,v in r.items() if k not in ('by_family','by_split')},indent=2))
