# Présentation de soutenance — 15 minutes

Message central : IDP assiste le diagnostic CI/CD avec des preuves contrôlées ;
le LLM ne décide pas et n'exécute pas.

| Temps | Slide | Message |
|---:|---|---|
| 0:00–1:00 | Problème | Logs, commits et historiques sont dispersés lors d'un échec CI/CD. |
| 1:00–2:15 | Objectifs | Traçabilité, analyses spécialisées, explications, aucune exécution auto. |
| 2:15–3:45 | Architecture | `workflow` → preuves → `delivery` → `supervisor` → interface. |
| 3:45–5:15 | Contrats de données | Une analyse exige des artefacts et des dates admissibles. |
| 5:15–6:45 | Supervisor | Investigation par étapes, budget limité et outils contrôlés. |
| 6:45–8:00 | LLM | JSON contraint, température 0, liste blanche et repli déterministe. |
| 8:00–9:15 | QLoRA | Adapter 4 bits, supervision de réponses JSON et smoke test. |
| 9:15–10:45 | Résultats | Démo reproductible et comparaison historique interprétée avec prudence. |
| 10:45–12:00 | Limites | Fixtures ≠ performance métier ; revue humaine obligatoire. |
| 12:00–14:00 | Démo | Régression → preuve → analyse 2.02 → cas `needs_data`. |
| 14:00–15:00 | Conclusion | Architecture contrôlée, extensible ; corpus réel et validation à venir. |

## Questions probables

**Pourquoi un LLM ?** Pour ordonner et expliquer de manière structurée ; les
décisions métier et validations restent déterministes.

**Pourquoi pas de correction automatique ?** Les données et sorties de modèle
peuvent être incomplètes. L'autorisation reste humaine et séparée.

**Le modèle est-il entraîné ?** Une chaîne QLoRA existe, mais le portail ne
déploie pas automatiquement un adapter. Les résultats disponibles sont
déclarés avec leurs limites.

**Comment réduisez-vous la fuite de données ?** Splits par famille/dépôt,
dates d'admissibilité, SHA-256 et masquage des tokens non supervisés.
