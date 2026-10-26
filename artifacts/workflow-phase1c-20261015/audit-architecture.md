# Phase 1C — audit préalable et architecture proposée

Date : 15 octobre 2026. État : **proposition uniquement, non appliquée**.

## 1. Audit de l'existant (avant préparation du code proposé)

| Référence dans l'application actuelle | Constat vérifié et réutilisation |
|---|---|
| `devops_portal/console/identity.py:5` | `require_user` refuse les identités anonymes ou inactives. Réutilisé à toutes les entrées des nouveaux services. |
| `devops_portal/workflow/services/projects.py:7` | `owned_projects` filtre owner_user et owner_key nul. Réutilisé pour les listes et l'autorisation imbriquée. |
| `devops_portal/workflow/services/projects.py:11` | `get_owned_project` renvoie 404 hors du périmètre de l'utilisateur. Réutilisé avant tout accès à un dépôt ou à ses commits. |
| `devops_portal/workflow/services/projects.py:15` | `create_project` reçoit l'utilisateur explicitement ; aucune possibilité de fournir owner_user/owner_key par kwargs. Réutilisé après validation des champs autorisés. |
| `devops_portal/workflow/models.py:32` | Project contient déjà propriétaire, nom, slug, description, dates et archived. Unicité du slug par propriétaire. |
| `devops_portal/workflow/models.py:52` | Repository contient projet, nom, kind, chemin canonique, clé de chemin unique globalement, branche, statut et date de vérification. Chemin, kind et projet immuables après création. |
| `devops_portal/workflow/models.py:106` | Commit contient SHA, parents, identités Git, dates, message, fichiers modifiés et hash des métadonnées. Unicité dépôt/SHA et observations immuables. |
| `devops_portal/workflow/services/git_reader.py:59` | Les racines proviennent de la configuration serveur. Aucun formulaire ne pourra les fournir ou les élargir. |
| `devops_portal/workflow/services/git_reader.py:66` | Vérification de l'emplacement, liens/junctions et structure .git, avec budgets. Réutilisée exclusivement, sans copie de sa logique Git. |
| `devops_portal/workflow/services/git_reader.py:117` | Grammaire fermée des commandes et arguments de lecture. Aucun subprocess Git ajouté par les écrans ou services de phase 1C. |
| `devops_portal/workflow/services/git_reader.py:146` | Arrêt de l'arbre de processus Windows et groupe Unix. Le lecteur existant est conservé intact. |
| `devops_portal/workflow/services/git_reader.py:233` | Environnement Git nettoyé, fsmonitor/hooks/external diff/textconv neutralisés et revalidation avant subprocess. |
| `devops_portal/workflow/services/git_reader.py:260` | `register_repository` valide puis enregistre. Réutilisé dans une transaction qui vérifie également la branche ; échec = aucun nouvel enregistrement. |
| `devops_portal/workflow/services/git_reader.py:269` | GitReader exige le dépôt enregistré dans le projet fourni. Le portail doit vérifier en plus le propriétaire avant son instanciation. |
| `devops_portal/workflow/services/git_reader.py:294` | Liste de SHA bornée à 100, avec has_more ; aucun historique complet implicite. |
| `devops_portal/workflow/services/git_reader.py:387` | Import atomique et idempotent ; collecte bornée, hash des snapshots vérifié. Réutilisé tel quel. |
| `devops_portal/console/authorization.py:151` | Nettoyage et refus des secrets connus dans les entrées métier (check_business_input à la ligne 159). Ces fonctions communes seront réutilisées ; aucun appel à 8005 nécessaire. |
| `devops_portal/console/views.py:31` | Connexion Django persistante distincte de l'association du jeton backend. Aucun changement prévu. |
| `devops_portal/portal/urls.py:4` | Routes du portail et analyses seulement ; aucun écran de gestion Project/Repository/Commit. Ajout d'un include namespacé. |
| `devops_portal/templates/base.html:2` | Squelette visuel, blocs head/content, utilisateur et déconnexion. Réutilisé ; ajout d'un seul lien « Mes projets » pour les utilisateurs connectés. |
| `devops_portal/templates/home.html:5` | Champs informatifs repository/commit pour une analyse ; ce ne sont pas des enregistrements Git vérifiés. Ils restent inchangés dans ce périmètre. |
| `devops_portal/portal/settings.py:42` | Racine autorisée actuelle : runtime/simulations. Pas de modification de configuration dans la proposition. |

