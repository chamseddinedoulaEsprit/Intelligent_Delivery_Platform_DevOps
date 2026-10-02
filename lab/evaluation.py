"""Controller-side scoring. Hidden references never enter the diagnostic view."""
import csv
import json
import math
from collections import Counter
from .common import PRIVATE,RUNS,RESULTS,BATCH,read,save,utc
from .agent import ReadOnlyTools,text


def eligibility(ref,run):
    if ref.get('excluded_reason'):return False,ref['excluded_reason']
    name=ref['scenario'];phase=run.get('failure_phase');status=run['status']
    if status=='blocked' or phase in ('environment','verification'):return False,'environment/verification prevented target execution'
    if name=='incomplete':return status=='unknown','intentionally incomplete observed case'
    if name in ('healthy','slow-stage'):return status=='passed','requires successful complete application journey'
    if name in ('failing-test','flaky-test'):
        attempts=read(RUNS/run['run_id']/'view'/'tests.json').get('attempts',[])
        actual=bool(attempts) and all(a.get('actual_handler_contract_passed') is True for a in attempts)
        return phase=='tests' and status=='failed' and actual,'requires actual handler contract success plus controlled assertion failure'
    if name=='bad-dependency':
        entries=read(RUNS/run['run_id']/'view'/'run_logs.json')['entries']
        s=text(entries)
        return phase=='build' and any(x in s for x in ('No matching distribution','Could not find a version')),'requires actual dependency-resolution failure'
    return phase=='application' and status=='failed','requires observed application failure after deployment'


