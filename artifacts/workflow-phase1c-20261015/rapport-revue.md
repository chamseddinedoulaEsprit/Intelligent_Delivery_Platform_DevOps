# Phase 1C — proposition prête pour revue, non appliquée

15 octobre 2026. Statut : prototype. Aucun changement du portail appliqué.

## Audit et réutilisation

L'[audit préalable](audit-architecture.md) contient les références fichier:ligne,
le parcours, les décisions de sécurité, le périmètre et les contrôles prévus.

[FAIT] La propriété est réutilisée depuis `workflow/services/projects.py:7`,
`:11` et `:15`, l'identité depuis `console/identity.py:5`. Les formulaires
n'exposent aucun champ propriétaire. Les services reçoivent request.user,
puis retrouvent le projet possédé avant de chercher le dépôt imbriqué.

[FAIT] Le lecteur `workflow/services/git_reader.py` n'est pas modifié.
L'enregistrement utilise sa fonction `register_repository` (:260), la
validation sa classe GitReader (:269), les SHA et l'import ses méthodes
existantes (:294, :387). Aucun subprocess n'est ajouté au code applicatif
proposé. Une petite sous-classe n'ajoute qu'un garde de métadonnées dans
read_commit ; elle hérite de l'import et de toutes les restrictions Git.

## Architecture et parcours utilisateur

Connexion Django → **Mes projets** → **Créer / ouvrir un projet** →
**Enregistrer un dépôt local** → **Revérifier la branche** →
**Importer les commits récents** → **Liste paginée des observations**.

| Route proposée | Méthode | Effet |
|---|---|---|
| `/projects/` | GET | Liste de ses projets, 20 par page |
| `/projects/new/` | GET / POST | Formulaire et création au nom de request.user |
| `/projects/<project_id>/` | GET | Projet possédé, dépôts paginés à 20 |
| `/projects/<project_id>/repositories/new/` | GET / POST | Validation et enregistrement transactionnel d'un dépôt local |
| `/projects/<project_id>/repositories/<repository_id>/` | GET | Métadonnées enregistrées et 25 commits par page, sans lancer Git |
| Même route suivie de `validate/` | POST | Vérification bornée de la branche via GitReader |
| Même route suivie de `import/` | POST | Import atomique/idempotent, limite explicite 1..100 |

[FAIT] Aucun jeton 8005 n'est nécessaire pour ces écrans. Aucun backend ni LLM
n'est appelé. Les UUID étrangers donnent 404 après filtrage de propriété,
les utilisateurs absents/inactifs sont refusés, et les écritures requièrent
POST et CSRF. Aucun rôle backend n'est inféré.

[INTERPRÉTATION] Pour cette première interface, l'enregistrement exige une
branche locale existante avec au moins un commit ; un dépôt vide ou une
branche absente est refusé et aucune ligne Repository n'est conservée.
Les worktrees liés, alternates, clones partiels/shallow et liens de métadonnées
restent refusés par le lecteur 1A. La racine serveur existante reste inchangée.

[FAIT] L'import porte sur les N commits les plus récents, 25 par défaut,
100 au maximum. `has_more` informe qu'il reste de l'historique. La pagination
concerne les observations déjà importées, sans contourner la limite d'import.
Un lot trop volumineux, une lecture refusée ou un secret détecté entraîne un
échec explicite, sans insertion partielle de nouveaux snapshots.

## Fichiers proposés

Deux fichiers existants seulement :

| Fichier | Diff prévu |
|---|---|
| `devops_portal/portal/urls.py` | Import de include et inclusion de workflow.urls sous projects/ |
| `devops_portal/templates/base.html` | Un lien « Mes projets » dans le bloc utilisateur authentifié |

Onze fichiers nouveaux, uniquement dans l'overlay de revue :

- `devops_portal/workflow/forms.py`
- `devops_portal/workflow/views.py`
- `devops_portal/workflow/urls.py`
- `devops_portal/workflow/services/portal.py`
- `devops_portal/workflow/templates/workflow/project_list.html`
- `devops_portal/workflow/templates/workflow/project_form.html`
- `devops_portal/workflow/templates/workflow/project_detail.html`
- `devops_portal/workflow/templates/workflow/repository_form.html`
- `devops_portal/workflow/templates/workflow/repository_detail.html`
- `devops_portal/workflow/templates/workflow/pagination.html`
- `devops_portal/workflow/tests/test_portal.py`

Le [diff complet](integration-proposee.diff) inclut les ajouts. Les fichiers
proposés sont consultables sous [proposed/devops_portal](proposed/devops_portal/).
Les empreintes avant/proposées et les fichiers protégés figurent dans
[source-hashes.json](source-hashes.json).

L'ajout de routage exact est :

```diff
-from django.urls import path
+from django.urls import include, path
 ... routes existantes inchangées ...
+urlpatterns += [path('projects/', include('workflow.urls'))]
```

Le lien ajouté dans le bloc `request.user.is_authenticated` est :

```html
<a href="{% url 'workflow:project_list' %}">Mes projets</a>
```

