"""One manual local integration check; not a benchmark or production incident."""
import json
from datetime import datetime, timezone
from pathlib import Path

from platform_lab.tools import example, execute
from .profile_404 import TAG
from .review_v21 import profile, propose


def main():
    root=Path(__file__).resolve().parents[1]
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=root/'artifacts'/('profile404-application-smoke-'+stamp)
    out.mkdir(parents=True,exist_ok=False)
    data=example('4.04')
    calculation=execute('4.04',data)
    metadata=profile('4.04')
    (out/'input.json').write_text(json.dumps({'input':data,'computed':calculation,
        'source':'fictional_manual_integration_fixture'},ensure_ascii=False,indent=2),encoding='utf-8')
    if metadata['alias']!=TAG:
        raise RuntimeError('Application profile is not configured for Qwen base')
    result=propose('4.04',data,calculation,{'kind':'fictional_manual_integration_fixture'},timeout=180)
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    summary={key:result.get(key) for key in ('profile','profile_version','status','model_called',
        'execution_kind','generated_tokens','stop_reason','rejected_by_guard','model_abstained','error')}
    summary.update(artifact_directory=str(out),benchmark=False)
    (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2),flush=True)
    if result['status']!='review_required' or result['profile']!=TAG:
        raise RuntimeError('Integration check failed; raw result retained, no retry')


if __name__=='__main__': main()
