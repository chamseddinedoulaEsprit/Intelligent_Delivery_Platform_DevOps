"""Remove only unused anonymous volumes proven to belong to the disposable probes."""
import json
import re
from .common import RESULTS, read, save, docker, utc


def main():
    area=RESULTS/'sealed';results=[]
    for case in read(area/'controller'/'references.json'):
        if case['name'] not in ('stopped-redis','stopped-db'):continue
        record=read(area/'controller'/'executions'/f"{case['run_id']}.json")
        inspected=json.loads(record['inspect']['stdout'])[0]
        expected='idp-evidence-'+case['run_id'][:16]
        if inspected['Name']!='/'+expected or record['create']['returncode']!=0 or record['cleanup']['returncode']!=0:
            raise ValueError('Disposable container ownership/removal not established')
        for mount in inspected.get('Mounts',[]):
            if mount['Type']!='volume':continue
            name=mount['Name']
            if not re.fullmatch('[0-9a-f]{64}',name):raise ValueError('Refuse to remove a named or unexpected volume')
            users=docker('ps','-aq','--filter','volume='+name,timeout=10)
            if users['returncode']!=0 or users['stdout'].strip():raise ValueError('Probe volume has users or cannot be verified')
            removed=docker('volume','rm',name,timeout=10)
            results.append(dict(case=case['name'],volume=name,container_users=users,removal=removed))
    save(area/'probe-volume-cleanup.json',dict(at=utc(),volumes=results))
    print(json.dumps(dict(volumes=len(results),removed=sum(r['removal']['returncode']==0 for r in results))))


if __name__=='__main__':main()
