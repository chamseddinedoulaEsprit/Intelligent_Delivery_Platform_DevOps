/* Opt-in UI module: reuses the page's authenticated api(path, body) function. */
export function mountAnalyses(host, api) {
  const node = (tag, text) => { const n = document.createElement(tag); n.textContent = text; return n; };
  const section = node('section', '');
  section.append(node('h2', 'Analyses calculées · explication consultative'));
  for (const [kind, title, fields] of [
    ['critical-path', '4.09 · Chemin critique', [['repo','owner/name'], ['workflow','ci.yml'], ['runs','10']]],
    ['change-coverage', '3.06 · Couverture des changements', [['base','main'], ['head','HEAD'], ['coverage_path','coverage.xml']]]
  ]) {
    const panel = node('div', ''); panel.className = 'tile'; panel.append(node('h3', title));
    const inputs = {};
    for (const [name, placeholder] of fields) {
      const label = node('label', name); const input = document.createElement('input');
      input.placeholder = placeholder; input.value = name === 'runs' ? '10' : '';
      label.append(input); panel.append(label); inputs[name] = input;
    }
    const button = node('button','Analyser'); const status = node('p','Aucune analyse lancée.');
    status.setAttribute('role','status'); const output = node('div','');
    button.onclick = async () => {
      button.disabled = true; status.textContent = 'Analyse en attente…'; output.replaceChildren();
      let submitted = false;
      try {
        const data = Object.fromEntries(Object.entries(inputs).map(([key,input]) => [key,key === 'runs' ? Number(input.value) : input.value]));
        const {job_id} = await api('/analysis/' + kind, data); submitted = true;
        let job;
        const deadline = Date.now() + 15 * 60 * 1000;
        do {
          if (Date.now() > deadline) throw Error('Délai d’affichage dépassé ; le job reste consultable : ' + job_id);
          await new Promise(resolve => setTimeout(resolve,1500));
          job = await api('/api/jobs/' + job_id);
          status.textContent = job.progress || job.state;
        } while (!['completed','failed','cancelled'].includes(job.state));
        if (job.state !== 'completed') throw Error(job.result?.message || job.result?.error || job.state);
        render(output, job.result, node);
        status.textContent = 'Analyse terminée · revue humaine requise.';
      } catch (error) { status.textContent = error.message; }
      finally { button.disabled = false; }
    };
    panel.append(button,status,output); section.append(panel);
  }
  host.append(section);
}

function render(host, result, node) {
  const facts = result.facts || {}, analysis = result.analysis || {};
  const llm = result.validation?.source === 'llm';
  host.append(node('strong',llm ? 'Explication IA' : 'Gabarit automatique'));
  host.append(node('p','Statut : ' + result.status));
  if (result.message) host.append(node('p',result.message));
  host.append(node('p',analysis.summary || analysis.pr_risk_summary || 'Explication indisponible.'));
  if (facts.critical_path) {
    host.append(node('h4','Chemin critique calculé'));
    host.append(node('strong',facts.critical_path.join(' → ')));
    host.append(node('p','Durée calculée : ' + facts.total_s + ' s'));
    for (const [job,timing] of Object.entries(facts.jobs || {}))
      host.append(node('p',job + ' · durée ' + timing.duration_s + ' s · marge ' + timing.slack_s + ' s'));
  }
  if ('changed_coverage_pct' in facts)
    host.append(node('p','Couverture des changements : ' + (facts.changed_coverage_pct == null ? 'non mesurable' : facts.changed_coverage_pct + ' %')));
  for (const gap of facts.gaps || []) {
    host.append(node('h4',gap.gap_id + ' · ' + gap.file + ' · lignes ' + gap.lines.join(', ')));
    host.append(node('pre',gap.code_excerpt));
  }
  for (const row of analysis.recommendations || [])
    host.append(node('p',row.action_id + ' · ' + row.rationale + ' · risque ' + row.risk));
  for (const row of analysis.untested_behaviors || [])
    host.append(node('p',row.gap_id + ' · ' + row.behavior + ' · risque ' + row.risk));
  for (const row of analysis.test_suggestions || [])
    host.append(node('p',row.gap_id + ' · ' + row.test_name + ' · ' + row.scenario + ' · assertions : ' + row.assertions.join('; ')));
  for (const job of facts.low_confidence_jobs || [])
    host.append(node('p','Mesures peu nombreuses : ' + job));
  for (const caveat of [...(analysis.caveats || []),...(facts.limitations || [])]) host.append(node('p',caveat));
  const details = node('details',''); details.append(node('summary','Faits, preuves et validation'));
  details.append(node('pre',JSON.stringify(result,null,2))); host.append(details);
}
