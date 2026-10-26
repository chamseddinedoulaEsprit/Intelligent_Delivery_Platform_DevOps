# Phase 1A — modèles de base et lecture Git

[FAIT] Nouveaux modèles : Project, Repository, Commit ; migration workflow/0001_initial.py. L'authentification, les écrans et les seize analyseurs ne sont pas modifiés. Aucun endpoint ajouté, aucune commande de pipeline, aucun code issu d'un dépôt exécuté.

## Reproduire les vérifications sans migrer la base de l'application

Depuis la racine du dépôt, PowerShell :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py test workflow console --settings=workflow.test_settings -v 2
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py makemigrations workflow --check --dry-run --settings=workflow.test_settings
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py sqlmigrate workflow 0001 --settings=workflow.test_settings
```

workflow.test_settings ajoute l'app uniquement pour ces commandes et utilise SQLite en mémoire. Les migrations nécessaires aux tests s'appliquent à cette base temporaire, pas à runtime/portal.sqlite3. Aucune installation supplémentaire.

Le diff d'enregistrement dans portal/settings.py est proposé séparément. Il n'est pas appliqué. Aucune migration ne doit être lancée sur la base de l'application avant la validation de ce diff.

## Services internes (pas une API publique)

- register_repository(project=..., name=..., path=..., kind=..., default_branch='main') : vérifie la politique de racines et la disposition Git, puis enregistre le dépôt. Ne crée ni ne modifie le dépôt Git.
- GitReader(repository_id, project_id=...) : exige un dépôt enregistré VALID du projet ; le futur contrôleur doit également autoriser l'utilisateur sur ce projet en phase 1B/1C. project_id seul ne constitue pas une authentification.
- list_commit_shas(limit=25) : au maximum 100 commits de la branche enregistrée, avec has_more explicite.
- read_commit(full_sha) : identités, parents, message et fichiers modifiés, sans checkout. Comparaison au premier parent pour un merge, à l'arbre vide pour un commit racine.
- read_file(full_sha, relative_path) : octets d'un fichier Git régulier, sans textconv, filtre ou lecture de lien symbolique.
- read_diff(base_sha, head_sha) : diff -U0 entre deux objets commit vérifiés.
- import_commits(limit=25) : seul appel de collecte qui écrit les snapshots Commit dans Django ; transaction atomique et import idempotent. N'écrit rien dans Git.

allowed_roots, utilisé explicitement dans les tests, est une politique interne serveur, jamais un paramètre de formulaire. Sans racines autorisées configurées, aucun dépôt n'est accessible. Le chemin, les liens et le statut d'enregistrement sont revérifiés lors des lectures.

## Limites et mesures de protection

- Aucun shell ; grammaires exactes de commandes de lecture, et non une simple allowlist de verbes. git config en écriture est refusé.
- Git découvert dans l'environnement serveur, jamais à l'intérieur du dépôt enregistré.
- Configuration globale et système ignorée ; variables Git héritées supprimées. fsmonitor, hooks, pager, attributs utilisateur, diff externe, textconv, signatures et protocoles réseau neutralisés. Aucun fetch ou chargement automatique.
- Phase 1A : dépôts de travail ordinaires uniquement. Worktrees liés, configurations incluses, clones partiels/shallow, alternates et liens/jonctions dans les métadonnées refusés. L'inspection des métadonnées est limitée à 10000 entrées et 5 secondes.
- Timeout de processus Git : 5 secondes ; stdout et stderr cumulés : 1 Mio au maximum, collectés par lectures bornées. Métadonnées de commit : 64 Kio ; contenu de fichier : 256 Kio ; liste de fichiers : 200. Dépassement = erreur explicite, jamais un snapshot partiellement importé.
- Import : budget de collecte de 30 secondes contrôlé entre lectures ; un sous-processus ou une inspection déjà commencé garde son propre délai borné. Ce n'est pas une échéance temps réel stricte à 30 secondes.
- Sous Windows, terminaison par taskkill /T /F pour le processus lancé ; sous Unix, groupe de processus séparé. Cette protection ne constitue pas un bac à sable pour un dépôt modifié simultanément par un acteur hostile ni une protection contre une vulnérabilité du binaire Git.
- Les sauvegardes, journalisation métier, runners, artefacts et branchements d'analyse restent hors de cette sous-étape.

## Fixtures et reproductibilité

Les tests créent un dépôt temporaire SHA-1 avec branche main, auteur/committer fixes, date 2001-01-01T00:00:00+00:00, core.autocrlf=false, core.filemode=false, modèle de dépôt vide et .gitattributes '* text eol=lf'. Les fichiers sont écrits en octets LF. Les SHA de deux générations indépendantes doivent être égaux et correspondre à un calcul SHA-1 indépendant des objets blob/tree/commit en Python standard.

Les scripts de trap sont des helpers fixes du test ; ils ne doivent jamais être invoqués. Les tests de limite utilisent uniquement un processus Python de contrôle créé par la suite, pas le code Python du dépôt fixture. La création réelle de liens symboliques peut être ignorée lorsque Windows la refuse ; un test simulant cette condition reste exécuté, sans remplacer une vérification sur un OS autorisant les liens.

## Modèles et identité

Project réserve soit owner_user (FK Django), soit owner_key opaque, exclusivement. Cela ne choisit ni ne modifie l'authentification. Repository garde l'emplacement, le projet et le mode immuables après enregistrement ; son path_key est dérivé du chemin canonique. Commit conserve les observations immuables ; seul le lien vers un autre commit corrigé du même dépôt est modifiable.

Les contraintes SQL protègent les unicités, le propriétaire exclusif et l'auto-correction. Les contrôles de cohérence entre tables sont applicatifs. Les écritures ORM de bas niveau (update/bulk_create) ne sont pas des interfaces autorisées pour importer des données : elles peuvent contourner des validations applicatives.

Références techniques consultées : https://git-scm.com/docs/git et https://git-scm.com/docs/git-diff (options no-ext-diff et no-textconv). La version Git de la machine est enregistrée dans le rapport de vérification.
