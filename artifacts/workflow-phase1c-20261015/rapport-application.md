# Phase 1C appliquée — vérifications du 15 octobre 2026

[FAIT] Application autorisée par l'utilisateur, limitée au diff proposé de phase
1C. Avant toute écriture, les 22 empreintes du manifest de revue, les 199 fichiers
surveillés et le diff complet ont été vérifiés. Aucun écart détecté.

## Périmètre effectivement appliqué

- Deux fichiers existants modifiés : `devops_portal/portal/urls.py` pour inclure
  les routes sous `/projects/`, et `devops_portal/templates/base.html` pour le
  lien « Mes projets » réservé aux utilisateurs Django connectés.
- Onze nouveaux fichiers : formulaires, vues, routes, service de gestion, six
  templates et tests 1C. Les octets appliqués correspondent exactement à
  l'overlay approuvé ; aucune correction supplémentaire de ces sources.
- Les deux fichiers sources antérieurs sont conservés sous
  `application-originals/`. Aucune copie de SQLite, session ou secret n'y figure.
- Aucun paquet installé, aucune migration créée/appliquée, aucun compte ou
  projet ajouté à la base applicative par les vérifications.
- Code et configuration de 8005, analyseurs, authentification, lecteur Git 1A,
  `delivery_agents/operations.py` et modèles existants inchangés. Aucune logique
  PipelineRun/JobRun, exécution de dépôt ou nouvelle analyse ajoutée.

## Fonctionnement disponible

Connexion Django → **Mes projets** (`/projects/`) → création/ouverture d'un
projet → enregistrement d'un dépôt local → vérification de sa branche → import
borné → liste paginée des commits déjà importés. Les écrans sont indépendants
de l'autorisation 8005. Aucun appel réseau backend n'est nécessaire.

Le propriétaire est request.user, enregistré dans Project.owner_user. Les
querysets de projet puis de dépôt sont filtrés avant d'utiliser le lecteur Git.
Les champs client de propriété, racines ou commande ne sont pas acceptés.
Un dépôt REAL utilise uniquement les lectures autorisées du lecteur 1A.

L'import concerne les N commits les plus récents de la branche, **25 par défaut,
100 maximum**. Il reste atomique et idempotent ; les commits importés sont
affichés par pages de 25. Le dépôt doit être local, dans une racine autorisée,
avec une branche locale existante contenant au moins un commit. Les restrictions
du lecteur 1A sur les structures de dépôt restent en place.

## Tests sur le code réel, sans copie de revue

| Vérification | Résultat observé |
|---|---|
| `manage.py test workflow console --settings=workflow.test_settings -v 2` | 92 exécutés, **91 réussis et 1 ignoré**, 54,070 s |
| Test complémentaire de la limite 25 | **1 réussi**, 10,693 s |
| `manage.py makemigrations --check --dry-run` | Exit 0, **No changes detected** |
| Empreintes avant/après tests | **210 fichiers conformes**, aucun écart, inventaire des migrations inchangé |

[FAIT] Le test ignoré reste celui de la création réelle d'un lien symbolique
interdite sous Windows. Les tests de refus des liens qui ne nécessitent pas
ce privilège passent. Les 60 tests de phase 1A/1B restent dans la suite, avec
les 32 tests nouveaux de phase 1C.

| Scénario demandé | Résultat sur l'application appliquée |
|---|---|
| A crée P | owner_user=A, owner_key nul ; champs de propriétaire injectés refusés |
| A logout/login | P retrouvé, sans jeton backend nécessaire |
| B consulte sa liste | P absent |
| B connaît l'ID de P | 404 sur les ressources de A, y compris les URL imbriquées |
| A ajoute un dépôt valide à P | Accepté ; Git et arbre de travail inchangés après lecture |
| B tente d'ajouter un dépôt à P | 404 avant l'instanciation du lecteur Git |
| B tente de consulter/importer un dépôt de A | Refus avant Git ; aucune possibilité de substitution via un autre projet dans l'URL |
| Chemin hors racine ou dépôt inexistant | Refus sans enregistrement |
| Import de 25 commits | Dépôt temporaire contenant 26 vrais commits de fixture ; exactement 25 insérés, has_more=true |
| Demande de 101 commits | HTTP 400 avant lecture Git ; les 25 observations précédentes restent inchangées |
| Commandes hors allowlist | Chaque Popen du parcours de test contrôlé : shell=False, exécutable Git et grammaire de lecture 1A ; aucun processus hors de cette grammaire |
| CSRF, doublons, secrets détectables | Refus et non-régression vérifiés dans la suite 1C |

[FAIT] Les commandes utilisent le vrai `devops_portal/manage.py` et les fichiers
appliqués. Le test complémentaire vérifie explicitement l'emplacement du module
workflow.views. Aucun overlay ni copie du code n'est employé. Les seules bases
migrées pour les tests sont SQLite en mémoire ; les dépôts Git sont des fixtures
temporaires avec identité et dates fixées. Leur code Python n'est jamais exécuté.

## Preuves et reproduction

- `application-receipt.json` : liste et empreintes exactes des fichiers appliqués.
- `application-verification.json` : commandes, durées, résultats, contrôle du
  périmètre avant/après, absence de migration et de phase 1D.
- `applied-project-tests.log`, `applied-import25-test.log`,
  `applied-migration-drift.log` : journaux des commandes réellement exécutées.
- `application-manifest.json` : empreintes des sources et preuves d'application.

Depuis la racine, PowerShell :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py test workflow console --settings=workflow.test_settings -v 2
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py makemigrations --check --dry-run
```

Pour rejouer l'ensemble, y compris l'import de 25 et le contrôle des empreintes :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\workflow-phase1c-20261015\verify_applied.py
```

Ce dernier contrôle compare aussi le fichier SQLite au reçu d'application. Si
la base a évolué à la suite d'un usage légitime du portail, il s'arrête pour
signaler cette dérive ; ne pas réappliquer le diff ni écraser les données.

Les rapports et manifests de proposition restent conservés comme état historique
antérieur. Ne pas relancer `prepare_review.py` sur les sources désormais appliquées.

## Limites conservées

- [FAIT] Le garde de secrets est limité aux valeurs connues et motifs reconnus.
  Il n'est pas une garantie absolue d'absence de secrets arbitraires. Aucun jeton
  réel n'est lu ou copié par ces tests de phase 1C.
- [FAIT] Il s'agit d'une recette TestClient sur l'application réelle, avec Git
  réel dans des fixtures. Aucun parcours navigateur, test de charge, HTTPS ou
  dépôt de production n'a été exercé. Le menu et les formulaires restent à
  vérifier visuellement dans votre environnement.
- [FAIT] Aucun processus du portail n'a été démarré ou redémarré par cette
  application de phase 1C. Un processus sans rechargement automatique doit être
  relancé pour servir les nouvelles sources.
- [INTERPRÉTATION] Ces résultats soutiennent le périmètre de gestion sécurisée
  prévu pour ce prototype ; ils ne constituent pas une qualification de production.

**Arrêt après application et vérification de la phase 1C. Phase 1D non commencée.**