[FAIT] Aucun `forms.py`, `workflow/views.py`, `workflow/urls.py` ou template de
gestion des ressources n'existe actuellement. Django installé : 5.2.18.

[FAIT] `base.html` et `home.html` se décodent strictement en UTF-8, sans caractère
de remplacement U+FFFD ni mojibake de type U+00C3. Dans home.html:5,
`D?p?t`, `observ?` et d'autres libellés sont des caractères `?` réellement
enregistrés. Django ne pourra pas restituer les accents perdus en changeant
simplement son décodage. Une lecture PowerShell avec l'encodage par défaut
peut, en plus, donner un affichage trompeur des accents valides.
[INCONNU] L'opération historique ayant perdu ces caractères n'est pas établie.
Le diff 1C ne corrige ni ne reformate ces libellés : une éventuelle correction
sera proposée dans un diff séparé, conformément à la contrainte antérieure.

## 2. Architecture et parcours proposés

1. Utilisateur connecté → lien **Mes projets** → liste paginée de ses projets.
2. **Créer un projet** → nom, slug, description uniquement. Le propriétaire est
   fixé par le serveur à request.user, jamais depuis les données du formulaire.
3. **Ouvrir un projet** → description et dépôts appartenant à ce projet, paginés.
4. **Enregistrer un dépôt local** → nom, chemin absolu local au serveur, kind et
   branche. Pas d'URL distante, clone, téléversement, commande ou racine client.
5. Validation par le lecteur 1A, résolution de la branche ; transaction annulée
   si la validation échoue. Un dépôt REAL ne déclenche que ces lectures Git.
6. **Ouvrir un dépôt** → informations enregistrées et commits déjà importés.
   Ce GET ne lit pas le système de fichiers et ne lance aucun processus Git.
7. POST **Revérifier** → relecture bornée de la branche par GitReader, date de
   dernière vérification réussie. Une ancienne validation n'est pas présentée
   comme une garantie de l'état courant du dépôt.
8. POST **Importer** → 25 commits par défaut, limite saisissable 1..100, import
   idempotent des N commits les plus récents de la branche. has_more est affiché.
   Ce n'est pas un curseur d'import de tout l'historique ; la limite maximale
   reste 100. Liste des snapshots importés paginée à 25 par page.

[INTERPRÉTATION] Une application `workflow` dédiée aux nouveaux écrans évite de
modifier les vues, le worker et l'authentification de phase 1B. Les services
vérifient aussi les droits pour ne pas dépendre uniquement des vues.

### Propriété, données et erreurs

- Toutes les URL sont UUID et imbriquées : projet, puis dépôt de ce projet.
  UUID n'est pas une protection à lui seul : les querysets sont filtrés par
  request.user AVANT l'accès au lecteur, y compris pour les POST directs.
- 403 pour une identité absente/inactive ; 404 pour une ressource étrangère,
  absente ou ne correspondant pas au projet de l'URL. Pas de recherche de
  propriétaire par jeton, session d'un autre utilisateur ou champ client.
- CSRF pour toutes les écritures, POST uniquement pour vérification/import.
- Les champs supplémentaires, notamment propriétaire, projet, racines et
  arguments Git, sont refusés ; les formulaires ne sont pas des ModelForm
  exposant les champs internes.
- Les doublons de nom/projet ou de chemin global ont un message générique,
  sans identifiant ni nom du propriétaire d'un dépôt déjà enregistré.
- Les erreurs ne renvoient ni stderr Git, chemins d'un autre utilisateur,
  exception brute, configuration .git ou corps de requête. Les vues annotent
  leurs paramètres POST comme sensibles.