def evaluate():
    rows=[];excluded=[];capability_validation=[];executions=[]
    for f in sorted((PRIVATE/'references').glob('*.json')):
        ref=read(f);rid=ref['run_id'];folder=RUNS/rid
        if BATCH and ref.get('batch')!=BATCH:continue
        if not (folder/'pipeline.json').exists():continue
        run=read(folder/'pipeline.json');valid,reason=eligibility(ref,run)
        restoration=read(folder/'restoration.json') if (folder/'restoration.json').exists() else {}
        executions.append(dict(run_id=rid,scenario=ref['scenario'],split=ref['split'],status=run['status'],failure_phase=run.get('failure_phase'),
            docker_build_executed=any(s['name']=='build' for s in run['stages']),application_status=run.get('application_status'),
            restoration_status=restoration.get('status','not_recorded'),source_restoration=restoration.get('source_restoration'),
            application_restoration_verified=restoration.get('docker_restoration')=='passed' and restoration.get('application',{}).get('status')=='passed'))
        if ref['split']!='evaluation':excluded.append(dict(run_id=rid,reason='development set'));continue
        if not valid:excluded.append(dict(run_id=rid,reason=reason,pipeline_status=run['status']));continue
        caps=read(folder/'capabilities.json') if (folder/'capabilities.json').exists() else {}
        results={}
        if '1.04' in caps:
            results['1.04']=bool(caps['1.04']['output']['suspects'])==(ref['scenario']=='flaky-test')
        if '3.04' in caps:
            paths=[d['path'] for d in caps['3.04']['output']['diff']]
            results['3.04']=paths==(['/redis_host'] if ref['scenario']=='redis-config' else [])
        if '3.12' in caps:results['3.12']=caps['3.12']['status']=='unknown'
        if caps.get('4.09',{}).get('status')=='computed':
            expected=sum(s.get('duration_seconds',0)/60 for s in run['stages'])
            results['4.09']=math.isclose(caps['4.09']['output']['duration_min'],expected,rel_tol=1e-9,abs_tol=1e-9)
        if '4.10' in caps:results['4.10']=caps['4.10']['output']['potentially_affected']==['vote','worker']
        capability_validation.append(dict(run_id=rid,checks=results,scope='injected test observations and declared reference graphs/config; not production state'))
        for policy in ('baseline','agent'):
            path=folder/f'{policy}.json'
            if not path.exists():continue
            diagnosis=read(path);supported=0;incorrect=0
            for assertion in diagnosis['observations']:
                file=assertion['evidence_ref']
                if file not in ReadOnlyTools.FILES.values():incorrect+=1;continue
                original=read(folder/'view'/file)
                if file=='history.json':
                    # Search output is a derived tool result. Validate returned documents, not full serialized output.
                    matches=diagnosis['similar_incidents']
                    known={d['id']:d for d in original.get('documents',[])}
                    valid_match=all(m['id'] in known and m['text']==known[m['id']]['text'] for m in matches)
                    supported+=int(valid_match);incorrect+=int(not valid_match)
                elif assertion['statement'] in text(original):supported+=1
                else:incorrect+=1
            restoration=read(folder/'restoration.json') if (folder/'restoration.json').exists() else {}
            rows.append(dict(run_id=rid,scenario=ref['scenario'],independent_group=ref['scenario'],expected_category=ref['expected_category'],
                predicted_category=diagnosis['proposed_category'],policy=policy,
                correct=diagnosis['proposed_category']==ref['expected_category'],abstained=diagnosis['abstained'],
                tool_calls=diagnosis['tool_calls'],analysis_seconds=diagnosis['duration_seconds'],
                excerpt_assertions_supported=supported,excerpt_assertions_incorrect=incorrect,
                retrieved_documents=len(diagnosis['similar_incidents']),restoration_status=restoration.get('status','not_recorded'),
                restoration_seconds=restoration.get('duration_seconds'),pipeline_status=run['status'],origin='injected_lab_incident'))
    summary={}
    for policy in ('baseline','agent'):
        selected=[r for r in rows if r['policy']==policy];classes=sorted({r['expected_category'] for r in selected}|{r['predicted_category'] for r in selected})
        per_class={}
        for c in classes:
            tp=sum(r['predicted_category']==c and r['expected_category']==c for r in selected)
            fp=sum(r['predicted_category']==c and r['expected_category']!=c for r in selected)
            fn=sum(r['predicted_category']!=c and r['expected_category']==c for r in selected)
            per_class[c]=dict(support=sum(r['expected_category']==c for r in selected),tp=tp,fp=fp,fn=fn,
                precision=tp/(tp+fp) if tp+fp else None,recall=tp/(tp+fn) if tp+fn else None)
        summary[policy]=dict(cases=len(selected),scenario_groups=len({r['scenario'] for r in selected}),
            accuracy=sum(r['correct'] for r in selected)/len(selected) if selected else None,classes=per_class,
            mean_tool_calls=sum(r['tool_calls'] for r in selected)/len(selected) if selected else None,
            mean_analysis_seconds=sum(r['analysis_seconds'] for r in selected)/len(selected) if selected else None,
            incomplete_abstentions=sum(r['abstained'] for r in selected if r['expected_category']=='unknown'),
            incomplete_cases=sum(r['expected_category']=='unknown' for r in selected))
    report=dict(generated_at=utc(),batch=BATCH,executions=executions,origin='controlled_injected_laboratory_incidents',rows=rows,summary=summary,excluded=excluded,capability_validation=capability_validation,
        retrieval_relevance='not_measured_no_human_judgments',causal_assertion_quality='not_measured_no_human_review',
        human_mttr_gain='not_measured',supervised_forecasts='not_evaluated_no_relevant_history',
        limitations=['Small controlled suite, not independent production incidents','Repeated scenarios share an independent_group',
            'Evidence metric checks excerpt integrity, not completeness or causal correctness','No LLM was executed',
            'Restoration is controller time, separate from analysis latency','Blocked target scenarios excluded rather than counted as model errors',
            'Baseline analysed first; cache/order effects prevent claims of comparative latency superiority'])
    save(RESULTS/'evaluation.json',report)
    RESULTS.mkdir(parents=True,exist_ok=True)
    with (RESULTS/'cases.csv').open('w',encoding='utf-8',newline='') as out:
        fields=list(rows[0]) if rows else ['run_id','policy','expected_category','predicted_category']
        writer=csv.DictWriter(out,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    lines=['# Rapport du laboratoire local','',f"Généré : {report['generated_at']}",'',
        'Incidents injectés, consultations locales et politique déterministe ; aucun agent LLM exécuté.','',
        '| Politique | Cas évaluables | Groupes de scénarios | Exactitude | Appels moyens | Latence moyenne (s) |',
        '|---|---:|---:|---:|---:|---:|']
    for name,s in summary.items():
        lines.append(f"| {name} | {s['cases']} | {s['scenario_groups']} | {s['accuracy']} | {s['mean_tool_calls']} | {s['mean_analysis_seconds']} |")
    lines+=['','## Effectifs par classe','']
    for name,s in summary.items():
        lines+=['',f'### {name}','','| Classe | Support | TP | FP | FN | Précision | Rappel |','|---|---:|---:|---:|---:|---:|---:|']
        for c,v in s['classes'].items():lines.append(f"| {c} | {v['support']} | {v['tp']} | {v['fp']} | {v['fn']} | {v['precision']} | {v['recall']} |")
    lines+=['','## Cas et erreurs','','| Run | Scénario contrôleur | Politique | Attendu | Proposé | Correct | Restauration |','|---|---|---|---|---|---|---|']
    for r in rows:lines.append(f"| {r['run_id']} | {r['scenario']} | {r['policy']} | {r['expected_category']} | {r['predicted_category']} | {r['correct']} | {r['restoration_status']} |")
    lines+=['','## Cas exclus ou bloqués','']+([f"- {r['run_id']} : {r['reason']}" for r in excluded] or ['Aucun cas de cette campagne exclu ou bloqué.'])
    lines+=['','## Vérifications des adaptateurs','',
        'Références : suspicion attendue des tentatives contrôlées, diff du host déclaré, checklist conservant inconnu, somme des étapes sérialisées et avals du graphe statique. Aucun impact réel de production certifié.','']
    for v in capability_validation:lines.append(f"- {v['run_id']} : {v['checks']}")
    lines+=['','## Limites','',
        '- Pertinence documentaire : non mesurée sans jugements humains ; seul le nombre de résultats est enregistré.',
        '- Les affirmations évaluées automatiquement sont des extraits exacts. La vérité des hypothèses causales nécessite une revue humaine.',
        '- Aucun gain de MTTR humain mesuré. Latence d’analyse et temps de restauration sont distincts.',
        '- Les cas de développement sont exclus du scoring ; le corpus contient seulement ces cas antérieurs, jamais la solution du cas courant.',
        '- Les capacités supervisées sans historique pertinent restent non évaluées ; sept objectifs spécialisés restent non implémentés.',
        '- La baseline est analysée en premier : effets de cache et ordre, aucune supériorité de latence établie.',
        '- Les tags upstream de base sont mobiles ; commit, versions installées et IDs des images effectivement utilisées sont conservés quand disponibles.']
    if (RESULTS/'environment.json').exists():
        env=read(RESULTS/'environment.json');lines+=['','## Environnement exécuté','',f"- Système : {env['os']}",f"- Python : {env['python_executable']}",
            f"- Vérification moteur : {env['docker_engine']['status']} ; {env['docker_engine']['stderr'][:1000]}"]
        lines.append(f"- Compose : {env['compose']['status']} ; {env['compose']['stdout'].strip()}")
        if env['docker_engine']['returncode']==0:
            engine_info=json.loads(env['docker_engine']['stdout'])
            lines.append(f"- Docker Engine : {engine_info.get('ServerVersion')} ; OS : {engine_info.get('OSType')}.")
        lines.append(f"- Contexte Docker : {env.get('docker_context',{}).get('stdout','non enregistré').strip()}. Endpoint conservé dans environment.json.")
        if env.get('ram_total_bytes'):
            lines.append(f"- RAM Linux totale : {env['ram_total_bytes']} octets ; disponible à l’inspection : {env['ram_available_bytes']} octets.")
        for message in env.get('docker_startup_errors',[]):
            if 'Hyper-V' in message:lines.append('- Journal de démarrage : '+message)
    lines+=['','## Vérifications du livrable réellement exécutées','']
    for name in ('regression-tests.json','compose-validation.json','start.json','verify.json','build-attempt.json','application-attempt.json','final-source-restoration.json'):
        p=RESULTS/name
        if p.exists():
            value=read(p)
            if name=='start.json':
                lines.append(f"- start : build {value['build']['status']}, déploiement {value.get('deployment',{}).get('status','not_executed')}. Durées enregistrées séparément.")
            else:
                details=f", code {value['returncode']}" if 'returncode' in value else ''
                if value.get('error'):details+=f", erreur {str(value['error'])[:400]}"
                lines.append(f"- {name} : {value.get('status','non renseigné')}{details}.")
            if name=='verify.json':
                lines.append(f"- Parcours verify : voter `{value['voter_id']}`, checks `{value['checks']}`, PostgreSQL `{value.get('database_vote')}`, Socket.IO `{value.get('socket_scores')}`. Payload Redis et log worker conservés dans verify.json.")
    lines+=['','## Exécutions et restaurations de cette campagne','',f'Campagne : `{BATCH or "historique"}`. Les campagnes antérieures sont exclues lorsque IDP_LAB_BATCH est défini.',
        'Les échecs contrôlés sont des observations attendues, à distinguer des blocages du harnais. Une restauration source_only ne valide jamais Docker.',
        '', '| Scénario | Run | Statut pipeline | Phase d’échec | Build Docker exécuté | Parcours applicatif | Restauration | Retour applicatif vérifié |',
        '|---|---|---|---|---|---|---|---|']
    for e in executions:
        lines.append(f"| {e['scenario']} | {e['run_id']} | {e['status']} | {e['failure_phase']} | {e['docker_build_executed']} | {e['application_status']} | {e['restoration_status']} | {e['application_restoration_verified']} |")
    blocked=[e for e in executions if e['status']=='blocked']
    lines+=['',f"Builds Docker réellement lancés : {sum(e['docker_build_executed'] for e in executions)} ; restaurations applicatives vérifiées : {sum(e['application_restoration_verified'] for e in executions)} ; scénarios bloqués : {len(blocked)}.",
        'Les scénarios de tests utilisent Flask et une queue factice ; le cas incomplet teste une vue masquée. Leur restauration de fichiers ne constitue pas une validation conteneurisée.',
        'Le rapport antérieur reste conservé dans results/REPORT.md ; les résultats d’une campagne nommée sont écrits dans results/<campagne>/.']
    preservation=RESULTS/'old-report-preservation.json'
    if preservation.exists():
        proof=read(preservation)
        lines+=['',f"Ancien rapport inchangé : {proof.get('unchanged')}. SHA-256 : `{proof.get('sha256_after')}`."]
    progress=RESULTS/'suite-progress.log'
    if progress.exists() and 'packet queue is empty, aborting' in progress.read_text(encoding='utf-8'):
        lines+=['','## Observation de transport','',
            'Le client Engine.IO a émis des messages `packet queue is empty, aborting`, conservés dans suite-progress.log. Le code local les émet lorsque sa boucle d’écriture attend un paquet au-delà du délai. Les statuts de parcours reposent sur les observations HTTP, Redis, worker, PostgreSQL et scores enregistrées, pas sur l’absence de messages du client. La stabilité d’une connexion longue et le rendu visuel du navigateur ne sont pas validés par ces parcours courts.']
    (RESULTS/'REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    return report
