# Application de la phase 2 — Agentic AI Supervisor

Date : 20 octobre 2026. Cible : portail Django local Windows.

**Décision : VALIDABLE pour le prototype local, sous validation finale de l'utilisateur.**

[FAIT] Le diff autorisé a été appliqué au portail réel. La migration
`supervisor.0001_initial` est exécutée. Les tests portent sur ces sources
appliquées, avec une base de test distincte en mémoire.
La phase 3 n'a pas été commencée.

## Contrôles préalables et périmètre

[FAIT] `preflight.py` a vérifié le manifeste de la proposition, les préimages
des fichiers, les empreintes des six fichiers de phase 1 et les empreintes
protégées du portail. Les deux diffs ont été régénérés et comparés octet par
octet ; `git apply --check` a réussi.

Le diff complet comprend exactement **20 fichiers : 3 modifiés, 17 ajoutés**.
Les fichiers existants modifiés sont `portal/settings.py`, `portal/urls.py`
et `delivery/templates/delivery/pipeline.html`. Les ajouts sont uniquement
dans `devops_portal/supervisor/`. Les octets appliqués correspondent aux
versions approuvées. Le diff de migration est un extrait du diff complet,
pas un second patch cumulatif.

[FAIT] Aucun changement dans le backend 8005, les moteurs d'analyse,
l'authentification existante, le runner ou `delivery_agents/operations.py`.
Aucune installation ni opération d'entraînement. Aucun redémarrage de
service effectué dans cette application.

Preuves : [précontrôle](preflight.json), [reçu et empreintes avant/après](application-receipt.json),
[contrôle après application](history-verification.json).

## Sauvegarde et migration

[FAIT] Sauvegarde SQLite créée par l'API de backup avant modification :
`portal-before-phase2.sqlite3`, conservée localement dans ce dossier.
SHA256 : `a79e5ca50122d62fb94fea9a802f151f63f28f10b93f6cd0e5cd0271f15ba16e`.

Une restauration vers `restore-rehearsal.sqlite3`, distincte de la base
applicative, a été exécutée : mêmes schémas et mêmes empreintes de toutes
les lignes, `integrity_check=ok`, aucune erreur de clé étrangère.
Les deux fichiers SQLite contiennent des données privées de session :
ils ne sont pas destinés au partage. Les trois sources précédentes sont
conservées sous `rollback/`.
La [procédure de restauration](restauration.md) distingue l'essai isolé
réalisé d'un retour arrière applicatif qui nécessiterait une nouvelle autorisation.

[FAIT] Le SQL et le plan ont été inspectés avant exécution. Le plan ne
contenait que `supervisor.0001_initial`. Cette migration crée :

- `supervisor_investigation` ;
- `supervisor_investigationstep`.

Les contraintes ajoutées par Django entraînent des reconstructions SQLite
des seules tables Supervisor nouvellement créées et encore vides. Aucun
schéma de table historique n'a été altéré ; aucune transformation de
données historiques.

[FAIT] Résultat : `[X] 0001_initial`, deux tables présentes ; intégrité
SQLite `ok`, zéro erreur de clé étrangère. Les modèles passent `check` ;
`makemigrations --check --dry-run` retourne `No changes detected`.

Ajouts normaux de métadonnées Django : une migration enregistrée, deux
content types, huit définitions de permissions. **Aucun nouveau droit
attribué à un utilisateur ou à un groupe.**

Preuves : [SQL inspecté](migration.sql), [plan](applied-migration-plan.txt),
[exécution](migration-result.log), [état des migrations](showmigrations.log),
[contrôle des modèles](final-model-check.log).

## Préservation et contrôle des données réelles

[FAIT] Comparaison des schémas et empreintes de toutes les lignes avant/après :

- 86 artefacts identiques, contenus, origines et empreintes compris.
- 95 analyses historiques identiques.
- 10 analyses précédemment bloquées restent `WAITING_DATA` et refusées
  par les contrats de preuves.
- 24 artefacts non admissibles restent consultables.
- Utilisateurs, sessions, propriétaires, droits et autres données métier
  historiques inchangés.
- Aucune investigation de test enregistrée dans la base applicative.

