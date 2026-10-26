"""Apply the user decision after validation; never open the final test."""
import argparse
import collections
import json
from pathlib import Path
import numpy as np
from training_kaggle.extraction101_eval_common import summary,sha,load_dev

def stats(rows):
    attempts=[r for r in rows if r.get('attempts')];counts=dict(collections.Counter(r['status'] for r in rows))
    first=sum(r['attempts'][0].get('guard',{}).get('json_ok',False) for r in attempts)
    last=sum(r['attempts'][-1].get('guard',{}).get('json_ok',False) for r in attempts)
    refs=sum(r['attempts'][-1].get('guard',{}).get('references_ok',False) for r in attempts)
    accepted=counts.get('candidate_accepted',0);abstain=counts.get('model_abstained',0)
    dev={r['id']:r for r in load_dev('data/1_01')[0]['val']};quotes_present=0;quotes_count=0
    for row in attempts:
        try:value=json.loads(row['attempts'][-1].get('response',{}).get('response',''))
        except (ValueError,TypeError):continue
        quote=value.get('quote') if isinstance(value,dict) else None
        if isinstance(quote,str) and quote:
            quotes_count+=1;quotes_present+=int(quote in dev[row['id']]['input']['log'])
    latency=[sum(a.get('wall_seconds',0) for a in r['attempts']) for r in attempts]
    return {'counts':counts,'json_first':first,'json_final':last,'refs_final':refs,'attempted':len(attempts),
            'json_fraction_all20':last/20,'refs_fraction_all20':refs/20,'coverage_all20':accepted/20,'abstention_all20':abstain/20,
            'json_fraction_attempted':last/len(attempts) if attempts else None,
            'nonempty_quotes_final':quotes_count,'quotes_present_in_log_final':quotes_present,
            'latency_median_s':float(np.median(latency)) if latency else None,
            'latency_p90_s':float(np.quantile(latency,.9)) if latency else None,'metrics':summary(rows)}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--artifacts',required=True);a=ap.parse_args();p=Path(a.artifacts);out=p/'finish-validation'
    assert (out/'complete.json').exists(),'Validation not complete'
    assert not (out/'decision.json').exists(),'Decision already frozen'
    q=json.loads((out/'qwen-val-results.json').read_text(encoding='utf-8'));ld=json.loads((out/'llama-val-results.json').read_text(encoding='utf-8'));l=ld['rows']
    assert len(q)==len(l)==20 and {r['id'] for r in q}=={r['id'] for r in l}
    baseline=json.loads((p/'baselines/results.json').read_text(encoding='utf-8'));tf=baseline['results']['val']['tfidf_logistic_lines']['char_f1']['mean']
    results={'llama':stats(l),'qwen':stats(q)};case1=[]
    for model,d in results.items():
        if d['metrics']['char_f1']['mean']>=tf and d['refs_fraction_all20']>=.90 and d['coverage_all20']>=.70:case1.append(model)
    if case1:case=1;selected=max(case1,key=lambda m:results[m]['metrics']['char_f1']['mean'])
    elif results['qwen']['json_fraction_all20']>=.8:case=2;selected='qwen'
    else:case=3;selected='tfidf_logistic_lines'
    decision={'case':case,'selected':selected,'validation_results':results,'tfidf_f1_val':tf,
              'tfidf_f1_project_cv':baseline['results']['cv_oof']['tfidf_logistic_lines']['char_f1']['mean'],
              'llama_runtime_reliability':'non fiable sur le PC cible' if ld['unreliable_on_target_pc'] else 'one correction completed; exploratory only',
              'test_opened':False,'status':'prototype exploratoire','result_never_demonstrated':True,
              'adapter_found':False,'final_test_evaluation':'blocked: no identified 1.01 adapter or training logs'}
    (out/'decision.json').write_text(json.dumps(decision,ensure_ascii=False,indent=2),encoding='utf-8')
    report='''# Rapport étape 4 — 1.01 — 13 octobre 2026

[FAIT] Statut **prototype exploratoire** ; aucun résultat ne pourra être qualifié de démontré. Corpus LogChunks CC BY 4.0, 112 train / 20 val / 21 test. Biais de position : 69/153 passages dans le dernier dixième. 1.04 arrêté, aucune source admissible (licence ou cible manquante). Test fermé ; aucun entraînement ou installation.

[FAIT] Le protocole et la règle utilisateur sont gelés avant la fin de validation. Les deux modèles utilisent les mêmes 20 cas et métriques ; abstentions, rejets, transport et dépassements de contexte valent zéro. Tous les ratios principaux ont pour dénominateur 20 ; les ratios sur tentatives sont aussi fournis. Il ne faut pas confondre JSON valide et sortie acceptée.

| Modèle | JSON premier/final | Références finales | Couverture | Abstention | F1 caractères [IC 95 % projet] | Latence médiane/P90 |
| --- | --- | --- | --- | --- | --- | --- |
'''
    for model,d in results.items():
        f=d['metrics']['char_f1'];lo,hi=f['project_bootstrap_95']
        report+=f"| {model} | {d['json_first']}/20 ; {d['json_final']}/20 | {d['refs_final']}/20 | {d['coverage_all20']:.0%} | {d['abstention_all20']:.0%} | {f['mean']:.3f} [{lo:.3f}, {hi:.3f}] | {d['latency_median_s']:.1f}/{d['latency_p90_s']:.1f} s |\n"
    f=baseline['results']['val']['tfidf_logistic_lines']['char_f1'];lo,hi=f['project_bootstrap_95']
    report+=f"\n[FAIT] TF-IDF-lignes : F1 val {tf:.3f} [{lo:.3f}, {hi:.3f}] ; validation croisée par projet {decision['tfidf_f1_project_cv']:.3f}. Bootstrap par projet 10 000 tirages, 6 projets val, IC descriptifs exploratoires. Les 20 IDs sont les mêmes ; les modèles n'utilisent que 18 entrées admissibles en commun et les 2 autres comptent zéro. Aucun nouveau découpage ni réglage test.\n\n"
    for model,d in results.items():report+=f"[FAIT] {model}, statuts : {json.dumps(d['counts'])}. JSON final sur tentatives : {d['json_final']}/{d['attempted']}.\n\n"
    for model,d in results.items():report+=f"[FAIT] {model} : citations non vides finales {d['nonempty_quotes_final']}, dont {d['quotes_present_in_log_final']} présentes littéralement dans le log. Ce contrôle textuel est distinct du garde-fou : une citation présente peut accompagner un mode de sortie interdit et donc un rejet.\n\n"
    report+=f"[FAIT] Correction Llama unique : num_ctx={json.loads((out/'frozen-plan.json').read_text())['llama_num_ctx']}, keep_alive=30m, timeout=600s, requêtes séquentielles, un retry de transport ; seuls les 8 dossiers initialement en erreur sont concernés. Cas corrigés tentés : {ld['correction_cases_attempted']} ; non tentés après arrêt : {ld['correction_cases_not_attempted_after_stop']}. Diagnostic : **{decision['llama_runtime_reliability']}**. Aucune seconde correction. Qwen reprend seulement les dossiers val manquants, mêmes paramètres figés.\n\n"
    report+='''[FAIT] Les sorties anciennes et les nouvelles tentatives sont conservées séparément. Les ratios et latences de Llama ci-dessus utilisent les résultats corrigés quand disponibles, les originaux sinon ; le coût de la première campagne ne doit pas être effacé. Les requêtes, durées, tokens et motifs d'arrêt sont archivés. La validité d'une référence ne prouve pas la pertinence du passage. Aucune référence rejetée n'est réparée.

[FAIT] GPU RTX 3050 Laptop 4 Go, RAM Windows 15,19 Gio. Observations de chargement Ollama initiales : Llama ~6,15 Go total /2,23 Go VRAM ; Qwen ~3,82 Go total /2,29 Go VRAM. Pas de mesure de pic. Les observations par cas sont archivées.

[INTERPRÉTATION] À contexte 8192, mémoire estimée poids+KV float16+surcoût : Llama 6,08–7,08 Gio ; Qwen 3,95–4,95 Gio. Ce ne sont pas des promesses de résidence GPU. La correction Llama utilise un contexte différent, décrit ci-dessus. Les bases sont des GGUF Q4_K_M locaux ; cela n'est pas équivalent à HF NF4.

'''
    report+=f"[FAIT] **Cas {case} retenu**, modèle/solution désigné : {selected}.\n\n"
    if case==2:
        report+='[FAIT] Les critères de performance/couverture du cas 1 ne sont pas satisfaits, tandis que Qwen atteint le seuil JSON de 80 %. La règle demande une préparation de fine-tuning exploratoire ; elle ne démontre aucune amélioration future.\n\n'
    elif case==1:report+='[FAIT] Au moins une base satisfait F1≥TF-IDF, références≥90 % et couverture≥70 % : aucun entraînement. Plan d’intégration à proposer, sans édition de l’application.\n\n'
    else:report+='[FAIT] Cas 3 : données insuffisantes, LLM de base non adapté. Solution désignée : TF-IDF-lignes avec validation de références ; aucun entraînement. Plan d’intégration non appliqué.\n\n'
    report+='''[INCONNU] Aucun adaptateur 1.01 ni journal de run retrouvé dans artifacts/ ; aucun dossier précis fourni après clarification. La phase annoncée « Kaggle terminé » ne peut pas être vérifiée : hash du dataset, seed, versions, révision et sur-apprentissage inconnus. L'adaptateur historique synthétique est interdit et n'est pas substitué.

[FAIT] L'évaluation finale unique des 21 tests, l'analyse d'un avantage d'adaptateur, les 10 logs hors distribution, la fusion/GGUF et l'intégration ne sont pas exécutés. Le test reste fermé afin de conserver son usage unique pour la comparaison complète. Aucun modèle choisi n'est activé dans l'application.

[INTERPRÉTATION] Limites : petite validation, biais de position, contamination possible de LogChunks, corrélation par dépôt, contextes trop longs et tâche différente du profil de classification ancien. Les intervalles ne rendent aucun résultat démontré. L'anomalie SHA256 de l'ancien corpus synthétique reste une limite de traçabilité, sans réutilisation.

## Reproduction

```powershell
python -m unittest discover -s tests_extraction101 -v
python -m training_kaggle.evaluate_extraction101_baselines --data data/1_01 --out artifacts/extraction101-baselines-reproduction
```

[FAIT] Ne pas relancer les générations pour reproduire les scores. Les sorties val et fichiers decision.json contiennent les données calculées ; leurs hashes sont dans le manifeste. Le script close_extraction101_stage4 peut recalculer dans une copie neuve en l'absence de son fichier decision.json. Aucune commande d'installation exécutée.
'''
    (out/'rapport-etape4.md').write_text(report,encoding='utf-8')
    print(json.dumps({'case':case,'selected':selected,'results':{m:{'f1':d['metrics']['char_f1']['mean'],'json':d['json_fraction_all20'],'refs':d['refs_fraction_all20'],'coverage':d['coverage_all20']} for m,d in results.items()},'test_opened':False},indent=2))

if __name__=='__main__':main()
