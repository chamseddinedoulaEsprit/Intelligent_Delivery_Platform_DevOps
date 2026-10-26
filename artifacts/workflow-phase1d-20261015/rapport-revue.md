# Phase 1D — dossier de proposition, aucun diff appliqué

Le dossier conserve son nom de début de préparation. Les sources proposées sont
uniquement sous proposed/. Aucune commande d'installation ou de migration du
portail n'est exécutée par cette revue.

## 1. Audit

L'[audit préalable](audit-architecture.md) détaille les références fichier:ligne
avant écriture de la proposition. Points structurants :

- `workflow/models.py:32,52,106` : Project, Repository, Commit réutilisables,
  aucun PipelineRun/JobRun/Artifact existant.
- `workflow/services/portal.py:64` : accès au dépôt dans un projet possédé.
- `workflow/services/git_reader.py:269,361` : accès Git enregistré et lecture
  des octets au SHA du commit ; conservé intact.
- `console/models.py:4` et le worker existant appartiennent à l'analyse 8005,
  et restent séparés de l'orchestration locale.
- Les deux anciens manifests de runtime/simulations sont des rapports de runs,
  pas des définitions de jobs. simulate_commits.py n'a pas les bornes de runner
  demandées : il n'est ni appelé ni modifié.

## 2. Architecture proposée

Services publics Python de `workflow/services/pipelines.py` :

```python
create_pipeline(user, project_id, repository_id, commit_id,
                request_key=..., mode='LOCAL_DEMO', trigger='MANUAL',
                manifest=None, rerun_of=None)
attach_manifest(user, run_id, manifest=None)
cancel_pipeline(user, run_id)
orchestrate(user, run_id)
```

Identité Django → projet/dépôt possédé → commit correspondant → manifest fermé
et DAG validé → création atomique → exécution locale limitée → états et sorties
en base. Aucune route ou vue nouvelle dans cette phase. Créer un run ne l'exécute
pas implicitement. OBSERVED_IMPORT est modélisé mais ne passe jamais au runner.

Manifest : version=1, jobs[] avec job_key, stage, command_id, needs[],
timeout_s (défaut 5, 1..10), max_attempts (défaut 1, 1..3). Au plus 12 jobs,
clés ASCII de 48 caractères au plus ; champs supplémentaires, commandes libres,
env, variables, args et chemins client refusés. Les seuls chemins de code lus
sont ceux fixés dans le registre serveur. Pas d'expansion de variable.

Un mapping est validé/canonisé/haché ; un manifest enregistré dans Git est lu
avec GitReader au commit sélectionné (32 KiB maximum), et son SHA256 doit
correspondre au pin Repository.manifest_sha256. Sans manifest, WAITING_ARTIFACT.
L'attachement est explicite, unique et ne modifie pas l'empreinte de la demande
initiale, pour permettre son rejeu idempotent.

**Idempotence** : request_key UUID unique + request_fingerprint SHA256 de la
demande normalisée. Rejeu identique → même run ; clé identique et contenu
différent → ValidationError contrôlée ; clé d'autrui → 404. Nouvelle UUID →
nouveau run. Rejouer un run terminé ne réexécute aucun job. Pas de revendication
de traitement distribué exactement une fois : SQLite peut refuser un conflit
concurrent ; il faut alors retenter la même clé.

**DAG** : tri topologique avec ordre lexical stable ; références inconnues,
auto-dépendances, doublons et cycles refusés avant création. Les FK de besoins
visent des tentatives du même pipeline. Les mutations M2M et créations bulk
passent aussi par validation ; le bulk est séquentiel et atomique pour voir
les arêtes déjà ajoutées dans le même lot.

**Tentatives** : max_attempts=1 par défaut. Pour un job FAILED/TIMED_OUT, une
politique explicite 2 ou 3 crée une nouvelle ligne pendant RUNNING. Les arêtes
des dépendants encore QUEUED sont reliées à cette nouvelle tentative. Aucun
résultat/horodatage/texte d'une ancienne tentative n'est réécrit. Un échec épuisé
entraîne SKIPPED pour ses dépendants. Un pipeline terminé ne se rouvre pas ;
RERUN crée un autre pipeline, lié à son parent et au même commit.

**Transitions** :

