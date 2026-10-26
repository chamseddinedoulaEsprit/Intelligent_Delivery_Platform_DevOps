# Revue du handoff — Sprint 1 « Données réelles »

Ce document est le handoff à donner à Claude Code. Il autorise uniquement le
travail du Sprint 1 sur la copie isolée de démonstration. Il n'autorise pas une
modification du portail réel, du backend 8005, des analyseurs, du runner ou une
installation de dépendance.

## Verdict de la revue

Le Sprint 1 est réalisable, mais le handoff original contient une ambiguïté
bloquante sur les artefacts JUnit : le workflow demande
`junit-job-${{ github.job }}`, qui produit un nom basé sur la clé textuelle du
job, tandis que le connecteur actuel cherche exactement
`junit-job-<job_id numérique>` dans `ci_integration/client.py`.

Claude Code doit résoudre cette correspondance dans la copie isolée et ajouter
un test. Il peut accepter les deux formes uniquement lorsqu'il vérifie que
l'artefact appartient au même `run_id`, au même `head_sha`, à la même tentative
et au job correspondant. Il ne doit jamais sélectionner un artefact par nom
seul. Si la correspondance ne peut pas être prouvée, l'état reste
`MISSING`/`PARTIAL` et le rapport ne débloque pas une analyse.

Autre précision : `guardrails.py` et `evaluation.py` se trouvent dans
`artifacts/agentic-orchestrator-production-review/isolated-copy/`, pas dans la
source `artifacts/adsp-prototype-validation-final/demo/`. Le handoff doit
réutiliser la copie de revue ou reporter explicitement que ces modules ne sont
pas présents dans la cible.

## Cible de travail

```text
artifacts/adsp-prototype-validation-final/demo/devops_portal/
```

La copie de référence avec les garde-fous est :

```text
artifacts/agentic-orchestrator-production-review/isolated-copy/devops_portal/
```

Choisir une seule copie de travail, la documenter dans le rapport, et ne pas
modifier `devops_portal/` à la racine du dépôt.

## Travail accepté dans ce sprint

1. Ajouter un workflow local `.github/workflows/idp-ci.yml` sans le pousser.
   Le workflow doit exécuter les tests, publier JUnit, produire
   `coverage.json` et un rapport `pip-audit` JSON. Les étapes doivent être
   reproductibles et ne doivent pas exécuter un dépôt importé par le portail.
2. Ajouter `import_runs.py`, en lecture seule, utilisant uniquement `GH_T`.
   Ne jamais imprimer, persister ou inclure le jeton dans une exception, un
   reçu, un artefact, SQLite ou un log.
3. Importer les derniers runs terminés avec `import_attempt`. Vérifier
   l'idempotence sur la clé existante connexion/run/tentative et ne jamais
   écraser une importation antérieure.
4. Ajouter `WORKFLOW_DEFINITION` avec `delivery.services.evidence` et une
   enveloppe de provenance. Le YAML est une preuve observée du workflow ; il
   ne doit pas être présenté comme une exécution locale.
5. Remplacer la coupe aveugle de fin de log par des fenêtres autour de
   `##[error]`, `FAILED`, `Traceback` et des lignes `E   `. La sortie dérivée est
   limitée à 12 000 caractères et cite le job, le run, la tentative et le
   SHA ; le log complet reste séparé et soumis aux limites existantes.

## Contraintes techniques à préserver

- `authorizes_execution` vaut toujours `false`.
- GET/consultation ne soumet jamais une analyse.
- Aucun code du dépôt GitHub importé ne doit être exécuté.
- Les jobs GitHub ne reçoivent aucune commande locale fictive.
- Les statuts `AVAILABLE`, `MISSING`, `FORBIDDEN`, `NETWORK_ERROR`, `PARTIAL`,
  `INVALID` et `EXPIRED` restent distincts.
- HTTP 403 reste `FORBIDDEN`, jamais `MISSING`.
- Les limites existantes restent actives : logs CI 128 KiB, `JobRun.stdout`
  64 KiB, backend 8005 12 000 caractères pour 1.01.
- Les dossiers Git autorisés restent limités à
  `artifacts/real-devops-integration-review/live-check/` et
  `demo/devops_portal/runtime/simulations/`.
