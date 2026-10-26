# Phase 3 — Real DevOps Integration : rapport final de proposition

21 octobre 2026 · démonstration locale Windows · prototype consultatif.

**[INTERPRÉTATION] Proposition validable pour un pilote local, avec collecte
réelle partielle. Le diagnostic de la cause réelle n'est pas validé : le log
GitHub est inaccessible (HTTP 403). Aucune application autorisée implicitement.**

## État du portail réel

[FAIT] Portail et SQLite inchangés : comparaison exacte de 659
empreintes protégées avant/après. Les 86 artefacts et 95 analyses historiques
restent identiques. Intégrité SQLite `ok`, zéro erreur de clé étrangère.
Aucune table ou migration CI ajoutée au portail réel. Backend 8005,
16 moteurs d'analyse et runner inchangés, y compris dans le diff proposé.
L'anomalie historique 4.03 n'a pas été réexécutée. Aucune installation,
aucun entraînement, aucun code du dépôt public exécuté, aucune phase 4.

## Résultat réel du pilote

[FAIT] Source accessible : GitHub Actions public, après vérification de
l'indisponibilité d'une source Jenkins exploitable. Le scénario utilise
`actions/hello-world-javascript-action`, run `24355267857`, tentative 1,
commit `bac7286622589a3ef9f1be674c72890339d35a94`.

- Clone Git complet dans `live-check/public-repository`, sans checkout ni
  exécution de son code. Commit vérifié par le GitReader sécurisé existant.
- Import dans `live-check/isolated.sqlite3`, exclusivement : PipelineRun
  OBSERVED_IMPORT, état FAILED, job `71120441823` (Lint Codebase).
- Début du job : 2026-04-13 16:43:22 UTC ; fin : 16:45:12 UTC ; durée
  calculée à partir de ces horodatages : **110 secondes**.
- Aucune commande locale ; code de sortie inconnu, conservé null ; aucun
  DAG déduit de l'ordre des jobs. La durée globale utilise les horodatages
  disponibles, pas un chronométrage local du pipeline distant.
- Artefacts admissibles : JOB_TIMINGS et PIPELINE_HISTORY, avec enveloppe
  versionnée et SHA256. Historique limité à la tentative importée.
- Logs : **HTTP 403**. Aucun JOB_LOG fabriqué, aucune tentative de contourner
  les permissions. Rapport JUnit : **absent**.
- Investigation de l'échec : **BLOCKED**, avec refus 403 distinct des preuves
  manquantes et aucune cause confirmée.
- Investigation des livraisons : **WAITING_APPROVAL**, étape 4.04 proposée
  sur les données disponibles. Aucun appel d'analyse ni inférence réelle.
- Rejeu identique : même import, aucun doublon. Autre propriétaire : 404.

Preuve : [résultat réel](live-import-result.json). Les mesures de durée
`verification_duration_seconds` concernent la reprise du contrôle local,
pas la durée du téléchargement initial. Aucun temps initial non mesuré
n'est présenté comme une mesure.

## Architecture et garanties proposées

Le propriétaire lie un Repository REAL déjà validé à un dépôt public.
L'import vérifie l'identité numérique distante, le SHA local, les IDs de
run/tentative/job et les dates. Les écritures sont atomiques et immuables.
La liaison du dépôt est déclarative ; vérifier un commit ne prouve pas
l'origine exclusive de tout le dépôt, qui peut être un fork.

CIConnection et CIImport apportent l'unicité de la liaison et de la
tentative. Le numéro distant de tentative est conservé dans le reçu ; chaque
snapshot a ses JobRun locaux attempt=1, sans écrasement de tentative passée.
L'état du pipeline décrit la conclusion distante ; la complétude de collecte
est un diagnostic séparé, elle ne change pas un échec distant en succès.

Les artefacts passent les contrats existants. CI_TEST_REPORT distingue un
rapport JUnit d'une observation de reruns : il ne rend pas 1.04 admissible.
Les quatre rôles et les seize capacités du Supervisor sont réutilisés.
Seuls ses adaptateurs de lecture et l'affichage reçoivent les diagnostics
de collecte ; aucune politique d'autorisation n'est affaiblie.

