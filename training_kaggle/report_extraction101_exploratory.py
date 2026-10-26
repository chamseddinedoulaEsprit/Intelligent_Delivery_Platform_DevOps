"""Report only completed exploratory base evaluations; no test data or inference."""
import argparse
import collections
import json
import importlib.metadata
from pathlib import Path
import numpy as np
from training_kaggle.extraction101_eval_common import load_dev,summary,score,sha,METRICS,SEED

def paired(records_a,records_b):
    aa={r['id']:r for r in records_a};bb={r['id']:r for r in records_b}
    if set(aa)!=set(bb):raise ValueError('Unpaired comparison')
    groups=sorted(set(r['project'] for r in aa.values()));ns=[];sums=[]
    for project in groups:
        ids=[k for k,r in aa.items() if r['project']==project];ns.append(len(ids))
        sums.append([sum(aa[k]['metrics'][m]-bb[k]['metrics'][m] for k in ids) for m in METRICS])
    picks=np.random.default_rng(SEED).integers(0,len(groups),size=(10000,len(groups)))
    sims=np.array(sums)[picks].sum(axis=1)/np.array(ns)[picks].sum(axis=1)[:,None]
    return {m:{'mean_difference':sum(aa[k]['metrics'][m]-bb[k]['metrics'][m] for k in aa)/len(aa),
               'project_bootstrap_95':[float(v) for v in np.quantile(sims[:,i],[.025,.975])]} for i,m in enumerate(METRICS)}
