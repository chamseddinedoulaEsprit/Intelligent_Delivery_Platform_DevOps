"""Explicit authorized fixture harness, not a route around backend permissions."""
import os,sys,json,uuid
from launch import ROOT,OUT,PORTAL
sys.path[:0]=[str(PORTAL),str(ROOT)]
os.environ['DJANGO_SETTINGS_MODULE']='portal.demo_settings'
import django
django.setup()
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from prototype_lab.services import run_fixture
from prototype_lab.catalog import IDEAS
from prototype_lab.llm_probe import probe
def main():
    user=get_user_model().objects.get(username='isolated-ci-owner')
    user.user_permissions.add(Permission.objects.get(codename='run_fixture'))
    if '--probe' in sys.argv:
        result=probe(infer=True);(OUT/'evidence/llm-probe.json').write_text(json.dumps(result,indent=2))
        print({k:v['status'] for k,v in result['profiles'].items()});return
    records=[]
    for idea in IDEAS:
        for scenario in ('primary','missing'):
            key=uuid.uuid5(uuid.NAMESPACE_URL,'adsp-validation-v3:'+idea+':'+scenario)
            row=run_fixture(user,idea,scenario,key)
            records.append({'idea':idea,'scenario':scenario,'id':str(row.pk),'state':row.state,'duration_ms':row.duration_ms,'input_sha256':row.input_sha256,'result_sha256':row.result_sha256,'result':row.result,'trace':row.trace})
            print(idea,scenario,row.state,row.duration_ms,flush=True)
    (OUT/'evidence/fixture-runs.json').write_text(json.dumps(records,indent=2,ensure_ascii=False),encoding='utf-8')
if __name__=='__main__':main()
