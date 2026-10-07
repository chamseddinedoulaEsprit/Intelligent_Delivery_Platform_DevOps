"""Latest per-idea evidence table; never promotes agreement to model accuracy."""
import argparse
import csv
import json
from pathlib import Path
from delivery_agents.catalog import SPECS
from .runtime import save

def write(root):
    root=Path(root)
    initial=json.loads((root/'initial02/summary.json').read_text())['rows']
    corrections=root/'corrected01/summary.json'
    latest={r['idea']:r for r in initial}
    trace_dirs={r['idea']:'initial02' for r in initial}
    for directory in ('corrected01','corrected02'):
        summary=root/directory/'summary.json'
        if summary.exists():
            updates=json.loads(summary.read_text())['rows'];latest.update({r['idea']:r for r in updates})
            trace_dirs.update({r['idea']:directory for r in updates})
    notes=json.loads((root/'inspection.json').read_text()) if (root/'inspection.json').exists() else {}
    rows=[]
    for aid in sorted(SPECS):
        r=latest.get(aid,{})
        trace=trace_dirs.get(aid,'initial02')+'/'+aid+'.json'
        payload=json.loads((root/trace).read_text()) if (root/trace).exists() else {}
        original=(payload.get('job',{}).get('result',{}).get('results') or [{}])[0]
        rows.append({'id':aid,'nom':SPECS[aid].name,'selection':SPECS[aid].selection,'methode':SPECS[aid].method,
            'decision':r.get('decision'),'calcul':r.get('computed'),'etat':r.get('status'),
            'erreurs_ciblees':json.dumps(r.get('issues',[]),ensure_ascii=False),'profil':r.get('profile_version'),
            'appel_reel':r.get('execution_kind')=='real_ollama','revue_assistant':notes.get(aid,''),
            'proprietaire_decision':original.get('decision_owner'),
            'formulation_controlee':original.get('explanation_mode') in ('controlled_tool_statement','controlled_policy_statement'),
            'prochain_controle_fixe':original.get('next_check_mode')=='controlled_review_procedure',
            'revue_humaine':'requise','trace':trace})
    with (root/'MATRICE_31.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    functional=json.loads((root/'functional01/results.json').read_text())
    text=['# Vérification des 31 idées — 7 octobre 2026','',
        f"Nouvelle exécution des outils : {functional['passed']}/{functional['cases']} cas fonctionnels synthétiques passent.",
        'Les appels Ollama sont exécutés séquentiellement via l’API authentifiée. Chaque trace conserve le calcul, le contrat, la requête et la réponse originales. Le premier lancement initial01 a seulement rencontré une API arrêtée : aucun appel Llama réussi ne lui est attribué.',
        '','Les sources préchargées peuvent être fictives, historiques de laboratoire ou mixtes. Une source historique réelle ne signifie pas collecte CI actuelle. Aucun acte de production, entraînement Llama ou téléchargement de poids.',
        '','Les corrections contrôlées sont indiquées dans les traces : leurs décisions ou formulations imposées ne mesurent pas une prédiction indépendante du LLM. Les prochains contrôles contrôlés sont des procédures de revue, pas des actions exécutées.',
        '','| Idée | Décision | État technique | Profil | Trace |','|---|---|---|---|---|']
    for row in rows:text.append(f"| {row['id']} — {row['nom']} | {row['decision']} | {row['etat']} | {row['profil']} | [JSON]({row['trace']}) |")
    text+=['','## Lecture des explications','']
    for aid,note in notes.items():text.append(f'- {aid} : {note}')
    text+=['','## Limites','',
        'Un cas préchargé par idée ne couvre pas tous les défauts possibles. Les variantes fonctionnelles testent les outils, pas 231 explications Llama. Les scénarios corrigés sont de développement ; aucune généralisation statistique ni métrique métier n’est déduite de leur réussite.',
        'Les contrôles de références, de champs et de format sont limités. La revue humaine doit encore examiner pertinence des sources, explications libres, causalité et utilité. Un accord seul ne valide pas une réponse.',
        'Les snapshots, sources et appels précédents sont conservés séparément. Aucune ancienne erreur n’est remplacée par une bonne réponse.']
    text+=['','## Reproduire les vérifications','',
        'Dans Ubuntu WSL, depuis le dépôt, utiliser de nouveaux dossiers pour conserver les traces :','',
        '```bash',
        'PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.check_all_ideas --out lab/results/campagne-NOUVEAU',
        'PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.check_functional_current --out lab/results/fonctionnel-NOUVEAU',
        'PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m unittest model_workflow.test_idea_revisions model_workflow.test_score_review model_workflow.test_review model_workflow.test_workflow',
        '```','',
        'Le test HTTP nécessite l’API locale 8005, Ollama 11434 et le fichier opérateur existant. Aucun jeton ne doit être imprimé. Pour la démonstration, actualiser http://localhost:8005 avec Ctrl+F5, choisir une idée et lancer un nouveau test ; les cartes historiques ne sont pas réécrites.']
    (root/'REPORT.md').write_text('\n'.join(text)+'\n',encoding='utf-8')
    save(root/'latest-summary.json',{'ideas':len(rows),'actual_latest_responses':sum(r['appel_reel'] for r in rows),
        'functional_passed':functional['passed'],'functional_total':functional['cases'],'rows':rows,'production_validated':False})
    print(json.dumps({'ideas':len(rows),'actual_latest_responses':sum(r['appel_reel'] for r in rows)}))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',required=True);write(p.parse_args().root)
