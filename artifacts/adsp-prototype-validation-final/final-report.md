# Rapport final — validation du prototype ADSP agentic AI

Date de vérification : 21 octobre 2026. Périmètre : copie isolée uniquement, sous `artifacts/adsp-prototype-validation-final/demo/`. Le portail principal, sa base de production, le backend 8005, les 16 moteurs existants et le runner existant n'ont pas été modifiés.

## Décision

**[FAIT]** L'application agentic est fonctionnelle pour une démonstration locale isolée. Elle démarre avec Django, exécute les 16 scénarios synthétiques autorisés, conserve une trace par étape, applique l'idempotence et affiche les résultats dans un navigateur headless réel.

**[INTERPRÉTATION]** Cela valide le parcours technique du prototype, pas la précision métier des modèles. Les sorties restent consultatives, avec `authorizes_execution=false`.

## Vérifications et tests

- Suite isolée corrigée : **356 tests exécutés, 355 réussis, 1 ignoré, 0 échec** (`evidence/full-0.log`).
- `manage.py check` : réussi, aucune anomalie (`evidence/full-1.log`).
- `makemigrations --check --dry-run` : `No changes detected` (`evidence/full-2.log`).
- Vérification de patch : `git diff --cached --check` réussi (`evidence/demo-patch-check.txt`).
- Le diff isolé est disponible dans `application-diff.patch`; il ne contient aucun profil navigateur ni base SQLite.

## 16 idées et quatre agents

Les quatre rôles sont réellement invoqués par le registre corrigé : **developer** (1.01, 1.02, 1.04, 1.07), **investigation** (2.01, 2.02, 2.03, 2.08), **security** (3.03, 3.04, 3.05, 3.06) et **delivery** (4.02, 4.03, 4.04, 4.09). Pour chaque idée, la page de détail expose : description, rôle, données, moteur, actions/outils, pipeline et mémoire, puis le statut et les limites. Les anciennes traces 1.03, 3.01, 3.02 et 4.01 restent consultables comme historique, sans permettre une nouvelle soumission.

Sur les 16 scénarios primaires : **12 COMPLETED** et **4 PARTIAL**. Les idées partielles sont 2.01, 2.08, 3.03 et 4.02, car les preuves réelles nécessaires au score complet ou à la comparaison prédictive manquent. Les 16 variantes sans preuve sont **WAITING_DATA** ; aucune donnée n'est inventée.

Les 16 traces et les hashes entrée/résultat sont dans `evidence/fixture-runs.json`. Les règles de propriétaire, permission, origine `DEMO_FIXTURE`, requête idempotente et refus d'exécuter le dépôt sont couvertes par les tests du laboratoire.

## Profils BO et modèles Ollama Ubuntu

Le routage corrigé utilise quatre modèles : BO1/developer vers `idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m`, BO2/investigation vers `idp-qwen3-code-localization-base:q4_k_m`, BO3/security vers `idp-qwen3-iac-305:contract-v2-q4_k_m` et BO4/delivery vers `idp-qwen3-anomaly-403:nab-v1-q4_k_m`. Le probe de la page Modèles vérifie chaque modèle et chaque profil séparément. Ces appels vérifient la disponibilité, le routage et la forme JSON, **pas la qualité ni la précision des 16 tâches**. Les moteurs TF-IDF, ML figé, règles, OSV, statistiques et graphes restent responsables des calculs métier.

## Flux GitHub Actions réel

Le scénario public importé est `actions/hello-world-javascript-action`, run `24355267857`, tentative 1, commit `bac7286622589a3ef9f1be674c72890339d35a94`, job `71120441823`. Le dépôt et le commit ont été vérifiés dans un clone Git complet. La durée distante du job est 110 s. Les logs GitHub ont répondu **HTTP 403** et aucun rapport JUnit n'était publié. Le Supervisor conserve donc la distinction entre preuve disponible, preuve manquante et collecte refusée ; il ne prétend pas identifier la cause réelle. La page `/validation/real/` affiche cet état. Voir `evidence/live-import-result.json` et `evidence/browser-captures.json`.

## Captures navigateur

24 captures PNG ont été produites par un navigateur headless réel sur Django localhost:8010 : tableau des agents, architecture, modèle/mémoire, flux GitHub, preuve réelle et les 16 traces (`screenshots/`). Elles sont destinées à la revue visuelle et non à une présentation générée.

## Limites et blocages

- Les fixtures primaires sont synthétiques et ne constituent pas une évaluation indépendante.
- Les logs GitHub sont refusés par 403 ; JUnit est absent ; aucune cause réelle n'est affirmée.
- Le backend 8005 n'était pas disponible pendant la vérification finale ; aucune autorisation n'a été contournée.
- Les scores et prédictions historiques restent exploratoires ; aucune qualification d'expert ni avantage démontré.
- Les quatre profils sont routés vers quatre modèles Ollama distincts ; leur présence ne prouve pas la qualité de leur fine-tuning.
- La base isolée `demo/runtime/portal.sqlite3` contient l'état de démonstration local et n'est pas incluse dans le manifeste publié.

## Reproduction locale

Depuis la racine du projet :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B artifacts\adsp-prototype-validation-final\set_demo_password.py
& .\devops_portal\.venv\Scripts\python.exe -B artifacts\adsp-prototype-validation-final\launch.py
```

Puis ouvrir `http://127.0.0.1:8010/validation/` avec l'utilisateur `isolated-ci-owner`. La commande de vérification complète est :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B artifacts\adsp-prototype-validation-final\verify_demo.py full
```

Aucune installation, migration de la base principale, exécution de code d'un dépôt importé ou génération de présentation n'a été effectuée.
