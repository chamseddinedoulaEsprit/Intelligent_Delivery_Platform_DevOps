# Contrats du superviseur

## Investigation

`id` UUID ; `created_at`, `updated_at` timestamps ; `pipeline` FK PROTECT PipelineRun ; `requested_by` FK PROTECT utilisateur Django ; `request_key` UUID unique ; `goal` choix fermé failed_pipeline/developer/investigation/security/delivery ; `status` choix fermé ; `started_at`, `deadline_at`, `finished_at` nullable ; `tool_calls` entier positif ; `planning_source` chaîne ; `summary` objet JSON ; `stop_reason` code statique ; `authorizes_execution=false` contraint en base.

États : RUNNING → WAITING_APPROVAL / WAITING_RESULTS → COMPLETED / PARTIAL / BLOCKED / TIMED_OUT / CANCELLED. Un état terminal n'est pas relancé. Une nouvelle investigation nécessite une nouvelle request_key. La même clé et le même périmètre renvoient l'objet existant ; un autre périmètre est refusé.

Le propriétaire est toujours celui du pipeline et l'utilisateur de la demande. Aucun champ propriétaire provenant du navigateur n'est accepté. Durée maximale 120 s, tool_calls ≤ 15, dates ordonnées. Les causes libres ne sont pas stockées comme observations établies.

## InvestigationStep

`id` UUID ; timestamps ; `investigation` FK PROTECT ; `ordinal` entier 1–10 ; `objective`, `tool`, `agent_role` chaînes contrôlées ; `depends_on` liste d'ordinaux antérieurs du même plan ; `analysis` FK PROTECT AnalysisRun nullable ; `event` FK PROTECT WorkflowEvent nullable ; `analyzer` identifiant fermé ; `evidence_ids` UUID d'artefacts du même pipeline ; `status` fermé ; `result` objet JSON limité à 64 Kio UTF-8 ; dates nullable ; `duration_ms` entier monotone mesuré ; `error_code`, `stop_reason` codes ; `request_started_at` nullable.

Unicité SQL `(investigation, ordinal)`. L'événement, l'analyse, l'analyseur et les preuves doivent correspondre au pipeline. Les dépendances ne peuvent pointer que vers des ordinaux inférieurs existants : cycles et auto-dépendances impossibles.

États : PENDING / WAITING_APPROVAL / REQUESTING / WAITING_RESULTS / SUCCEEDED / BLOCKED / FAILED / SKIPPED. La réservation REQUESTING précède la soumission ; un état incertain ne déclenche aucun nouvel essai. Les étapes d'analyse exigent leurs dépendances SUCCEEDED. Les deux étapes finales constituent des barrières de collecte de résultats terminés : les étapes bloquées restent des limites, jamais des succès inventés.

## Budgets

10 étapes au maximum : inspection + capacités + jusqu'à six analyses + vérification + synthèse. 15 appels d'outils. 120 secondes persistées. Sortie de chaque outil ≤ 65 536 octets UTF-8. Entrée bornée à 32 événements, 128 artefacts, 64 jobs et 128 analyses par pipeline ; au-delà, refus explicite.

Le précontrôle backend existant a un timeout de connexion 3 s et de lecture 30 s. Aucun nouvel appel de soumission ne commence avec moins de 35 s disponibles. Le superviseur ne patiente pas dans une boucle sur les jobs backend ; les demandes déjà confiées au worker peuvent continuer après son échéance ou son annulation. Annuler l'investigation n'annule pas un job backend.

[LIMITE] Les contrôles temporels encadrent les outils et leurs retours ; ils ne constituent pas une interruption dure de toute requête SQLite/OS bloquée. Le prototype est destiné à une démonstration locale, pas à une garantie temps réel. La durée du worker existant (jusqu'à 600 s) reste distincte des 120 s de coordination.

## Vérification des résultats

Réutilisation de `result_error` et `engine_details`. Pour un résultat utilisable, les preuves actuelles doivent être admissibles, leurs identifiants identiques à ceux du résultat historique et les entrées reconstruites identiques au snapshot. Les indicateurs de validation doivent être explicitement vrais. Pour 1.01, bornes de lignes et extrait exact sont vérifiés indépendamment. Les causes structurées confirmées sont refusées pour 1.04/2.02.

Les références internes et les nombres propres aux autres moteurs restent sous leurs validateurs backend : le superviseur ne réimplémente pas seize moteurs et n'affirme pas en établir la vérité indépendamment. Le hash du résultat, l'identifiant de l'analyse et les preuves sont conservés pour revue.

## Assistance LLM facultative

Le POST de conseil est désactivé par défaut (`SUPERVISOR_LLM_ENABLED=False` par absence de configuration). L'activer côté serveur ne contourne ni la connexion personnelle backend ni la vérification du tag Ollama configuré. Le client réseau est `lab.llm.OllamaClient`, avec le parseur JSON strict existant et un schéma fermé.

Le modèle reçoit seulement la liste des identifiants admissibles, sans log, jeton ni contenu de dépôt. Il peut proposer leur ordre, en conservant chaque identifiant exactement une fois. Ce conseil reste distinct du plan exécutable et des autorisations individuelles. Son intérêt métier n'est pas évalué ici ; aucun diagnostic LLM libre n'est généré.

Au plus trois réponses sont examinées (premier essai + deux corrections), sous un budget d'inférence total de 10 s et le budget global restant. Cinq appels sont réservés de manière conservatrice pour le précontrôle, les tags et les trois essais possibles. Un outil inventé, une clé supplémentaire, un doublon, une réponse tardive ou un transport défaillant déclenche le repli déterministe explicite. Aucun texte brut de modèle n'est persisté : seuls le choix validé, son empreinte et les métadonnées non secrètes le sont.

L'absence de réponse Ollama est une limite de vérification réelle, pas un blocage du mode déterministe. Les tests du mode assisté utilisent des clients simulés et ne permettent pas de qualifier un modèle réel comme disponible.

## Synthèse

Pipeline, commit, jobs échoués, état, faits observés, résultats vérifiés, extraits pertinents, causes possibles, composants suspects, incidents similaires, propositions, risque de politique, références, capacités indisponibles, contradictions observables, limites et prochaine action humaine. Listes vides si aucun résultat validé n'existe. Aucun pourcentage de confiance inventé, aucune autorisation d'exécution.
