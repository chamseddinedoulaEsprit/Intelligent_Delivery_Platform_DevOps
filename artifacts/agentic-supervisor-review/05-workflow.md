# Parcours prioritaire : pipeline échoué

1. L'utilisateur ouvre son pipeline ; le lien « Préparer une investigation » ouvre un GET sans écriture.
2. Un POST crée le plan avec une request_key unique et un objectif fermé.
3. Le propriétaire, les limites de volume et les états des jobs sont vérifiés.
4. `capabilities` examine les événements et leurs preuves. Les capacités indisponibles restent visibles avec leurs raisons ; elles ne deviennent pas des étapes exécutables.
5. Priorité de failed_pipeline : 1.01, 2.02, 2.03, 1.07, 2.01, 2.08. Les politiques de remédiation nécessitent une proposition et son événement existants ; rien n'est fabriqué pour les déclencher.
6. Un résultat existant et vérifié peut être repris en lecture seule. Un résultat absent attend l'autorisation explicite. Un état backend contradictoire est bloqué pour réconciliation séparée.
7. Le POST d'une étape conserve la session exacte, passe par `submit_analysis`, puis le worker existant effectue le POST vers 8005. Aucun accès privilégié ou jeton partagé.
8. Le résultat backend reste dans son historique. La synchronisation explicite habituelle du portail peut le rattacher à AnalysisRun ; le superviseur ne force aucune transition historique.
9. Le POST d'actualisation réexamine les étapes, sans nouvelle soumission. Les validations, références et hash sont affichés.
10. La synthèse indique ce qui est observé, ce qui reste hypothétique, les preuves absentes et la prochaine décision humaine.

## Démonstration automatisée

Le scénario de test utilise le dépôt Git temporaire déterministe existant et le runner borné existant : l'échec de test et les logs sont réellement produits dans cette simulation. La réponse d'analyse est une fixture explicitement synthétique qui cite une ligne mesurée. Le client backend et ses autorisations sont simulés, sans appel 8005 réel. Le test traverse la soumission, le worker, la synchronisation explicite, les contrôles du superviseur et le rendu Django.

Ce scénario vérifie l'intégration ; il ne mesure aucune performance ML et n'atteste pas la disponibilité d'un modèle sur ce PC. Aucun jeu de test scellé n'est ouvert.
