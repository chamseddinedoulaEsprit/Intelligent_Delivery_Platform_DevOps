// Execute the actual UI event handlers against the live HTTP server.
// Minimal DOM harness: complements API tests, not a browser rendering test.
const fs=require('fs'),vm=require('vm'),assert=require('assert');
class Element {
 constructor(){this.value='';this.children=[];this.textContent='';this.disabled=false;this.dataset={}}
 append(child){this.children.push(child);if(!this.value&&child.value)this.value=child.value}
 replaceChildren(){this.children=[]}
}
const elements=new Map(),storage=new Map();
const document={getElementById:id=>{if(!elements.has(id))elements.set(id,new Element());return elements.get(id)},createElement:()=>new Element()};
document.getElementById('mode').value='tools';
const context={document,fetch:(url,options)=>fetch('http://localhost:8002'+url,options),setTimeout,clearTimeout,
 sessionStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)},console,Blob,URL};
vm.createContext(context);
const script=fs.readFileSync('index.html','utf8').split('<script>')[1].split('</script>')[0];vm.runInContext(script,context);
async function until(predicate){const deadline=Date.now()+30000;while(!predicate()){if(Date.now()>deadline)throw Error('UI deadline');await new Promise(r=>setTimeout(r,100))}}
(async()=>{
 await until(()=>document.getElementById('idea').children.length===31);
 assert(JSON.parse(document.getElementById('input').value).logs);
 for(const option of document.getElementById('idea').children){
  document.getElementById('idea').value=option.value;document.getElementById('idea').onchange();
  assert(JSON.parse(document.getElementById('input').value)._fixture);
  assert(document.getElementById('idea-title').textContent.startsWith(option.value));
  assert(document.getElementById('idea-function').textContent);
  assert(document.getElementById('idea-benefits').textContent);
  assert(document.getElementById('idea-limits').textContent);
  assert(document.getElementById('idea-workflow').children.length>=3);
 }
 document.getElementById('idea').value='2.03';document.getElementById('idea').onchange();
 assert.equal(document.getElementById('idea-status').textContent,'Idée sélectionnée');
 assert(JSON.parse(document.getElementById('input').value).components);
 document.getElementById('input').value='{}';
 await document.getElementById('example').onclick();
 assert(JSON.parse(document.getElementById('input').value)._fixture);
 await document.getElementById('one').onclick();
 await until(()=>!document.getElementById('one').disabled);
 assert(document.getElementById('computed').textContent.includes('/services/vote/redis/db'));
 await document.getElementById('all').onclick();
 await until(()=>!document.getElementById('all').disabled);
 assert.equal(document.getElementById('rows').children.length,31);
 assert.equal(document.getElementById('progress').value,31);
 assert.equal(document.getElementById('export').disabled,false);
 document.getElementById('rows').children[0].onclick();
 assert(document.getElementById('computed').textContent.includes('configuration'));
 assert.equal(document.getElementById('error').textContent,'');
 console.log('UI handlers passed: 31 French cards and automatic JSON examples, reset, individual test, full suite, progress, selected result, export enabled.');
})().catch(e=>{console.error(e);process.exitCode=1});