La synthèse distingue : preuves stockées, absence/expiration, refus HTTP,
autres erreurs de collecte, capacité indisponible, étape en attente
d'autorisation, investigation bloquée et résultat partiel. Les résultats
validés sur fixtures ne deviennent pas des causes réelles confirmées.

## Sécurité du transport et des secrets

- GET uniquement ; nom owner/repo validé et chemins d'API fermés. Pas d'URL
  libre, de shell, de déclenchement ou annulation de CI externe.
- API JSON sans redirection. Téléchargements : une redirection HTTPS vers
  une famille explicite de stockages GitHub, aucun jeton transmis au stockage.
- 32 requêtes maximum, budget de collecte 90 s, timeout réseau au plus 8 s,
  contrôles entre lectures. Une lecture bloquante peut dépasser le budget
  global jusqu'à son timeout : ce n'est pas une préemption OS dure.
- 20 jobs maximum, listes d'artefacts limitées à 60, logs 64 Kio,
  réponse JSON/ZIP 1 Mio, archives bornées sans extraction sur disque,
  DTD/entités XML et traversées de chemins refusées.
- Jeton GitHub personnel facultatif, Actions en lecture, utilisé uniquement
  pour la demande. Aucune persistance dans session, SQLite, artefacts, reçus
  ou journaux. Le client ne lit aucun jeton partagé de l'environnement.
- Détection des valeurs connues et motifs de secrets avant persistance ;
  cette détection ne garantit pas de reconnaître tout secret arbitraire.

[FAIT] Le test réel était anonyme. Le chemin authentifié et la non-transmission
du jeton sont testés avec un transport simulé. Aucun jeton personnel réel n'a
été utilisé. L'accès effectif aux logs avec permission reste à vérifier.

## Tests exécutés sur la copie isolée

**[FAIT] 311 tests : 310 réussis, 1 ignoré, 0 échec, 0 erreur ;
durée 378.758 secondes.** Soit 261 tests historiques et 50 tests nouveaux.
Le test ignoré concerne le privilège de création de symlink sous Windows.
`check` ne signale aucun problème ; `makemigrations --check --dry-run`
retourne `No changes detected`.

Les tests couvrent isolation A/B, droits avant réseau, CSRF, idempotence,
nouvelle tentative, absence d'exécution locale, commit erroné, mauvaise
tentative/job, contenu sensible, pagination, limites, HTTP 403/429,
timeouts, redirections, jeton non transmis au stockage, ZIP/XML, provenance,
rapport attribué au mauvais job, états du Supervisor et résultat partiel.
Un jeton synthétique est recherché dans toutes les tables du test après une
erreur contrôlée : absent de SQLite et de la réponse de débogage.

Le parcours avec log et JUnit disponibles est **synthétique et étiqueté**,
utilise un vrai dépôt Git temporaire et les services Django. La soumission
explicite autorisée réutilise le dispatcher existant ; aucun accès réel 8005
n'est invoqué pendant ces tests. Le test réel, lui, conserve le refus 403.

La page Django a été vérifiée avec `Client(HTTP_HOST='localhost')`.
Les ALLOWED_HOSTS de production n'ont pas été élargis. Ce contrôle n'est
pas une validation visuelle manuelle dans un navigateur.

Preuves : [suite complète](all-tests.log), [résultats des commandes](full-results.json),
[tests ciblés](ci-tests.log), [précondition phase 2](phase2-gate.json).

## Migrations et diff

