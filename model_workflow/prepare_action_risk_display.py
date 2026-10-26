"""Prepare the action-risk presentation correction for approval."""
import difflib
import hashlib
import json
from pathlib import Path


def main():
    source = Path('model_workflow/selected_dashboard.js')
    before = source.read_text(encoding='utf-8')
    anchor = "      if (data.analyzer === '1.01')"
    insertion = """      if (data.analyzer === '2.01') {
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
"""
    assert before.count(anchor) == 1
    after = before.replace(anchor, insertion + anchor)
    out = Path('artifacts/action-risk-display-20261013')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'selected_dashboard.proposed.js').write_text(after, encoding='utf-8')
    diff = ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True), fromfile='a/' + str(source), tofile='b/' + str(source)))
    (out / 'integration-proposee.diff').write_text(diff, encoding='utf-8')
    (out / 'hashes.json').write_text(json.dumps({'before': hashlib.sha256(source.read_bytes()).hexdigest(), 'proposed': hashlib.sha256(after.encode()).hexdigest()}, indent=2), encoding='utf-8')
    print(diff)


if __name__ == '__main__':
    main()