def pct(x):return f'{100*x:.1f} %'
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--data',required=True);ap.add_argument('--artifacts',required=True)
    a=ap.parse_args();out=Path(a.artifacts)
    if (out/'rapport-etapes3-4.md').exists():raise FileExistsError('Report already frozen')
    dev,_=load_dev(a.data);devrows=dev['train']+dev['val'];ids={r['id'] for r in devrows}
    baseline=json.loads((out/'baselines/results.json').read_text(encoding='utf-8'))
    bp=[json.loads(s) for s in (out/'baselines/predictions.jsonl').read_text(encoding='utf-8').splitlines()]
    tokens=json.loads((out/'token-lengths-v2.json').read_text(encoding='utf-8'));eligible={r['id'] for r in tokens['rows'] if r['joint_eligible']}
    model_results=json.loads((out/'model-results.json').read_text(encoding='utf-8'));models={}
    for model in ('llama','qwen'):
        records=[json.loads(p.read_text(encoding='utf-8')) for p in (out/'model-generations'/model).glob('*.json')]
        if {r['id'] for r in records}!=ids:raise ValueError('Incomplete or unexpected generation cohort')
        models[model]=records
    conditions={scope:{} for scope in ('val','cv_oof')}
    for scope in conditions:
        for method in sorted({r['method'] for r in bp if r['scope']==scope}):conditions[scope][method]=[r for r in bp if r['scope']==scope and r['method']==method]
        for model,records in models.items():conditions[scope][model]=[r for r in records if scope=='cv_oof' or r['original_partition']=='val']
    aggregate={scope:{name:summary(records) for name,records in methods.items()} for scope,methods in conditions.items()}
    common={scope:{name:summary([r for r in records if r['id'] in eligible]) for name,records in methods.items()} for scope,methods in conditions.items()}
    paired_results={scope:{'llama_minus_qwen':paired([r for r in methods['llama'] if r['id'] in eligible],[r for r in methods['qwen'] if r['id'] in eligible]),
                          **{m+'_minus_tfidf':paired([r for r in methods[m] if r['id'] in eligible],
                                                   [r for r in methods['tfidf_logistic_lines'] if r['id'] in eligible]) for m in ('llama','qwen')}} for scope,methods in conditions.items()}
    failures=[];health={}
    for model,records in models.items():
        counts=collections.Counter(r['status'] for r in records);reasons=collections.Counter();lengths=collections.Counter()
        for r in records:
            for attempt in r['attempts']:
                response=attempt.get('response',{});guard=attempt.get('guard',{})
                if guard.get('reason'):reasons[guard['reason']]+=1
                stop=response.get('done_reason','unknown');lengths[stop]+=1
                if guard.get('status')=='rejected_by_guard' or attempt.get('error'):
                    failures.append({'model':model,'id':r['id'],'project':r['project'],'partition':r['original_partition'],
                                     'attempt':attempt['attempt'],'reason':guard.get('reason') or attempt.get('error'),
                                     'generated_tokens':response.get('eval_count'),'stop_reason':stop,
                                     'limit_reached':stop=='length' or response.get('eval_count',0)>=512})
        health[model]={'counts':dict(counts),'rejection_reasons_per_attempt':dict(reasons),'stop_reasons_per_attempt':dict(lengths)}
    oracle=common['cv_oof']['oracle_line_envelope']['char_f1']['mean']
    best=max(('llama','qwen'),key=lambda m:common['cv_oof'][m]['char_f1']['mean'])
    best_f1=common['cv_oof'][best]['char_f1']['mean'];headroom=1.-best_f1
    findings={'all_development':aggregate,'joint_eligible':common,'paired_project_bootstrap':paired_results,'health':health,
              'rejections_and_transport_errors':failures,'best_apparent_model_cv_f1':best,
              'headroom_to_annotation_oracle_char_f1':headroom,'headroom_to_line_oracle_char_f1':oracle-best_f1,
              'status':'exploratory_never_demonstrated','test_opened':False,
              'kaggle_notebook_prepared':False,'model_results_sha256':sha(out/'model-results.json')}
    (out/'comparaison-exploratoire.json').write_text(json.dumps(findings,ensure_ascii=False,indent=2),encoding='utf-8')
    hardware=json.loads((out/'hardware-memory.json').read_text(encoding='utf-8'))
    report='''# Étapes 3–4 — Extraction 1.01 — 13 octobre 2026

[FAIT] Statut **exploratoire**, modèles **prototypes**. Le résultat ne pourra jamais être qualifié de « démontré ». Aucun fine-tuning, aucun notebook Kaggle préparé, aucune intégration modifiée. 1.04 demeure arrêté. L'ancien corpus synthétique et Workflow Failure ne sont pas utilisés. Les 21 cas test n'ont pas été ouverts ; seule leur empreinte enregistrée dans le manifeste est référencée.

[FAIT] Le registre additif `registre-addendum.json` conserve les volumes 112 train / 20 val / 21 test et le biais de position : **69/153 passages dans le dernier dixième**. Les 132 cas train+val forment la cohorte de développement. Les résultats ne mesurent pas une généralisation à la production.

## Méthode et baselines

[FAIT] Métriques : span exact, F1 caractères, passage gold entièrement contenu. Les scores invalides, abstentions et non-évaluables comptent zéro. Bootstrap par projet : 10 000 tirages, IC percentile 95 %. Cinq plis extérieurs par projet sur train+val ; TF-IDF et LR ajustés dans chaque train extérieur. Choix de N à l'intérieur de chaque pli sur des projets distincts du pli extérieur. Le score val de N choisi sur val est optimiste ; il ne remplace pas les prédictions extérieures.

'''
    report+=f"[FAIT] N choisi sur les 20 val : **{baseline['tail_n_val']} dernières lignes**. TF-IDF par ligne, mots 1–2 grammes, min_df=2, 30 000 features maximum ; LR C=1, classes équilibrées, seed 42. La première ligne d'erreur utilise le motif fermé documenté.\n\n"
    report+='''[FAIT] `delivery_agents.operations.classify` retourne une famille et des IDs, sans span : baseline d'extraction non applicable, aucune logique modifiée ni dupliquée. Les deux oracles ne sont pas des modèles : annotation oracle=100 % par définition ; enveloppe de lignes oracle=meilleure enveloppe déterminée à partir du gold, utile pour la granularité.

## Résultats sur la cohorte complète

'''
    for scope in ('val','cv_oof'):
        report+=f"[FAIT] {'Validation (20 cas / 6 projets)' if scope=='val' else 'Validation croisée : 132 prédictions extérieures / 38 projets'}. IC bootstrap par projet entre crochets.\n\n"
        report+='| Condition | Span exact | F1 caractères [IC 95 %] | Passage contenu |\n| --- | ---: | --- | ---: |\n'
        for name,result in aggregate[scope].items():
            ci=result['char_f1']['project_bootstrap_95']
            report+=f"| {name} | {pct(result['exact_span']['mean'])} | {result['char_f1']['mean']:.3f} [{ci[0]:.3f}, {ci[1]:.3f}] | {pct(result['gold_contained']['mean'])} |\n"
        report+='\n'
    report+='''## Longueurs et comparaison sur les mêmes entrées admissibles

[FAIT] Tokenizers construits à partir des vocabulaires/merges des GGUF servis. Qwen concorde avec le tokenizer officiel de la révision cdbee75f17c01a7cc42f958dc650907174af0554 sur les 132 prompts. Les deux contrôles hors cohorte concordent avec prompt_eval_count. Correction technique du BOS Llama documentée ; ancien contrôle échoué conservé, sans génération de cohorte avant correction.

'''
    for model,s in tokens['summary'].items():report+=f"[FAIT] {model} : prompt {s['prompt_min']}–{s['prompt_max']} tokens ; {s['ineligible']} cas dépassent le budget commun prompt+512≤8192.\n\n"
    report+=f"[FAIT] Intersection admissible : **{len(eligible)}/132**, dont {sum(r['id'] in eligible for r in dev['val'])}/20 val. Les autres cas restent dans la cohorte et comptent zéro pour les deux bases. Tous les logs avaient déjà été tronqués à 12 000 caractères lors de la construction ; aucune nouvelle troncature. Le CSV donne les longueurs de chaque cas, jamais celles du test.\n\n"
    report+='[FAIT] Dans le train original : 105/112 entrées tiennent pour Llama, 76/112 pour Qwen, et 73/112 pour les deux. Les 112 exemples acceptés en exploratoire ne sont donc pas tous utilisables avec ce budget de contexte. Toute décision ultérieure de fine-tuning devra tenir compte du volume effectivement admissible ; aucune augmentation de limite ni reconstruction n’est décidée ici.\n\n'
    for scope in ('val','cv_oof'):
        report+=f"[FAIT] Sous-ensemble commun admissible — {scope}. Aucun réglage supplémentaire sur ce sous-ensemble.\n\n| Condition | Cas | Span exact | F1 caractères | Passage contenu |\n| --- | ---: | ---: | ---: | ---: |\n"
        for name,result in common[scope].items():report+=f"| {name} | {result['n']} | {pct(result['exact_span']['mean'])} | {result['char_f1']['mean']:.3f} | {pct(result['gold_contained']['mean'])} |\n"
        report+='\n'
    report+='''[FAIT] Bases zero-shot : une prédiction conservée par modèle/cas, réutilisée pour val et le pli extérieur. Aucun entraînement ni réglage du prompt sur les plis. Il ne s'agit pas de cinq générations indépendantes par cas. Les résultats par projet et les IC de toutes les métriques sont dans comparaison-exploratoire.json.

## Conformité, références et rejets

'''
    for model,r in model_results['results'].items():
        c=r['all_development_compliance'];report+=f"[FAIT] {model} : {c['attempted']} cas tentés sur {c['cases']}. JSON premier essai {c['json_ok_first']}/{c['attempted']}, après retry éventuel {c['json_ok_final']}/{c['attempted']}. Schéma final {c['schema_ok_final']}/{c['attempted']}, références finales {c['references_ok_final']}/{c['attempted']}. Statuts : {json.dumps(health[model]['counts'],ensure_ascii=False)}.\n\n"
    report+='''[FAIT] Un seul retry de format/référence est autorisé et archivé ; aucun JSON réparé. Une citation est acceptée seulement si présente exactement une fois. Un span de lignes valide ne prouve pas qu'il désigne le bon passage. L'abstention est distincte d'un rejet. Ce corpus ne contient que des réponses attendues : il ne permet pas d'évaluer les abstentions justifiées sur des cas négatifs.

[FAIT] Le détail des rejets par tentative, tokens générés et motifs d'arrêt figure dans comparaison-exploratoire.json ; les requêtes et réponses intégrales sont dans model-generations/. Les non-évaluables ne sont pas des sorties générées et n'ont pas de motif d'arrêt inventé.

## Comparaisons appariées exploratoires

| Comparaison sur le sous-ensemble commun, CV | Différence F1 caractères | IC 95 % par projet |
| --- | ---: | --- |
'''
    for name,d in paired_results['cv_oof'].items():
        f=d['char_f1'];lo,hi=f['project_bootstrap_95'];report+=f"| {name} | {f['mean_difference']:+.3f} | [{lo:+.3f}, {hi:+.3f}] |\n"
    report+='''
[INTERPRÉTATION] Un intervalle contenant zéro n'établit ni un avantage ni une équivalence formelle. Même un intervalle excluant zéro reste exploratoire ici. Les observations de plusieurs cas d'un dépôt sont corrélées ; le bootstrap groupe les dépôts mais ne supprime pas l'incertitude du petit corpus ou le chevauchement des trains de CV.

## Ressources et latences locales

'''
    report+=f"[FAIT] GPU détecté : {hardware['gpu']}. RAM Windows mesurée : {hardware['windows_memory_bytes']['total']/2**30:.2f} Gio ; ce n'est pas une mesure de la limite RAM WSL.\n\n"
    for model,r in model_results['results'].items():
        mem=hardware['models'][model];lat=r['latency_wall_seconds'];report+=f"[FAIT] {model} : poids quantifiés {mem['weights_bytes_observed']/2**30:.2f} Gio. Latence locale par cas tenté, retries compris : médiane {lat['median']:.2f} s, P90 {lat['p90']:.2f} s, n={lat['n']}. Les premiers chargements sont enregistrés séparément dans les contrôles techniques et les réponses API.\n\n"
        low,high=mem['estimated_total_GiB'];report+=f"[INTERPRÉTATION] {model} : mémoire totale estimée {low:.2f}–{high:.2f} Gio à 8192 tokens, incluant KV float16 et 0,5–1,5 Gio de surcoût estimé. Ce n'est ni un pic mesuré ni de la VRAM seule. Les observations /api/ps par génération montrent la répartition effective ; elles ne constituent pas un profilage du pic mémoire du processus.\n\n"
    report+='''[FAIT] Deux bases Ollama Q4_K_M, sans adaptateur. Qwen : blob conforme à la conversion de la révision HF épinglée. Llama : identité par digest/blob du modèle servi ; commit HF exact inconnu. Les scores locaux ne se transfèrent pas à HF NF4 ni à une future fusion/quantification.

## Marge pour un fine-tuning et point d'arrêt

'''
    report+=f"[FAIT] Sur les {len(eligible)} cas communs en CV, meilleur F1 moyen apparent : {best}={best_f1:.3f} ; annotation oracle=1 ; écart={headroom:.3f}. L'enveloppe de lignes oracle vaut {oracle:.3f}, soit un écart de {oracle-best_f1:.3f}. Les modèles et la baseline de position sont comparés aux mêmes IDs ; les résultats complets incluent les échecs dus au budget de contexte.\n\n"
    if headroom>0:
        report+='[INTERPRÉTATION] Une marge apparente d’extraction subsiste sous le plafond sur les cas admissibles. Cela ne montre pas qu’un fine-tuning la comblera : abstentions excessives, prompt, granularité des spans, annotations et position peuvent expliquer une partie des erreurs. Les dépassements de contexte ne sont pas corrigés par le fine-tuning. Le choix de poursuivre, et du modèle, reste utilisateur.\n\n'
    else:report+='[INTERPRÉTATION] Aucune marge apparente sous le plafond de lignes n’est observée avec cette mesure. Aucun notebook de fine-tuning à préparer sur ce constat.\n\n'
    report+='''[FAIT] Aucun notebook Kaggle préparé. Statut final : exploratoire/prototype. Ne pas affirmer expertise, causalité, précision en production, efficacité de l'abstention sur des négatifs, équivalence HF/Ollama, ou avantage « démontré ». Contamination possible du benchmark public ; biais de position et petits groupes conservés. Arrêt après les étapes 3–4, en attente du choix utilisateur.

## Reproduction

```powershell
python -m unittest discover -s tests_extraction101 -v
python -m training_kaggle.evaluate_extraction101_baselines --data data/1_01 --out artifacts/extraction101-baselines-reproduction
```

[FAIT] Le premier contrôle est sans réseau et sans partition test. Les baselines sont reproductibles avec les versions archivées. Ne pas relancer les générations pour reproduire ce rapport : reprendre les sorties conservées. Le script report_extraction101_exploratory reconstruit les calculs à partir des fichiers, sans génération ; copier les artefacts dans un dossier nouveau et retirer de cette copie les deux fichiers de rapport produits avant de le lancer. Les commandes, scripts, empreintes et corrections sont archivés dans le manifeste.
'''
    (out/'rapport-etapes3-4.md').write_text(report,encoding='utf-8')
    print(json.dumps({'best_apparent_model':best,'common_cases':len(eligible),'best_cv_f1':best_f1,'line_oracle_cv_f1':oracle,
                      'headroom':headroom,'test_opened':False,'status':'exploratory_never_demonstrated'},indent=2))

if __name__=='__main__':main()
