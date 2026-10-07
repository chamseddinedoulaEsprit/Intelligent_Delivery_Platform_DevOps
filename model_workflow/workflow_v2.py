"""V2 workflow retains original preparation and persists original model responses."""
import json
from pathlib import Path
from platform_lab.store import Store,utc
from platform_lab.models import Registry
from platform_lab.tools import execute
from .runtime import prepare as prepare_original,save,LINKS
from .review_v21 import profile,propose
from delivery_agents.validation import digest

def prepare(out,progress=lambda *a:None):
    """Fail before collecting misleading evidence when lab services are stopped."""
    from platform_lab.laboratory import COMPOSE,command
    progress('preflight','Vérification des cinq services Docker du laboratoire')
    check=command(COMPOSE+['ps','--status','running','--services'])
    required={'vote','redis','worker','db','result'}
    running=set(check.get('stdout','').split())
    if check['returncode']!=0 or required-running:
        missing=', '.join(sorted(required-running))
        raise RuntimeError('Laboratoire Docker indisponible. Services arrêtés ou absents : '+missing+
            '. Dans Ubuntu WSL, depuis le dépôt : docker compose -p idp-voting-lab -f lab/compose.json start')
    return prepare_original(out,progress)

def run(out,progress=lambda *a:None,cancel=lambda:False):
    out=Path(out);plan=json.loads((out/'plan.json').read_text());inputs=json.loads((out/'inputs.json').read_text());sources=json.loads((out/'provenance.json').read_text())
    if digest(inputs)!=plan['input_digest']:raise ValueError('Prepared inputs changed')
    version_manifest=out/'v2-profile-hashes.json';hashes={aid:profile(aid)['profile_sha256'] for aid in plan['order']}
    if version_manifest.exists():
        if json.loads(version_manifest.read_text())!=hashes:raise ValueError('V2 profiles changed after start')
    else:save(version_manifest,hashes)
    store=Store(out/'workflow.sqlite');registry=Registry(out/'models',store);results=[];byid={}
    for aid in plan['order']:
        if cancel():break
        progress('model',aid+' · revue v2',results);dest=out/'models_results_v2'/(aid+'.json')
        if dest.exists():r=json.loads(dest.read_text())
        else:
            try:
                c=execute(aid,inputs[aid],store=store,registry=registry,audit_path=out/'audit-v2.jsonl')
                upstream=[{'idea':key,'proposal':byid[key].get('proposal'),'trust':'Unverified suggestion'} for key in LINKS.get(aid,[]) if key in byid]
                r=propose(aid,inputs[aid],c,sources[aid],upstream)
            except Exception as exc:r={'idea':aid,'status':'blocked','error':str(exc),'authorizes_execution':False}
            r.update(phase=plan['phases'][aid],provenance=sources[aid],executed_at=utc());save(dest,r)
        results.append(r);byid[aid]=r;progress('completed_idea',aid+' · '+r['status'],results)
    answer={'workflow_id':plan['workflow_id'],'results':results,'completed':len(results),'total':31,
        'actual_model_responses':sum('response' in r for r in results),'cancelled':cancel(),'pipeline':plan['docker_collection'],
        'runtime_version':'profiles-v2.1','profile_versions':sorted({profile(aid)['profile_version'] for aid in plan['order']}),
        'production_validated':False,'authorizes_execution':False}
    save(out/'report.json',answer);return answer
