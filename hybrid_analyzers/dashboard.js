/* Additive UI; all untrusted content is textContent, never HTML. */
(() => {
  'use strict';
  const labels = {'4.09': 'Chemin critique', '3.06': 'Couverture des changements',
    '1.01': 'Suggestion de passage CI', '1.04': 'Tests instables — hypothèses non confirmées'};
  const routes = {'4.09': 'critical-path', '3.06': 'change-coverage', '1.01': 'failure-excerpt', '1.04': 'flaky-test'};
  const node = (tag, text = '') => { const n = document.createElement(tag); n.textContent = text; return n; };
  function render(target, result) {
    target.replaceChildren();
    target.append(node('strong', result.validation.source === 'llm' ? 'Explication IA' : 'Règles automatiques'));
    target.append(node('p', `Statut : ${result.status} · prototype · aucune autorisation d’exécution`));
    const f = result.facts, a = result.analysis;
    if (result.analyzer === '4.09' && f.critical_path) {
      target.append(node('h3', 'Chemin critique calculé : ' + f.critical_path.join(' → ')));
      target.append(node('p', 'Durée : ' + f.total_s + ' secondes'));
      target.append(node('pre', JSON.stringify(f.jobs, null, 2)));
    }
    if (result.analyzer === '3.06') {
      target.append(node('h3', `${f.status || result.status} · couverture ${f.changed_coverage_pct ?? 'non mesurée'} %`));
      for (const gap of f.gaps || []) {
        target.append(node('h4', gap.gap_id + ' · ' + gap.file));
        target.append(node('pre', gap.code_excerpt));
      }
    }
    if (result.analyzer === '1.01') {
      target.append(node('p', 'Suggestion de passage uniquement. F1 val : 0,507 ; CV par projet : 0,250. Fiabilité exploratoire, aucun diagnostic.'));
      for (const c of f.candidates || []) {
        target.append(node('p', `Lignes ${c.start_line}–${c.end_line} · score ${c.score}`));
        target.append(node('mark', c.excerpt));
      }
    }
    if (result.analyzer === '1.04') {
      target.append(node('h3', f.observed_status || result.status));
      target.append(node('p', 'Causes possibles : hypothèses non confirmées.'));
    }
    target.append(node('h3', 'Explication et suggestions consultatives'));
    target.append(node('pre', JSON.stringify(a, null, 2)));
    const details = node('details'), summary = node('summary', 'Faits et preuves fournies');
    details.append(summary, node('pre', JSON.stringify(f, null, 2))); target.append(details);
    const references = node('div');
    for (const id of result.evidence_ids || []) {
      const button = node('button', id); button.type = 'button';
      button.onclick = () => { details.open = true; details.scrollIntoView({block: 'nearest'}); };
      references.append(button);
    }
    target.append(references);
  }
  window.HybridAnalysisUI = {render};
  function install() {
    if (!document.getElementById('token') || document.getElementById('hybrid-analysis')) return;
    const section = node('section'); section.id = 'hybrid-analysis';
    section.append(node('h2', 'Analyses hybrides · prototype'));
    const select = node('select');
    for (const [id, label] of Object.entries(labels)) { const option = node('option', `${id} · ${label}`); option.value = id; select.append(option); }
    const input = node('textarea'); input.value = '{}'; input.setAttribute('aria-label', 'Observations JSON nécessaires');
    const submit = node('button', 'Analyser les observations'), state = node('p', 'Aucune observation soumise.'), result = node('div');
    result.setAttribute('aria-live', 'polite');
    section.append(select, input, submit, state, result);
    document.getElementById('token').closest('section').after(section);
    async function api(path, body) {
      const response = await fetch(path, {method: body ? 'POST' : 'GET',
        headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + document.getElementById('token').value},
        ...(body ? {body: JSON.stringify(body)} : {})});
      const value = await response.json(); if (!response.ok) throw Error(value.error || 'Erreur API'); return value;
    }
    submit.onclick = async () => {
      submit.disabled = true; state.textContent = 'Analyse en attente…'; result.replaceChildren();
      try {
        const job = await api('/analysis/' + routes[select.value], JSON.parse(input.value));
        const deadline = Date.now() + 300000;
        while (Date.now() < deadline) {
          const row = await api('/api/jobs/' + job.job_id);
          state.textContent = row.progress || row.state;
          if (['completed', 'cancelled', 'failed'].includes(row.state)) {
            if (!row.result || !row.result.validation) throw Error('Résultat indisponible');
            render(result, row.result); return;
          }
          await new Promise(resolve => setTimeout(resolve, 1000));
        }
        throw Error('Délai d’affichage dépassé ; la tâche reste consultable dans la file.');
      } catch (e) { state.textContent = 'Erreur : ' + e.message; }
      finally { submit.disabled = false; }
    };
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', install);
  else install();
})();