[FAIT] `verify_live_reads.py` utilise le code appliqué avec la base réelle en
`mode=ro` et `query_only`, connexions réseau et soumissions interdites.
La page de préparation répond 200 au propriétaire et 404 à une autre
identité. L'ancienne analyse 4.03 reste `QUEUED` alors que son backend est
`completed` : le Supervisor signale `analysis_backend_desynchronization`,
retourne `usable=false` et ne la synchronise ni ne la soumet à nouveau.

Preuves : [historique](history-verification.json),
[lectures réelles et refus](live-read-verification.json).

## Tests sur le code appliqué

[FAIT] **261 tests : 260 réussis, 1 ignoré ; durée 319.875 secondes.**
Le test ignoré concerne la création de symlink non disponible dans
l'environnement Windows. Aucun échec ni erreur.

La suite utilise `workflow.test_settings` : base en mémoire et migrations
réellement exercées, dont `supervisor.0001_initial`. Elle ne repose pas
uniquement sur les résultats précédents de la copie isolée.

Contrôles couverts :

- Isolation A/B, utilisateur anonyme, accès directs, CSRF et GET sans effet.
- Idempotence, clé rejouée et objectif incohérent, refus inter-pipeline.
- Jeton absent, rôle viewer refusé par l'autorité backend simulée,
  contexte expiré, deux sessions distinctes.
- Dépendances, dix étapes maximum, budget de quinze appels et expiration
  à 120 secondes ; erreur de transport et repli LLM bornés.
- Lecture seule des consultations ; demandes d'analyse explicites.
- Fonctionnement déterministe sans Ollama ; conseil LLM désactivé par défaut.
- Preuves invalides, provenance incorrecte, extraits inventés et contrôles
  manquants refusés ; résultats partiels conservés.
- Non-réexécution de l'analyse historique 4.03 ; annulation sans effet
  de remédiation ; outils inconnus et shell libre refusés.

### Parcours d'investigation testé

`test_end_to_end_failed_pipeline_results_and_django` vérifie :
pipeline de simulation échoué → investigation → étape fondée sur des
preuves → demande explicite autorisée → worker → résultat → réconciliation
explicite existante → synthèse → page Django présentant l'extrait
`AssertionError` et le statut prototype.

[FAIT] Les échanges backend de ce scénario sont simulés par les tests.
Il s'agit d'une vérification de l'intégration appliquée, **pas d'une
nouvelle exécution réelle de modèle via 8005 ou Ollama**.

Preuves : [journal complet](tests-applied.log), [commandes et résultats](test-results.json),
[Django check](final-django-check.log).

## Reproduction