| Entité | Origine | Destinations admises |
|---|---|---|
| Pipeline | WAITING_ARTIFACT | QUEUED, CANCELLED |
| Pipeline | QUEUED | RUNNING, CANCELLED |
| Pipeline | RUNNING | SUCCEEDED, FAILED, COMPLETED_WITH_ERRORS, CANCELLED ; mise à jour du seul signal d'annulation possible sans changer d'état |
| Job | QUEUED | RUNNING, SKIPPED, CANCELLED |
| Job | RUNNING | SUCCEEDED, FAILED, TIMED_OUT, CANCELLED |

Les statuts terminaux n'ont pas de transition sortante. Une annulation pendant
RUNNING pose cancel_requested ; le runner l'observe, termine son groupe puis
clôture les états. Après crash, RUNNING n'est jamais repris automatiquement.

## 3. Modèles et contraintes

Tous héritent de UUID primaire, created_at et updated_at de DomainModel.

### PipelineRun

| Champ | Type / contrainte |
|---|---|
| repository | FK Repository, PROTECT, required |
| commit | FK Commit, PROTECT, required ; même repository par validation applicative |
| manifest_artifact | UUID nullable, non éditable ; CHECK SQL impose NULL dans cette phase, aucun faux Artifact ni FK vers un modèle absent |
| trigger | CharField(8), MANUAL / COMMIT / RERUN ; MANUAL par défaut |
| mode | CharField(16), LOCAL_DEMO / OBSERVED_IMPORT |
| request_key | UUID, unique SQL, non éditable |
| request_fingerprint | CharField(64), SHA256 de la demande initiale, non éditable |
| manifest_snapshot | JSONField, objet canonique validé, défaut {} |
| manifest_sha256 | CharField(64), nullable, correspond au snapshot |
| status | CharField(24), sept statuts demandés ; QUEUED par défaut |
| started_at / finished_at | DateTimeField nullable ; ordre SQL finished>=started lorsqu'elles existent ; présence selon l'état par validation |
| rerun_of | FK PipelineRun nullable, PROTECT ; CHECK SQL interdit soi-même ; même dépôt et commit par validation |
| failure_summary | CharField(240), vide autorisé, messages contrôlés sans exception brute |
| cancel_requested | BooleanField, False par défaut |

LOCAL_DEMO impose SIMULATION à la création et à l'exécution. Le runner recontrôle
VALID et projet actif. RERUN exige rerun_of ; les autres triggers l'interdisent.
QUEUED/WAITING_ARTIFACT n'ont pas de dates d'exécution, RUNNING a seulement le
début, les fins SUCCEEDED/FAILED/COMPLETED_WITH_ERRORS ont les deux dates.

### JobRun

| Champ | Type / contrainte |
|---|---|
| pipeline_run | FK PipelineRun, PROTECT |
| job_key | CharField(48), clé ASCII du manifest |
| stage | CharField(16), CHECKS / BUILD / TESTS / PREPARE / DEMO_DELIVERY / OBSERVE |
| attempt | PositiveSmallInteger, défaut 1 ; CHECK SQL 1..3 et unicité SQL (pipeline_run, job_key, attempt) |
| needs | M2M dirigée vers JobRun, through JobDependency |
| command_id | CharField(40), membre du registre et compatible avec stage |
| timeout_s / max_attempts | PositiveSmallInteger, 1..10 / 1..3 ; valeurs du manifest |
| execution_context | JSONField, défaut {} avant exécution ; schéma fermé : version, commit_sha, manifest_sha256, command_id, source_hashes, worker_sha256 |
| status | CharField(12), sept statuts demandés, QUEUED par défaut |
| started_at / finished_at | DateTimeField nullable ; ordre SQL et présence selon l'état par validation |
| duration_ms | BigInteger nullable ; CHECK SQL non négatif ; mesure monotonic_ns, jamais soustraction des dates UTC |
| exit_code | BigInteger nullable ; conserve aussi les codes de terminaison Windows sans débordement 32 bits signé |
| skip_reason | CharField(120), requis pour SKIPPED |
| error_summary | CharField(240), code contrôlé |
| stdout / stderr | TextField, limite de capture combinée 65 536 octets UTF-8 |
| output_truncated | BooleanField, False par défaut |

Une nouvelle tentative doit suivre la précédente FAILED/TIMED_OUT et respecter
max_attempts, pendant un pipeline actif. Un job doit correspondre à une entrée
du manifest, sans possibilité d'injecter un command_id différent. SUCCEEDED
exige exit_code=0 ; un job FAILED ne peut avoir exit_code=0. Un job SKIPPED
ne prétend pas avoir démarré, un code de sortie ou une durée d'exécution.

