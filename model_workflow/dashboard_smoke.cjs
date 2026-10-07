// Execute through stdin, supplied with IDP_TEST_HTML/ROWS globals by the caller.
// DOM simulation only: this is not a browser rendering or accessibility audit.
const assert=require('node:assert/strict');
const vm=require('node:vm');
class Element {
  constructor(tag='div'){this.tagName=tag;this.children=[];this.value='';this.disabled=true;this.textContent=''}
  append(...nodes){this.children.push(...nodes);if(this.tagName==='select'&&!this.value&&nodes[0])this.value=nodes[0].value}
  replaceChildren(...nodes){this.children=[...nodes];if(this.tagName==='select')this.value=''}
  click(){}
}
const elements={};
const document={getElementById:id=>elements[id]||(elements[id]=new Element(id==='agent'?'select':'div')),createElement:tag=>new Element(tag)};
let requestBody;
const context={document,console,Blob,URL,setInterval:()=>1,clearInterval:()=>{},
 fetch:async(path,options)=>{
   if(path==='/api/agents')return {ok:true,json:async()=>IDP_TEST_ROWS};
   if(path==='/api/agent-run'){requestBody=JSON.parse(options.body);return {ok:true,json:async()=>({job_id:'test-job'})}}
   if(path==='/api/jobs/test-job')return {ok:true,json:async()=>({state:'completed',progress:'Finished',result:{results:[],completed:0,total:1}})};
   return {ok:false,status:404,json:async()=>({error:'test missing'})};
 }};
vm.createContext(context);vm.runInContext(IDP_TEST_HTML.match(/<script>([\s\S]*?)<\/script>/)[1],context);
(async()=>{
  document.getElementById('token').value='fictional-test-token';await elements.connect.onclick();
  assert.equal(elements.token.value,'');assert.equal(elements.agent.children.length,31);
  for(const row of IDP_TEST_ROWS){elements.agent.value=row.id;elements.agent.onchange();assert.equal(JSON.parse(elements.input.value).decision_at,row.example.decision_at);assert(elements.card.children.some(n=>n.textContent.includes(row.alias)))}
  elements.agent.value='3.03';elements.agent.onchange();elements.fixture.onclick();assert.equal(JSON.parse(elements.input.value)._fixture,true);assert(elements.source.textContent.includes('fictif'));elements.reset.onclick();assert.equal(JSON.parse(elements.input.value)._fixture,false);
  elements.agent.value='1.01';elements.agent.onchange();const edited=JSON.parse(elements.input.value);edited.phase='manual-presentation';elements.input.value=JSON.stringify(edited);
  await context.start(false);assert.equal(requestBody.id,'1.01');assert.equal(requestBody.data.phase,'manual-presentation');
  context.render({results:[{idea:'1.01',status:'disagrees',proposal:{decision:'code',reason:'Unsafe <script> is just text',next_check:'Review'},specialist:{computed:{decision:'configuration'}}}],total:1});
  assert.equal(elements.results.children.length,1);assert(elements.results.children[0].className.includes('warning'));
  context.render({results:[{idea:'2.01',status:'review_required',agrees_with_specialist:true,verification:{format_valid:true,reference_valid:true,decision_agreement:true,semantic_status:'contradiction_detected',issues:[{message:'Le modèle affirme true, mais destructive=false.'}],warnings:[]}}],total:1});
  assert(elements.results.children[0].className.includes('warning'));assert(elements.results.children[0].children.some(n=>n.textContent.includes('destructive=false')));
  assert(!IDP_TEST_HTML.includes('id="compare"'));assert(!IDP_TEST_HTML.includes('id="version"'));assert(!IDP_TEST_HTML.includes('id="paired"'));
  for(const score of [0,0.7321,1]){context.render({results:[{idea:'1.02',specialist:{computed:{decision:'scored',data:{class_score:score,model_version:'test-version',model_scope:'fictional_lab_only'}}},verification:{decision_agreement:false}}]});assert(elements.results.children[0].children.some(n=>n.textContent==='Score calculé : '+score));assert(elements.results.children[0].children.some(n=>n.textContent.includes('Désaccord :')))}
  context.render({results:[{idea:'1.08',explanation_mode:'controlled_tool_statement',next_check_mode:'controlled_review_procedure',specialist:{computed:{data:{matches:[{id:'real-source-id',similarity:0.5,text:'Symptoms',historical_resolution:'Original English procedure'}]}}}}]});
  assert(elements.results.children[0].children.some(n=>n.textContent.includes('Original English procedure')));
  assert(elements.results.children[0].children.some(n=>n.textContent.includes('formulation contrôlée')));
  assert(elements.results.children[0].children.some(n=>n.textContent.includes('procédure de revue')));
  const contents=n=>[n.textContent,...n.children.map(contents)].join(' ');
  for(const row of IDP_TEST_ROWS){
    elements.agent.value=row.id;elements.agent.onchange();
    const text=contents(elements.card);
    assert(text.includes('Architecture du pipeline · '+row.id));
    assert(text.includes('Messages du pipeline'));
    assert(text.includes('Réponses possibles du calcul spécialisé'));
    assert(!text.includes('undefined'));
    assert.equal(JSON.parse(elements.input.value).decision_at,row.example.decision_at);
  }
  vm.runInContext("for(const m of Object.values(pipelineCatalog)) for(const d of m.decisions) if(!pipelineMeanings[d]) throw Error('Missing decision description: '+d)",context);
  context.render({results:[{idea:'2.07',source_scope:'mixed',specialist:{computed:{decision:'simulation_passed',data:{simulated_state:{label:'<img onerror=alert(1)>'},checks:[]}}},request:{messages:[{content:'actual request'}]},response:{message:{content:'actual response'}}}]});
  const actual=contents(elements.results);
  assert(actual.includes('actual request'));assert(actual.includes('actual response'));
  assert(actual.includes('simulated_state'));assert(actual.includes('<img onerror=alert(1)>'));
  assert(actual.includes('simulation_passed'));
  context.render({results:[],error:'Laboratoire Docker indisponible'});
  assert(contents(elements.results).includes('Laboratoire Docker indisponible'));
  assert(elements.message.textContent.includes('Laboratoire Docker indisponible'));
  await elements.single.onclick();assert.equal(requestBody.mode,'personalized');
  await elements.workflow.onclick();assert.equal(requestBody.mode,'personalized');assert.equal(requestBody.suite,true);
  console.log(JSON.stringify({scope:'simulated DOM, not real browser rendering',passed:12,checks:['31 latest profile JSON selections','token cleared','edited JSON submitted','disagreement visible','fixture and observed sources','agreement alone never green','no comparison or version selector','individual and workflow use latest mode','original runbook and controlled-review labels visible','31 architecture panels retain input selection','all decision labels explained','actual messages and computed data rendered as text']}));
})().catch(e=>{console.error(e);process.exitCode=1});
