"""Read-only local availability probe. No chat, model loading, pull or credentials."""
import json
import os
from pathlib import Path
import sys
from datetime import datetime, timezone
OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from lab.llm import OllamaClient
address=os.environ.get('IDP_OLLAMA','http://127.0.0.1:11434')
report={'checked_at':datetime.now(timezone.utc).isoformat(),'read_only':True,'inference_tested':False}
try:
    client=OllamaClient(address)
    report['tags']=client.request('/api/tags',timeout=3)
    report['loaded']=client.request('/api/ps',timeout=3)
    report['available']=True
except Exception as exc:
    report['available']=False
    report['error_type']=type(exc).__name__
    report['meaning']='Availability unverified; deterministic supervisor remains usable.'
(OUT/'ollama-availability.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'available':report['available'],'inference_tested':False,'error_type':report.get('error_type')}))
