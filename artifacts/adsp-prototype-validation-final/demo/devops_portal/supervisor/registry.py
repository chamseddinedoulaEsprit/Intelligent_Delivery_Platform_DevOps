"""Closed adapters around existing policies. Availability is evidence, not config."""
from delivery.registry import SPECS, title
from delivery.evidence_contracts import CONTRACTS

ROLES = {role:tuple(k for k,s in SPECS.items() if s.objective==role)
         for role in ('developer','investigation','security','delivery')}
TOOLS = frozenset(('inspect_pipeline','inspect_evidence','list_capabilities','get_job_logs',
    'get_commit_diff','get_existing_analysis','request_authorized_analysis',
    'inspect_analysis_result','inspect_incident_history','validate_findings','summarize'))
MAX_STEPS, MAX_CALLS, MAX_SECONDS, MAX_OUTPUT, MAX_PLANNING_RETRIES = 10, 15, 120, 65536, 2

def registry():
    return [dict(analyzer_id=k, agent_role=s.objective, description=title(k),
        required_artifacts=list(s.artifacts), supported_events=[s.event],
        input_contract={a:{f:('/'.join(x.__name__ for x in t) if isinstance(t,tuple) else t.__name__)
                           for f,t in CONTRACTS[a].required.items()} for a in s.artifacts},
        output_contract='console.result_contract.result_error + backend validation + current evidence + excerpt checks',
        engine=s.engine, permissions='Django pipeline owner; explicit POST; exact issuing session; 8005 POST authoritative',
        timeout={'supervisor_seconds':120,'submission_preflight_seconds':33,'existing_worker_seconds':600},
        availability='unavailable_connector' if k=='3.06' else 'unverified_without_authorized_backend_request',
        limitations=[s.limit]) for k,s in SPECS.items()]
