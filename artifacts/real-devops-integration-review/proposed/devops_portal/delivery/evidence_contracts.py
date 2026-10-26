"""Versioned evidence contracts. Pure validation: no network, Git, model or execution.

The envelope is reserved metadata inside Artifact.payload, covered by its existing
SHA256. It never goes to an analyzer. All times need an explicit UTC offset.
"""
from dataclasses import dataclass
import math
import re
from delivery_agents.validation import instant, canonical

VERSION = 1
MAX_BYTES = 196608
MAX_ROWS = 1000
CONTROL_KEYS = ('test_id', 'commit_id', 'environment_id', 'artifact_id', 'seed', 'order_id')


@dataclass(frozen=True)
class Contract:
    required: dict
    optional: tuple = ()


# Names already stored by delivery.registry remain canonical; no migration of choices.
CONTRACTS = {
    'CI_TEST_REPORT': Contract({'cases': list, 'source_job_id': int, 'commit_sha': str}),
    'JOB_LOG': Contract({'log': str, 'job_context': dict}),
    'GIT_DIFF': Contract({'base': str, 'head': str, 'diff': str}),
    'GIT_DIFF_STATS': Contract({'additions': int, 'deletions': int, 'previous_runs': int,
        'previous_failures': int, 'history': list, 'decision_at': str},
        ('num_parents','is_merge','message_length','trigger_hour','trigger_weekday')),
    'TEST_EXECUTIONS': Contract({'test_attempts': list, 'decision_at': str}, ('synthetic',)),
    'COVERAGE_REPORT': Contract({'commit_sha': str, 'format': str, 'files': list}),
    'JOB_TIMINGS': Contract({'duration_statistics': dict, 'metadata': dict}),
    'PIPELINE_HISTORY': Contract({'runs': list, 'period_start': str, 'period_end': str, 'decision_at': str}),
    'PIPELINE_STATES': Contract({'pipeline_graph': dict, 'decision_at': str}),
    'OBSERVATIONS': Contract({'observations': list, 'decision_at': str}, ('hypotheses',)),
    'DEPENDENCY_MANIFEST': Contract({'manifest_type': str, 'manifest_text': str}, ('packages','roots','dependencies')),
    'EXPECTED_CONFIG': Contract({'expected_config': dict, 'reference_version': str}, ('approved_changes',)),
    'OBSERVED_CONFIG': Contract({'current_config': dict}),
    'METRIC_SERIES': Contract({'context': str, 'history': list, 'observed_value': (int,float), 'decision_at': str}, ('minimum_delta','metadata')),
    'IAC_RESOURCES': Contract({'iac_resources': list, 'decision_at': str}),
    'ACTION_PROPOSAL': Contract({'action': dict, 'checks': dict, 'decision_at': str}, ('candidates',)),
    'ACTION_POLICY': Contract({'policy': dict, 'decision_at': str}),
    'INCIDENT_HISTORY': Contract({'documents': list, 'decision_at': str}),
    'COMPONENT_MAP': Contract({'components': list, 'decision_at': str}),
    'PIPELINE_MANIFEST': Contract({'version': int, 'jobs': list}),
    'WORKFLOW_DEFINITION': Contract({'workflow_yaml': str}),
}
# Designed contracts only: not enabled for storage/import or dispatch in this phase.
RESERVED = {
    'GIT_COMMIT_METADATA': Contract({'commit_sha': str, 'parents': list, 'committed_at': str, 'message': str}),
    'SBOM': Contract({'format': str, 'packages': list, 'dependencies': list}),
    'PIPELINE_DEPENDENCIES': Contract({'nodes': list, 'edges': list, 'decision_at': str}),
    'IAC_SOURCE': Contract({'commit_sha': str, 'relative_path': str, 'format': str, 'content': str}),
    'REMEDIATION_CANDIDATES': Contract({'candidates': list, 'decision_at': str}),
}
ALIASES = {'INCIDENT_OBSERVATIONS': 'OBSERVATIONS', 'IAC_NORMALIZED_RESOURCES': 'IAC_RESOURCES'}

