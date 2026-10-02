"""Post-evaluation observations only; never changes labels, policy or scoring."""
import json
from collections import Counter
from .common import RESULTS, read, save


def main():
    area=RESULTS/'sealed';evaluation=read(area/'evaluation.json');refs=read(area/'controller'/'references.json')
    parent={c['run_id']:c['run_id'] for c in refs}
    def root(key):
        while parent[key]!=key:key=parent[key]
        return key
    def union(a,b):parent[root(b)]=root(a)
    for a in refs:
        for b in refs:
            if a['independent_group']==b['independent_group']:union(a['run_id'],b['run_id'])
        for key in ('derived_from','other_source_run_id'):
            if a.get(key) in parent:union(a['run_id'],a[key])
    groups={}
    for c in refs:groups.setdefault(root(c['run_id']),[]).append(c['name'])
    policies={}
    for policy in ('adaptive','fixed'):
        rows=[r for r in evaluation['rows'] if r['policy']==policy];errors=Counter();coverage=[];no_tools=[]
        for row in rows:
            result=read(area/row['trace'])
            successful={t['tool'] for t in result['tool_trace'] if t['status']=='passed'}
            coverage.append(dict(name=row['name'],sources=sorted(successful),count=len(successful),status=row['status']))
            for t in result['tool_trace']:
                if t['status']!='passed':errors[t.get('error','unspecified')]+=1
            if result['tool_calls']==0:no_tools.append(dict(name=row['name'],expected=row['expected'],category=row['raw_category'],status=row['status']))
        policies[policy]=dict(raw_excessive_abstentions=sum(r['raw_category']=='unknown' and r['expected']!='unknown' for r in rows),
            accepted_excessive_abstentions=sum(r['excessive_abstention'] for r in rows),
            successful_tool_reads=sum(r['tool_calls']-r['invalid_tool_calls'] for r in rows),
            errors=dict(errors),coverage=coverage,no_tools=no_tools)
    result=dict(provenance_components=list(groups.values()),component_count=len(groups),
        component_count_is_not_an_independent_incident_count=True,policies=policies,
        human_review='not_measured',labels_changed=False,policies_changed=False)
    save(area/'findings.json',result)
    paragraphs=['\n## Lecture complémentaire après scoring\n',
        'Les deux variantes Llama obtiennent chacune 16/16 schémas et 16/16 listes de références valides, mais seules 14/16 réponses passent toutes les règles de validation. Les quatre rejets concernent les exigences d’abstention ou des citations limitées au statut initial. Une référence existante ne valide toujours pas la justification. Les 32 lignes de revue humaine restent non remplies.',
        'Le mode adaptatif totalise 20 consultations rejetées par les contrôles d’arguments ou de répétition. Les appels moyens du tableau sont les tentatives, refus inclus. La collecte fixe utilise des arguments déterministes et ne rencontre aucun appel refusé. Ces erreurs d’orchestration sont distinctes des erreurs d’interprétation : la collecte fixe échoue sur les trois cas ambigus malgré ses six sources.',
        f"Les {len(refs)} instances utilisent 12 noms de familles. En reliant aussi chaque transformation à ses sources et en réunissant les membres d’une même famille, le graphe comprend {len(groups)} composantes de parenté. Ces composantes ne sont pas des incidents de production indépendants. Les liens précis et la couverture des sources par cas sont exportés dans findings.json. Tout futur découpage par groupes devra conserver ensemble ces transformations et leurs sources.",
        'Les abstentions du tableau ne comptent que les sorties acceptées. Llama adaptatif a aussi une abstention brute excessive sur healthy-get, rejetée faute de motif ; elle apparaît dans le CSV comme sortie invalide et dans findings.json comme abstention brute. Le seul unknown accepté sans consultation correspond à un cas non corrélé : la catégorie mécanique correcte ne valide pas la pertinence de l’arrêt ni de ses affirmations.',
        'Limite de contrat à vérifier humainement : les champs initiaux pipeline_status/application_status des nouveaux probes représentent le résultat du contrôle ciblé, pas une nouvelle exécution CI complète. Le GET sain et les processus isolés ont un périmètre explicite dans leurs observations. Avant un vrai pipeline, fournir aussi un diagnostic_target_scope et les identifiants d’artifact/requête/environnement ; faire adjudicer les labels none/unknown selon ce périmètre.',
        'Décision proposée : conserver les politiques déterministes comme références. La collecte fixe est une piste de recherche plus contrôlée et plus rapide dans cette mesure (18,62 s de diagnostic, 26,73 s avec préchargement, contre 68,21 s et 75,61 s pour l’adaptatif). Son score 10/16 rejoint les deux références et ne justifie aucun gagnant ; ses trois erreurs ambiguës empêchent une utilisation autonome. Poursuivre une collecte de faits et des règles explicites d’insuffisance/association avant de supposer qu’un modèle supplémentaire est nécessaire. Tout changement fondé sur ce lot impose de le reclasser en développement et de préparer un autre test.',
        'Aucun nouveau timeout ni blocage d’exécution dans le lot final. Les cinq services principaux restent en fonctionnement. Les deux volumes anonymes des probes arrêtés ont été supprimés après vérification de leur provenance et de l’absence d’utilisateurs ; le volume principal est conservé (probe-volume-cleanup.json). Aucune restauration applicative nouvelle ni gain MTTR n’est mesuré.']
    path=area/'REPORT.md';content=path.read_text(encoding='utf-8')
    marker='\n## Lecture complémentaire après scoring\n'
    content=content.split(marker)[0]
    # Editorial unit correction using the recorded Linux ps value, without changing frozen code/metrics.
    content=content.replace('environ 6,5 Gio RSS','6 493 176 Kio RSS (environ 6,19 Gio)')
    path.write_text(content+'\n\n'.join(paragraphs)+'\n',encoding='utf-8')
    print(json.dumps(dict(component_count=len(groups),policies=policies),indent=2))


if __name__=='__main__':main()
