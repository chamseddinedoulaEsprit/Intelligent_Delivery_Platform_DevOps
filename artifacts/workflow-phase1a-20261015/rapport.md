# Phase 1A — modèles de base et lecteur Git

[FAIT] Livré : Project, Repository, Commit, migration workflow/0001_initial.py, lecteur Git et tests. Aucun changement d'authentification, de serveur 8005, de logique d'analyseur ou de delivery_agents/operations.py. Aucun code provenant d'un dépôt n'a été exécuté ; seules les commandes Git contrôlées et les helpers fixes de la suite de tests ont été lancés.

## Vérifications exécutées

- Django/unittest : 39 tests découverts, 38 réussis et 1 ignoré, 21,895 secondes. Inclut les 11 tests console existants. Résultat : OK (skipped=1).
- Test ignoré : création effective de liens symboliques refusée par Windows. Le contrôle de rejet est aussi couvert par un test simulant le résultat système, qui passe. Une vérification réelle des symlinks sur un OS autorisant leur création reste à effectuer.
- Fixtures : deux dépôts temporaires indépendants produisent les mêmes SHA ; ces SHA correspondent aussi à une implémentation indépendante de l'encodage des objets Git SHA-1.
- SHA fixture healthy : d1d354adcbc5d7f60b905a9204aebe96569f3e55.
- SHA fixture regression : b9164a4644df71b41fe044832b9203f47c0479a8.
- Git vérifié : 2.44.0.windows.1. Aucun changement global de configuration Git.
- Lecture des métadonnées, fichiers et diff : empreintes de tous les fichiers du dépôt, y compris .git, identiques avant et après.
- Tests : écritures Git refusées, inclut git config en écriture ; options/révisions et chemins invalides refusés ; contexte de projet et enregistrement révoqué contrôlés ; import idempotent et atomique ; cohérence des corrections et contraintes de propriétaire vérifiées.
- Configurations fsmonitor, diff externe, textconv et environnement Git hostiles : aucun helper externe déclenché. Sorties et timeout effectivement testés avec des processus de contrôle fixes.
- makemigrations --check --dry-run : aucune différence entre modèles et migration.
- SQL généré conservé dans migration-preview.sql ; aucune exécution de ce SQL sur la base applicative.
- Lecture SQLite en mode ro : 0 table workflow et 0 migration workflow dans runtime/portal.sqlite3.

## Reproduction sans migration de la base applicative

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py test workflow console --settings=workflow.test_settings -v 2
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\workflow\prepare_phase1a_review.py
```

Aucune dépendance ajoutée et aucune installation effectuée. workflow.test_settings est un nouveau module explicite utilisant SQLite en mémoire ; les migrations de test sont temporaires.

## Diff en attente

integration-proposee.diff modifie uniquement devops_portal/portal/settings.py : enregistrement de WorkflowConfig et racine autorisée runtime/simulations. Le hash du fichier avant/après proposé figure dans settings-hashes.json. settings-preview.txt permet la revue intégrale. Aucun de ces changements n'a été appliqué. Le manifeste SHA256 couvre les nouveaux fichiers et ce dossier de revue.

La migration 0001 est générée et testée, mais n'est pas appliquée à l'application. Après validation de ce diff, la commande de migration sera limitée à workflow 0001 ; aucune phase 1B/1C n'est incluse dans cette autorisation.

## Limites

[INTERPRÉTATION] Les tests soutiennent la lecture bornée de dépôts enregistrés ordinaires et la reproductibilité de la fixture ; ils ne constituent pas une qualification de sécurité générale du binaire Git ou d'un dépôt modifié simultanément par un acteur hostile.

- Aucun écran, identité stable, runner de pipeline, artefact métier ou événement créé en phase 1A.
- Aucun accès au test fermé 1.01 et aucun appel LLM nécessaire aux tests.
- Authentification/autorisation de l'utilisateur sur Project réservée aux phases 1B/1C ; le service exige un project_id mais ce seul identifiant n'autorise pas un utilisateur.
- Worktrees liés, clones shallow/partiels, alternates, inclusions de configuration et métadonnées avec liens/jonctions sont refusés explicitement. Les dépôts dépassant le budget d'inspection sont refusés.
- Sur cette machine, les liens symboliques réels et le comportement sous Linux/macOS restent non vérifiés. L'égalité des SHA est vérifiée sur Windows et par construction indépendante des octets Git ; aucune exécution sur ces autres OS n'est revendiquée.
- Le futur runner devra confirmer l'arrêt complet des descendants sous Windows ; le lecteur utilise déjà taskkill /T /F pour ses propres processus, sans prétendre implémenter ce runner.
- L'ancien corpus et les seize modèles restent inchangés et au statut prototype.

Arrêt en attente de validation du diff ; pas de passage à la phase 1B.
