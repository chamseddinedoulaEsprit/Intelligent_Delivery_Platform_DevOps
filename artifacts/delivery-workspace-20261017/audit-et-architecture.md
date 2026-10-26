# Extension du workflow Django — 17 octobre 2026

[FAIT] L'inspection trouve le code 1D déjà appliqué et le reçu
`artifacts/workflow-phase1d-20261015/application-receipt.json` à applied=true.
`showmigrations workflow` montre 0001 appliquée et **0002 non appliquée**.
L'état local prime sur le résumé de conversation qui disait 1D non appliquée.

## Réutilisation

- `workflow/models.py` : Project, Repository, Commit et propriétaire Django.
- `workflow/services/git_reader.py` : lecture au SHA, diff -U0, racines et
  neutralisation des mécanismes Git ; conservé intact.
- `workflow/pipeline_models.py` et `services/pipelines.py` : DAG, états,
  tentatives, runner fermé SIMULATION, verrou et processus bornés ; intacts.
- `console/authorization.py` : autorisation exacte liée à la session, compte,
  génération et run, expiration 15 minutes ; réutilisée par import.
- `console/management/commands/portal_worker.py` : POST 8005, interrogation des
  jobs, refus et journaux SHA256 ; utilisé sans modification.
- `console/presentation.py` : cartes de résultats et limites historiques.
- `model_workflow/selected_portfolio.py` : identifiants et titres existants.

## Flux ajouté

Compte Django → projet possédé → dépôt/commit → PipelineRun préparé → demande
explicite ExecutionTicket → runner 1D → Artifact → WorkflowEvent → AnalysisRun
avec prérequis → autorisation backend de la demande → worker existant → preuves,
résultats et propositions consultatives dans le portail.

Le registre d'événements est déterministe. Le LLM n'attribue pas les permissions
et ne déclenche pas les jobs. Le backend existant conserve les algorithmes et
modèles, et peut répondre par un repli ou des données insuffisantes.

Quatre objectifs : assistance développeur (1.01/1.02/1.04/1.07), investigation
sûre (2.01/2.02/2.03/2.08), vérification avant livraison (3.03/3.04/3.05/3.06),
compréhension des livraisons (4.02/4.03/4.04/4.09).

## Schéma proposé

Une nouvelle app additive `delivery` évite de réécrire les modèles, analyseurs
et permissions existants. Sa migration initiale dépend de workflow 0002 et
console 0001 ; elle ne transforme aucune donnée existante.

| Modèle | Rôle / contraintes |
|---|---|
| Artifact | Pipeline et job optionnel cohérents ; JSON 192 Kio ; type fermé ; origine explicite ; horodatage ; SHA256 ; clé de déduplication unique ; immutabilité applicative |
| WorkflowEvent | Pipeline/job cohérents ; type fermé ; clé unique dans le pipeline ; immutabilité applicative |
| AnalysisRun | Couple événement/analyseur unique ; état, preuves, entrée figée, WorkflowRun backend facultatif, résultat, moteur communiqué et erreur ; preuves et propriétaire du backend contrôlés |
| InterventionProposal | Action de même pipeline ; titre public ; contrainte SQL authorizes_execution=False ; jamais exécutée |
| ExecutionTicket | Un seul ticket par PipelineRun ; SIMULATION + LOCAL_DEMO uniquement ; QUEUED → RUNNING → DONE/FAILED ; pas de reprise automatique |

Le champ réservé PipelineRun.manifest_artifact reste NULL : le manifest est
conservé comme Artifact typé relié au pipeline, sans contourner la contrainte
existante. Dépôt/commit des preuves sont dérivés de leur pipeline immuable.

## Activation proposée

Trois modifications de fichiers existants seulement :

1. `portal/settings.py` : enregistrer l'app delivery.
2. `portal/urls.py` : ajouter `/workspace/`.
3. `templates/base.html` : ajouter le lien « Espace DevOps » pour le compte connecté.

Ces modifications sont générées dans proposed/ et dans existing-files.diff ;
elles ne sont pas appliquées. Les fichiers delivery sont nouveaux et restent
inactifs dans la configuration normale. Aucun changement à 8005, aux analyseurs,
à operations.py, aux identités, aux règles Git ou au runner 1D.

## Limites structurantes

[FAIT] 3.06 est inscrit au registre mais bloqué : son endpoint actuel accepte
des chemins locaux ; ce portail ne les transmet pas. Les autres connecteurs
routent des données bornées vers les endpoints existants, sans garantir que
les prérequis de chaque analyseur sont disponibles sur un nouveau projet.

[FAIT] Le runner réalise uniquement des simulations sur la fixture de code
approuvée. Il ne devient pas un runner CI de dépôts arbitraires. Le seed produit
trois commits synthétiques reproductibles, pas des cas de production.

[FAIT] La consultation réseau en lecture seule a répondu HTTP 200 sur
8005/health/live et Ollama/api/tags. Les tags listés sont consignés dans
services-readonly.json. Cette réponse ne vérifie pas une autorisation operator,
le chargement d'un modèle ou sa qualité. Aucun jeton n'a été lu ou transmis.

[INTERPRÉTATION] Cette extension permet une recette locale du parcours et rend
les limites visibles. Elle n'établit pas que les seize fonctionnalités sont
fiables en production. Les modèles restent prototypes consultatifs.

[INCONNU] Qualité des résultats sur les vrais dépôts de l'utilisateur, qualité
des explications des modèles disponibles, latence sous charge, fonctionnement
en environnement multi-utilisateur de production. Aucun score n'est inventé.
