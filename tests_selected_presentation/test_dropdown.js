/* Offline DOM harness, not a real browser test. Receives fixtures on stdin. */
const vm = require('node:vm');
const assert = require('node:assert/strict');
let input = '';
process.stdin.setEncoding('utf8');
process.stdin.on('data', chunk => input += chunk);
process.stdin.on('end', async () => {
  const fixture = JSON.parse(input);
  class Element {
    constructor(tag) { this.tag = tag; this.children = []; this.value = ''; this.textContent = ''; }
    append(...children) { this.children.push(...children); if (this.tag === 'select' && !this.value) this.value = children[0]?.value || ''; }
    replaceChildren(...children) { this.children = []; this.value = ''; this.append(...children); }
  }
  const ids = ['token','idea','scenario','input','description','limits','engine','provenance','result','connect','health','health-result','run','reset','export','state'];
  const elements = Object.fromEntries(ids.map(id => [id, new Element(['idea','scenario'].includes(id) ? 'select' : 'div')]));
  const context = {document: {getElementById: id => elements[id], createElement: tag => new Element(tag)},
    fetch: async path => { assert.equal(path, '/api/agents'); return {ok:true, json: async () => fixture.rows}; }, setTimeout, Date, JSON, Error, console};
  vm.runInNewContext(fixture.script, context);
  await elements.connect.onclick();
  assert.equal(elements.idea.children.length, 16);
  let scenarios = 0;
  for (const row of fixture.rows) {
    elements.idea.value = row.id;
    elements.idea.onchange();
    assert.equal(elements.scenario.children.length, 3);
    for (const entry of row.scenarios) {
      elements.scenario.value = entry.id;
      elements.scenario.onchange();
      assert.deepEqual(JSON.parse(elements.input.value), entry.input);
      assert.ok(elements.provenance.textContent.includes(entry.purpose));
      scenarios++;
    }
  }
  assert.equal(scenarios, 48);
  console.log('Offline DOM: 16 ideas, 48 scenario selections and exact JSON inputs passed.');
});
