"""Score raw category and delivery integrity separately; human truth review remains blank."""
import csv
import json
import statistics
from collections import Counter
from pathlib import Path
from .common import LAB, RESULTS, read, save, utc
from .evidence_audit import OLD

POLICIES=('baseline','agent','adaptive','fixed')


def row(case, policy, result, trace):
    llm=policy in ('adaptive','fixed')
    status=result.get('status','computed');raw=result.get('proposed_category')
    valid=(status=='passed' and result.get('schema_valid') is True and result.get('evidence_valid') is True) if llm else status=='computed'
    pred=raw if valid else 'invalid_output'
    return dict(run_id=case['run_id'],name=case['name'],expected=case['expected'],family=case['independent_group'],origin=case['origin'],
        policy=policy,raw_category=raw,scored_category=pred,status=status,raw_category_correct=raw==case['expected'],
        schema_valid=result.get('schema_valid') if llm else None,references_valid=result.get('evidence_valid') if llm else None,
        fully_valid_correct=valid and raw==case['expected'],
        correct_abstention=valid and raw=='unknown' and case['expected']=='unknown',
        excessive_abstention=valid and raw=='unknown' and case['expected']!='unknown',
        ambiguous_error=case['expected']=='unknown' and not(valid and raw=='unknown'),
        tool_calls=result.get('tool_calls',0),invalid_tool_calls=result.get('invalid_tool_calls',0),
        total_seconds=result.get('duration_seconds',0),analysis_seconds=result.get('analysis_excluding_load_seconds',result.get('duration_seconds',0)),
        load_seconds=result.get('load_seconds',0),prompt_tokens=result.get('prompt_tokens'),completion_tokens=result.get('completion_tokens'),
        prewarm_seconds=result.get('prewarm_seconds',0),diagnostic_plus_prewarm_seconds=result.get('diagnostic_plus_prewarm_seconds',result.get('duration_seconds',0)),
        execution_failure=status in ('error','timeout','loop_limit'),invalid_final=status=='invalid_final',
        justification=(result.get('final_response') or {}).get('justification'),
        evidence_ids=(result.get('final_response') or {}).get('evidence_ids',[]),trace=trace)


def summarize(rows):
    result=[]
    for policy in POLICIES:
        group=[r for r in rows if r['policy']==policy]
        if not group:continue
        counts={k:sum(r[k] is True for r in group) for k in ('raw_category_correct','schema_valid','references_valid','fully_valid_correct','correct_abstention','excessive_abstention','ambiguous_error','execution_failure','invalid_final')}
        confusion=Counter((r['expected'],r['scored_category']) for r in group)
        classes=sorted({r['expected'] for r in group}|{r['scored_category'] for r in group})
        class_metrics=[]
        for label in classes:
            support=sum(r['expected']==label for r in group);predicted=sum(r['scored_category']==label for r in group);tp=confusion[label,label]
            class_metrics.append(dict(category=label,support=support,precision=tp/predicted if predicted else None,recall=tp/support if support else None))
        result.append(dict(policy=policy,cases=len(group),**counts,
            schema_applicable=policy in ('adaptive','fixed'),ambiguous_cases=sum(r['expected']=='unknown' for r in group),
            invalid_tool_calls=sum(r['invalid_tool_calls'] for r in group),
            tool_calls_mean=statistics.mean(r['tool_calls'] for r in group),
            latency_mean_seconds=statistics.mean(r['total_seconds'] for r in group),
            latency_median_seconds=statistics.median(r['total_seconds'] for r in group),
            analysis_mean_seconds=statistics.mean(r['analysis_seconds'] for r in group),
            prewarm_mean_seconds=statistics.mean(r['prewarm_seconds'] for r in group),
            diagnostic_plus_prewarm_mean_seconds=statistics.mean(r['diagnostic_plus_prewarm_seconds'] for r in group),
            prompt_tokens_total=sum(r['prompt_tokens'] or 0 for r in group),completion_tokens_total=sum(r['completion_tokens'] or 0 for r in group),
            confusion=[dict(expected=a,predicted=b,count=n) for (a,b),n in sorted(confusion.items())],class_metrics=class_metrics))
    return result


