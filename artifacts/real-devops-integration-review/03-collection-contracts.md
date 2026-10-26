# Contrats de collecte proposés

API officielle GitHub, version d'en-tête épinglée `2022-11-28`.
Une seule base API : `https://api.github.com`. Ressources publiques uniquement.

Un jeton personnel facultatif est transmis uniquement à api.github.com, avec
permission Actions en lecture sur le dépôt concerné. Il n'est pas enregistré
dans la session, les modèles ou le reçu ; il n'est jamais transmis au stockage
après redirection. L'essai réel a été effectué sans jeton et a reçu HTTP 403
pour le log. Aucun contournement ni essai authentifié réel n'a été effectué.

| Ressource | Requête GET | Utilisation |
|---|---|---|
| Dépôt | `/repos/{owner}/{repo}` | Identité numérique et nom canonique, refus des dépôts privés |
| Workflows | `/repos/{owner}/{repo}/actions/workflows` | Catalogue borné |
| Runs | `/repos/{owner}/{repo}/actions/runs` | Liste bornée |
| Tentative | `/repos/{owner}/{repo}/actions/runs/{id}/attempts/{attempt}` | SHA et état de la tentative exacte |
| Jobs | `/repos/{owner}/{repo}/actions/runs/{id}/attempts/{attempt}/jobs` | Ensemble complet et borné de jobs |
| Logs | `/repos/{owner}/{repo}/actions/jobs/{id}/logs` | Texte borné, absence/expiration explicite |
| Artefacts | `/repos/{owner}/{repo}/actions/runs/{id}/artifacts` | Recherche d'un rapport JUnit publié |
| Archive | `/repos/{owner}/{repo}/actions/artifacts/{id}/zip` | Rapport JUnit seulement, taille et entrées bornées, aucune extraction sur disque |

Les noms attendus de rapports JUnit sont `junit-job-{job_id}`. Un autre nom
ne permet pas d'attribuer automatiquement un rapport à un job. Les archives
expirées, ambiguës ou trop volumineuses restent indisponibles. XML avec
DTD/entités refusé ; chemins absolus et traversées refusés ; aucun fichier
de l'archive n'est exécuté.

## Données persistées

- `CIConnection` : lien propriétaire via Repository, nom et ID numérique
  du dépôt distant. Aucun secret.
- `CIImport` : PipelineRun associé, run distant, tentative distante,
  workflow, reçu JSON borné et empreinte.
- PipelineRun : mode OBSERVED_IMPORT, commit vérifié, état externe
  terminal et dates déduites des horodatages de jobs ; aucun ticket runner.
- JobRun : identifiant technique dérivé du job distant, commande vide,
  étape OBSERVE (catégorie de stockage), statut, dates et durée distante.
  Aucun exit_code inventé.
- `JOB_LOG` : texte exact accepté et contexte de job au SHA observé.
- `JOB_TIMINGS` : mesures d'une seule tentative, samples=1,
  low_confidence=true. Pas de DAG reconstruit à partir de l'ordre des jobs.
- `PIPELINE_HISTORY` : snapshot de cette tentative seulement, périmètre
  annoncé ; ne prétend pas décrire l'historique complet du dépôt.
- `CI_TEST_REPORT` : comptes et cas JUnit observés ; pas de conclusion flaky.

Tous les artefacts passent `envelope`, `put`, `validate_envelope` et le garde
de contenu public. Aucune relaxation des contrats existants. SHA256 couvre
le JSON canonique, provenance comprise. Les données manquantes ne sont pas
promues en preuves admissibles.

## Échecs et idempotence

Import atomique après collecte complète des métadonnées obligatoires.
Un conflit d'identité, de SHA, de temps ou de pagination invalide le lot.
Un échec d'un contenu optionnel est consigné ; il ne fabrique aucun artefact.
L'import déjà enregistré est retourné sans nouvel appel externe ni nouvelle
soumission d'analyse. Une tentative ultérieure forme une nouvelle observation.

Le GET de consultation ne collecte, ne synchronise et ne soumet rien.
Le POST d'import n'appelle aucun analyseur. Les événements ne font que
préparer les capacités ; les autorisations 8005 restent indispensables
pour demander une analyse.