- Réutiliser `supervisor/guardrails.py` et `supervisor/evaluation.py` depuis
  la copie de revue ; ne pas les réécrire ni contourner leur décision.

## Fichiers probablement concernés

Créer ou modifier uniquement dans la copie isolée, après vérification du
statut Git :

```text
.github/workflows/idp-ci.yml
import_runs.py
ci_integration/client.py       # seulement pour la correspondance JUnit prouvée
ci_integration/services.py     # seulement si le contrat d'import l'exige
delivery/services/evidence.py  # seulement pour l'enveloppe WORKFLOW_DEFINITION
tests ciblés du connecteur et de l'évidence
```

Ne modifier aucun moteur dans `delivery_agents/`, `pipeline_prototypes/` ou
`hybrid_analyzers/`. Ne pas créer de migration sans nécessité démontrée ; si
une migration devient nécessaire, la générer dans la copie et la proposer sans
l'appliquer à une autre base.

## Tests exigés avant le rapport

Ajouter des tests ciblés pour :

- import de plusieurs runs terminés ;
- import idempotent ;
- correspondance dépôt/commit/run/tentative/job ;
- JUnit nommé par clé textuelle et par identifiant numérique, avec rejet d'un
  artefact appartenant à un autre run ou SHA ;
- définition du workflow admissible et provenance correcte ;
- fenêtres de log sous 12 000 caractères et marqueurs absents ;
- HTTP 403 distinct de `MISSING` ;
- absence de `GH_T` dans SQLite, artefacts, traces et exceptions ;
- absence de commande locale sur un `OBSERVED_IMPORT` ;
- isolation entre utilisateurs ;
- `authorizes_execution=false`.

Puis exécuter une seule fois la suite complète avec :

```powershell
$env:PYTHONPATH = (Get-Location).Path
Push-Location <copie>\devops_portal
& <racine>\devops_portal\.venv\Scripts\python.exe -B manage.py test workflow console delivery supervisor ci_integration prototype_lab --settings=prototype_lab.test_settings -v 1 --noinput
& <racine>\devops_portal\.venv\Scripts\python.exe -B manage.py check --settings=prototype_lab.test_settings
& <racine>\devops_portal\.venv\Scripts\python.exe -B manage.py makemigrations --check --dry-run --settings=prototype_lab.test_settings
Pop-Location
```

Le rapport doit donner les chiffres réels, sans reprendre la référence
`373/372/1` si le code a changé.

## Critère de sortie du Sprint 1

Mesurer le nombre d'idées qui passent de `WAITING_DATA` à `READY` avant/après
sur le pipeline réel `encode/httpx`, run `37009481166`, commit et tentative
exactement associés. Si huit idées ne sont pas débloquées, le sprint peut être
`PARTIEL` avec la liste exacte des preuves manquantes ou refusées. Il ne faut
pas fabriquer des preuves pour atteindre le seuil.

## Rapport final attendu de Claude Code

Le rapport doit rester inférieur à 25 lignes et inclure : statut du Sprint 1,
fichiers modifiés, tests exacts, mesure avant/après, données réelles et
synthétiques, limites, risques et action attendue de l'utilisateur (par
exemple pousser le workflow ou annoter une preuve). Il doit confirmer que le
portail réel n'a pas été modifié et s'arrêter après ce sprint.

## Instruction finale à copier dans Claude Code

> Exécute uniquement le Sprint 1 décrit dans
> `artifacts/sprint1-review/Sprint1_HANDOFF_REVIEW.md`. Travaille sur la copie
> isolée documentée, réutilise les garde-fous existants, lis d'abord uniquement
> les plages nécessaires des fichiers à modifier, puis ajoute les tests ciblés.
> Ne pousse pas le workflow, n'utilise que `GH_T`, n'affiche jamais le jeton,
> n'exécute aucun dépôt importé et ne modifie pas le portail réel, le backend
> 8005, les analyseurs ou le runner. Traite explicitement la correspondance
> JUnit clé textuelle/ID numérique et refuse toute association non prouvée.
> Lance la suite complète une seule fois en fin de sprint, vérifie `check` et
> `makemigrations --check`, rédige le rapport de moins de 25 lignes avec les
> chiffres réels, puis STOP. Si le même blocage persiste après deux tentatives,
> arrête et rapporte sa cause exacte.