- Le garde réutilise le nettoyage 1B et le jeton déjà présent dans LA session
  de la demande, sans le stocker ailleurs ni vérifier son rôle. Les champs
  sensibles sont refusés sans être réaffichés. Des motifs supplémentaires
  bornés refusent clés privées, identifiants d'URL et formats usuels de secrets.
- Les métadonnées Git sont contrôlées avant l'insertion par une sous-classe
  minimale de GitReader qui ne redéfinit que read_commit pour appeler le
  garde. L'import, les commandes et tous les budgets restent ceux du lecteur
  1A. Un secret détecté annule le lot entier ; aucun snapshot n'est réécrit
  ou expurgé en prétendant conserver le même hash.
- Les anciens snapshots sensibles éventuels sont masqués à l'affichage sans
  mutation de l'historique. L'échappement HTML Django reste actif.
- Pas de logs des champs ou métadonnées Git ; pas d'artefacts contenant des
  observations réelles dans cette préparation. Les tests utilisent les fixtures
  déterministes 1A, sans exécution du Python contenu dans ces dépôts.

[INCONNU] Un texte arbitraire peut contenir un secret sans signature reconnue.
Le garde ne prétend pas détecter exhaustivement tous les secrets possibles.
Les racines autorisées restent une décision de l'administrateur serveur, pas
une délégation automatique de droits sur tous les fichiers du système.

## 3. Fichiers prévus

Modifications proposées :

- `devops_portal/portal/urls.py` : include `workflow.urls` sous `/projects/`.
- `devops_portal/templates/base.html` : lien authentifié vers « Mes projets ».

Nouveaux fichiers proposés :

- `workflow/forms.py`, `workflow/views.py`, `workflow/urls.py`.
- `workflow/services/portal.py` : orchestration des services de propriété et
  du lecteur existants ; aucun subprocess.
- `workflow/templates/workflow/` : cinq templates de gestion et un fragment de pagination commun.
- `workflow/tests/test_portal.py` : tests unitaires et parcours TestClient.

Tous ces fichiers seront écrits uniquement dans le dossier `proposed/` de
l'artefact de revue. Le diff inclura également chaque nouveau fichier.

## 4. Tests prévus

- Refus anonyme/inactif ; 405 des opérations en GET ; CSRF absent/refusé et
  POST avec CSRF valide accepté.
- Création du projet par A, owner_user exact, owner_key nul ; aucune identité
  injectable. Reconnexion, listes A/B, accès direct étranger 404.
- Création d'un dépôt dans son projet, refus avant Git dans un projet étranger,
  et refus des associations projet/dépôt croisées dans les URL.
- Racine absente, hors racine, chemin relatif/URL/UNC/traversée, répertoire
  inexistant/non Git, branche absente et doublon gérés sans donnée brute.
- Dépôt valide accepté, kind REAL conservé sans exécution ni écriture Git ;
  snapshots avant/après identiques. Pièges de hooks/fsmonitor/diff/textconv
  non déclenchés et commandes contrôlées par l'allowlist existante.
- Import borné, idempotent, pagination ; paramètres inconnus et limites
  invalides refusés avant Git. Échec ou secret dans un lot : zéro insertion.
- Secret connu/motif détecté absent du HTML, du projet/dépôt/commit et des
  erreurs. Métadonnées affichées échappées ; aucun appel HTTP réel dans la suite.
- Suite complète workflow + console, non-régression 1A/1B et détection de
  toute dérive de migrations, sur une copie temporaire seulement.

## 5. Migration

[FAIT] Les champs, relations et contraintes requis existent dans 0001. Aucune
modification de modèles proposée et **aucune migration nécessaire**. Une
vérification `makemigrations --check --dry-run` sera faite sur la copie de revue.
Aucune migration n'est appliquée à la base applicative.

## 6. Hors périmètre

8005, analyseurs, delivery_agents/operations.py, identité/authentification,
PipelineRun/JobRun, exécution des tests d'un dépôt, écrans d'analyse, clonage,
déploiement et élargissement des racines. Aucun paquet installé.

STOP après livraison du diff et des résultats de revue. Application soumise à
une validation ultérieure de l'utilisateur.