[FAIT] Aucune correction d'encodage ou refonte du template existant n'est
mélangée à ce diff. L'audit décrit les `?` déjà présents dans home.html et
distingue ces caractères perdus d'un simple affichage PowerShell mal décodé.

## Résultats des tests sur copie temporaire

[FAIT] **92 tests exécutés en 43,552 s : 91 réussis, 1 ignoré.**
Les 60 tests antérieurs et les 32 nouveaux tests sont inclus. Le test ignoré
est celui de la création effective de symlink refusée sous Windows ; le refus
des liens reste également testé avec une simulation ne nécessitant pas ce droit.

| Contrôle demandé | Tests 1C correspondants |
|---|---|
| Non authentifié refusé | 01, 24 |
| Création projet par A, propriétaire imposé | 02, 03 |
| Reconnexion et même projet | 04 |
| B ne voit pas A, URL directe refusée | 05, 12, 13, 25 |
| Dépôt dans son projet ; projet étranger refusé avant Git | 06, 07, 25 |
| Hors racine, inexistant/non Git, racines absentes | 08, 09 |
| Branche absente : transaction annulée | 10 |
| Dépôt valide, REAL sans modification du dépôt | 07, 14 |
| Doublons de chemin/nom/slug sans fuite de propriétaire | 11, 23, 31 |
| Import borné et idempotent | 14, 15 |
| Consultation sans Git ; mutations en GET refusées | 16 |
| Revalidation selon la politique serveur courante | 17 |
| CSRF refusé sans jeton, création acceptée avec jeton valide | 18 |
| Champs internes et arguments Git refusés | 03, 19, 28 |
| Secrets détectés refusés sans écho, sans insertion | 20, 21, 22 |
| Contrôle des services indépendamment des vues | 25 |
| Chaque processus lancé par le parcours passe la grammaire Git 1A | 26 |
| Listes paginées et nombre de commits borné | 27 |
| HTML échappé, ancien texte sensible masqué | 29 |
| Erreurs Git sans stderr brut | 30 |
| JSON excessivement imbriqué : refus contrôlé | 32 |

[FAIT] Les tests utilisent les dépôts temporaires et identités/dates fixes
des fixtures 1A. Les SHA de référence sont comparés à leur encodage indépendant.
Les commits supplémentaires de pagination sont réellement créés dans ces
fixtures synthétiques ; aucun SHA n'est fabriqué pour simuler un dépôt réel.
Aucun code de ces dépôts n'est exécuté et aucun corpus d'évaluation fermé
n'est ouvert. Les requêtes HTTP sont interdites dans les nouveaux tests.

## Migration et preuve de non-application

[FAIT] Aucune modification de modèle ; **aucune migration nécessaire ou créée**.
Le contrôle sur copie renvoie `No changes detected` (exit 0).

[FAIT] Les empreintes des **199 fichiers surveillés** avant/après revue sont
identiques, y compris le fichier SQLite applicatif, le lecteur Git, les modules
d'identité et le worker, le serveur 8005, les analyseurs et
delivery_agents/operations.py. Les migrations des tests s'exécutent seulement
sur SQLite en mémoire. Aucun compte ou dépôt applicatif n'est créé.

Preuves : [tests-proposition.log](tests-proposition.log),
[migration-drift.txt](migration-drift.txt), [verification.json](verification.json).

## Limites

- [INCONNU] La détection de secrets arbitraires ne peut pas être garantie.
  Le garde refuse le jeton connu de la demande, les formes reconnues par le
  nettoyage commun, les clés privées et certains formats usuels ; il ne scanne
  pas les sessions d'autrui et ne réécrit pas les faits pour dissimuler un échec.
- [FAIT] Les chemins et métadonnées sont des observations locales au serveur.
  Aucune sélection de fichiers du poste distant ou clonage n'est implémenté.
  La racine serveur ne constitue pas une isolation des permissions OS entre
  dépôts : sa configuration doit rester administrée.
- [FAIT] L'import conserve les bornes temporelles/volumiques de GitReader.
  L'interface n'ajoute pas de worker d'analyse ni de parcours de tout l'historique.
- [FAIT] La recette est TestClient + Git réel dans des fixtures temporaires,
  sans navigateur, HTTPS, charge multi-utilisateur ou dépôt de production.
  Les permissions d'accès OS et l'apparence sont à revoir avant mise en service.
- [FAIT] Aucun paquet installé, aucune commande à exécuter sur 8005,
  aucun début de PipelineRun/JobRun ni d'écran d'analyse.

## Reproduction de la revue uniquement

Depuis la racine, PowerShell :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\workflow-phase1c-20261015\prepare_review.py
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\workflow-phase1c-20261015\verify_proposal.py
```

Ces scripts travaillent sur l'overlay et une copie temporaire, sans installer
de paquet ni modifier le portail. Ils refusent une dérive du baseline depuis
la préparation. Le hasher MD5 est limité aux comptes fictifs de la copie de test.
Les hashers et sessions du portail ne changent pas.

**STOP : aucun diff appliqué. Validation explicite requise avant application.**