Depuis la racine du dépôt, dans PowerShell :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py test workflow console delivery supervisor --settings=workflow.test_settings -v 2
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py makemigrations --check --dry-run
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py showmigrations supervisor
```

Les scripts d'application et de précontrôle sont des reçus reproductibles
de procédure avec protections anti-rejeu ; **ne pas réappliquer le patch**.
Les vérifications historiques comparent l'état immédiatement après
intégration : après une utilisation normale de l'application, de nouvelles
données légitimes peuvent rendre cette comparaison stricte différente.

## Limites et vérifications humaines

[INTERPRÉTATION] Les contrôles permettent de proposer la clôture de cette
intégration locale. Ils ne qualifient pas le système pour la production.

- La CI externe et l'inférence réelle Ollama n'ont pas été validées ici.
- Le parcours visuel a été vérifié par le client de test Django, sans
  nouvelle session manuelle de navigateur.
- 3.06 reste indisponible faute de connecteur sécurisé.
- Les données de simulation restent des simulations ; les imports
  déclaratifs ne deviennent pas des preuves indépendantes.
- La synthèse est déterministe. Le conseil LLM optionnel ne fait que
  réordonner les capacités admissibles ; il ne déclenche aucune analyse.
- Le délai de coordination est contrôlé aux frontières des appels,
  sans préemption dure d'une opération OS ou SQLite bloquée. Une demande
  backend déjà autorisée peut finir après ce délai.
- L'annulation du Supervisor n'annule pas automatiquement un travail
  backend. La réconciliation de l'ancien cas 4.03 reste à autoriser
  séparément ; aucune relance automatique.
- Les validations de références ne prouvent pas une causalité métier.
  Aucune remédiation n'est exécutée.

À vérifier manuellement après prise en compte du code par le serveur :
ouvrir un pipeline avec son propriétaire, consulter la préparation
d'investigation, vérifier les preuves et limites affichées, puis tester
une demande explicite avec une autorisation personnelle si souhaité.

**STOP : attendre la validation finale de phase 2. Aucune phase 3 engagée.**

## Fichiers applicatifs et SHA256 après application

| Fichier | Opération | SHA256 |
|---|---|---|
| `devops_portal/delivery/templates/delivery/pipeline.html` | Modifié | `cae433a720e2bb0798108c9a1e4c2859a0455939875babcecf1ebd7301ae6560` |
| `devops_portal/portal/settings.py` | Modifié | `3cde9f473c0757493c58fb187c91aecdb87832b0c82f9bd323627ba65c84a883` |
| `devops_portal/portal/urls.py` | Modifié | `0b9cdb0a35f311c8ada1f23e3f599c59279ffcea970829b20e9feb0be53243a9` |
| `devops_portal/supervisor/__init__.py` | Ajouté | `e63278893617064c27e4e8b9d3b523c449b933570925bb9865721f64e326008c` |
| `devops_portal/supervisor/advisor.py` | Ajouté | `5e78bd6a8e7a2356fbb0030918a74fb3f5e56dfdd87b4f43fe74c79bbfcec05a` |
| `devops_portal/supervisor/apps.py` | Ajouté | `853c72a7b12afda476e9ec1cba88b360edcd286ee9c2d8f40d1a8a38ee51f0bc` |
| `devops_portal/supervisor/migrations/0001_initial.py` | Ajouté | `b2871f349041ef8a1cf50491eda5ab691e17192ee70ef5e09687fc22dcbfdb6d` |
| `devops_portal/supervisor/migrations/__init__.py` | Ajouté | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `devops_portal/supervisor/models.py` | Ajouté | `02bd2c028d91f4d1ef02d664e6eb24f266f7ab7984038ebfea9e1d0cf40e8e8f` |
| `devops_portal/supervisor/registry.py` | Ajouté | `447a6d3b78bdb79385b1c5bc35c0129336ee73cb2756f5abe1957b332a60becd` |
| `devops_portal/supervisor/schema_settings.py` | Ajouté | `4f88e7995a439294d26b2fe9ae0882293c903602bd418c550ce46d12a2bf8b22` |
| `devops_portal/supervisor/services.py` | Ajouté | `1acabc0ee87e38f91c96957d0fe7218a9d4f41b84603796dceaccefa3e842f1b` |
| `devops_portal/supervisor/templates/supervisor/detail.html` | Ajouté | `cc23fd5f88d895623ab7490392820caa5125a6935c14c79ae2e349fa93e145a1` |
| `devops_portal/supervisor/templates/supervisor/start.html` | Ajouté | `b19642368702ecb9ed377c012e9475a7bd633d701e025e5f0ac3af160b992769` |
| `devops_portal/supervisor/test_advisor.py` | Ajouté | `aa18af47c189a5aa07032abad8e1b08acd3b8974dfa9cd02f418f9cdc6508530` |
| `devops_portal/supervisor/test_settings.py` | Ajouté | `da02fc00244665346807c64e9bb7dca991c22c1357281e48c5e6d6328811b832` |
| `devops_portal/supervisor/tests.py` | Ajouté | `a1a42665e77a72d98b469942c32ae990975833c35ffc70c03978e248acc6e498` |
| `devops_portal/supervisor/tools.py` | Ajouté | `0c2442478ffd24a3b9aaeb536367f79195ec6e1d4e4f2d884f985a73d0232f23` |
| `devops_portal/supervisor/urls.py` | Ajouté | `e20396ba2c9ac183155503deaf5f5a1065150bc6830b0c6b2e76316555e47f37` |
| `devops_portal/supervisor/views.py` | Ajouté | `024e1d5e81e61c955a97783ea044c84014fe5ec31bfc1a05066d937e5d952064` |
