/* One selected portfolio, multiple explicit test scenarios; no hidden suite. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const node = (tag, text = '') => { const e = document.createElement(tag); e.textContent = text; return e; };
  let catalog = [], latest = null, active = false;
  async function api(path, body) {
    const response = await fetch(path, {method: body ? 'POST' : 'GET', headers: {'Content-Type': 'application/json', Authorization: 'Bearer ' + $('token').value}, ...(body ? {body: JSON.stringify(body)} : {})});
    const value = await response.json(); if (!response.ok) throw Error(value.error || 'Erreur API'); return value;
  }
  function chosen() { return catalog.find(r => r.id === $('idea').value); }
  function changeScenario() {
    const entry = chosen().scenarios.find(s => s.id === $('scenario').value);
    $('input').value = JSON.stringify(entry.input, null, 2);
    const origin = {synthetic_demonstration: 'Démonstration synthétique — pas des données réelles ni une évaluation', requires_real_user_coverage: 'Rapport de couverture réel à fournir', public_github_collection: 'Collecte GitHub publique réelle à l’exécution', declared_versions_from_repository: 'Versions déclarées dans le dépôt ; installation non vérifiée'};
    $('provenance').textContent = (origin[entry.provenance] || entry.provenance) + '. ' + entry.purpose;
  }
  function changeIdea() {
    const row = chosen(); $('scenario').replaceChildren();
    for (const entry of row.scenarios) { const option = node('option', entry.label); option.value = entry.id; $('scenario').append(option); }
    $('description').textContent = row.presentation.functionality;
    $('limits').textContent = 'Prototype consultatif. ' + row.presentation.limits;
    $('engine').textContent = row.presentation_engine === 'profile' ? 'Profil Ollama : ' + row.alias : 'Le code calcule, l’explication est vérifiée ; gabarit/règles si nécessaire.';
    changeScenario();
  }
  function render(data) {
    latest = data; const target = $('result'); target.replaceChildren();
    target.append(node('p', 'Prototype consultatif · revue humaine · aucune autorisation d’exécution'));
    if (data.validation) {
      target.append(node('strong', data.validation.source === 'llm' ? 'Explication IA' : 'Règles / calcul / modèle classique'));
      target.append(node('p', 'Statut : ' + data.status));
      if (data.analyzer === '2.01') {
        const policy = data.facts?.policy, checks = policy?.data?.checks || {};
        const tiers = {bounded: 'Risque encadré selon les règles', high: 'Risque élevé selon les règles', unknown: 'Risque indéterminé : contrôles incomplets'};
        const tier = policy?.data?.risk_tier;
        if (policy?.status === 'computed' && tiers[tier]) {
          target.append(node('h3', tiers[tier]), node('p', 'Évaluation par règles disponible ; probabilité d’échec indisponible.'));
          for (const [key, label] of Object.entries({preconditions: 'Préconditions', backup: 'Sauvegarde', restoration_test: 'Test de restauration', scope_verified: 'Périmètre vérifié'})) {
            target.append(node('p', label + ' : ' + (checks[key] === true ? 'déclaré satisfait' : checks[key] === false ? 'déclaré non satisfait' : 'non renseigné')));
          }
          target.append(node('p', 'Contrôles déclarés dans l’entrée, non vérifiés indépendamment. Ce niveau de politique ne prédit pas le succès de l’action.'));
        } else {
          target.append(node('p', 'Évaluation par règles indisponible : fournir une action avec destructive et reversible booléens, ainsi que les contrôles.'));
        }
        target.append(node('p', 'Prédiction indisponible : historique de résultats d’actions comparables et modèle calibré évalué indépendamment manquants. Aucun score ni impact n’est inventé.'));
      }
      if (data.analyzer === '1.01') target.append(node('p', 'Suggestion de passage uniquement · F1 val 0,507 / CV par projet 0,250.'));
      if (data.analyzer === '1.02') target.append(node('p', 'Modèle exploratoire : AP test 0,524 contre 0,730 pour l’historique ; score non validé sur votre projet.'));
      if (data.analyzer === '1.04' || data.analyzer === '2.02') target.append(node('p', 'Causes possibles non confirmées.'));
      if (data.facts.critical_path) target.append(node('h3', 'Chemin critique : ' + data.facts.critical_path.join(' → ')));
      for (const c of data.facts.candidates || []) { if (c.excerpt) { target.append(node('p', `Lignes ${c.start_line}–${c.end_line} · score ${c.score}`), node('mark', c.excerpt)); } }
      for (const gap of data.facts.gaps || []) target.append(node('h4', gap.gap_id + ' · ' + gap.file), node('pre', gap.code_excerpt));
    } else {
      for (const row of data.results || []) {
        target.append(node('h3', row.idea + ' · ' + (row.proposal?.decision || row.status)), node('p', 'Modèle : ' + (row.profile || 'non appelé')));
        if (row.proposal) target.append(node('p', row.proposal.reason), node('p', row.proposal.next_check || ''));
      }
    }
    const details = node('details'); details.open = true; details.append(node('summary', 'Faits, preuves et réponse complète'), node('pre', JSON.stringify(data, null, 2))); target.append(details);
    $('export').disabled = false;
  }
  $('connect').onclick = async () => {
    try {
      const rows = await api('/api/agents'); catalog = rows.filter(r => r.selection === 'selected');
      $('idea').replaceChildren(); for (const row of catalog) { const option = node('option', row.id + ' · ' + row.presentation_title); option.value = row.id; $('idea').append(option); }
      changeIdea(); $('state').textContent = `${catalog.length} idées sélectionnées · ${catalog.reduce((n,r)=>n+r.scenarios.length,0)} scénarios disponibles.`;
      for (const id of ['idea', 'scenario', 'run', 'reset']) $(id).disabled = false;
    } catch (e) { $('state').textContent = 'Connexion : ' + e.message; }
  };
  $('idea').onchange = changeIdea; $('scenario').onchange = changeScenario; $('reset').onclick = changeScenario;
  $('health').onclick = async () => { try { $('health-result').textContent = JSON.stringify(await api('/health/ready'), null, 2); } catch (e) { $('state').textContent = e.message; } };
  $('run').onclick = async () => {
    if (active) return; active = true; for (const id of ['run', 'idea', 'scenario']) $(id).disabled = true; $('result').replaceChildren(); $('state').textContent = 'Test en attente…';
    try {
      const row = chosen(), inputs = JSON.parse($('input').value);
      const body = row.presentation_engine === 'profile' ? {id: row.id, data: inputs, mode: 'personalized'} : inputs;
      const queued = await api(row.presentation_endpoint, body), deadline = Date.now() + 300000;
      while (Date.now() < deadline) {
        const job = await api('/api/jobs/' + queued.job_id); $('state').textContent = job.state + ' · ' + job.progress;
        if (['completed', 'failed', 'cancelled'].includes(job.state)) { render(job.result || {}); return; }
        await new Promise(resolve => setTimeout(resolve, 1000));
      }
      throw Error('Délai d’affichage dépassé ; la tâche reste dans la file.');
    } catch (e) { $('state').textContent = 'Erreur : ' + e.message; }
    finally { active = false; for (const id of ['run', 'idea', 'scenario']) $(id).disabled = false; }
  };
  $('export').onclick = () => { if (!latest) return; const url = URL.createObjectURL(new Blob([JSON.stringify(latest, null, 2)], {type: 'application/json'})); const a = node('a'); a.href = url; a.download = 'idp-presentation-result.json'; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000); };
})();
