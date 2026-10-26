"""Edit ONLY the isolated copy, with exact-match guards."""
from pathlib import Path
OUT=Path(__file__).resolve().parent
P=OUT/'proposed/devops_portal'
def replace(path, old, new):
    p=P/path;s=p.read_text(encoding='utf-8')
    if s.count(old)!=1: raise RuntimeError('Expected one source match: '+str(path))
    p.write_text(s.replace(old,new),encoding='utf-8',newline='\n')

replace('delivery/services/evidence.py',
'''    payload_check(payload)
    digest = hashlib.sha256(encoded(payload)).hexdigest()
    key = hashlib.sha256(encoded([str(run.pk), str(job.pk) if job else None, kind, digest, producer, origin])).hexdigest()
    old = Artifact.objects.filter(dedup_key=key).first()
    if old:
        return old
''',
'''    from .provenance import envelope
    from delivery.evidence_contracts import validate_envelope, ContractError
    payload_check(payload)
    now = timezone.now()
    if timezone.is_naive(observed_at) or observed_at > now:
        raise ValidationError('invalid_observation_timestamp')
    # Stable semantic identity is calculated before adding the collector timestamp.
    # Never rewrite a previous row or change its original provenance.
    identity = hashlib.sha256(encoded(payload)).hexdigest()
    key = hashlib.sha256(encoded(['evidence-v1', str(run.pk), str(job.pk) if job else None,
        kind, identity, producer, origin, observed_at.isoformat()])).hexdigest()
    old = Artifact.objects.filter(dedup_key=key).first()
    if old:
        return old
    if '_evidence' not in payload and origin == 'MEASURED_SIMULATION':
        payload = envelope(run, kind, payload, origin=origin, producer=producer,
            observed_at=observed_at, job=job, collected_at=now)
    if '_evidence' in payload:
        try:
            validate_envelope(kind, payload, run=run, job=job, origin=origin, producer=producer,
                observed_at=observed_at, stored_at=now, now=now)
        except ContractError as exc:
            # Unknown schemas remain importable for consultation, never admissible.
            if exc.code != 'SCHEMA_UNSUPPORTED':
                raise ValidationError(exc.code) from None
    payload_check(payload)
    digest = hashlib.sha256(encoded(payload)).hexdigest()
''')
replace('delivery/services/evidence.py',"    now = timezone.now()\n    origin =", "    now = run.created_at\n    origin =")
replace('delivery/services/evidence.py',
"        'previous_failures': sum(x.status in ('FAILED', 'COMPLETED_WITH_ERRORS') for x in prior)}",
"""        'previous_failures': sum(x.status in ('FAILED', 'COMPLETED_WITH_ERRORS') for x in prior),
        'decision_at': run.created_at.isoformat(),
        'history': [{'id': str(x.pk), 'status': x.status, 'finished_at': x.finished_at.isoformat(),
                     'available_at': x.finished_at.isoformat()} for x in prior]}""")
replace('delivery/services/evidence.py',
"    if observed_at > timezone.now():", "    if timezone.is_naive(observed_at) or observed_at > timezone.now():")
replace('delivery/services/evidence.py',
"    item = put(run, kind, payload, producer='django_user:' + str(user.pk),",
"""    # Context in an import is an assertion to check, never ownership authority.
    # The URL and request.user already selected the only admissible pipeline.
    job = None
    meta = payload.get('_evidence') if isinstance(payload, dict) else None
    if isinstance(meta, dict) and isinstance(meta.get('context'), dict) and meta['context'].get('job_id'):
        job = run.jobs.filter(pk=meta['context']['job_id']).first()
        if job is None:
            raise ValidationError('WRONG_JOB')
    item = put(run, kind, payload, job=job, producer='django_user:' + str(user.pk),""")