MESSAGES = {
    'MISSING': 'Preuve absente.', 'INVALID': 'Format ou contenu de preuve invalide.',
    'SCHEMA_UNSUPPORTED': 'Schéma ou version incompatible ; preuve conservée pour consultation.',
    'LEGACY_UNDOCUMENTED': 'Preuve legacy sans provenance suffisante pour cette analyse ; fournir un rapport versionné.',
    'HASH_MISMATCH': 'Intégrité de la preuve refusée.', 'SIZE_LIMIT': 'Preuve au-delà de 192 Kio ou de la limite de lignes.',
    'WRONG_REPOSITORY': 'Preuve associée à un autre dépôt.', 'WRONG_COMMIT': 'Preuve associée à un autre commit.',
    'WRONG_PIPELINE': 'Preuve associée à un autre pipeline.', 'WRONG_JOB': 'Preuve associée à un autre job.',
    'WRONG_ATTEMPT': 'Preuve associée à une autre tentative.',
    'TEMPORAL_INVALID': 'Dates incohérentes ou données non disponibles à la décision.',
    'EXPIRED': 'Preuve expirée pour la décision demandée.',
    'PROVENANCE_INSUFFICIENT': 'Provenance insuffisante ou assertion non corroborée.',
    'ORIGIN_MISMATCH': 'Origine incompatible ; aucune requalification automatique autorisée.',
    'RERUNS_NOT_COMPARABLE': 'Fournir au moins trois tentatives distinctes et comparables du même commit.',
    'DEPENDENCIES_UNRESOLVED': 'Versions exactes non résolues ; fournir un manifeste verrouillé admissible.',
    'STATES_MISSING': 'États horodatés ou dépendances de pipeline manquants.',
    'CAPABILITY_UNAVAILABLE': 'Connecteur sécurisé de couverture vers 8005 non activé ; aucun chemin local transmis.',
    'EVENT_NOT_RELEVANT': 'Analyse non pertinente pour cet événement.',
    'PREDICTION_CLOSED': 'Prédiction pré-exécution fermée : le pipeline a déjà démarré.',
}


class ContractError(ValueError):
    def __init__(self, code, field=''):
        self.code, self.field = code, field
        super().__init__(code)


def require(condition, code='INVALID', field=''):
    if not condition:
        raise ContractError(code, field)


def reason(code, kind='', artifact_id=None, field=''):
    # Never echo submitted values, statements, paths or exception strings.
    return {'code': code, 'artifact_type': kind, 'artifact_id': artifact_id,
            'field': field, 'message': MESSAGES[code] + (' Type : ' + kind if kind else '')}


def timestamp(value):
    try:
        return instant(value)
    except (TypeError, ValueError, OverflowError):
        raise ContractError('TEMPORAL_INVALID') from None


def finite(value, minimum=0):
    return type(value) in (int,float) and math.isfinite(value) and value >= minimum


def rows(value, maximum=MAX_ROWS, *, empty=False):
    require(isinstance(value,list) and len(value)<=maximum and (empty or value), 'INVALID')
    require(all(isinstance(r,dict) for r in value))
    return value


def available(records, decision, *, strict=False):
    for row in records:
        t=timestamp(row.get('available_at'))
        require(t < decision if strict else t <= decision, 'TEMPORAL_INVALID')
        if 'observed_at' in row:
            require(timestamp(row['observed_at']) <= t, 'TEMPORAL_INVALID')


