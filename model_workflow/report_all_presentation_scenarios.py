"""Summarize executed presentation checks without calling any model."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run')
    args = parser.parse_args()
    run = Path(args.run)
    rows = json.loads((run / 'results.json').read_text(encoding='utf-8'))
    events, counts = [], Counter()
    for row in rows:
        value = row.get('result') or {}
        counts['tasks_' + row['outcome']] += 1
        outputs = value.get('results') or [value]
        for output in outputs:
            status = output.get('status', 'no_status')
            counts['results_' + status] += 1
            if output.get('authorizes_execution') is not False:
                events.append({'idea': row['idea'], 'scenario': row['scenario'], 'issue': 'missing_or_invalid_execution_prohibition'})
            if output.get('verification', {}).get('decision_agreement') is False:
                events.append({'idea': row['idea'], 'scenario': row['scenario'], 'issue': 'model_specialist_disagreement'})
            if status in ('blocked', 'error') or row['outcome'] != 'completed':
                events.append({'idea': row['idea'], 'scenario': row['scenario'], 'issue': status, 'reason': output.get('error') or output.get('analysis')})
    render = json.loads((run / 'rendering-current.json').read_text(encoding='utf-8'))
    summary = {'executed': len(rows), 'expected': 48, 'counts': dict(counts), 'events': events,
               'rendered': len(render), 'display_errors': [r for r in render if r['display_error']],
               'browser_visual_check_performed': False, 'fine_tuning_performed': False, 'independent_evaluation': False}
    (run / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    lines = ['# Tests des scénarios de présentation', '',
             f'[FAIT] {len(rows)}/48 scénarios exécutés via API authentifiée locale, séquentiellement. Données de démonstration déclarées ; aucun corpus de test fermé ouvert.',
             '', '[FAIT] Comptes des tâches et résultats : ' + json.dumps(dict(counts), ensure_ascii=False),
             '', f'[FAIT] {len(render)} résultats rejoués dans le gestionnaire de clic JavaScript par simulateur DOM hors réseau ; {len(summary["display_errors"])} erreurs d’affichage.',
             '', '[FAIT] Correctif d’affichage validé et appliqué : quota HTTP 429, erreurs de tâche, résultats partiels, rejets et désaccords rendus visibles. Aucun statut backend changé en succès.',
             '', '[FAIT] Limitation de quota rencontrée par le premier lanceur, corrigée dans le lanceur ; tâche déjà soumise récupérée par son identifiant sans la dupliquer. Original conservé dans original-3.03-unpinned.json.',
             '', '[INTERPRÉTATION] Un needs_data sur entrée absente, couverture manquante ou prédiction non disponible est un comportement attendu, pas une erreur à masquer. Une tâche completed ne valide ni la précision ni la pertinence de la proposition.',
             '', '[INCONNU] Aucun contrôle visuel en navigateur réel ; simulation DOM uniquement. La qualité sémantique des textes libres reste à revoir humainement.',
             '', '## Alertes observées', '']
    lines += ['- [FAIT] ' + json.dumps(event, ensure_ascii=False) for event in events]
    lines += ['', '## Reproduction', '', '`python -m model_workflow.test_all_presentation_scenarios` lance une NOUVELLE campagne consultative, avec appels Ollama et collecte réseau selon les scénarios.',
              '', f'`python -m model_workflow.check_all_scenario_rendering {run.as_posix()}` rejoue les résultats conservés sans génération.',
              '', '`python -m unittest discover -s tests_selected_presentation -v` ; `python -m pipeline_prototypes.run_integration_tests`.', '', '[FAIT] Statut : prototypes consultatifs. Aucune exécution de remédiation déclenchée.']
    (run / 'rapport.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    files = list(run.glob('*')) + [Path('model_workflow/selected_dashboard.js')]
    (run / 'manifest.json').write_text(json.dumps({str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file() and p.name != 'manifest.json'}, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    main()
