# Phase 3 — audit préalable

[FAIT] L'utilisateur a officiellement clôturé la phase 2 et autorisé cette
proposition isolée. `prepare.py` contrôle les empreintes des phases 1 et 2,
la migration Supervisor et SQLite avant de lancer la non-régression.
Le résultat du prérequis est enregistré dans `phase2-gate.json`.

## Réutilisation

| Composant | Référence dans le portail avant proposition | Décision |
|---|---|---|
| Git Reader | `workflow/services/git_reader.py:269`, `:301` | Vérifier le dépôt enregistré et le commit par lecture bornée. Aucun clone/fetch par le connecteur. |
| PipelineRun | `workflow/pipeline_models.py:38`, `:75` | Mode OBSERVED_IMPORT déjà présent, mais manifest local obligatoire. Proposer une validation spécifique de l'observation. |
| JobRun | `workflow/pipeline_models.py:110`, `:154` | Les commandes et dates sont actuellement contraintes par le runner local. Branche d'observation nécessaire, sans commande fictive ni code de sortie déduit. |
| Artifact | `delivery/models.py:24` | Immutabilité, SHA256, budget et contrôles existants conservés. |
| Contrats | `delivery/evidence_contracts.py:20`, `:268` | Enveloppe v1, contexte, provenance et dates ; ajouter seulement un contrat de rapport de tests CI, distinct des reruns comparables. |
| Événements | `delivery/services/evidence.py:53` | Émission idempotente ; pas de déclenchement de modèle. |
| Analyseurs admissibles | `delivery/services/dispatch.py:27`, `:92`, `:129` | Réutiliser assess, capabilities et soumission autorisée. Ne pas changer les moteurs. |
| Supervisor | `supervisor/services.py:153`, `:220` | Investigation sur preuves admissibles ; demande explicite. |
| Registre | `supervisor/registry.py:5` | Quatre rôles et seize capacités conservés. |
| Backend 8005 | `console/services.py:18` | Autorité distincte et inchangée. Aucun appel lors de la collecte CI. |
| Collecteur GitHub de durées | `cicd_critical_path/github.py:22`, `:89` | Collecteur existant spécialisé pour 4.09, sans import Django ni liaison propriétaire. Ne pas le modifier ; transport CI fermé nécessaire pour le nouvel import. |

## Accessibilité observée

[FAIT] Le 20 octobre 2026 :

- GET `http://127.0.0.1:8080/api/json?tree=jobs[name,url]` : connexion indisponible.
- GET `https://ci.jenkins.io/api/json?tree=jobs[name,url]` : HTTP 200, corps `{}`.
- Deux chemins de jobs publics Jenkins essayés : HTTP 200, corps `{}`.
  Ces réponses ne prouvent aucune connexion Jenkins exploitable.
- Aucun nom de variable d'environnement contenant JENKINS/GITLAB/GITHUB
  détecté ; aucune valeur de secret consultée.
- L'API GitHub Actions publique répond avec des runs et jobs.
- Exemple réel accessible : `actions/hello-world-javascript-action`,
  run `24355267857`, tentative 1, conclusion failure,
  commit `bac7286622589a3ef9f1be674c72890339d35a94`,
  job `71120441823`, début `2026-04-13T16:43:22Z`,
  fin `2026-04-13T16:45:12Z`. La liste d'artefacts renvoie zéro élément.

[INTERPRÉTATION] GitHub Actions public est le pilote accessible retenu
en l'absence d'une autre source fournie. Les logs et rapports absents
doivent rester absents ; aucun résultat synthétique ne les remplacera.

## Documentation officielle consultée

- [Jenkins Remote Access API](https://www.jenkins.io/doc/book/using/remote-access-api/)
- [GitHub Actions — workflow jobs](https://docs.github.com/en/rest/actions/workflow-jobs)
- [GitHub Actions — workflow runs](https://docs.github.com/en/rest/actions/workflow-runs)
- [GitHub Actions — artifacts](https://docs.github.com/en/rest/actions/artifacts)

## Limites conservées

Ollama non confirmé, connecteur 3.06 indisponible, ancien résultat 4.03
désynchronisé. L'import ne synchronise ni ne réexécute l'historique.
Les sources locales, les moteurs, le backend et le runner restent inchangés
pendant la préparation.
