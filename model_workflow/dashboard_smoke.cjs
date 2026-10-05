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
  for(const row of IDP_TEST_ROWS){elements.agent.value=row.id;elements.agent.onchange();assert.equal(JSON.parse(elements.input.value).decision_at,row.example.decision_at);assert(elements.card.children.some(n=>n.textContent.includes(row.legacy_profile.alias)))}
  elements.agent.value='3.03';elements.agent.onchange();elements.fixture.onclick();assert.equal(JSON.parse(elements.input.value)._fixture,true);assert(elements.source.textContent.includes('fictif'));elements.reset.onclick();assert.equal(JSON.parse(elements.input.value)._fixture,false);
  elements.agent.value='1.01';elements.agent.onchange();const edited=JSON.parse(elements.input.value);edited.phase='manual-presentation';elements.input.value=JSON.stringify(edited);
  await context.start(false);assert.equal(requestBody.id,'1.01');assert.equal(requestBody.data.phase,'manual-presentation');
  context.render({results:[{idea:'1.01',status:'disagrees',proposal:{decision:'code',reason:'Unsafe <script> is just text',next_check:'Review'},specialist:{computed:{decision:'configuration'}}}],total:1});
  assert.equal(elements.results.children.length,1);assert(elements.results.children[0].className.includes('warning'));
  context.render({results:[{idea:'2.01',status:'review_required',agrees_with_specialist:true,verification:{format_valid:true,reference_valid:true,decision_agreement:true,semantic_status:'contradiction_detected',issues:[{message:'Le modèle affirme true, mais destructive=false.'}],warnings:[]}}],total:1});
  assert(elements.results.children[0].className.includes('warning'));assert(elements.results.children[0].children.some(n=>n.textContent.includes('destructive=false')));
  await context.start(false,'comparison');assert.equal(requestBody.mode,'comparison');
  await elements.single.onclick();assert.equal(requestBody.mode,'legacy');const retainedInput=elements.input.value;elements.version.value='personalized';elements.version.onchange();assert.equal(elements.input.value,retainedInput);assert(elements.card.children.some(n=>n.textContent.includes(IDP_TEST_ROWS.find(r=>r.id==='1.01').alias)));await elements.single.onclick();assert.equal(requestBody.mode,'personalized');
  console.log(JSON.stringify({scope:'simulated DOM, not real browser rendering',passed:8,checks:['31 JSON selections','token stays out of DOM after connection','edited JSON submitted','disagreement remains visible','fictional and actual source selection','agreement alone never green','comparison uses same input','individual version selector submits selected mode']}));
})().catch(e=>{console.error(e);process.exitCode=1});