def validate_data(kind, payload, commit_sha):
    catalogue = {**CONTRACTS, **RESERVED}
    require(kind in catalogue, 'SCHEMA_UNSUPPORTED')
    require(isinstance(payload,dict))
    try:
        size = len(canonical(payload).encode())
    except (TypeError, ValueError, RecursionError):
        raise ContractError('INVALID') from None
    require(size <= MAX_BYTES, 'SIZE_LIMIT')
    for key, types in catalogue[kind].required.items():
        val=payload.get(key)
        require(isinstance(val,types) and not (isinstance(val,bool) and types != bool), field=key)
        if types == str: require(bool(val.strip()), field=key)
        if isinstance(val,list): require(len(val)<=MAX_ROWS, 'SIZE_LIMIT',key)
    p=payload
    decision=timestamp(p['decision_at']) if 'decision_at' in p else None
    if kind=='CI_TEST_REPORT':
        require(p['commit_sha']==commit_sha,'WRONG_COMMIT')
        require(type(p['source_job_id']) is int and p['source_job_id']>0)
        for r in rows(p['cases'],1000):
            require(isinstance(r.get('name'),str) and 0<len(r['name'])<=240)
            require(r.get('outcome') in ('pass','fail','error','skipped'))
            require(r.get('duration_s') is None or finite(r['duration_s']))
    elif kind=='JOB_LOG':
        require(p['job_context'].get('commit_sha')==commit_sha,'WRONG_COMMIT')
        require(type(p['job_context'].get('attempt')) is int and p['job_context']['attempt']>=1,'WRONG_ATTEMPT')
    elif kind=='GIT_DIFF':
        require(p['head']==commit_sha,'WRONG_COMMIT')
        require(re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',p['base']) is not None)
    elif kind=='GIT_DIFF_STATS':
        for name in ('additions','deletions','previous_runs','previous_failures'):
            require(type(p[name]) is int and p[name]>=0,field=name)
        history=rows(p['history'],100,empty=True)
        available(history,decision,strict=True)
        require(len({r.get('id') for r in history})==len(history) and all(r.get('id') for r in history))
        require(all(r.get('status') in ('SUCCEEDED','FAILED','COMPLETED_WITH_ERRORS','CANCELLED') for r in history))
        require(p['previous_runs']==len(history) and p['previous_failures']==sum(r['status'] in ('FAILED','COMPLETED_WITH_ERRORS') for r in history))
        for r in history: require(timestamp(r.get('finished_at'))<=timestamp(r['available_at']),'TEMPORAL_INVALID')
    elif kind=='TEST_EXECUTIONS':
        rr=rows(p['test_attempts'],100)
        require(len(rr)>=3,'RERUNS_NOT_COMPARABLE')
        require(all(all(k in r and r[k] is not None and str(r[k]) for k in CONTROL_KEYS) for r in rr),'RERUNS_NOT_COMPARABLE')
        require(all(r['commit_id']==commit_sha for r in rr),'WRONG_COMMIT')
        require(len({tuple(str(r[k]) for k in CONTROL_KEYS) for r in rr})==1,'RERUNS_NOT_COMPARABLE')
        require(all(type(r.get('attempt')) is int and r['attempt']>=1 and r.get('execution_id') for r in rr),'RERUNS_NOT_COMPARABLE')
        require(len({r['execution_id'] for r in rr})==len(rr) and len({r['attempt'] for r in rr})==len(rr),'RERUNS_NOT_COMPARABLE')
        require(all(r.get('outcome') in ('pass','fail') for r in rr),'RERUNS_NOT_COMPARABLE')
        available(rr,decision)
    elif kind=='COVERAGE_REPORT':
        require(p['commit_sha']==commit_sha,'WRONG_COMMIT')
        require(p['format'] in ('coverage.py','cobertura','jacoco','lcov'))
        paths=set()
        for f in rows(p['files']):
            path=f.get('path','')
            require(isinstance(path,str) and path and not path.startswith(('/','\\')) and ':' not in path and '..' not in path.replace('\\','/').split('/'))
            require(path not in paths);paths.add(path)
            executable=f.get('executable_lines');covered=f.get('covered_lines')
            require(isinstance(executable,list) and isinstance(covered,list) and len(executable)<=10000 and len(covered)<=10000)
            require(all(type(v) is int and v>=1 for v in executable+covered))
            require(len(set(executable))==len(executable) and len(set(covered))==len(covered) and set(covered)<=set(executable))
    elif kind=='JOB_TIMINGS':
        require(p['metadata'].get('commit_sha')==commit_sha,'WRONG_COMMIT')
        require(0<len(p['duration_statistics'])<=100)
        for stat in p['duration_statistics'].values():
            require(isinstance(stat,dict) and finite(stat.get('duration_s')))
            require(type(stat.get('samples')) is int and stat['samples']>=1)
            for key in ('min_s','max_s','stddev_s'):
                if key in stat: require(finite(stat[key]))
            require(stat.get('min_s',stat['duration_s'])<=stat['duration_s']<=stat.get('max_s',stat['duration_s']))
            if stat['samples']<3: require(p['metadata'].get('low_confidence') is True)
    elif kind=='PIPELINE_HISTORY':
        start,end=timestamp(p['period_start']),timestamp(p['period_end'])
        require(start<end<=decision,'TEMPORAL_INVALID')
        rr=rows(p['runs'],100);available(rr,decision)
        require(len({r.get('id') for r in rr})==len(rr) and all(r.get('id') for r in rr))
        for r in rr:
            t=timestamp(r.get('finished_at'))
            require(start<=t<end and t<=timestamp(r['available_at']),'TEMPORAL_INVALID')
            require(r.get('status') in ('success','failed','cancelled') and finite(r.get('duration_min')) and bool(r.get('pipeline_type')))
    elif kind=='PIPELINE_STATES':
        g=p['pipeline_graph'];nodes=g.get('nodes')
        require(isinstance(nodes,dict) and 0<len(nodes)<=100,'STATES_MISSING')
        ids=set(nodes)
        require(all(isinstance(r,dict) and r.get('state') in ('success','failed','running','queued','cancelled','blocked') for r in nodes.values()),'STATES_MISSING')
        available(nodes.values(),decision)
        edges=rows(g.get('edges'),500,empty=True)
        require(all(e.get('from') in ids and e.get('to') in ids and e.get('from')!=e.get('to') and e.get('kind') in ('hard','soft','artifact','trigger') for e in edges),'STATES_MISSING')
        require(g.get('source') in ids,'STATES_MISSING')
        remaining=set(ids)
        while remaining:
            roots={n for n in remaining if not any(e['to']==n and e['from'] in remaining for e in edges)}
            require(bool(roots),'STATES_MISSING');remaining-=roots
    elif kind in ('OBSERVATIONS','INCIDENT_HISTORY','COMPONENT_MAP','IAC_RESOURCES'):
        key={'OBSERVATIONS':'observations','INCIDENT_HISTORY':'documents','COMPONENT_MAP':'components','IAC_RESOURCES':'iac_resources'}[kind]
        rr=rows(p[key]);available(rr,decision)
        if kind=='OBSERVATIONS': require(all(isinstance(r.get('statement'),str) and r['statement'] and r.get('id') for r in rr))
        if kind=='IAC_RESOURCES': require(all(r.get('id') and r.get('type') for r in rr))
    elif kind=='METRIC_SERIES':
        rr=rows(p['history'],100);require(len(rr)>=3)
        require(finite(p['observed_value']))
        available(rr,decision,strict=True)
        require(all(r.get('context')==p['context'] and finite(r.get('value')) for r in rr))
    elif kind=='DEPENDENCY_MANIFEST':
        # Existing parser is pure. No OSV call, package install or model invocation.
        from pipeline_prototypes.dependencies import parse_manifest
        try: graph=parse_manifest(p['manifest_type'],p['manifest_text'])
        except (ValueError,TypeError,KeyError,AttributeError): raise ContractError('DEPENDENCIES_UNRESOLVED') from None
        require(bool(graph.get('packages')) and len(graph['packages'])<=200,'DEPENDENCIES_UNRESOLVED')
        require(not any(x!='requirements_without_lock_has_no_transitive_graph' for x in graph.get('missing',[])),'DEPENDENCIES_UNRESOLVED')
        require(all(r.get('version') and not re.search(r'[<>=*~^\s]',r['version']) for r in graph['packages']),'DEPENDENCIES_UNRESOLVED')
    elif kind=='ACTION_PROPOSAL':
        require(all(type(p['action'].get(k)) is bool for k in ('destructive','reversible')))
        if 'candidates' in p: rows(p['candidates'],100)
    elif kind=='PIPELINE_MANIFEST':
        from workflow.services.pipeline_manifest import validate_manifest
        validate_manifest({k:v for k,v in p.items() if k!='_evidence'})
    elif kind=='GIT_COMMIT_METADATA':
        require(p['commit_sha']==commit_sha,'WRONG_COMMIT')
        timestamp(p['committed_at'])
        require(len(p['parents'])<=32 and len(set(p['parents']))==len(p['parents']))
        require(all(isinstance(v,str) and v!=commit_sha and re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',v) for v in p['parents']))
    elif kind=='SBOM':
        require(p['format'] in ('CycloneDX','SPDX'))
        packages=rows(p['packages'],200);ids={r.get('id') for r in packages}
        require(None not in ids and len(ids)==len(packages))
        require(all(all(isinstance(r.get(k),str) and r[k] for k in ('name','version','ecosystem')) for r in packages),'DEPENDENCIES_UNRESOLVED')
        require(all(not re.search(r'[<>=*~^\s]',r['version']) for r in packages),'DEPENDENCIES_UNRESOLVED')
        for edge in rows(p['dependencies'],1000,empty=True):
            require(edge.get('from') in ids and edge.get('to') in ids)
    elif kind=='PIPELINE_DEPENDENCIES':
        nodes=rows(p['nodes'],100);available(nodes,decision)
        ids={n.get('id') for n in nodes};require(None not in ids and len(ids)==len(nodes))
        edges=rows(p['edges'],500,empty=True)
        require(all(e.get('from') in ids and e.get('to') in ids and e.get('kind') in ('hard','soft','artifact','trigger') for e in edges))
    elif kind=='IAC_SOURCE':
        require(p['commit_sha']==commit_sha,'WRONG_COMMIT')
        path=p['relative_path']
        require(not path.startswith(('/','\\')) and ':' not in path and '..' not in path.replace('\\','/').split('/'))
        require(p['format'] in ('hcl','yaml','json','dockerfile'))
    elif kind=='REMEDIATION_CANDIDATES':
        rr=rows(p['candidates'],100);available(rr,decision)
        require(all(r.get('id') and isinstance(r.get('evidence_ids'),list) and r['evidence_ids'] for r in rr))


def validate_envelope(kind, payload, *, run, job, origin, producer, observed_at, stored_at, now):
    m=payload.get('_evidence')
    require(isinstance(m,dict),'LEGACY_UNDOCUMENTED')
    require(m.get('schema_id')=='idp.evidence.'+kind and type(m.get('schema_version')) is int and m['schema_version']==VERSION,'SCHEMA_UNSUPPORTED')
    ctx=m.get('context');require(isinstance(ctx,dict),'PROVENANCE_INSUFFICIENT')
    for field,expected,code in [('repository_id',str(run.repository_id),'WRONG_REPOSITORY'),('commit_sha',run.commit.sha,'WRONG_COMMIT'),('pipeline_id',str(run.pk),'WRONG_PIPELINE'),('job_id',str(job.pk) if job else None,'WRONG_JOB'),('attempt',job.attempt if job else None,'WRONG_ATTEMPT')]:
        require(field in ctx and ctx[field]==expected,code)
    if kind=='CI_TEST_REPORT':
        require(job is not None and run.mode=='OBSERVED_IMPORT','WRONG_JOB')
        require(job.job_key=='gha-'+str(payload.get('source_job_id')),'WRONG_JOB')
    require(m.get('original_origin')==origin,'ORIGIN_MISMATCH')
    require(m.get('origin_kind') in ('OBSERVED','MEASURED','CALCULATED','MODEL_OUTPUT','SYNTHETIC'),'ORIGIN_MISMATCH')
    require(type(m.get('synthetic')) is bool,'ORIGIN_MISMATCH')
    if origin=='SYNTHETIC_TEST': require(m['synthetic'] and m['origin_kind']=='SYNTHETIC','ORIGIN_MISMATCH')
    if origin=='MEASURED_SIMULATION':
        calculated={'GIT_DIFF_STATS','JOB_TIMINGS','PIPELINE_HISTORY','METRIC_SERIES','WORKFLOW_DEFINITION','PIPELINE_MANIFEST'}
        require(m['synthetic'] and run.mode=='LOCAL_DEMO' and run.repository.kind=='SIMULATION','ORIGIN_MISMATCH')
        require(m['origin_kind']==('CALCULATED' if kind in calculated else 'MEASURED'),'ORIGIN_MISMATCH')
    if origin=='USER_IMPORT': require(not m['synthetic'] and m['origin_kind']!='SYNTHETIC','ORIGIN_MISMATCH')
    if 'synthetic' in payload: require(payload['synthetic']==m['synthetic'],'ORIGIN_MISMATCH')
    if m['origin_kind']=='MODEL_OUTPUT': raise ContractError('PROVENANCE_INSUFFICIENT')
    source=m.get('source');require(isinstance(source,dict),'PROVENANCE_INSUFFICIENT')
    require(source.get('producer')==producer and isinstance(source.get('reference'),str) and 0<len(source['reference'])<=240,'PROVENANCE_INSUFFICIENT')
    require(source.get('attestation')==('local_record' if origin=='MEASURED_SIMULATION' else 'user_claim'),'PROVENANCE_INSUFFICIENT')
    observed,available_at,collected=(timestamp(m.get(k)) for k in ('observed_at','available_at','collected_at'))
    require(observed==observed_at and observed<=available_at<=collected<=stored_at<=now,'TEMPORAL_INVALID')
    if 'decision_at' in payload: require(timestamp(payload['decision_at'])<=collected,'TEMPORAL_INVALID')
    if 'expires_at' in m: require(timestamp(m['expires_at'])>=now,'EXPIRED')
    validate_data(kind,payload,run.commit.sha)
    return m
