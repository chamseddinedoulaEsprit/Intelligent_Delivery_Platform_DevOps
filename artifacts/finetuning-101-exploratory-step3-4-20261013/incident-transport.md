# Incident technique — 13 octobre 2026

[FAIT] Le serveur Ollama reste joignable, mais la campagne Llama rencontre des délais de 180 secondes et des HTTP 500. L'envoi a été interrompu après la validation, sans suppression des sorties ni relance des cas enregistrés. Les sorties éventuellement perdues pendant une requête interrompue ne sont pas considérées comme évaluées. Aucun score agrégé complet Llama ne doit être annoncé.

[FAIT] Le script reçoit un sélecteur de modèle pour tenter Qwen séparément, avec les mêmes paramètres, prompt et critères. Cette modification concerne l'orchestration seulement ; aucune logique applicative ou configuration serveur modifiée. Aucune génération terminée n'est écrasée. La validation croisée des bases reste incomplète jusqu'à la disponibilité de toutes les sorties.