Trois migrations proposées : CI 0001 (deux tables nouvelles), delivery 0002
(choix CI_TEST_REPORT), workflow 0003 (champ command_id vide admissible
uniquement pour l'observation). Les deux dernières sont des **no-op SQLite**.
Aucune donnée historique transformée.

[Migration et retour arrière](04-migrations-and-rollback.md),
[SQL et plan](migration-review.json).

**[FAIT] `git apply --check` réussit pour le diff complet et l'extrait des
migrations. Aucun patch appliqué au portail réel.** L'extrait est inclus
dans le diff complet : ne pas appliquer les deux cumulativement.

- [Diff complet](integration-proposee.diff)
- [Migrations seules, pour inspection](migrations-proposees.diff)
- [Contrôle des patches](patch-checks.json)
- [Fichiers et empreintes avant/après](verification.json)

| Fichier | Opération proposée |
|---|---|
| `devops_portal/ci_integration/__init__.py` | Nouveau |
| `devops_portal/ci_integration/client.py` | Nouveau |
| `devops_portal/ci_integration/diagnostics.py` | Nouveau |
| `devops_portal/ci_integration/migrations/0001_initial.py` | Nouveau |
| `devops_portal/ci_integration/migrations/__init__.py` | Nouveau |
| `devops_portal/ci_integration/models.py` | Nouveau |
| `devops_portal/ci_integration/services.py` | Nouveau |
| `devops_portal/ci_integration/templates/ci_integration/catalog.html` | Nouveau |
| `devops_portal/ci_integration/templates/ci_integration/index.html` | Nouveau |
| `devops_portal/ci_integration/tests.py` | Nouveau |
| `devops_portal/ci_integration/urls.py` | Nouveau |
| `devops_portal/ci_integration/validation.py` | Nouveau |
| `devops_portal/ci_integration/views.py` | Nouveau |
| `devops_portal/delivery/evidence_contracts.py` | Modifié |
| `devops_portal/delivery/migrations/0002_alter_artifact_kind.py` | Nouveau |
| `devops_portal/delivery/registry.py` | Modifié |
| `devops_portal/delivery/templates/delivery/base.html` | Modifié |
| `devops_portal/delivery/templates/delivery/pipeline.html` | Modifié |
| `devops_portal/portal/settings.py` | Modifié |
| `devops_portal/portal/urls.py` | Modifié |
| `devops_portal/supervisor/services.py` | Modifié |
| `devops_portal/supervisor/templates/supervisor/detail.html` | Modifié |
| `devops_portal/supervisor/tools.py` | Modifié |
| `devops_portal/workflow/migrations/0003_alter_jobrun_command_id.py` | Nouveau |
| `devops_portal/workflow/pipeline_models.py` | Modifié |

## Reproduction depuis la racine du projet

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B artifacts/real-devops-integration-review/verify.py full
& .\devops_portal\.venv\Scripts\python.exe -B artifacts/real-devops-integration-review/review_migrations.py
& .\devops_portal\.venv\Scripts\python.exe -B artifacts/real-devops-integration-review/live_check.py --resume
git -c core.fsmonitor=false apply --check -- artifacts/real-devops-integration-review/integration-proposee.diff
```

`--resume` utilise la collecte réelle déjà conservée et vérifie le parcours
local sans relancer la collecte. Le script sans cette option prépare un
nouvel essai uniquement dans un dossier isolé vide ; il refuse d'écraser
les preuves existantes. La base isolée contient des sessions de test :
ne pas la publier. Aucun environnement virtuel supplémentaire n'est requis.

## Limites restantes et décision

- Le pilote n'apporte pas encore un diagnostic réel d'échec : log refusé,
  JUnit absent, aucune cause identifiable démontrée. Fournir une autorisation
  GitHub Actions de lecture sur un run avec logs encore disponibles est le
  prérequis du prochain essai ; ne pas transmettre le jeton dans le chat.
- L'import est un snapshot immuable : un import partiel n'est pas enrichi
  automatiquement lors d'un rejeu. Le rafraîchissement explicite des preuves
  appartient à une proposition ultérieure ; ne pas supprimer l'historique.
- Dépôts publics, tentatives terminées, jusqu'à 20 jobs. Pas de CI privée,
  synchronisation continue, découverte universelle des rapports JUnit ou DAG.
- La détection de rapport exige `junit-job-<job_id>`. Aucun rapport d'une autre
  tentative n'est attribué sur la seule ressemblance de son nom de test.
- Git local complet requis dans une racine autorisée ; aucun clone depuis
  l'interface. La préparation Git du pilote est un script de revue distinct.
- USER_IMPORT/user_claim reste l'origine conservatrice du contrat v1,
  avec producteur API et référence explicites ; pas d'attestation indépendante.
- Ollama non confirmé, 3.06 indisponible, historique 4.03 désynchronisé.
- Import synchrone borné, sans validation de charge multi-utilisateur.
  Les refus réseau et de contrat sont préférés à des résultats inventés.

Les stratégies SonarQube, Docker, Kubernetes, Prometheus, Grafana et couverture
restent documentées dans [l'architecture](02-architecture.md), sans implémentation.

**STOP : dossier de proposition terminé. Attendre l'approbation du diff et
des migrations avant toute application ; phase 4 non commencée.**
