# 01 — Audit technique · 19 octobre 2026

[FAIT] Audit et proposition uniquement. Aucune application au portail, aucune installation, aucun entraînement, aucune consultation de test ML scellé. Base interrogée avec SQLite mode=ro et query_only. Les chiffres et hashes sont dans 02-inventory.json, before.json et verification.json.

## État vérifié

2 projets, 1 dépôt, 3 commits, 9 PipelineRun, 54 JobRun, 86 Artifact, 36 WorkflowEvent, 95 AnalysisRun, 0 InterventionProposal. États AnalysisRun : 71 WAITING_DATA, 16 READY, 4 SUCCEEDED, 3 FAILED, 1 QUEUED. Le succès technique ne prouve pas la pertinence métier.

Migrations applicatives observées : console 0001_initial ; workflow 0001_initial et 0002_pipeline_runs ; delivery 0001_evidence_workflow. La référence historique est 170 tests exécutés, 169 réussis et 1 ignoré pour symlink Windows.

## Responsabilités, contrats et contrôles existants

Les références ci-dessous portent sur les fichiers du portail ACTUEL, non sur la copie proposée.

| Composant / référence | Entrée → sortie | Contrôles actuels | Lacune / risque | Réutilisation |
|---|---|---|---|---|
| delivery/models.py:15 payload_check | objet JSON → accepté ou ValidationError | JSON canonique, 192 Kio, détection connue de secrets | Pas de schéma métier/version ; détection de secrets non exhaustive | Réutilisé sans modification |
| delivery/models.py:24 Artifact | pipeline/job/type/payload/provenance → ligne immuable ORM | hash, job du même pipeline, origine simulation | commit transitoire via pipeline ; SHA ne prouve pas l'authenticité | Réutilisé sans migration |
| delivery/models.py:47 WorkflowEvent | pipeline/job/kind/key → événement | scope job, unicité pipeline/event_key | Le type d'événement ne prouve pas les données requises | Réutilisé |
| delivery/models.py:61 AnalysisRun | événement/ID/input_snapshot → résultat | scope preuves, propriétaire backend, JSON borné | missing en texte ; garde-fous sémantiques dispersés | JSON existant pour rapport structuré |
| delivery/models.py:92 InterventionProposal | action_artifact/title → proposition | même pipeline, ACTION_PROPOSAL, aucune exécution | Données d'action parfois incomplètes | Conservation, validation de preuve avant analyse |
| delivery/services/evidence.py:15 put | données + producteur/origine → Artifact | hash, déduplication, modèle | Identité ne distingue pas date d'observation ; pas de version | Ajout enveloppe et déduplication versionnée |
| delivery/services/evidence.py:26 emit | événement/key → événement unique | recherche avant création + contrainte DB | Course concurrente possible à la création ; transaction/outbox hors phase | Conservation |
| delivery/services/evidence.py:31 collect_commit | utilisateur + run → manifeste/diff/stats | lecteur sécurisé, bornage, run pas démarré, historique fini avant demande | Identifiants des runs historiques absents ; root commit sans diff volontaire | Ajout historique sourcé et décision explicite |
| delivery/services/evidence.py:67 collect_finished | run terminal → logs/observations/durées/historique | durées mesurées, cohortes, pas de durée zéro inventée | Anciens producteurs historiques différents ; pas de rapport de tests par cas | Versionner nouvelles preuves, préserver anciennes |
| delivery/services/evidence.py:144 import_evidence | utilisateur/URL + JSON/date/synthetic → preuve | propriétaire, projet archivé, futur, contenu sensible | JSON importé non attesté, pas de job précis dans formulaire | Métadonnées de contexte vérifiées ; jamais autorité d'identité |
| delivery/services/dispatch.py:27 prepare | event/spec → inputs/IDs/missing | hash, champs, formes de base, 3 reruns, prédiction fermée après départ | fallback vers rapport sans job ; comparabilité et dates partiellement déléguées | assess déterministe + wrapper compatible |
| delivery/services/dispatch.py:88 refresh_plan | utilisateur/run → lignes READY/WAITING_DATA | analyses soumises gelées | motifs non structurés | reasons dans input_snapshot._evidence_report |
| delivery/services/dispatch.py:103 submit_analysis | utilisateur/session/analysis → demande liée à session | autorisation séparée, claim transactionnel | nouvelle enveloppe ne doit pas atteindre 8005 | Retrait métadonnées avant envoi ; auth intacte |
| delivery/forms.py:11 ; delivery/views.py:120 | formulaire → import ou refus | CSRF, identité, champs fermés ; erreur générique | Aide à la saisie des nouveaux schémas non fournie par UI | Aucune modification UI dans ce diff |
| delivery/views.py:135 | ID de preuve → affichage | propriétaire + hash | métadonnées legacy absentes | Consultation conservée |
| workflow/models.py:32,52,106 | propriétaire/dépôt/commit → modèles | identités, chemin canonique, SHA, appartenance | Git timestamp seul n'est pas preuve indépendante de disponibilité | Réutilisé |
| workflow/pipeline_models.py:38,110,212 | pipeline/jobs/DAG → état | commit du dépôt, REAL refusé en local, tentatives, dépendances | Pas un collecteur de CI externe | Intact |
| workflow/services/git_reader.py:66,117,164,269 | dépôt enregistré + requête fermée → données bornées | racines, allowlist, neutralisation Git, timeout | Pas de validation sémantique des futurs rapports externes | Intact, aucun Git libre ajouté |
| delivery/migrations/0001_evidence_workflow.py:9 | schéma → tables existantes | types/uniqueness/contraintes | nouveaux types = future migration explicite | Aucun changement |
| analysis_framework/pipeline.py:36 | faits → résultat validé/repli | schéma/références/nombres | validation de sortie ≠ provenance d'entrée | Moteur intact |

## Contrats réels des moteurs

delivery/registry.py:25 décrit les 16 routages. hybrid_analyzers/flaky_test.py:12 impose six clés de comparabilité ; delivery_agents/validation.py:31 filtre available_at ; pipeline_prototypes/dependencies.py:43 parse les versions verrouillées ; delivery_agents/operations.py:128 attend pipeline_graph.nodes comme dictionnaire et edges avec kind ; hybrid_analyzers/service.py:44 est le service couverture existant. Ces moteurs ne sont pas modifiés.

[FAIT] 3.06 reste bloqué explicitement à delivery/services/dispatch.py:63. 2.01, 2.08 et 4.02 peuvent produire des faits déterministes tout en demandant des données supplémentaires pour une prétention prédictive : pipeline_prototypes/operations.py:6,18,31. Un input admissible ne change pas ces limites.

## Risques et décisions

[INTERPRÉTATION] Valider le contexte et les dates AVANT de composer les entrées. Refuser un rapport invalide au lieu d'utiliser silencieusement un rapport plus ancien. Garder les cas historiques consultables, et les analyses déjà soumises figées. Une ancienne preuve de simulation doit être recoupée avec les lignes locales si on veut maintenir sa consommation.

[INCONNU] Authenticité indépendante des futures observations externes, disponibilité actuelle des modèles et du backend, performance prédictive sur projets réels. Aucun test de rôle live 8005 n'est effectué dans cette phase.
