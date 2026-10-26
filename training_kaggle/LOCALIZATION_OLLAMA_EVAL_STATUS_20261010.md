# État de l’évaluation Ollama de localisation — 2026-10-10

## Décision

Campagne de génération **non lancée**. Le serveur Ollama local ne répond pas
sur `127.0.0.1:11434`, `ollama` n’est pas disponible dans le `PATH`, et aucun
tag/digest de modèle ne peut donc être enregistré. Le corpus de validation
Defects4J disponible dans ce dépôt ne contient pas les 46 exemples demandés.
Les résultats historiques restent inchangés.

## Faits vérifiés

- `requirements.txt` déclare désormais `jsonschema>=4.23,<5`. Le `.venv`
  testé ne contient toujours pas `jsonschema`; la tentative d’installation
  n’a pas abouti et a été interrompue sans prétendre à une installation. Le
  cache pip local ne contient pas non plus de wheel exploitable.
- `model_workflow/test_server_jsonschema_dependency.py` vérifie que le serveur
  refuse de démarrer si `jsonschema` manque. Résultat : test réussi.
- Les tests existants de localisation et ce nouveau test passent ensemble :
  `python -m unittest model_workflow.test_localization_guard
  model_workflow.test_code_localization
  model_workflow.test_server_jsonschema_dependency -v` — 12 tests réussis.
- `defects4j-validation-evidence-v1` annonce 24 cas prévus, 18 entrées
  disponibles, 4 timeouts, 1 non reproduit et 1 en attente. Ses 18 entrées
  appartiennent aux projets Chart, JxPath et Mockito. Ce n’est pas un jeu de
  46 cas et il est trop petit en nombre de projets pour une estimation
  bootstrap projet précise.
- La liste des 6 manquants et l’écart temporel Mockito-8 (pending au gel,
  reproduced dans le run v3 ultérieur), ainsi que les options de régénération,
  sont détaillés dans `LOCALIZATION_OLLAMA_DECISION_RULE_ADDENDUM_20261010.md`.
- Le test gelé distinct prévoit 24 cas : 18 entrées et 6 timeouts, sur
  Compress, Jsoup et Time. Il est laissé séparé et n’est pas recyclé pour
  compléter la validation.
- L’audit `results/localization-ollama-eval-20261010/input-audit.json`
  confirme, pour les 18 lignes disponibles, que chaque entrée correspond au
  champ `input` de son dossier de revue ; les champs de référence sont
  séparés et aucun champ cible n’est ajouté au niveau supérieur. Il s’agit
  d’un audit structurel : aucun Ollama n’a reçu ces données et les chemins
  candidats peuvent chevaucher indépendamment les chemins de patch.

## Préparation conservée

- Règle pré-enregistrée avant toute nouvelle génération :
  `LOCALIZATION_OLLAMA_DECISION_RULE_20261010.md`.
- Déclaration de dépendance : `requirements.txt`.
- Test de refus sûr : `../model_workflow/test_server_jsonschema_dependency.py`.
- Audit reproductible de séparation entrée/référence :
  `audit_localization_eval_inputs.py`.
- Audit produit : `results/localization-ollama-eval-20261010/input-audit.json`.
- SHA-256 de cet audit : `37c011c1b4e8bad38adbac1bf5f66a718fb0fd913850a369bf25fe4475bb3c9c`.

Rejouer l’audit depuis la racine du dépôt :

```powershell
.\.venv\Scripts\python.exe training_kaggle\audit_localization_eval_inputs.py `
  --out training_kaggle\results\localization-ollama-eval-20261010\input-audit.json
```

## Ce qui reste inconnu ou non exécuté

- Tag, digest, paramètres de génération et gabarit réellement servis par
  Ollama : inconnus, car le backend n’est pas joignable.
- Conditions A/B/C, premier-candidat, BM25, aléatoire, exemples d’abstention,
  métriques, intervalles bootstrap et revue humaine : non exécutés.
- Loc-Bench : non ajouté ; aucun jeu externe local identifié et vérifié dans
  cette passe.
- Le chemin `/api/code-localization` : non appelé. Aucun changement n’a été
  fait à la route ni au profil 2.03.

La règle de décision ne peut donc pas être appliquée. Statut inchangé :
**prototype**. Prochaine étape concrète : démarrer/configurer Ollama avec le
tag Qwen de base prévu, puis fournir ou construire un jeu de validation
Defects4J de 46 cas avec partitions groupées par projet. Après cela, figer les
paramètres et exécuter les conditions sans modifier la règle ni les anciens
résultats.
