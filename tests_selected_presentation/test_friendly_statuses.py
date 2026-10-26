import json
from pathlib import Path
import shutil
import subprocess
import unittest


class FriendlyStatusTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node unavailable; no installation')
    def test_real_incomplete_results_have_help_and_preserve_contract(self):
        source = Path('artifacts/friendly-statuses-20261013/selected_dashboard.proposed.js').read_text(encoding='utf-8')
        source = source.replace('  function render(data) {', '  globalThis.renderForTest = render;\n  function render(data) {')
        rows = json.loads(Path('artifacts/all-presentation-scenarios-20261013/20261013T190730/results.json').read_text(encoding='utf-8'))
        outputs = [r['result'] for r in rows if r['result'].get('status') == 'needs_data']
        harness = r"""
const vm=require('node:vm'),assert=require('node:assert/strict');let raw='';process.stdin.on('data',c=>raw+=c);process.stdin.on('end',()=>{
 const fixture=JSON.parse(raw),elements={};
 class Element{constructor(tag){this.tag=tag;this.children=[];this.textContent='';}append(...c){this.children.push(...c);}replaceChildren(){this.children=[];}}
 const document={getElementById:id=>elements[id]||=new Element('div'),createElement:tag=>new Element(tag)};
 const context={document};vm.runInNewContext(fixture.script,context);
 for(const output of fixture.outputs){
  const before=JSON.stringify(output);context.renderForTest(output);
  assert.equal(JSON.stringify(output),before);assert.equal(output.status,'needs_data');
  const text=elements.result.children.filter(e=>e.tag==='p').map(e=>e.textContent).join('\n');
  assert.ok(!text.includes('needs_data'),text);assert.ok(text.includes('informations à compléter')||text.includes('Informations à compléter'),text);
  const details=elements.result.children.find(e=>e.tag==='details');assert.equal(details.open,false);
  assert.ok(details.children.find(e=>e.tag==='pre').textContent.includes('needs_data'));
 }
 assert.equal(fixture.outputs.length,21);console.log('21 real incomplete results explained; original machine statuses preserved.');
});
"""
        result = subprocess.run(['node', '-e', harness], input=json.dumps({'script': source, 'outputs': outputs}), text=True, encoding='utf-8', capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
