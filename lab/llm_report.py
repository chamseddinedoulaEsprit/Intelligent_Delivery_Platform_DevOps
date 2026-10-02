"""Score frozen diagnostic cases, retaining invalid model output as failures."""
import csv
import json
from collections import Counter
from .common import read,save,utc


def evaluate_campaign(area):
    config=read(area/'config.json');references=read(area/'controller'/'observed-references.json')
    rows=[];missing=[]
    for index,model in enumerate(config['models']):
        for case in references:
            for policy in ('baseline','agent','llm'):
                path=area/'diagnostics'/str(index)/case['run_id']/f'{policy}.json'
                if not path.exists():
                    missing.append(dict(model=model['name'],run_id=case['run_id'],policy=policy,reason='probe invalid' if not case.get('execution_valid',True) else 'not executed'));continue
                result=read(path)
                valid=policy!='llm' or result.get('status')=='passed' and result.get('schema_valid') and result.get('evidence_valid')
                prediction=result.get('proposed_category');scored=prediction if valid else 'invalid_output'
                provided={'initial.json'}|{t.get('evidence_ref') for t in result.get('tool_trace',[]) if t.get('status')=='passed'}
                bad_refs=result.get('invalid_evidence_references',[])
                restoration=read(case['restoration_source']) if case.get('restoration_source') else {}
                rows.append(dict(model=model['name'],model_digest=model['digest'],cohort=case['cohort'],run_id=case['run_id'],case_name=case['name'],
                    independent_group=case['independent_group'],origin=case['origin'],policy=policy,expected=case['expected'],
                    predicted=scored,raw_predicted=prediction,correct=scored==case['expected'],raw_category_correct=prediction==case['expected'],
                    status=result.get('status','computed'),schema_valid=result.get('schema_valid') if policy=='llm' else None,
                    evidence_valid=result.get('evidence_valid') if policy=='llm' and result.get('schema_valid') else None,
                    observation_count=len(result.get('observations',[])),
                    nonexistent_or_unprovided_refs=sum('Incident' not in b['reason'] and b['reference'] not in provided for b in bad_refs),
                    mismatched_quotes=sum('Incident' not in b['reason'] and b['reference'] in provided for b in bad_refs),
                    unreturned_incident_refs=sum('Incident' in b['reason'] for b in bad_refs),
                    abstained=result.get('abstained',False),tool_calls=result['tool_calls'],invalid_tool_calls=result.get('invalid_tool_calls',0),
                    invalid_evidence_references=len(bad_refs),
                    analysis_seconds=result['duration_seconds'],model_load_seconds=result.get('load_seconds',0),
                    analysis_excluding_load_seconds=result.get('analysis_excluding_load_seconds',result['duration_seconds']),
                    prompt_tokens=result.get('prompt_tokens'),completion_tokens=result.get('completion_tokens'),
                    historical_restoration_seconds=restoration.get('duration_seconds'),historical_restoration_status=restoration.get('status'),
                    trace=str(path.relative_to(area))))
    summaries=[]
    for model in config['models']:
        for cohort in ('known','novel'):
            for policy in ('baseline','agent','llm'):
                selected=[r for r in rows if r['model']==model['name'] and r['cohort']==cohort and r['policy']==policy]
                n=len(selected)
                confusion=Counter((r['expected'],r['predicted']) for r in selected);classes={}
                for category in sorted({r['expected'] for r in selected}|{r['predicted'] for r in selected}):
                    tp=sum(r['expected']==category and r['predicted']==category for r in selected)
                    fp=sum(r['expected']!=category and r['predicted']==category for r in selected)
                    fn=sum(r['expected']==category and r['predicted']!=category for r in selected)
                    classes[category]=dict(support=sum(r['expected']==category for r in selected),tp=tp,fp=fp,fn=fn,
                        precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None)
                summaries.append(dict(model=model['name'],cohort=cohort,policy=policy,cases=n,correct=sum(r['correct'] for r in selected),
                    raw_category_correct=sum(r['raw_category_correct'] for r in selected),accuracy=sum(r['correct'] for r in selected)/n if n else None,
                    classes=classes,confusion=[dict(expected=a,predicted=b,count=c) for (a,b),c in sorted(confusion.items())],
                    ambiguous_cases=sum(r['expected']=='unknown' for r in selected),
                    correct_ambiguous_abstentions=sum(r['expected']=='unknown' and r['correct'] and r['abstained'] for r in selected),
                    wrong_ambiguous=sum(r['expected']=='unknown' and not r['correct'] for r in selected),
                    false_abstentions=sum(r['expected']!='unknown' and r['abstained'] for r in selected),
                    schema_valid_count=sum(r['schema_valid'] is True for r in selected) if policy=='llm' else None,
                    evidence_valid_count=sum(r['evidence_valid'] is True for r in selected) if policy=='llm' else None,
                    invalid_calls=sum(r['invalid_tool_calls'] for r in selected),invalid_refs=sum(r['invalid_evidence_references'] for r in selected),
                    timeouts=sum(r['status']=='timeout' for r in selected),
                    mean_tool_calls=sum(r['tool_calls'] for r in selected)/n if n else None,
                    mean_analysis_seconds=sum(r['analysis_seconds'] for r in selected)/n if n else None,
                    mean_analysis_excluding_load_seconds=sum(r['analysis_excluding_load_seconds'] for r in selected)/n if n else None))
    report=dict(generated_at=utc(),case_count=len(references),rows=rows,summary=summaries,missing=missing,
        conditions=config,scope='Frozen known snapshot replays plus new controlled probes and explicit evidence transformations',
        caveats=['Known nine cases are continuity checks, not unseen evaluation','Ten novel cases are not independent production incidents',
            'Baseline/agent repeated in each model block; never count those repeats as additional independent cases',
            'Classification rules are unchanged; all policies receive identical bounded per-case views and corpus',
            'Shared text projection can change the signature baseline relative to historical full logs; continuity scores are not exact replay of full historical input',
            'Model order is blocked to avoid GPU thrashing; policy and case order randomized with recorded seeds',
            'One measurement per model/case/policy; no statistical significance claim',
            'Invalid schema/reference/model execution failures count as invalid_output, never rewarded as unknown',
            'A valid quote is evidence delivery/integrity, not causal truth; human review required',
            'Historical restoration durations are reused records, not resolutions by any current policy',
            'No new model download, paid API, production performance, human MTTR gain or supervised model validation'])
    save(area/'evaluation.json',report)
    with (area/'cases.csv').open('w',encoding='utf-8',newline='') as out:
        fields=list(rows[0]) if rows else ['run_id','policy'];writer=csv.DictWriter(out,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    with (area/'human-review.csv').open('w',encoding='utf-8',newline='') as out:
        fields=['model','cohort','run_id','policy','trace','reviewer','retrieval_relevance_0_2','causal_support_0_2','unsupported_claims','contradictions_considered','abstention_appropriate','notes']
        writer=csv.DictWriter(out,fieldnames=fields);writer.writeheader()
        for r in rows:writer.writerow({k:r[k] for k in fields if k in r})
    (area/'HUMAN_REVIEW.md').write_text('''# Grille de revue humaine

Remplir human-review.csv après consultation des traces et preuves, puis des références du contrôleur. Aucun score n’est prérempli.

- Pertinence documentaire : 0 hors sujet, 1 partiellement utile, 2 directement utile ; laisser vide si aucun document retrouvé.
- Appui causal : 0 unsupported/contredit, 1 compatible mais non discriminant, 2 mécanisme soutenu par plusieurs observations concordantes. Une citation valide ne vaut pas causalité démontrée.
- Compter les affirmations sans preuve, noter les contradictions ignorées et la pertinence de l’abstention.
- Relire les cas contradictoires : leurs observations proviennent volontairement de contextes différents ; aucune cause unique du target n’est attestée.
- Pour une comparaison humaine/MTTR, préparer une étude indépendante chronométrée ; ce laboratoire ne mesure aucun gain humain.
''',encoding='utf-8')
    lines=['# Comparaison locale Ollama / politiques DevOps','',f"Généré : {report['generated_at']}",'',
        'Les 9 cas connus rejouent des observations historiques. Les 10 cas nouveaux sont des probes exécutés ou des transformations de preuves explicitement contrôlées. Aucun résultat en production revendiqué.',
        'Les réponses LLM invalides sont des échecs, sans substitution par une politique déterministe. Les nombres corrects ci-dessous exigent catégorie correcte, schéma valide et références réellement fournies.',
        '', '| Modèle | Cohorte | Politique | Corrects / cas | Catégorie brute correcte | Schéma valide | Références valides | Appels invalides | Références invalides | Timeouts | Appels moyens | Analyse moyenne (s) |',
        '|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for s in summaries:
        schema=s['schema_valid_count'] if s['schema_valid_count'] is not None else 'n/a'
        evidence=s['evidence_valid_count'] if s['evidence_valid_count'] is not None else 'n/a'
        calls=round(s['mean_tool_calls'],3) if s['mean_tool_calls'] is not None else 'n/a'
        seconds=round(s['mean_analysis_seconds'],3) if s['mean_analysis_seconds'] is not None else 'n/a'
        lines.append(f"| {s['model']} | {s['cohort']} | {s['policy']} | {s['correct']}/{s['cases']} | {s['raw_category_correct']} | {schema} | {evidence} | {s['invalid_calls']} | {s['invalid_refs']} | {s['timeouts']} | {calls} | {seconds} |")
    lines+=['','## Modèles réellement installés et exécutés','']
    for model in config['models']:lines.append(f"- `{model['name']}` : digest `{model['digest']}`, aller-retour natif vérifié avant évaluation. Traces de chargement dans warmup/ et paramètres figés dans config.json.")
    lines+=['',f"Serveur : `{config['base_url']}`. Paramètres : `{config['options']}` ; budget {config['budget']} ; délai {config['timeout']} s ; taille maximale d’un résultat {config['max_result_chars']} caractères.",
        f"Prompt : `{config['prompt_version']}` ; SHA-256 `{config['prompt_sha256']}`.",
        'Le chargement préalable du modèle est enregistré séparément. Les load_duration résiduels figurent dans chaque trace ; analysis_excluding_load_seconds est aussi exporté. Les ordres réels sont enregistrés dans order.json.',
        '', '## Effectifs, confusion et abstentions','']
    lines+=['','Les fichiers ont une projection textuelle commune de 3500 caractères, identique pour les trois politiques. Les résultats connus ne doivent donc pas être confondus avec les scores des logs historiques complets. Les citations inexistantes, non fournies, les extraits mal attribués et les IDs documentaires inventés sont distingués dans cases.csv. Une réponse JSON mal formée ne reçoit pas un crédit de références valides.','']
    for s in summaries:
        lines+=['',f"### {s['model']} / {s['cohort']} / {s['policy']}",'',
            '| Attendu | Prédit | Effectif |','|---|---|---:|']
        for cell in s['confusion']:lines.append(f"| {cell['expected']} | {cell['predicted']} | {cell['count']} |")
        lines+=['','| Classe | Support | Précision | Rappel |','|---|---:|---:|---:|']
        for category,v in s['classes'].items():lines.append(f"| {category} | {v['support']} | {v['precision']} | {v['recall']} |")
        lines.append(f"Abstentions correctes sur cas ambigus : {s['correct_ambiguous_abstentions']}/{s['ambiguous_cases']} ; erreurs sur cas ambigus : {s['wrong_ambiguous']} ; abstentions sur cas discriminables : {s['false_abstentions']}.")
    lines+=['','## Erreurs conservées','', '| Modèle | Cohorte | Cas | Politique | Attendu | Prédit | Statut | Trace |','|---|---|---|---|---|---|---|---|']
    for r in rows:
        if not r['correct']:lines.append(f"| {r['model']} | {r['cohort']} | {r['case_name']} | {r['policy']} | {r['expected']} | {r['raw_predicted']} | {r['status']} | [{r['run_id']}]({r['trace']}) |")
    lines+=['','## Origine et portée de chaque cas','', '| Cas | Cohorte | Origine | Groupe apparenté |','|---|---|---|---|']
    for c in references:lines.append(f"| {c['name']} | {c['cohort']} | {c['origin']} | {c['independent_group']} |")
    lines+=['','Les probes Docker sont des conteneurs jetables utilisant les images existantes : résolution npm, client pg et requêtes Flask dans le réseau du laboratoire. Ils ne simulent pas tous un déploiement complet. Les tests de contrats utilisent une queue factice. Les vues masquées, contradictoires et l’instruction de log sont des transformations explicitement injectées.',
        'Les services principaux restent inchangés ; ces probes ne constituent pas de nouvelles restaurations applicatives. Les 6 restaurations du rapport WSL précédent restent des observations historiques distinctes.',
        '', '## Blocages et exécutions manquantes','']
    lines += [f"- {m}" for m in missing] or ['Aucune exécution manquante.']
    lines+=['','## Revue humaine et limites','']+['- '+c for c in report['caveats']]
    lines+=['','Pertinence documentaire et affirmations causales : non mesurées. Grille : [HUMAN_REVIEW.md](HUMAN_REVIEW.md), cases à remplir dans human-review.csv.',
        'Protocole natif : [documentation Ollama](https://docs.ollama.com/capabilities/tool-calling). Format et compteurs : [API chat](https://docs.ollama.com/api/chat).']
    (area/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return dict(status='reported',rows=len(rows),cases=len(references),summary=summaries,missing=missing)