### JobDependency

FK job et prerequisite vers JobRun, toutes deux PROTECT. Paire unique et
auto-arête interdite en SQL. Même pipeline, absence de cycle et immutabilité
des besoins d'un job commencé sont vérifiés par l'application.

[FAIT] Les invariants inter-tables ne sont pas prétendus comme des CHECK SQL
avec jointure. Les méthodes ordinaires save/update/bulk_update/delete des runs
refusent la mutation de l'historique ; le service utilise une écriture interne
validée, bornée aux champs de transition, avec compare-and-swap sur status et
updated_at. Un administrateur écrivant du SQL brut peut contourner ces protections
applicatives : aucun trigger d'immutabilité SQL n'est revendiqué.

## 4. Runner sécurisé

Registre central : demo.checks.v1, demo.build.v1, demo.tests.v1,
demo.prepare.v1, demo.delivery.v1, demo.observe.v1. Aucun command_id de timeout,
commande système ou code de test adversarial n'est accepté dans un manifest.

SIMULATION seul n'autorise pas du code arbitraire. Deux fichiers à contenu exact
approuvé (app.py, test_app.py) sont lus au commit épinglé avec le lecteur 1A.
Trois variantes de app.add sont admises : addition, régression par soustraction,
correction par sum. Toute autre source est refusée **avant le runner**.

Le helper serveur ne travaille que dans un répertoire temporaire neuf contenant
ces deux fichiers. Aucun checkout, .git, hook, working tree ou fichier non
vérifié n'y est chargé. Il recontrôle encore les octets avant la compilation
ou le unittest. CHECKS/BUILD compilent sans écrire de bytecode ; TESTS exécute
la minuscule fixture approuvée. PREPARE/DEMO_DELIVERY/OBSERVE produisent un
résultat explicitement démonstratif, sans déploiement ni observation de production.

Python absolu, -I -S -B, argv fixe, shell=False, environnement réduit sans
PYTHONPATH/variables de secrets héritées. stdin sert seulement à un signal fixe
de démarrage. Windows : Job Object kill-on-close associé avant ce signal, sinon
refus fermé. POSIX : groupe propre et arrêt par SIGKILL. Le test Windows vérifie
qu'un descendant réellement créé ne peut écrire son marqueur après le timeout.
Voir la [documentation primaire Microsoft](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects).

Temps par processus ≤10 s ; sorties combinées ≤64 KiB, dépassement = échec
explicite. Budget d'exécution de 60 s après préparation des sources ; les
lectures préparatoires restent soumises aux limites Git 1A. Au plus 36 tentatives.
Ce n'est pas un sandbox OS/RAM/réseau pour code non fiable. L'exécution reste
un démonstrateur de fixture, pas une CI générale.

## 5. Fichiers concernés

Seul fichier existant proposé : `devops_portal/workflow/models.py`, ajout de
l'import final des nouveaux modèles, sans réécrire les modèles 1A.

Huit nouveaux fichiers proposés :

- workflow/pipeline_models.py
- workflow/services/pipeline_commands.py
- workflow/services/pipeline_manifest.py
- workflow/services/pipeline_process.py
- workflow/services/pipeline_worker.py
- workflow/services/pipelines.py
- workflow/tests/test_pipelines.py
- workflow/migrations/0002_pipeline_runs.py

Ils sont tous sous proposed/devops_portal/. Aucun fichier du serveur 8005, des
analyseurs, de l'authentification, des écrans 1C ou de delivery_agents/operations.py
n'est modifié. Pas de WorkflowEvent, Artifact complet, AnalysisRun ou phase 1E.

## 6. Migration éventuelle

**Nécessaire et proposée : workflow 0002_pipeline_runs**, dépendance 0001_initial.
Trois nouvelles tables, relation M2M explicite et contraintes listées ci-dessus.
Les tables existantes et leurs données ne sont pas transformées. Génération
et application uniquement sur la copie de revue / SQLite en mémoire pour tests.
Toute application au portail exige une validation séparée ; aucune commande
migrate n'est lancée contre sa base.

## 7. Tests et reproduction

Les résultats définitifs sont conservés dans verification.json et
tests-proposition.log. Les 23 nouveaux tests ciblés sont passés avant la suite
complète. Ils couvrent chaque cas minimal demandé : clés, propriété, mode,
DAG, prérequis, tentatives, manifest fermé, codes de sortie, durée monotone,
contexte, annulation, absence d'appel backend/analyseur et processus bornés.