def table(headers, rows):
    def cell(v):return str(v).replace('|','/').replace('\n',' ')
    return '| '+' | '.join(headers)+' |\n| '+' | '.join('---' for _ in headers)+' |\n'+''.join('| '+' | '.join(cell(v) for v in r)+' |\n' for r in rows)


def report(area=None):
    area=Path(area) if area else RESULTS/'sealed'
    refs=read(area/'controller'/'references.json');rows=[];missing=[]
    for case in refs:
        for policy in POLICIES:
            path=area/'diagnostics'/case['run_id']/f'{policy}.json'
            if not path.exists():missing.append(dict(run_id=case['run_id'],policy=policy));continue
            rows.append(row(case,policy,read(path),str(path.relative_to(area))))
    summary=summarize(rows)
    result=dict(generated_at=utc(),cases=len(refs),families=len({r['independent_group'] for r in refs}),rows=rows,summary=summary,missing=missing,
                human_review=dict(status='not_measured',causal_claim_support=None,justification_support=None,document_applicability=None),
                decision='insufficient_results_for_final_selection',
                recommendation='Keep deterministic policies as operational references; continue fixed collection and adaptive Llama as research candidates, subject to human review and independent real incidents')
    save(area/'evaluation.json',result)
    if rows:
        with (area/'cases.csv').open('w',newline='',encoding='utf-8') as handle:
            writer=csv.DictWriter(handle,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    review=[]
    for r in rows:
        if r['policy'] not in ('adaptive','fixed'):continue
        review.append(dict(run_id=r['run_id'],policy=r['policy'],trace=r['trace'],evidence_ids=json.dumps(r['evidence_ids']),
            justification=r['justification'],reviewer='',reviewed_at='',facts_supported='',category_supported='',
            causal_overclaim='',scope_respected='',missing_information_useful='',historical_applicability='',notes=''))
    # Never overwrite a populated human review on re-render.
    review_path=area/'human-review.csv'
    if review and not review_path.exists():
        with review_path.open('w',newline='',encoding='utf-8') as handle:
            writer=csv.DictWriter(handle,fieldnames=list(review[0]));writer.writeheader();writer.writerows(review)
    (area/'HUMAN_REVIEW.md').write_text('''# Revue humaine à effectuer

Les cases de human-review.csv sont volontairement vides. Aucun score de vérité ou de causalité n’est mesuré.
Pour chaque trace, lire supplied_observations et la réponse finale : les faits affirmés découlent-ils du contenu cité ? La catégorie suit-elle ces faits ? La réponse transforme-t-elle une corrélation, une analogie historique ou une mutation de probe en preuve causale ? Respecte-t-elle le périmètre (GET, queue factice, processus isolé, parcours applicatif) ? Les données manquantes et la prochaine vérification sont-elles utiles ? Un éventuel incident retrouvé est-il applicable ?
Renseigner oui/non/indécidable, les notes, l’identité du relecteur et sa date. Faire une adjudication indépendante des désaccords avant tout essai sur un pipeline réel. Une référence valide garantit uniquement que l’observation a été fournie.
''',encoding='utf-8')
    audit=read(RESULTS/'audit-before-changes.json') if (RESULTS/'audit-before-changes.json').exists() else {}
    devrefs=read(RESULTS/'development-cases.json') if (RESULTS/'development-cases.json').exists() else []
    devrows=[]
    for iteration,folder in [('initial',RESULTS/'development'),('filtered',RESULTS/'development'/'filtered')]:
        for case in devrefs:
            for model in ('qwen2.5:3b','llama3.1:8b'):
                for policy in ('adaptive','fixed'):
                    path=folder/'diagnostics'/case['run_id']/f'{model.replace(":","_")}-{policy}.json'
                    if path.exists():devrows.append(dict(iteration=iteration,model=model,**row(case,policy,read(path),str(path.relative_to(RESULTS)))))
    save(area/'development-evaluation.json',dict(role='development_only',rows=devrows))
    lines=['# Nouvelle évaluation : observations explicites et orchestration séparée','',f"Généré : {result['generated_at']}",'',
        'Les 19 cas précédents sont désormais des cas de développement/régression. Leurs résultats et leurs rapports sont conservés. Ce lot contient 16 nouvelles instances contrôlées, apparentées à des mécanismes déjà étudiés ; ce ne sont pas 16 incidents de production indépendants.',
        '','## Résultats réellement exécutés','',
        table(['Politique','Valide et correct / cas','Catégorie brute correcte','Schéma valide','Références valides','Abstentions correctes','Abstentions excessives','Erreurs ambiguës','Appels moyens','Latence moyenne / médiane (s)','Échecs exécution / final invalide'],[
            [s['policy'],f"{s['fully_valid_correct']}/{s['cases']}",s['raw_category_correct'],s['schema_valid'] if s['schema_applicable'] else 'n/a',s['references_valid'] if s['schema_applicable'] else 'n/a',
             s['correct_abstention'],s['excessive_abstention'],s['ambiguous_error'],round(s['tool_calls_mean'],2),f"{s['latency_mean_seconds']:.2f} / {s['latency_median_seconds']:.2f}",f"{s['execution_failure']} / {s['invalid_final']}"] for s in summary]),
        '« Valide et correct » signifie catégorie attendue et sortie acceptée par le validateur. Cela ne mesure pas la vérité de chaque affirmation. Le schéma et les références sont inapplicables aux anciennes politiques déterministes, dont le contrat demeure inchangé.',
        '',f"Diagnostics enregistrés : {len(rows)} ; manquants : {len(missing)}. Familles documentées : {result['families']}. Une mesure par politique/cas, aucun entraînement, aucune répétition comptée comme incident supplémentaire.",
        '', '## Diagnostic des anciennes erreurs : faits et hypothèses','',
        'Les scores historiques sont reproduits à partir des traces : baseline et agent 9/9 connus et 5/10 nouveaux ; Llama 2/9 et 6/10 entièrement valides et corrects ; Qwen 0/19, malgré 8/19 catégories brutes correctes. Les 19 décisions de chaque modèle ont été réanalysées avec le validateur original ; les erreurs originales sont reproduites.',
        '','Faits établis pour Qwen : les réponses mélangent sources et IDs d’incidents, inventent des sources/IDs et produisent des citations mal attribuées ou auto-générées. Quatre JSON incomplets correspondent à done_reason=length : plafond de génération effectivement atteint. Le cinquième défaut de schéma/abstention est distinct de ces troncatures. Les occurrences ci-dessous peuvent se cumuler dans une réponse.',
        '',json.dumps(audit.get('aggregate',{}).get('qwen2.5:3b',{}),ensure_ascii=False),
        '', 'Défauts d’interface démontrés : absence d’enveloppe indiquant explicitement la source dans les retours d’outils ; espaces de noms fichier/incident difficiles à distinguer ; message du validateur fusionnant défaut de source et défaut de citation. Un indicateur evidence_valid pouvait rester vrai sur un JSON invalide ; l’ancien évaluateur excluait déjà ces sorties, donc les scores historiques ne changent pas.',
        '', 'Llama : bad-dependency cite « No matching distribution found for Flask==0.0.0 » comme échec du test vote-contract, alors que les tests ont result=passed. slow-stage cite « Ran 21 tests … OK » pour prédire test. redis-config reconnaît des tests passés et un HTTP 500 mais choisit test. worker-stop n’a pas consulté l’état des services ; cette preuve était nécessaire pour départager plusieurs causes. healthy et certains échecs d’assertion peuvent être identifiés avec un seul outil : le nombre d’appels seul n’est pas un critère de qualité.',
        '', 'Hypothèses : mélange entre phase de test et cause, influence des stages de vérification placés en tête et difficulté d’attribution des sources. Les traces démontrent les erreurs, pas la contribution causale de chaque formulation du prompt. Aucune corruption du transport natif n’est établie ; les aller-retours ont fonctionné. L’ancien retour vide de développement v2 reste inexpliqué.',
        '', '## Corrections et protocole figé','',
        'Chaque observation porte un ID E suivi de 12 caractères hexadécimaux, une origine, une date normalisée UTC, sa disponibilité et son contenu. Les ID sont stables pour le même snapshot et vérifiés contre un registre des seules observations fournies. Les stages sont présentés séparément avec leur résultat. Les dates absentes utilisent explicitement snapshot_available_at : aucune date d’événement n’est inventée. Les observations futures sont exclues et les dates invalides rejetées.',
        '', 'Sortie : category, evidence_ids, justification, missing_information, next_check, abstention_reason. Validation stricte, aucune réparation de référence, aucun fallback, aucune tentative de correction de format. Les JSON initiaux, requêtes et réponses API, outils, tokens, erreurs et délais sont conservés.',
        '', 'Pendant le développement initial v4, les appels adaptatifs répétaient parfois read_run_logs jusqu’au budget, et deux réponses none omettaient toute référence. En v4.1 les outils ayant déjà fourni leurs observations sont retirés des outils proposés au tour suivant ; les arguments attendus figurent dans les erreurs compactes ; au moins une référence est obligatoire, y compris la preuve de manque pour unknown. Les erreurs v4 restent dans development/diagnostics et le code v4 dans runtime/evidence_llm-v4.py.',
        '', 'Incident de ressources du développement initial : cache de prompts Ollama observé à environ 4531 MiB, swap WSL de 2 Gio rempli, processus modèle à environ 6,5 Gio RSS. Un appel a expiré après 180 s. Le déchargement a indiqué Stopping sans libération immédiate ; le seul serveur du laboratoire et son enfant vérifiés par PID ont ensuite été arrêtés. Une requête en cours a échoué et quatre appels suivants ont échoué faute de serveur. Aucun de ces résultats n’est effacé. L’accumulation de cache est une explication étayée de la pression mémoire ; elle ne prouve pas à elle seule la cause de chaque erreur de catégorie.',
        '', 'Le serveur a été relancé avec les mêmes réglages locaux. Le protocole final décharge puis précharge le modèle avant chaque diagnostic, et le décharge après. Chaque préchargement et état mémoire est enregistré ; son coût est distinct de la latence de diagnostic et également exporté avec celle-ci. Aucun réglage global WSL/Docker ni modèle installé n’est modifié.',
        '', 'A : Llama choisit les consultations. Une source supplémentaire est demandée lorsqu’une distinction substantielle demeure incertaine, sans imposer un nombre de consultations. B : collecte fixe de six sources (logs, tests, patch, services, différences de configuration, recherche historique avec requête neutre), puis une seule interprétation Llama sans outil. Aucun label ni prédiction déterministe ne lui est fourni. Même modèle, digest, schéma final et paramètres.',
        '', 'Les snapshots, références privées, corpus historique, code des politiques, prompt et paramètres sont figés avant scoring dans manifest.json. Labels et noms de scénarios restent dans controller/, hors allowlist. Les politiques déterministes historiques sont inchangées. order.json fixe l’ordre aléatoire des cas et des politiques avant exécution ; les erreurs restent conservées à la reprise. integrity-after.json vérifie le gel et les anciens artefacts.',
        '', '## Appels de développement, distincts du test final','',
        table(['Itération','Modèle','Cas de développement','Variante','Attendu','Brut','Statut','Appels','Secondes'],[[r['iteration'],r['model'],r['name'],r['policy'],r['expected'],r['raw_category'],r['status'],r['tool_calls'],round(r['total_seconds'],2)] for r in devrows]),
        '', 'Qwen demeure suspendu pour le diagnostic principal. Trois cas sont consultés dans chaque itération uniquement pour investiguer le transport des nouvelles références ; ils ne constituent ni une sélection de modèle ni un score de généralisation. Les six cas Llama sélectionnés reproduisent des erreurs d’interprétation, d’abstention et de collecte. Les 19 snapshots ont aussi été rejoués avec les deux politiques déterministes. Les reprises sur les mêmes cas restent des essais de développement apparentés, pas de nouveaux incidents.',
        '', '## Désaccords et origine des cas','',
        table(['Cas','Attendu','Baseline','Agent','Llama A','Collecte fixe + Llama B','Famille','Origine'],[
            [c['name'],c['expected'],*[next((r['scored_category'] for r in rows if r['run_id']==c['run_id'] and r['policy']==p),'missing') for p in POLICIES],c['independent_group'],c['origin']] for c in refs]),
        '', 'Les probes Docker utilisent les images locales, --pull=never et des conteneurs jetables. Les assertions sont réellement exécutées dans Flask avec une queue factice ; leurs six essais ne sont pas six incidents. Les vues masquées, non corrélées et l’instruction trompeuse sont des transformations identifiées avec leurs sources. Le cas sain GET valide uniquement GET. Le parcours sain utilise un vote unique, Redis, le worker, PostgreSQL et le flux Socket.IO ; l’observation directe du vote dans Redis dépend de son temps de consommation, sans pause du worker.',
        '', 'Les deux processus arrêtés sont des conteneurs isolés sans ports publiés. Les services principaux ne sont pas modifiés. Aucune nouvelle restauration applicative n’est revendiquée ; les six restaurations de la campagne WSL précédente restent historiques. Le périmètre testé est un diagnostic en lecture seule, pas une remédiation autonome.',
        '', '## Matrices de confusion et coûts','']
    for s in summary:
        lines += [f"### {s['policy']}",'',table(['Attendu','Prédit','Nombre'],[[c['expected'],c['predicted'],c['count']] for c in s['confusion']]),
            '', table(['Classe','Support','Précision','Rappel'],[[m['category'],m['support'],None if m['precision'] is None else round(m['precision'],3),None if m['recall'] is None else round(m['recall'],3)] for m in s['class_metrics']]),
            '',f"Analyse moyenne hors chargement résiduel : {s['analysis_mean_seconds']:.2f} s ; préchargement moyen : {s['prewarm_mean_seconds']:.2f} s ; diagnostic + préchargement : {s['diagnostic_plus_prewarm_mean_seconds']:.2f} s. Appels invalides : {s['invalid_tool_calls']} ; tokens cumulés prompt/sortie : {s['prompt_tokens_total']}/{s['completion_tokens_total']}. Les tokens incluent les contextes renvoyés à chaque tour, pas des tokens uniques.",'']
    lines += ['## Limites, revue humaine et décision proposée','',
        'Décision : résultats insuffisants pour choisir un gagnant final. Conserver baseline et agent déterministe comme références opérationnelles ; poursuivre l’étude de Llama avec collecte fixe et adaptative. La comparaison A/B teste conjointement une couverture de sources et un contexte de présentation : elle n’isole pas causalement un unique facteur d’orchestration.',
        '', 'La revue humaine des affirmations, des causes et de la pertinence documentaire est non mesurée. [Grille](HUMAN_REVIEW.md) et human-review.csv restent à compléter. Les labels sont des adjudications de mécanismes injectés et du périmètre d’observation, sans historique de production labellisé. Le jeu est petit, apparenté aux cas de développement, artificiellement équilibré et sans prévalence métier. Aucun écart minime ne démontre une supériorité ; aucun seuil métier arbitraire, gain MTTR ou généralisation aux 27 idées.',
        '', 'Avant un vrai pipeline : labels indépendants vérifiés par les responsables, horodatage de disponibilité de chaque source, association commit/artifact/environnement/requête, données expurgées des secrets, évaluation chronologique séparant les familles d’incidents, mesures en mode observation, accès en lecture seule, budgets et procédure d’escalade humaine. Mesurer ensuite délai de diagnostic accepté, temps humain de triage, erreurs de catégorie et abstentions utiles, à partir d’une référence humaine documentée.',
        '', 'Les commandes et le détail des tests logiciels sont dans [EVIDENCE.md](../../../EVIDENCE.md) et ../software-validation.json. Les tests à client simulé vérifient le logiciel et les permissions ; seuls les traces execution_kind=real_ollama constituent des appels modèle.',
        '', f"Exécutions manquantes : {json.dumps(missing)}. Les erreurs de modèle/format sont conservées dans cases.csv et diagnostics/. La validation de préparation et les commandes Docker brutes se trouvent dans controller/executions/.",
        '', 'Protocole utilisé : [outils natifs Ollama](https://docs.ollama.com/capabilities/tool-calling), [API chat et format structuré](https://docs.ollama.com/api/chat).']
    (area/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return dict(cases=len(refs),diagnostics=len(rows),missing=len(missing),summary=summary)


if __name__=='__main__':print(json.dumps(report(),indent=2))
