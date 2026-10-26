"""Replay recorded API outcomes through the actual UI click handler in offline DOM."""
import argparse
import json
from pathlib import Path
import subprocess


HARNESS = r"""
const vm = require('node:vm'), assert = require('node:assert/strict');
let raw = ''; process.stdin.on('data', c => raw += c); process.stdin.on('end', async () => {
 const fixture = JSON.parse(raw), elements = {}, outcomes = []; let current;
 class Element { constructor(tag){this.tag=tag;this.children=[];this.textContent='';this.value='';} append(...c){this.children.push(...c);if(this.tag==='select'&&!this.value)this.value=c[0]?.value||'';} replaceChildren(){this.children=[];this.value='';} }
 const document={getElementById: id => elements[id] ||= new Element(['idea','scenario'].includes(id)?'select':'div'),createElement:tag=>new Element(tag)};
 const flatten=e=>e.textContent+'\n'+e.children.map(flatten).join('\n');
 const context={document,Date,console,setTimeout,fetch:async(path,options)=>{
   if(path==='/api/agents')return {ok:true,json:async()=>fixture.catalog};
   const row=fixture.catalog.find(r=>r.id===current.idea), scenario=row.scenarios.find(s=>s.id===current.scenario);
   if(path===row.presentation_endpoint){
    const actual=JSON.parse(options.body), expected=row.presentation_engine==='profile'?{id:row.id,data:scenario.input,mode:'personalized'}:scenario.input;
    assert.deepEqual(actual,expected);
    if(current.http_status!==202)return {ok:false,json:async()=>current.response};
    return {ok:true,json:async()=>({job_id:current.job_id})};
   }
   assert.equal(path,'/api/jobs/'+current.job_id);
   return {ok:true,json:async()=>({state:current.outcome,progress:'Recorded real execution',result:current.result})};
 }};
 vm.runInNewContext(fixture.script,context);await elements.connect.onclick();
 for(const entry of fixture.results){
  current=entry;elements.idea.value=entry.idea;elements.idea.onchange();elements.scenario.value=entry.scenario;elements.scenario.onchange();
  await elements.run.onclick();
  const state=elements.state.textContent, text=flatten(elements.result);
  outcomes.push({idea:entry.idea,scenario:entry.scenario,display_error:state.startsWith('Erreur :'),state,rendered_text:text});
 }
 console.log(JSON.stringify(outcomes));
});
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run')
    parser.add_argument('--script', default='model_workflow/selected_dashboard.js')
    args = parser.parse_args()
    run = Path(args.run)
    fixture = {'catalog': json.loads((run / 'catalog.json').read_text(encoding='utf-8')),
               'results': json.loads((run / 'results.json').read_text(encoding='utf-8')),
               'script': Path(args.script).read_text(encoding='utf-8')}
    result = subprocess.run(['node', '-e', HARNESS], input=json.dumps(fixture), capture_output=True, encoding='utf-8', timeout=30)
    if result.returncode:
        raise RuntimeError(result.stderr)
    outcomes = json.loads(result.stdout)
    output = run / ('rendering-proposed.json' if args.script != 'model_workflow/selected_dashboard.js' else 'rendering-current.json')
    output.write_text(json.dumps(outcomes, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'replayed': len(outcomes), 'display_errors': [{'idea':r['idea'],'scenario':r['scenario'],'state':r['state']} for r in outcomes if r['display_error']]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
