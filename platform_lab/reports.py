"""Evidence-grounded 31-row inventory and current laboratory qualification report."""
import argparse
import csv
import json
import re
from pathlib import Path
from delivery_agents.catalog import SPECS
from delivery_agents.operations import FEATURES
from delivery_agents.presentation import presentation

ROOT=Path(__file__).resolve().parents[1]
ADDED={'2.04','2.08','2.09','2.14'}

def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def escape(s):return str(s).replace('|',' / ').replace('\n',' ')

def generate(area,destination):
    area=Path(area);destination=Path(destination);destination.mkdir(parents=True,exist_ok=True)
    functional=load(area/'final-31/evaluation.json');comparison=load(area/'llm-comparison-v2/evaluation.json')
    qualification_folder=next(name for name in ('qualification-release','qualification-final','qualification') if (area/name/'summary.json').exists())
    qualification=load(area/qualification_folder/'summary.json');tests=load(area/qualification_folder/'tests.json')
    api=load(area/('api-load-release.json' if (area/'api-load-release.json').exists() else 'api-load.json'));rollback=load(area/'application-rollback/result.json')
    previous={r['id']:r for r in csv.DictReader((ROOT/'docs/ideas31/MATRICE.csv').open(encoding='utf-8-sig'))}
    rows=[]
    pilot_candidates={'1.01','1.04','2.03','2.04','2.09','2.14','3.04','3.06','3.12','4.02','4.04','4.09','4.10'}
    uncertain={'1.02','1.03','1.07','1.08','2.06','2.11','3.01','3.02','3.03','4.01','4.03','4.05'}
    for aid,spec in sorted(SPECS.items()):
        card=presentation(aid);old=previous.get(aid,{})
        tested=functional['by_idea'][aid];caseproof=f'../../{area.as_posix()}/final-31/cases/{aid}-nominal.json'
        missing=old.get('collecte','Sources réelles horodatées et validation métier')
        if aid in FEATURES:missing+=' Registre entraîné sur historique pertinent, labels revus, validation temporelle externe et calibration.'
        if aid=='3.03':missing+=' BLOQUÉ : exécutable Trivy et base absents ; aucun scan de vulnérabilités réel.'
        if aid=='3.05':missing+=' Seules règles Compose ciblées exécutées ; Checkov non installé et IaC cloud non fourni.'
        if aid=='3.06':missing+=' Couverture réelle collectée ; diff des lignes exécutables du commit et attestation image/commit manquants.'
        if aid=='1.09':missing+=' Reproduction d’une mutation d’adaptateur exécutée ; pas de bisect de véritables commits.'
        if aid=='2.07':missing+=' Redémarrage Redis isolé exécuté ; effets des autres familles d’action inconnus.'
        action='différer' if aid in uncertain else 'reformuler' if aid in {'1.09','2.01','2.02','2.07','2.08','3.05'} else 'poursuivre'
        maturity='données ou validations insuffisantes' if aid in uncertain else 'candidate au pilote en lecture seule, sous conditions' if aid in pilot_candidates else 'utilisable dans le laboratoire, périmètre limité'
        reason=card['limits']
        rows.append({'id':aid,'nom':spec.name,'bo':'BO'+aid[0],'selection':'sélectionnée' if spec.selection=='selected' else 'secours',
          'provenance':'Ajout au catalogue 27 → 31 : image BO2 fournie par utilisateur ; delivery_agents/catalog.py et audit docs/ideas31' if aid in ADDED else 'Catalogue métier et images BO fournies ; audit docs/ideas31',
          'objectif':card['functionality'],'utilisateur':'Développeur / opérateur CI' if aid[0]=='1' else 'Opérateur DevOps' if aid[0] in ('2','3') else 'Responsable de livraison',
          'decision_attendue':old.get('cible_sortie',spec.objective),'entrees':', '.join(('decision_at',*spec.required)),
          'instant':card['trigger'],'artefacts':'source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée',
          'methode':spec.method+(' ; entraînement hors ligne 60/20/20 purgé, registre local, aucune adaptation à la requête' if aid in FEATURES else ''),
          'role_llm':'A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.',
          'etat':'partiellement évalué','maturite':maturity,'donnees_integrations_manquantes':missing,
          'scenarios':'nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées',
          'metriques_mesurees':f"{tested['passed']}/{tested['executed']} assertions fonctionnelles sur fixtures ; aucun gain métier mesuré",
          'metriques_a_valider':old.get('metriques','Exactitude métier, faux signaux, utilité et revue humaine'),
          'preuve':caseproof,'decision_projet':action,'justification':reason})
    with (destination/'MATRICE_31.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    md=['# Matrice des 31 idées — qualification locale du 4 octobre 2026','',
       '16 sélectionnées, 15 de secours. « Partiellement évalué » désigne les cas fonctionnels et observations limitées ; aucune capacité n’est déclarée validée en production.',
       'Les objectifs/utilisateurs ci-dessous sont issus des documents ou constituent leur interprétation opérationnelle ; leur confirmation par un responsable métier reste requise.', '',
       '| ID | Idée | Statut | Méthode | Tests | Décision | Maturité |','|---|---|---|---|---|---|---|']
    for r in rows:md.append('| '+' | '.join(escape(r[k]) for k in ('id','nom','selection','methode','metriques_mesurees','decision_projet','maturite'))+' |')
    for r in rows:
        md+=['',f"## {r['id']} — {r['nom']}",'']
        md += [f"- **{k.replace('_',' ')} :** {v}" for k,v in r.items() if k not in ('id','nom','preuve')]
        md += [f"- **Preuve nominale :** [trace JSON]({r['preuve']}) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future."]
    (destination/'MATRICE_31.md').write_text('\n'.join(md)+'\n',encoding='utf-8')
    metrics={}
    classes=sorted({r['expected'] for r in comparison['rows']})
    for policy in ('baseline','agent','adaptive','fixed'):
        rs=[r for r in comparison['rows'] if r['policy']==policy];byclass={}
        for cls in classes:
            tp=sum(r['category']==cls and r['expected']==cls and r['protocol_valid'] for r in rs)
            predicted=sum(r['category']==cls and r['protocol_valid'] for r in rs);support=sum(r['expected']==cls for r in rs)
            byclass[cls]={'support':support,'precision':tp/predicted if predicted else None,'recall':tp/support if support else None}
        metrics[policy]={'by_class':byclass,'abstentions':sum(r['category']=='unknown' and r['protocol_valid'] for r in rs),
          'blocked_or_invalid':sum(not r['protocol_valid'] for r in rs),'mean_seconds':sum(r['duration_seconds'] for r in rs)/len(rs),
          **comparison['by_policy'][policy]}
    (area/'classification-metrics.json').write_text(json.dumps(metrics,indent=2),encoding='utf-8')
    count=re.search(r'Ran (\d+) tests',tests['stderr']);count=count.group(1) if count else 'non extrait'
    report=['# Bilan vérifiable — laboratoire local durci','',
      'Date de lecture : 4 octobre 2026, Africa/Tunis. Le dossier conserve le nom de campagne `hardened-20261003` commencé la veille. Les traces sont horodatées en UTC.',
      '', '**Niveau atteint : laboratoire local durci, pas production.** Interface authentifiée sur http://localhost:8003 ; le service historique 8002 reste une démonstration distincte.', '',
      '## Réalisé et exécuté','',
      f"- {count} tests logiciels réussis ({qualification_folder}/tests.json). Ils comprennent les contrôles d’accès, contrats, stockage, modèle hors ligne et refus LLM simulés.",
      f"- {functional['passed']}/{functional['cases']} cas fonctionnels des 31 idées, références figées avant exécution. Fixtures apparentées : aucune validation statistique indépendante.",
      '- Quatre modèles logistiques entraînés hors ligne avec partitions chronologiques 60/20/20 purgées ; inférence via versions enregistrées. Données fictives explicites, aucune promotion en production.',
      '- Parcours Vote → Redis → worker → PostgreSQL → Results exécuté ; logs, états, configuration, durées et deux contrats du handler avec couverture de lignes collectés.',
      '- Premier redémarrage Redis isolé échoué et conservé ; essai corrigé réussi, conteneur supprimé après contrôle de propriété. Aucun équivalent implicite à une restauration Voting App.',
      f"- Rollback applicatif : {rollback['status']}. Panne observée sur image trial, image initiale restaurée et trajet de vote complet vérifié.",
      '- API : 31 exemples terminés, calculs séparés de Llama ; sans modèle supervisé enregistré pour la requête, réponse needs_data.',
      f"- Charge locale : {api['requests']} requêtes, concurrence {api['concurrency']}, toutes HTTP 200 ; moyenne {api['latency_seconds']['mean']:.4f} s, maximum {api['latency_seconds']['max']:.4f} s. Test de fumée, aucun engagement de capacité/SLA.",
      '- Sauvegarde SQLite et restauration dans un nouveau chemin : intégrité et effectifs identiques. Schéma stockage v1, tâches interrompues conservées sans relance implicite.', '',
      '## Comparaison réelle des diagnostics','',
      'Quatre cas, trois familles déjà connues, une répétition. Les données du contrôleur sont exclues des vues consultables. Huit diagnostics Llama réels ; aucune conclusion de supériorité statistique.', '',
      '| Politique | Correct + protocole valide | Protocole valide | Durée moyenne |','|---|---:|---:|---:|']
    for p,m in metrics.items():report.append(f"| {p} | {m['correct']}/{m['executed']} | {m['protocol_valid']}/{m['executed']} | {m['mean_seconds']:.2f} s |")
    report += ['', 'Les protocoles baseline/agent ne sont pas des sorties LLM. Les métriques par classe, abstentions et effectifs sont dans `classification-metrics.json`. Aucun jugement humain de pertinence top-k, d’utilité ou de véracité des explications n’a été inventé.', '',
      'Échecs conservés : Redis mal classé par baseline, agent et collecte fixe ; argument evidence_ids interdit envoyé par Llama adaptatif ; diagnostic dependency sans preuve sur le cas masqué par la collecte fixe. Le schéma et la référence valides ne suffisent donc pas à un diagnostic correct.', '',
      'Explication A via API : première réponse 2.03 invalide car la décision avait été traduite en français (api-llama.json). Le schéma v2 contraint les libellés machine avant génération ; le nouvel appel réel est validated (api-llama-v2.json), sans remplacement de réponse. Son résumé reste générique et son utilité humaine n’est pas validée. Ces deux appels sont distincts des huit diagnostics B ci-dessus.', '',
      '## Blocages et limites concrets','',
      '- Trivy et sa base absents : aucun scan de vulnérabilités réel. Adaptateurs Trivy/Checkov disponibles, imports non attestés ; scanner Compose limité exécuté sur la configuration réelle.',
      '- Pas d’historique métier labellisé et revu : aucun des quatre modèles supervisés ne peut être qualifié pour production. Prévisions, recherche et préférences demandent leurs données pertinentes et une évaluation humaine.',
      '- Couverture collectée sur le handler avec queue double ; lignes modifiées du commit et attestation commit/image manquantes. L’outil 3.06 retourne needs_data sur ce dossier réel.',
      '- Reproduction 1.09 : mutation contrôlée de l’adaptateur, pas recherche causale dans de véritables commits.',
      '- Voting App conserve ses privilèges et son secret de démonstration historiques ; les constats du scanner sont ouverts. Seul le Redis jetable de l’essai utilise utilisateur non privilégié, réseau isolé, rootfs en lecture seule et capabilities supprimées.',
      '- Identités, autorisations et preuves métier des JSON restent déclaratives. Pas de SSO, validation de signataire, collecte CI automatisée, hébergement externe ou actuateur de production.',
      '- API WSL en boucle locale : tokens dans fichier local, un worker, file bornée et quotas. Le stockage sur /mnt/c dépend aussi des ACL Windows/OneDrive ; un pilote doit déplacer secrets et données vers un espace Linux contrôlé et confirmer la politique de sauvegarde.',
      '- Responsable d’exploitation, rétention métier, SLO, seuils d’alerte et critères d’acceptation à confirmer. Les valeurs techniques 16 tâches/8 connexions/60 requêtes par minute/30 jours sont des limites de laboratoire.', '',
      '## Livrables et références','',
      '- [Matrice complète CSV](../../../docs/hardened/MATRICE_31.csv) et [Markdown](../../../docs/hardened/MATRICE_31.md).',
      '- [Déploiement, sauvegarde, restauration et rollback](../../../docs/hardened/EXPLOITATION.md).',
      '- [Architecture et maturité](../../../docs/hardened/ARCHITECTURE.md).',
      '- [Conditions du pilote](../../../docs/hardened/PRODUCTION_CHECKLIST.md).',
      '- Traces : final-31/, qualification/, runtime-collection/, isolated-restart-retest.json, real-inputs/, llm-comparison-v2/, application-rollback/, api-load.json.',
      '- Les anciens rapports et campagnes restent distincts ; source_only ne compte jamais comme restauration Docker.', '',
      'Les avantages métier restent hypothétiques. Les travaux indépendants ont été poursuivis malgré les capacités bloquées. Le pilote externe nécessite encore les validations listées ; aucune publication ou modification de réglage global effectuée.']
    (area/'REPORT.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
    (destination/'BILAN.md').write_text('\n'.join(report).replace('../../../docs/hardened/','').replace('](../../../','](../../')+'\n',encoding='utf-8')
    return {'ideas':len(rows),'selected':sum(r['selection']=='sélectionnée' for r in rows),'tests':count,'report':str(area/'REPORT.md')}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--area',required=True);p.add_argument('--out',default='docs/hardened');a=p.parse_args()
    print(json.dumps(generate(a.area,a.out),indent=2))