[FAIT] Résultat final : **115 tests exécutés en 82,963 s : 114 réussis,
1 ignoré**. Le test ignoré est celui de la création effective d'un symlink
refusée par Windows ; les tests de refus de liens simulés passent.
`makemigrations --check --dry-run` sur la copie renvoie **No changes detected**
avec la migration proposée présente. Les empreintes des **210 fichiers
surveillés**, dont le SQLite applicatif, sont identiques avant/après.
La migration 0002 n'a été appliquée que sur la base de test en mémoire.

| Cas minimal demandé | Test de référence |
|---|---|
| Pipeline valide, jobs et dépendances créés | PipelineTests.01 |
| request_key rejoué / nouveau / contenu incompatible | .02 |
| Commit d'un autre dépôt, utilisateur étranger | .03 |
| LOCAL_DEMO sur REAL et OBSERVED_IMPORT refusés par le runner | .04 |
| DAG valide, cycle, auto-dépendance et parent manquant | .05 |
| Dépendance inter-pipeline, M2M et bulk invalides | .06 |
| Job sans besoin et chaîne après succès | .07 |
| Échec de prérequis, SKIPPED, exit_code=1 | .08 |
| Tentative 2 et conservation immuable de tentative 1 | .09 |
| command_id inconnu, shell/args/env/chemins/variables refusés | .10 |
| Manifest absent/attaché, rejeu après attachement | .11 |
| Dates incohérentes et secret dans contexte refusés | .12 |
| Annulation avant démarrage sans processus | .13 |
| Timeout → COMPLETED_WITH_ERRORS et dépendants SKIPPED | .14 |
| Source non approuvée refusée avant processus | .15 |
| Appels 8005 et analyseurs interdits | .16 |
| RERUN nouveau run lié au parent, sans écrasement | .17 |
| RUNNING après interruption non repris implicitement | .18 |
| Bornes et types des champs manifest | .19 |
| exit_code=7, stdout/stderr et horloge monotone | BoundedProcessTests.test_exit_and_duration_measured_monotonically |
| Dépassement réel de sortie et borne combinée | BoundedProcessTests.test_output_bounded_on_both_streams |
| shell=False et environnement réduit | BoundedProcessTests.test_shell_false_and_environment_not_inherited |
| Timeout réel et descendant réellement créé puis terminé | BoundedProcessTests.test_timeout_kills_descendant_tree |

Les tests de routage du timeout dans le scheduler emploient un résultat simulé,
signalé dans leur code ; les tests de la primitive processus déclenchent aussi
de vrais timeout et dépassement de sortie dans des helpers contrôlés, qui ne
sont pas accessibles par le registre du manifest.

Premiers essais conservés : interruption du premier processus de revue sans
résultats complets ; premier passage ciblé avec deux erreurs, dont un savepoint
manquant dans un test M2M négatif et un timeout Git de préparation de fixture.
Le savepoint est corrigé dans le test ; les bornes du lecteur ne sont pas
augmentées. Le passage ciblé suivant est OK, 23 tests en 39,016 s.
Ces interruptions ne sont pas des mesures de latence produit.

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\workflow-phase1d-20261015\prepare_review.py
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\workflow-phase1d-20261015\verify_proposal.py
```

Ces commandes ne préparent/testent qu'une copie. Aucun paquet installé. Le
hasher MD5 ne concerne que les comptes fictifs de la copie de test.

Limites : recette SQLite/Windows mono-worker ; POSIX prévu mais pas revendiqué
comme testé ici. Pas de navigateur, charge multi-utilisateur, reprise après
crash ou exécution distribuée. La détection de secrets conserve ses limites
1C ; le contexte n'accepte aucun texte libre, variable, chemin ou jeton.

## 8. Diff proposé

[integration-proposee.diff](integration-proposee.diff) contient l'intégralité des
neuf fichiers proposés, dont la migration. [source-hashes.json](source-hashes.json)
contient les empreintes avant/proposées et celles des fichiers protégés.

Le seul ajout à un fichier existant est :

```diff
+# Phase 1D models live separately; existing domain models remain unchanged.
+from .pipeline_models import PipelineRun, JobRun, JobDependency
```

**STOP : aucune application au portail, aucune migration de sa base et aucune
phase 1E. Le diff et sa migration attendent une validation explicite.**
