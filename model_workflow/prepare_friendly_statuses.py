"""Prepare French presentation labels; retain original machine contracts."""
import difflib
import hashlib
import json
from pathlib import Path


def main():
    source = Path('model_workflow/selected_dashboard.js')
    before = source.read_text(encoding='utf-8')
    helper = """  function statusText(data) {
    if (data.status !== 'needs_data') return ({ok: 'Analyse disponible', error: 'Analyse interrompue'})[data.status] || data.status;
    const facts = data.facts || {};
    const partial = (data.evidence_ids || []).length > 0 || facts.policy?.status === 'computed' || facts.policy_ranking?.status === 'computed' || facts.deterministic_propagation?.status === 'computed';
    return partial ? 'Analyse partielle — informations à compléter' : 'Informations à compléter avant analyse';
  }
  function completionHelp(idea) {
    return {
      '1.01': 'Ajoutez le log CI du job à analyser.',
      '1.02': 'Renseignez les caractéristiques observées du pipeline avant son exécution.',
      '1.04': 'Fournissez au moins trois essais du même test avec les mêmes conditions déclarées, leurs résultats et leurs logs.',
      '2.01': 'Les règles peuvent être consultées. Une probabilité fiable demande un historique de résultats d’actions comparables et un modèle évalué ; aucun champ saisi ne remplace cette validation.',
      '2.02': 'Ajoutez des observations horodatées avec leurs identifiants et les services concernés.',
      '2.08': 'Le classement par politique reste consultable. La qualité d’un classement appris nécessite des résultats réels de remédiations comparables.',
      '3.03': 'Fournissez les versions exactes et un graphe de dépendances résolues pour compléter le scan ; les résultats partiels restent visibles.',
      '3.06': 'Fournissez un vrai rapport de couverture du dépôt analysé et des révisions Git valides. Aucun rapport n’est créé artificiellement.',
      '4.02': 'La propagation du graphe reste consultable. Les probabilités de panne nécessitent des observations historiques des pipelines liés.',
      '4.09': 'Vérifiez le dépôt, le workflow et l’accès GitHub ; les runs doivent fournir des jobs comparables avec leurs durées.'
    }[idea] || 'Complétez les observations nécessaires à cette analyse.';
  }
"""
    after = before.replace('  function render(data) {', helper + '  function render(data) {')
    old = "      target.append(node('p', 'Statut : ' + data.status));"
    new = "      target.append(node('p', 'État : ' + statusText(data)));\n      if (data.status === 'needs_data') target.append(node('p', completionHelp(data.analyzer)));"
    assert after.count(old) == 1
    after = after.replace(old, new)
    old = "      if (data.analysis?.summary || data.analysis?.explanation || data.analysis?.message) target.append(node('p', data.analysis.summary || data.analysis.explanation || data.analysis.message));"
    new = "      if (data.status !== 'needs_data' && (data.analysis?.summary || data.analysis?.explanation || data.analysis?.message)) target.append(node('p', data.analysis.summary || data.analysis.explanation || data.analysis.message));"
    assert after.count(old) == 1
    after = after.replace(old, new)
    old = "      if (missing.length) target.append(node('p', 'Données ou validations manquantes : ' + missing.join(', ')));"
    new = "      if (missing.length && data.status !== 'needs_data') target.append(node('p', 'Données ou validations manquantes : ' + missing.join(', ')));"
    assert after.count(old) == 1
    after = after.replace(old, new)
    after = after.replace("details.open = true; details.append(node('summary', 'Faits, preuves et réponse complète')", "details.open = false; details.append(node('summary', 'Détails techniques : faits, preuves et réponse complète')")
    out = Path('artifacts/friendly-statuses-20261013')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'selected_dashboard.proposed.js').write_bytes(after.encode('utf-8'))
    (out / 'integration-proposee.diff').write_text(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), fromfile='a/model_workflow/selected_dashboard.js', tofile='b/model_workflow/selected_dashboard.js')), encoding='utf-8')
    (out / 'hashes.json').write_text(json.dumps({'before': hashlib.sha256(source.read_bytes()).hexdigest(), 'proposed': hashlib.sha256(after.encode()).hexdigest()}, indent=2), encoding='utf-8')
    print('French status labels prepared; backend statuses unchanged. Review integration-proposee.diff.')


if __name__ == '__main__':
    main()
