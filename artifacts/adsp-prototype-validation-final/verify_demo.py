import os,sys,subprocess,json
from launch import OUT,ROOT,PORTAL,PYTHON,environment
def main():
    full='full' in sys.argv
    apps=['workflow','console','delivery','supervisor','ci_integration','prototype_lab'] if full else ['prototype_lab']
    commands=[['test',*apps,'--settings=prototype_lab.test_settings','-v','2'],['check','--settings=portal.demo_settings'],['makemigrations','--check','--dry-run','--settings=portal.demo_settings']]
    records=[]
    for i,args in enumerate(commands):
        name=('full' if full else 'lab')+'-'+str(i)+'.log'
        with (OUT/'evidence'/name).open('w',encoding='utf-8') as log:
            p=subprocess.run([str(PYTHON),'-B',str(PORTAL/'manage.py'),*args],cwd=PORTAL,env=environment(),stdout=log,stderr=subprocess.STDOUT,shell=False)
        records.append({'args':args,'exit_code':p.returncode,'log':name});print(name,p.returncode,flush=True)
        if p.returncode:break
    (OUT/'evidence'/('full-results.json' if full else 'lab-results.json')).write_text(json.dumps(records,indent=2))
    return int(any(x['exit_code'] for x in records))
if __name__=='__main__':raise SystemExit(main())