# Keep backend submission/authorization and result handling exactly as before.
p=P/'delivery/services/dispatch.py';s=p.read_text(encoding='utf-8')
a=s.index('def prepare(event, spec):');b=s.index('\n\ndef refresh_plan',a)
replacement='''def assess(event, spec):
    """Deterministic read-only report; never probe backend or execute an analyzer."""
    from .provenance import inspect_artifact
    from delivery.evidence_contracts import reason
    evidence, inputs, reasons, reports = [], {}, [], []
    if spec.event != event.kind:
        reasons.append(reason('EVENT_NOT_RELEVANT'))
        return inputs, evidence, reasons, reports
    for kind in spec.artifacts:
        candidates = Artifact.objects.filter(pipeline=event.pipeline, kind=kind).order_by('-created_at', '-pk')
        if kind == 'ACTION_PROPOSAL' and event.kind == 'intervention_proposed':
            proposal = InterventionProposal.objects.filter(pipeline=event.pipeline,
                pk=event.event_key.removeprefix('proposal:')).first()
            candidates = candidates.filter(pk=proposal.action_artifact_id) if proposal else candidates.none()
        if kind in ('JOB_LOG', 'OBSERVATIONS', 'TEST_EXECUTIONS', 'COVERAGE_REPORT') and event.job_id:
            # No unscoped fallback and no older-valid fallback after an invalid newer report.
            matching = candidates.filter(job=event.job)
            item = matching.first() or candidates.first()
        else:
            item = candidates.first()
        if item is None:
            reasons.append(reason('MISSING', kind))
            if spec.identifier == '4.03' and kind == 'METRIC_SERIES':
                reasons[-1]['message'] += ' Fournir trois exécutions antérieures comparables.'
            continue
        report = inspect_artifact(item, event.pipeline, expected_job=event.job, analyzer=spec.identifier)
        reports.append(report)
        if not report['admissible']:
            reasons.extend(report['reasons'])
            continue
        evidence.append(str(item.pk))
        inputs.update({k:v for k,v in item.payload.items() if k in spec.fields})
        if kind == 'JOB_LOG' and spec.identifier == '1.07':
            inputs['query_text'] = item.payload['log'][:8000]
            inputs['decision_at'] = event.created_at.isoformat()
        if kind == 'JOB_LOG' and spec.identifier == '2.03':
            inputs['logs'] = [{'id':str(item.pk), 'text':item.payload['log'],
                              'available_at':item.observed_at.isoformat()}]
            inputs['decision_at'] = event.created_at.isoformat()
    if spec.identifier == '3.06':
        reasons.append(reason('CAPABILITY_UNAVAILABLE'))
    elif not reasons:
        for field in REQUIRED[spec.identifier]:
            if field not in inputs or inputs[field] is None:
                reasons.append(reason('INVALID', field=field))
    if spec.identifier == '1.02' and event.pipeline.started_at and not any(r['code']=='PREDICTION_CLOSED' for r in reasons):
        reasons.append(reason('PREDICTION_CLOSED'))
    return inputs, evidence, reasons, reports


def prepare(event, spec):
    # Backward-compatible service signature and human-readable missing list.
    inputs, evidence, reasons, reports = assess(event, spec)
    return inputs, evidence, [r['message'] for r in reasons]


def capabilities(user, run_id):
    """Future Agent Registry interface: permissions first; no calls or mutations."""
    run = owned_pipeline(user, run_id)
    answer = []
    for event in run.events.exclude(kind='evidence_added').order_by('created_at', 'pk'):
        for spec in SPECS.values():
            if spec.event != event.kind:
                continue
            _, evidence, reasons, reports = assess(event, spec)
            existing = AnalysisRun.objects.filter(event=event, analyzer=spec.identifier).first()
            answer.append({'event_id':str(event.pk), 'analyzer':spec.identifier,
                'admissible':not reasons, 'reasons':reasons, 'evidence_ids':evidence,
                'evidence_reports':reports, 'engine_configured':spec.engine,
                'engine_availability':'unverified_without_authorized_backend_request',
                'analysis_status':existing.status if existing else None,
                'engine_observed':existing.engine_observed if existing else None,
                'limitations':[spec.limit], 'authorizes_execution':False})
    return answer
'''
s=s[:a]+replacement+s[b:];p.write_text(s,encoding='utf-8',newline='\n')
replace('delivery/services/dispatch.py',
'''            inputs, evidence, missing = prepare(event, spec)
            row.input_snapshot, row.evidence_ids, row.missing = inputs, evidence, missing''',
'''            inputs, evidence, reasons, reports = assess(event, spec)
            missing = [r['message'] for r in reasons]
            inputs['_evidence_report'] = {'contract_version':1, 'reasons':reasons, 'artifacts':reports}
            row.input_snapshot, row.evidence_ids, row.missing = inputs, evidence, missing''')
replace('delivery/services/dispatch.py',
"            inputs={row.analyzer: row.input_snapshot}, state='authorization_pending')",
"            inputs={row.analyzer: {k:v for k,v in row.input_snapshot.items() if k != '_evidence_report'}}, state='authorization_pending')")

# Metadata alone doesn't change DB models, enumerations or migrations.
print('Isolated services prepared; live files untouched')
