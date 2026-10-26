# Phase 1D — audit préalable et décisions proposées (non appliquées)

15 octobre 2026. Préparation uniquement. Ni code applicatif ni base modifiés.

## 1. Audit

| Existant | Constat / réutilisation |
|---|---|
| workflow/models.py:19 | DomainModel : UUID, dates, full_clean avant sauvegarde. Réutilisé. |
| workflow/models.py:32, :52, :106 | Project, Repository, Commit existent. Pas de PipelineRun, JobRun ou Artifact. Relations PROTECT et snapshots Git immuables réutilisés. |
| workflow/services/projects.py:7, :11 | Querysets par owner_user et 404 pour les projets étrangers. Réutilisés via owned_repository. |
| workflow/services/portal.py:29, :64 | Garde de contenu et accès au dépôt dans le projet possédé. Réutilisés, sans autorisation 8005. |
| workflow/services/git_reader.py:269, :301, :361 | Lecteur enregistré, commit épinglé, fichiers lus depuis les objets Git ; aucune lecture exécutante du working tree. Réutilisés sans modification. |
| workflow/services/git_reader.py:164 | Le processus Git borné retourne stdout seulement et lève sur exit non nul : inadapté à l'enregistrement d'un job échoué avec stderr et exit_code. Pas de réutilisation pour exécuter des jobs. |
| console/models.py:4 | WorkflowRun concerne l'analyse ; ne remplace pas PipelineRun. Conservé intact. |
| console/management/commands/portal_worker.py:30 | Worker des analyseurs via Backend ; non utilisé, non modifié. |
| console/worker_lock.py:7 | Verrou worker.lock tenu par ce worker ; réutiliser ce même verrou bloquerait l'orchestrateur. Un verrou local distinct est proposé. |
| simulate_commits.py:9–34 | Ancien script autonome good/broken/fixed ; exécute unittest sans les budgets demandés. Non appelé et non modifié. |
| runtime/simulations/*/manifest.json | Deux rapports inspectés : synthetic_repository, measured_executions, runs ; chaque run contient state, commit_sha, returncode, log_sha256. Aucune définition de jobs/needs/command_id. |
| workflow/models.py:69–70 | Repository.manifest_path/manifest_sha256 existent : permettent de lire un manifest épinglé via GitReader. |
| workflow/tests/fixtures.py:33 | Fixture LF, auteurs/committer/dates fixes, deux commits healthy/regression. Réutilisée dans les tests ; pas d'exécution de fichiers arbitraires. |

[FAIT] Les nouveaux écrans de phase 1C ne fournissent pas de runner. Aucune
route/vue d'analyse ni aucun connecteur backend ne sera modifié dans cette phase.

## 2. Architecture proposée

Services Python authentifiés : create_pipeline(user, project_id, repository_id,
commit_id, request_key, ...), attach_manifest, cancel_pipeline, orchestrate.
Pas de nouvelle route ni écran dans cette phase.

Identité → dépôt possédé → commit du dépôt → validation du manifest → création
atomique du pipeline, des premières tentatives et du DAG → exécution locale
uniquement SIMULATION/VALID → résultats bornés → statut agrégé.

### Manifest version 1

```json
{"version":1,"jobs":[
 {"job_key":"checks","stage":"CHECKS","command_id":"demo.checks.v1","needs":[],"timeout_s":5,"max_attempts":1},
 {"job_key":"build","stage":"BUILD","command_id":"demo.build.v1","needs":["checks"],"timeout_s":5,"max_attempts":1},
 {"job_key":"tests","stage":"TESTS","command_id":"demo.tests.v1","needs":["build"],"timeout_s":5,"max_attempts":1}
]}
```

Liste fermée de champs ; aucun run/shell/args/env/variable/chemin client.
Commandes centralisées : demo.checks.v1, demo.build.v1, demo.tests.v1,
demo.prepare.v1, demo.delivery.v1, demo.observe.v1, associées à leur stage.
1..12 jobs, clés ASCII bornées, dépendances uniques, timeout 1..10 s,
max_attempts 1..3. Tri topologique déterministe et rejet avant création des
cycles, auto-dépendances et références manquantes. JSON canonique haché SHA256.
Une lecture depuis Repository.manifest_path exige son hash épinglé au commit.
Sans manifest, WAITING_ARTIFACT ; aucune fausse observation d'exécution.

### Idempotence

UUID request_key unique en base et empreinte immuable de la demande initiale.
Même utilisateur/périmètre et même demande → même run, sans nouvelle exécution.
Même clé avec paramètres incompatibles → conflit contrôlé. Clé étrangère à
l'utilisateur → 404, sans révéler le run. Nouvelle UUID → nouveau run.
Une contrainte unique protège la course ; les conflits SQLite peuvent nécessiter
une relance explicite de la même clé, jamais un deuxième lancement automatique.

### DAG, tentatives et transitions

JobDependency relie deux JobRun du même pipeline ; aucun lien vers soi ou cycle.
Au maximum 36 tentatives et nombre fini d'arêtes. Les relations sont contrôlées
au save et lors d'ajouts M2M/bulk. Aucune exécution avant succès des prérequis.

max_attempts=1 par défaut. Avec 2 ou 3, un échec/timeout crée une nouvelle ligne
pendant le même pipeline RUNNING ; la précédente reste immuable. Les dépendants
encore QUEUED sont reliés à la nouvelle tentative avant toute exécution. Après
épuisement, les dépendants sont SKIPPED. Aucune réouverture d'un run terminé :
une relance explicite crée un nouveau PipelineRun, trigger=RERUN, rerun_of.

Pipeline : WAITING_ARTIFACT → QUEUED → RUNNING → SUCCEEDED / FAILED /
COMPLETED_WITH_ERRORS / CANCELLED. Annulation avant démarrage possible.
Job : QUEUED → RUNNING → SUCCEEDED / FAILED / TIMED_OUT / CANCELLED ;
QUEUED → SKIPPED / CANCELLED. Statuts terminaux immuables dans l'API ORM proposée.
FAILED distingue un échec de commande ; COMPLETED_WITH_ERRORS inclut timeout,
indisponibilité du runner ou donnée de fixture refusée. Pas de completed trompeur.
Les transitions emploient validation et compare-and-swap sur l'état précédent.

## 3. Modèles et contraintes proposées

PipelineRun : repository FK PROTECT, commit FK PROTECT, manifest_artifact UUID
nullable réservé (doit rester null jusqu'à 1E, aucun faux modèle Artifact),
trigger/mode/status par listes fermées, request_key UUID unique, manifest_snapshot
JSON, manifest_sha256 nullable, request_fingerprint SHA256, started_at/finished_at,
rerun_of FK PROTECT, failure_summary borné, cancel_requested bool, dates/UUID
hérités. Cohérence dépôt/commit/rerun, LOCAL_DEMO interdit sur REAL, dates.

JobRun : pipeline_run FK PROTECT, job_key, stage, attempt 1..3,
needs M2M via JobDependency, command_id, timeout_s, max_attempts,
execution_context JSON strict, status, started_at/finished_at, duration_ms
BigInteger non négatif, exit_code BigInteger nullable, skip_reason/error_summary,
stdout/stderr bornés, output_truncated bool. Unicité pipeline/job_key/attempt.

JobDependency : job FK PROTECT, prerequisite FK PROTECT ; paire unique et
auto-dépendance interdite en base ; même pipeline et DAG vérifiés par le code.
Les invariants entre tables ne sont pas présentés comme des CHECK SQL avec jointure.
Les chemins/jetons/variables client ne font pas partie d'execution_context.

## 4. Runner sécurisé

[INTERPRÉTATION] Le label SIMULATION seul n'est pas une frontière de sécurité.
Seuls les contenus exacts de la minuscule fixture add(a,b) et de son unittest,
approuvés dans le registre serveur, peuvent être exécutés. Variantes +, - et
sum((a,b)) ; le commit et les hashes des deux fichiers sont conservés. Les octets
sont lus via GitReader au SHA sélectionné, puis copiés dans un espace temporaire
ne contenant ni .git ni fichiers non vérifiés. Le helper vérifie encore les octets.
Le working tree et ses scripts ne sont jamais exécutés. Ceci reste une CI de
démonstration très restreinte, pas une CI générique pour du code non fiable.

Helper serveur fixe Python -I -S -B, argv fixe, shell=False, environnement réduit,
pas d'installation réseau, aucun outil de déploiement. Commandes prepare/delivery/
observe explicitement démonstratives, sans opération sur l'infrastructure.

Windows : Job Object avec kill-on-close ; le helper attend un signal stdin fixe
avant tout travail, envoyé après association au Job Object. Échec d'association
→ refus fermé. Timeout/annulation/quota → arrêt du groupe entier. POSIX : groupe
de processus dédié, SIGKILL au groupe. Une limite d'output combinée 64 KiB,
timeout/job ≤10 s et budget monotone global de 60 s. Durée mesurée par monotonic_ns,
pas par différence des dates murales. Pas de secret dans les contextes ou erreurs.

Références primaires Windows :
[Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects),
[AssignProcessToJobObject](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-assignprocesstojobobject).
Ces mécanismes gèrent un groupe de processus ; ils ne constituent pas un bac à
sable pour code arbitraire. Aucune telle garantie n'est revendiquée.

## 5. Fichiers et migration

Seul fichier existant proposé : workflow/models.py, pour importer les modèles
d'un nouveau pipeline_models.py. Nouveaux modules de manifest, registre de
commandes, exécution bornée, helper isolé, orchestration, tests et migration
workflow/0002_pipeline_runs.py. Aucun fichier 1A/1B/1C fonctionnel réécrit.

Migration nécessaire : trois tables et leurs contraintes/relations/index.
Générée et vérifiée sur une copie seulement ; jamais sur la base du portail.
La migration reste une proposition à valider avant application séparée.

## 6. Tests et limites

Tous les cas minimaux demandés : modèles, clés rejouées/nouvelles, propriété,
commit étranger, REAL, DAG/cycles/même pipeline, prérequis, tentatives, dates,
commandes inconnues/shell interdit, timeout, output, exit_code, durée monotone,
secret/contexte, annulation et absence d'appels 8005/analyseurs.
Suite unittest complète workflow+console, migrations 0001→0002 sur SQLite en
mémoire, non-régression et empreintes application/SQLite inchangées.

Limites : prototype mono-worker local, code exact de fixture uniquement, pas de
claim distribué ni reprise automatique d'un RUNNING après crash. L'opérateur
doit examiner une interruption ; rejouer request_key ne réexécute rien. Pas
d'Artifact, WorkflowEvent, AnalysisRun ou phase 1E. Pas de navigateur/API pipeline.
La détection de secrets garde les limites déjà documentées en 1C.

STOP après préparation du diff et rapport de tests. Aucune application autorisée.
