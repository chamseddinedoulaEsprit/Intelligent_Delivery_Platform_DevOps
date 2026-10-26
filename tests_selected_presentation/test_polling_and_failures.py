import json
from pathlib import Path
import shutil
import subprocess
import unittest


HARNESS = r"""
const vm=require('node:vm'), assert=require('node:assert/strict');
let raw='';process.stdin.on('data',c=>raw+=c);process.stdin.on('end',async()=>{
 const fixture=JSON.parse(raw);let posts=0,waits=0;const elements={};
 class Element{constructor(tag){this.tag=tag;this.children=[];this.value='';this.textContent='';}append(...c){this.children.push(...c);if(this.tag==='select'&&!this.value)this.value=c[0]?.value||'';}replaceChildren(){this.children=[];this.value='';}}
 const document={getElementById:id=>elements[id]||=new Element(['idea','scenario'].includes(id)?'select':'div'),createElement:tag=>new Element(tag)};
 const row={id:'2.01',selection:'selected',presentation_title:'Demo',presentation_engine:'seven',presentation_endpoint:'/analysis/evaluate-action',presentation:{functionality:'Demo',limits:'Prototype'},scenarios:[{id:'test',label:'Demo',input:{},provenance:'synthetic_demonstration',purpose:'Offline test'}]};
 const context={document,Date,setTimeout:fn=>{waits++;fn();},fetch:async(path,options)=>{
  if(path==='/api/agents')return {ok:true,status:200,json:async()=>[row]};
  if(path==='/analysis/evaluate-action'){
    posts++; if(posts===1)return {ok:false,status:429,json:async()=>({error:'Local quota exceeded'})};
    return {ok:true,status:202,json:async()=>({job_id:'unit-job'})};
  }
  assert.equal(path,'/api/jobs/unit-job');return {ok:true,status:200,json:async()=>({state:'failed',result:{error:'unit_failure'},progress:'failed'})};
 }};
 vm.runInNewContext(fixture.script,context);await elements.connect.onclick();await elements.run.onclick();
 assert.equal(posts,2);assert.equal(waits,1);assert.equal(elements.state.textContent,'Erreur : unit_failure');
 assert.equal(elements.result.children.length,0);assert.equal(elements.run.disabled,false);
 console.log('Quota response retried once; task failure visible; controls released.');
});
"""


class PollingAndFailuresTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node missing; no install')
    def test_quota_retry_and_failed_job_are_explicit(self):
        script = Path('model_workflow/selected_dashboard.js').read_text(encoding='utf-8')
        result = subprocess.run(['node', '-e', HARNESS], input=json.dumps({'script': script}), text=True, encoding='utf-8', capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
