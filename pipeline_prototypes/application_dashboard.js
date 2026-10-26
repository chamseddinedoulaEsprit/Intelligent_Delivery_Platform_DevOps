/* Seven prototypes on the existing authenticated application. No fake examples. */
(() => {
  'use strict';
  const descriptions = {
    '1.02': ['predict-pipeline-failure', 'Prédiction des échecs CI', 'Features pré-run : files_changed, commit_size, previous_failure_rate, previous_duration… Modèle exploratoire ; aucun avantage établi sur la baseline historique.'],
    '2.01': ['evaluate-action', 'Risque des actions', 'decision_at, action {destructive,reversible}, checks. Risque de politique disponible ; probabilités apprises indisponibles.'],
    '2.02': ['root-cause-analysis', 'Hypothèses de cause', 'decision_at, observations [{id,available_at,service,text}]. Causes non confirmées ; confiance non calibrée laissée nulle.'],
    '2.08': ['rank-remediations', 'Classement des remédiations', 'decision_at, candidates, policy. Classement de politique consultatif ; succès des alternatives non mesuré.'],
    '3.03': ['scan-dependencies', 'Vulnérabilités des dépendances', 'manifest_type, manifest_text ; ou packages [{id,ecosystem,name,version}], roots, dependencies, transitives_complete. Scan OSV partiel signalé.'],
    '3.04': ['detect-config-drift', 'Dérives de configuration', 'expected_config, current_config, reference_version. approved_changes et rules facultatifs ; différence ne signifie pas changement non autorisé.'],
    '4.02': ['propagate-risk', 'Propagation entre pipelines', 'decision_at, pipeline_graph {nodes,edges,source}. Portée/blocages calculés ; probabilités downstream non disponibles.']
  };
  const node = (tag, text = '') => { const e = document.createElement(tag); e.textContent = text; return e; };
  function render(target, output, inputs) {
    target.replaceChildren();
    target.append(node('strong', output.validation.source === 'llm' ? 'Explication IA' : 'Règles / modèle classique'));
    target.append(node('p', `Statut : ${output.status} · prototype consultatif · aucune exécution autorisée`));
    if (output.analyzer === '1.02') {
      target.append(node('p', 'Attention : AP test 0,524, contre 0,730 pour la baseline historique ; test de 40 cas / 2 dépôts. Ce score n’est pas une probabilité validée pour votre projet.'));
      if (output.facts.failure_probability != null) target.append(node('h3', `${output.facts.prediction} · ${output.facts.risk_level} · score ${output.facts.failure_probability}`));
    }
    if (['2.01', '2.08', '4.02'].includes(output.analyzer)) target.append(node('p', 'Les données de résultats observés manquent pour les scores appris. Les faits et règles disponibles restent visibles.'));
    if (output.analyzer === '2.02') target.append(node('p', 'Hypothèses non confirmées, revue humaine nécessaire.'));
    if (output.analyzer === '3.03') for (const row of output.facts.findings || []) {
      target.append(node('h4', `${row.package} ${row.version} · ${row.vulnerability} · ${row.severity}`));
      target.append(node('p', 'Chemin fourni : ' + (row.dependency_path || ['inconnu']).join(' → ')));
    }
    if (output.analyzer === '3.04') for (const row of output.facts.changes || []) {
      target.append(node('h4', row.path));
      target.append(node('pre', JSON.stringify({expected: row.expected, observed: row.observed, authorized: row.authorized}, null, 2)));
    }
    if (output.analyzer === '4.02' && inputs.pipeline_graph) {
      target.append(node('h3', 'Graphe fourni — probabilités aval non estimées'));
      for (const [id, value] of Object.entries(inputs.pipeline_graph.nodes || {})) {
        const edges = (inputs.pipeline_graph.edges || []).filter(e => (Array.isArray(e) ? e[0] : e.from) === id).map(e => Array.isArray(e) ? e[1] : e.to);
        target.append(node('p', `${id} · état ${value.state || 'inconnu'} → ${edges.join(', ') || 'aucun successeur fourni'}`));
      }
    }
    const details = node('details'); details.append(node('summary', 'Faits, preuves et explication'), node('pre', JSON.stringify(output, null, 2))); target.append(details);
    for (const id of output.evidence_ids || []) {
      const b = node('button', id); b.type = 'button'; b.onclick = () => { details.open = true; details.scrollIntoView({block: 'nearest'}); }; target.append(b);
    }
  }
  window.SevenPrototypeUI = {render};
  function install() {
    if (!document.getElementById('token') || document.getElementById('seven-prototypes')) return;
    const section = node('section'); section.id = 'seven-prototypes'; section.append(node('h2', 'Sept analyses complémentaires · prototypes'));
    const select = node('select'); select.setAttribute('aria-label', 'Analyse complémentaire');
    for (const [id, entry] of Object.entries(descriptions)) { const option = node('option', `${id} · ${entry[1]}`); option.value = id; select.append(option); }
    const help = node('p'), input = node('textarea'); input.value = '{}'; input.setAttribute('aria-label', 'Observations JSON, données réelles requises');
    const button = node('button', 'Analyser'), state = node('p', 'Aucune observation fournie.'), output = node('div'); output.setAttribute('aria-live', 'polite');
    help.textContent = descriptions[select.value][2]; select.onchange = () => { help.textContent = descriptions[select.value][2]; output.replaceChildren(); };
    section.append(select, help, input, button, state, output);
    const anchor = document.getElementById('hybrid-analysis') || document.getElementById('token').closest('section'); anchor.after(section);
    async function api(path, body) {
      const response = await fetch(path, {method: body ? 'POST' : 'GET',
        headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + document.getElementById('token').value},
        ...(body ? {body: JSON.stringify(body)} : {})});
      const value = await response.json(); if (!response.ok) throw Error(value.error || 'Erreur API'); return value;
    }
    button.onclick = async () => {
      button.disabled = true; select.disabled = true; output.replaceChildren(); state.textContent = 'Analyse en attente…';
      try {
        const inputs = JSON.parse(input.value), route = descriptions[select.value][0];
        const queued = await api('/analysis/' + route, inputs), deadline = Date.now() + 300000;
        while (Date.now() < deadline) {
          const job = await api('/api/jobs/' + queued.job_id); state.textContent = job.progress || job.state;
          if (['completed', 'failed', 'cancelled'].includes(job.state)) {
            if (!job.result || !job.result.validation) throw Error('Résultat indisponible');
            render(output, job.result, inputs); return;
          }
          await new Promise(resolve => setTimeout(resolve, 1000));
        }
        throw Error('Délai d’affichage dépassé ; la tâche reste consultable dans la file.');
      } catch (e) { state.textContent = 'Erreur : ' + e.message; }
      finally { button.disabled = false; select.disabled = false; }
    };
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', install); else install();
})();
