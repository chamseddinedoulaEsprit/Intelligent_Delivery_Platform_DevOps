import json
from pathlib import Path
import shutil
import subprocess
import unittest
from model_workflow.selected_portfolio import scenarios
from pipeline_prototypes.operations import action_risk


class ActionRiskDisplayTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node unavailable; no installation')
    def test_real_policy_results_have_distinct_explanations(self):
        script = Path('artifacts/action-risk-display-20261013/selected_dashboard.proposed.js').read_text(encoding='utf-8')
        # Expose the existing render function only inside this offline VM test.
        script = script.replace('  function render(data) {', '  globalThis.renderForTest = render;\n  function render(data) {')
        harness = r"""
const vm = require('node:vm'), assert = require('node:assert/strict');
let raw = ''; process.stdin.on('data', c => raw += c); process.stdin.on('end', () => {
 const fixture = JSON.parse(raw), elements = {};
 class Element { constructor(){this.children=[];this.textContent='';} append(...c){this.children.push(...c);} replaceChildren(){this.children=[];} }
 const document = {getElementById: id => elements[id] ||= new Element(), createElement: () => new Element()};
 const context = {document}; vm.runInNewContext(fixture.script, context);
 const flatten = e => e.textContent + '\n' + e.children.map(flatten).join('\n');
 for(const entry of fixture.outputs){
  context.renderForTest(entry.result);
  const result = elements.result;
  const visible = result.children.filter(e => e.children.length === 0).map(flatten).join('\n');
  assert.ok(visible.includes(entry.expected), visible);
  assert.ok(visible.includes('Statut : needs_data'));
  assert.ok(visible.includes('probabilité d’échec indisponible'));
  assert.ok(visible.includes('non vérifiés indépendamment'));
 }
 console.log('Three real rule outputs rendered with distinct tiers; needs_data preserved.');
});
"""
        labels = {'checked': 'Risque encadré selon les règles', 'destructive': 'Risque élevé selon les règles', 'missing': 'Risque indéterminé : contrôles incomplets'}
        outputs = [{'result': action_risk(s['input']), 'expected': labels[s['id']]} for s in scenarios('2.01')]
        result = subprocess.run(['node', '-e', harness], input=json.dumps({'script': script, 'outputs': outputs}), capture_output=True, text=True, encoding='utf-8', timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == '__main__':
    unittest.main()
