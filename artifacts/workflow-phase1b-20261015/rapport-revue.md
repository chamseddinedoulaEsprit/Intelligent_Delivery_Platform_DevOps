# Phase 1B — proposition non appliquée

[FAIT] Ce dossier contient une proposition de diff et sa vérification sur une
copie temporaire du portail. Aucun fichier de l'application courante n'a été
modifié. Aucun utilisateur n'a été créé dans la base réelle. Aucune nouvelle
migration, aucune installation, aucun appel réseau réel aux modèles ou à 8005.

## Ce que le diff change

Fichiers existants proposés :

| Fichier | Changement |
|---|---|
| console/views.py | Connexion Django, retrait de l'identité aléatoire, gestion distincte du jeton, filtrage des runs et liaison du contexte à la demande. |
| console/services.py | Erreurs backend normalisées sans contenu sensible, un seul POST et nettoyage de l'audit. Aucun changement du calcul ou du prompt d'orchestration. |
| console/management/commands/portal_worker.py | Lookup exact du contexte d'autorisation, contrôles avant les appels, refus sans recherche d'une autre session, état completed_with_errors. |
| templates/home.html | Formulaire Django puis association/retrait du jeton personnel dans une section distincte. Aucune page projet de phase 1C ajoutée. |
| templates/base.html | Affichage de l'identité Django et déconnexion Django. |
| console/tests.py | Adaptation des 11 tests existants au contrat d'identité Django ; conservation des vérifications de garde, transport et affichage sécurisé. |

Nouveaux fichiers proposés : console/identity.py, console/authorization.py,
console/test_identity.py, workflow/services/projects.py et README-phase1B.md.
Le diff intégral est integration-proposee.diff ; les versions proposées se
trouvent dans proposed/devops_portal/. Les empreintes avant/après proposées
sont dans source-hashes.json. Le diff n'a pas été appliqué.

## Identité et propriété

```text
identifiants Django
    -> authenticate / django_login
    -> request.user
    -> create_project(user, name, slug, description)
    -> Project.owner_user=user, owner_key=NULL
    -> owned_projects(user) / get_owned_project(user, id)
```

Les services de projet ne prennent pas owner_user/owner_key en paramètre métier
fourni par le navigateur. Même un superutilisateur n'obtient pas d'accès croisé
par ces services. Les écrans et routes projets restent hors de cette phase.

Les nouveaux WorkflowRun utilisent django:<User.pk> sans changer le schéma.
Les anciens propriétaires restent inchangés, ne sont pas revendiqués par les
nouveaux comptes et ne sont pas traités par le nouveau worker. Leur reprise
éventuelle nécessite une procédure ultérieure avec preuve de rattachement.

## Autorisation backend et rôle

```text
jeton personnel fourni dans la session Django
    -> GET /api/agents (lecture)
    -> liaison d'un contexte exact au run
    -> contrôles de session, compte, génération et expiration par le worker
    -> POST d'analyse unique
    -> 8005 vérifie son rôle et autorise ou refuse
```

Le serveur n'expose pas de rôle dans son catalogue. Le portail n'affirme donc
jamais avoir découvert viewer/operator/admin. Le contrôle du rôle reste au
POST 8005. Un viewer peut consulter le portail et passer le GET ; un HTTP 403
à la soumission arrête les analyses suivantes et reste visible. Aucun POST
de sondage n'est effectué pour découvrir les droits.

## Contexte exact sans nouvelle table

Le jeton est conservé uniquement dans la session serveur qui l'a reçu. Une
référence publique access_context contient version, user_id, run_id et nonce.
Cette référence ne suffit pas à autoriser une requête.

Le worker dérive une clé HMAC avec le secret du serveur et lit une ligne
django_session précise, utilisée comme autorisation dédiée, qui référence
la session émettrice. Cette ligne ne contient pas de copie du jeton et n'est
pas une session de connexion Django. Aucune clé de session ou HMAC exploitable
n'est stockée dans WorkflowRun, Project ou les artefacts.

Le compte doit être actif ; l'identité, le hash d'authentification Django et
la génération de l'autorisation doivent correspondre. Les contextes sont bornés
à 15 minutes et 100 contextes actifs par session. Deux sessions du même compte
ne peuvent pas fournir leurs jetons l'une à la place de l'autre. Une nouvelle
liaison au lancement utilise la session de la demande de lancement.

