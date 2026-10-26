# Addendum technique — 13 octobre 2026 — avant toute génération de cohorte

[FAIT] Le contrôle technique Llama hors cohorte a rendu prompt_eval_count=236 pour 235 tokens dans le rendu local contenant explicitement BOS. Il a généré un token, sans donnée du corpus et sans score de tâche. Ce contrôle échoué reste dans llama-technical-token-check.json.

[INTERPRÉTATION] Le moteur ajoute un BOS même avec raw=true. Le rendu Llama est corrigé pour laisser le moteur ajouter ce BOS, sans en envoyer un second explicitement. Le comptage inclut ce token implicite. Un nouveau contrôle hors cohorte doit confirmer exactement prompt_eval_count avant l'évaluation ; sinon arrêt.

[FAIT] Système, contenu utilisateur, schéma, paramètres, données et règles de score sont inchangés. Les comptages initiaux sont conservés. Les comptages corrigés sont dans token-lengths-v2.json/csv ; les contrôles techniques corrigés portent le suffixe -v2. Aucun résultat d'extraction de modèle n'a motivé cette correction, aucune entrée train/val/test n'a encore été générée. Les baselines restent inchangées.
