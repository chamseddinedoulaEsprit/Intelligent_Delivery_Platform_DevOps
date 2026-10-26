"""Summarize actual scenario artifacts, hash delivery, no inference or test reads."""
import csv
from collections import Counter
import hashlib
import importlib.metadata
import json
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    out = root / 'artifacts/hybrid-architecture-20261013'
    rows = [json.loads(line) for line in (out / 'real-scenarios/results.jsonl').read_text(encoding='utf-8').splitlines()]
    summary = []
    for row in rows:
        validation = []
        folder = out / 'real-scenarios' / (row['analyzer'].replace('.', '-') + '-' + ('llama' if row['model'].startswith('llama') else 'qwen'))
        for path in folder.glob('*/*.json'):
            event = json.loads(path.read_text(encoding='utf-8'))
            if event.get('event') == 'validation':
                validation.append({'generation': event.get('generation'), 'errors': event['validation'].get('errors', [])})
        summary.append({'analyzer': row['analyzer'], 'model': row['model'], 'duration_s': row['duration_s'],
                        'transport_errors': row['transport_errors'], 'status': row['result']['status'],
                        'source': row['result']['validation']['source'], 'response_validations': validation})
    totals = {'runs': len(rows), 'llm_accepted': sum(r['source'] == 'llm' for r in summary),
              'fallbacks': sum(r['source'] in ('template_fallback', 'rules') for r in summary),
              'transport_errors': sum(r['transport_errors'] for r in summary),
              'scope': 'five local smoke attempts, not task accuracy or deployment reliability',
              'coverage_demo_blocked': 'coverage.py_not_installed', 'test_101_opened': False,
              'full_api_to_browser_executed': False, 'existing_app_files_modified': False}
    versions = {name: importlib.metadata.version(name) for name in ('jsonschema', 'PyYAML', 'numpy', 'scipy', 'scikit-learn', 'requests')}
    (out / 'scenario-summary.json').write_text(json.dumps({'totals': totals, 'attempts': summary, 'versions': versions}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    with (out / 'revue-humaine.csv').open('w', encoding='utf-8', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['analyzer', 'model', 'provenance', 'pertinence_1_5', 'preuves_pertinentes', 'hypotheses_prudentes', 'commentaire'])
        for row in rows:
            writer.writerow([row['analyzer'], row['model'], row['provenance'], '', '', '', ''])
        writer.writerow(['3.06', '', 'bloqué : coverage.py absent', '', '', '', ''])
    table = '\n'.join('| ' + ' | '.join([r['analyzer'], r['model'], r['source'], f"{r['duration_s']:.2f}", str(r['transport_errors'])]) + ' |' for r in summary)
    errors = '\n'.join('- [FAIT] ' + r['analyzer'] + ' / ' + r['model'] + ' : ' +
                       json.dumps(r['response_validations'], ensure_ascii=False) for r in summary)
    report = f'''# Architecture hybride — 13 octobre 2026 — prototype

[FAIT] Livraison additive des étapes 2 à 7 sous forme de modules et d'une proposition d'intégration. Étape 8 partiellement exécutée : fonctions de service avec sources réelles et clients Ollama, tests API/queue et DOM hors réseau. **Aucun bout en bout sur le serveur de l'application ni navigateur réel**, car les deux fichiers à modifier attendent l'accord utilisateur. Le scénario de couverture réelle reste bloqué. Aucun fine-tuning, installation, modification de operations.py, ni lecture du test de 21.

## Architecture et fichiers

[FAIT] `hybrid_analyzers/service.py` fournit les cinq fonctions publiques ; ses quatre analyseurs s'enregistrent dans un nouveau Registry par analyse, puis utilisent analysis_framework et explainer_core. Transport via lab.llm.OllamaClient. Calculs DAG, what-if, diff et adaptateurs coverage importés ; pas de copie des algorithmes de operations.py. Schémas/validateurs spécifiques, sources llm/template_fallback/rules, authorizes_execution=false.

[FAIT] Fichiers créés dans hybrid_analyzers/ : __init__.py, common.py, critical_path.py, coverage.py, failure_excerpt.py, flaky_test.py, github_names.py, service.py, api_extension.py, dashboard.js, prepare_diff.py, prepare_coverage_demo.py, run_real_scenarios.py, run_tests.py, cli.py, finish_report.py, README.md. Tests : tests_hybrid/test_analyzers.py et tests_hybrid/test_api_ui.py. Artifacts : ce rapport, journaux, empreintes, diff, CSV de revue vide, cache GitHub et scénarios listés dans le manifeste.

## Calculs et données vérifiés

[FAIT] 4.09 : pytest-dev/pluggy, test.yml, commit **6995073de5ebc58d97dc017a7c2b7c5904f4c485**, workflow SHA256 **a2f154d574a20eba3e3aeb79a49f06fdbb88ee640b221592d840e87b52016efb**. Licence MIT récupérée à ce commit : [source](https://github.com/pytest-dev/pluggy/blob/6995073de5ebc58d97dc017a7c2b7c5904f4c485/LICENSE). Dix derniers runs réussis demandés, seulement **trois** runs comparables du dépôt retenus : 38346397149, 38344082734, 38316063119. Durées de jobs de l'API réellement récupérées, maxima de matrix puis médianes ; DAG environ 70 secondes. Ce n'est pas une mesure d'accélération CI réalisée.

[FAIT] La première collecte deploy.yml n'avait aucun run admissible. Le collecteur historique de test.yml ne reconnaissait pas les noms matrix avec propriétés include ajoutées. Adaptation additive : nom d'affichage fondé sur les axes originaux, correspondance unique ; timings observés conservés, code historique intact. Échecs et correction conservés dans github-collection-diagnostic.json, github-test-diagnostic.json et les journaux de collecte.

[FAIT] 3.06 : mini-dépôt explicitement artificiel construit pour la démonstration, commits **5847fde64c853033c32c8ec7df935667663f3e26** et **8458e0f5358664a2e135cde161017fff8d65131b**, test réellement exécuté et passé. **coverage.py absent ; aucun rapport ni pourcentage de couverture réelle inventé.** Les huit cas de couverture et quatre formats restent des fixtures unitaires, pas cette mesure réelle.

[FAIT] 1.01 : premier log de validation LogChunks dans l'ordre figé ; seule son entrée a été passée au moteur. Pickle local SHA256 65c295bac7fe993562d6d6f2b8c4088c39bf20b1f10b44eef7a3ec8564fb6056, entraîné précédemment sur train uniquement, hash de train vérifié. Aucun réentraînement ni test ouvert. La sortie est une **suggestion de passage**, scores non calibrés ; F1 historique val 0,507, CV par projet 0,250, pas un score de cette démonstration.

[FAIT] 1.04 : trois reruns **synthétiques explicitement étiquetés**, mêmes contrôles fournis, mélange pass/fail réel dans cette fixture ; état flaky_observed. Aucun dataset d'apprentissage admissible. Indéterminé sans citation, catégories de causes possibles fermées, confirmed=false. Aucun lien causal validé.

## Essais locaux Ollama exécutés

[FAIT] Plan écrit avant les appels : Llama 3.1 8B d'abord, Qwen3-4B uniquement après une erreur de transport Llama ; température 0, seed 42, contexte 8192, sortie 512, timeout par requête 45 s, keep_alive 5m. Deux rejets maximum, un retry de transport séparé. Le changement de modèle motivé par transport n'est pas une optimisation après scoring.

| Analyseur | Modèle | Source finale | Durée totale s | Erreurs transport |
|---|---|---|---:|---:|
{table}

[FAIT] Sur **5 tentatives de modèle**, 1 réponse LLM acceptée, 4 replis (**80 %**) et 6 erreurs de transport. Comptes par analyseur : 4.09, 1 repli/2 tentatives ; 1.01, 2/2 ; 1.04, 1/1 ; 3.06, non exécuté. Durées incluent les retries, la collecte préalable 4.09 est séparée. Ces nombres ne sont ni une mesure d'exactitude, ni un taux de fiabilité en production.

[FAIT] Contrôles des réponses et motifs d'arrêt :

{errors}

[FAIT] Toutes les sorties brutes, métadonnées de génération et validations sont préservées dans real-scenarios/. Une erreur de transport ne permet pas de connaître le motif d'arrêt de la génération serveur ; ce motif reste inconnu, jamais assimilé automatiquement à une troncature.

## API et affichage : diff en attente

[FAIT] Diff complet : artifacts/hybrid-architecture-20261013/integration-proposee.diff. platform_lab/api.py : import des mixins, Runtime/Handler héritent de ces mixins, branche de traitement dans le worker existant, CSP permet script local. platform_lab/dashboard.html : un script local ajouté. **Aucun des deux fichiers modifié**. Les quatre routes POST sont prêtes dans l'extension : /analysis/critical-path, /analysis/change-coverage, /analysis/failure-excerpt, /analysis/flaky-test.

[FAIT] Emplacement choisi : panneau commun après Accès local, réutilisant le jeton gardé en mémoire et la file existante. Badge IA/règles, chemin critique mis en évidence, blocs GAP, passages marqués avec score et avertissement, causes non confirmées, faits dépliables et boutons de preuve. Tous les logs rendus via textContent, pas HTML. États vide, attente, erreur ; polling borné à cinq minutes, tâche ensuite toujours consultable. Pas de revendication d'ergonomie vérifiée dans un navigateur.

[FAIT] Les tests emploient l'authentification réelle Handler.auth avec comptes fictifs, stockage SQLite et appels handler en mémoire. Les scripts UI sont exécutés sur un DOM unitaire simulé via Node, aucune socket. Des timeouts finis existent pour chaque opération ; **pas de deadline globale stricte** ni annulation d'un appel déjà en cours. La couverture est confinée au dépôt configuré pour l'API.

## Validation, limites et résultats antérieurs

[FAIT] Commande : `python -m hybrid_analyzers.run_tests`. **74 tests passent** dans le dernier journal artifacts/hybrid-architecture-20261013/unittest-delivery.log. Suites : socle commun, quatre adaptateurs, huit graphes et huit cas de couverture existants réutilisés, parité operations.py, transport simulé, secrets/cache/rate limit, auth, file, validation des entrées, rendu DOM. Les premiers échecs sont conservés ; le dernier résultat fait foi.

[FAIT] 4.04 : comparaison contract-v2 archivée, base et adaptateur chacun 57/57 décisions et références exactes, aucun désaccord ; **aucun avantage de l'adaptateur sur ces critères**, test déjà observé pour diagnostic, sémantique non revue. Source : training_kaggle/results/profile404-contract-v2-completed-20261013/idp-profile-4-04-20261013T000755Z/train/comparison.json.

[FAIT] 1.01 : aucun fine-tuning final exécuté, arrêt utilisateur à 63 train admissibles sous seuil 100 ; ce n'est pas un résultat négatif mesuré d'adaptateur. 1.04 : arrêt faute de source admissible, pas un échec d'entraînement mesuré. Ces limites ne sont pas réécrites en expériences qui auraient eu lieu.

[INTERPRÉTATION] La séparation calcul/explication/validation apporte une justification concrète à l'architecture hybride. Les rejets observés et petits corpus ne permettent pas de qualifier les modèles d'experts. Présence d'une citation, quantité admise ou schema_ok ne prouve ni causalité ni pertinence sémantique. Revue humaine toujours nécessaire.

[FAIT] Versions présentes, sans installation : {json.dumps(versions)}. coverage 7.10.7 existe sur [PyPI officiel](https://pypi.org/pypi/coverage/7.10.7/json), Python >=3.9. Commandes proposées seulement, dans le dépôt :

```powershell
python -m venv .venv-hybrid-demo
.\\.venv-hybrid-demo\\Scripts\\python.exe -m pip install coverage==7.10.7
```

[FAIT] Ce qui manque pour clore : accord sur le diff ; rapport coverage.py réellement exécuté ; ensuite serveur authentifié branché et navigateur réel pour les quatre scénarios. GITHUB_TOKEN absent mais la collecte publique a réussi sans ; nécessaire si rate limit ou accès privés, aucun jeton demandé dans le chat. Ollama disponible mais erreurs de transport observées. Aucune installation autorisée implicitement.

[INCONNU] Qualité sémantique réelle, effets sur incidents CI, latence API→navigateur, mesure mémoire pendant ces scénarios et qualité des assertions proposées : non vérifiés. CSV revue-humaine.csv préparé, colonnes de jugement vides. Contamination possible des sources publiques, biais LogChunks, couverture incomplète, faible nombre de mesures, conditions cachées des reruns et quantification restent des limites.

[FAIT] Vérifications manuelles : pertinence des preuves, nécessité des dépendances ACT, validité des hypothèses de découpage, liaison SHA/coverage, qualité des assertions, pertinence du passage CI et prudence des hypothèses 1.04. Statut de tout : **prototype consultatif**, aucune exécution déclenchée.
'''
    report_path = root / 'artifacts/rapport-architecture-hybride.md'
    report_path.write_text(report, encoding='utf-8')
    files = [p for p in (root / 'hybrid_analyzers').glob('*') if p.is_file()]
    files += [p for p in (root / 'tests_hybrid').glob('*.py')]
    files += [p for p in out.rglob('*') if p.is_file() and '.git' not in p.parts and '__pycache__' not in p.parts
              and p.name != 'manifest.json'] + [report_path]
    files += list((root / 'artifacts/hybrid-github-cache').glob('*.json'))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    snapshot = root / 'artifacts/architecture-hybride-step1-20261013/manifest.json'
    originals = json.loads(snapshot.read_text(encoding='utf-8'))['reused_source_snapshot']
    integrity = {name: sha(root / name) == digest for name, digest in originals.items()}
    stage1_files = json.loads(snapshot.read_text(encoding='utf-8'))['new_files']
    integrity.update({name: sha(root / name) == digest for name, digest in stage1_files.items()
                      if name.startswith('analysis_framework/')})
    expected = {'platform_lab/api.py': '3bd107e4357eea129bc9995575cb889c108dfdb920b5c073ec1fab295e536354',
                'platform_lab/dashboard.html': '45ec7c41ac49eeb68dec3558ff6d6104d47dced8961cdf4d66a2b460dd46c2a7'}
    integrity.update({name: sha(root / name) == digest for name, digest in expected.items()})
    manifest = {'date': '2026-10-13', 'status': 'prototype', 'test_101_opened': False,
                'existing_sources_unchanged': integrity,
                'files': {str(p.relative_to(root)).replace('\\', '/'): sha(p) for p in sorted(set(files))}}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'totals': totals, 'source_integrity': integrity,
                      'manifest_sha256': sha(out / 'manifest.json')}, indent=2))


if __name__ == '__main__':
    main()