Déconnexion, retrait du jeton, remplacement du jeton, expiration et changement
de mot de passe invalident les contextes concernés. Aucun contexte de secours
n'est choisi. Une requête déjà acceptée par 8005 ne peut pas être annulée par
ce seul mécanisme. Le rechargement/révocation des comptes 8005 reste celui du
serveur existant, qui les charge au démarrage.

## Confidentialité

[FAIT] Les sessions DB Django sont signées mais pas chiffrées au repos. Le
jeton et les références de session restent donc des secrets dans le stockage
serveur autorisé. Ce diff n'ajoute pas de coffre chiffré et ne prétend pas
résoudre la protection physique de SQLite ou de ses sauvegardes.

Les entrées contenant le jeton connu sont refusées avant stockage métier ;
les résultats sont nettoyés avant sauvegarde/audit, y compris lorsqu'un backend
de test renvoie le jeton dans un texte. Le nettoyage existant est réutilisé.
Les erreurs transport exposent des codes contrôlés et non les messages ou
corps du provider. Aucun jeton administrateur n'est injecté depuis auth.json.

[INTERPRÉTATION] Ces contrôles et tests soutiennent la séparation des secrets
et données métier ; ils ne constituent pas une preuve exhaustive d'absence de
tout secret arbitraire dans tous les logs possibles. DEBUG doit être désactivé
avant usage partagé. Le choix d'un stockage chiffré nécessiterait une décision
et une configuration distinctes.

## Résultats de vérification

[FAIT] 60 tests exécutés sur SQLite en mémoire : 59 réussis, 1 ignoré, 13,998 s.
Le test ignoré reste celui de la création réelle de symlinks refusée sous
Windows. Les tests Git et modèles de phase 1A restent inclus.

Cas d'identité/autorisation couverts :

- Reconnexion Django, backend indisponible, identité indépendante du jeton.
- Création de projets avec owner_user et isolation entre comptes, même staff.
- Champs owner/user_id du navigateur sans effet sur la propriété du run.
- Deux sessions d'un même compte avec deux jetons différents, sans mélange.
- Retrait, déconnexion, remplacement, expiration, session supprimée, compte
  désactivé et changement de mot de passe.
- Ancien login par jeton seul refusé ; anciens runs non réattribués.
- Backend indisponible/révoqué : aucune nouvelle demande créée ou mise en file.
- HTTP 403 simulé : pas de contournement ni lancement des analyses suivantes.
- Lookup exact du contexte, contexte altéré refusé, pas de repli sur une autre session.
- Conservation du contexte pendant la planification ; démarrage idempotent.
- Erreurs de job visibles en completed_with_errors ; needs_data reste un
  résultat partiel explicite et n'est pas renommé en erreur technique.
- Absence du jeton et de la clé de session dans les enregistrements métier ;
  jeton renvoyé par le faux backend masqué dans les résultats et l'audit.

[FAIT] makemigrations --check --dry-run sur la copie : No changes detected.
Les empreintes des sources de l'application, des modèles, du serveur 8005
et de delivery_agents/operations.py sont identiques avant/après la vérification.

## Commandes de reproduction

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\workflow-phase1b-20261015\build_proposal.py
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\workflow-phase1b-20261015\verify_proposal.py
```

Ces commandes construisent et testent la proposition ; elles ne l'appliquent
pas. Les helpers bloquent les requêtes réelles dans les tests. Le hasher MD5
est strictement réservé aux mots de passe fictifs de la copie temporaire ; les
hashers de l'application ne changent pas.

## Points restant à valider

- Validation utilisateur du diff et du mécanisme de contexte dédié avant application.
- Aucun essai de rôle viewer/operator réel sur 8005 : ses refus sont simulés
  dans la suite. L'identité backend n'est ni découverte ni synchronisée.
- Aucun compte réel provisionné ; aucun parcours visuel vérifié dans un navigateur.
- L'ancien script verify_live.py utilise encore le login par jeton et n'est
  pas exécuté. Son adaptation sera une proposition séparée.
- Arrêt/redémarrage coordonné du worker et du serveur après une éventuelle
  application, pour éviter un mélange d'anciens et nouveaux contrats de session.
- Protection au repos, rétention des sessions, contexte expiré en file longue
  et reprise des historiques restent des limites explicites du prototype.

Arrêt : application non modifiée et phase 1C non commencée.
