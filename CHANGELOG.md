# v2.2 — laboratoire Voting App et troisième audit

- Domaines binaires contrôlés, advisories typés/datés, chronologie UTC, diff JSON Pointer préservant les objets vides et checklist contextualisée à un instant explicite.
- Laboratoire Compose isolé, checkout upstream épinglé, contrôleur d'injections et snapshots de preuves sans références privées.
- Baseline de signatures et agent déterministe à outils en lecture seule ; aucun LLM exécuté.
- 20 tests de régression passent dans un venv isolé ; configuration Compose validée. Trois scénarios hors Docker évalués ; six scénarios conteneurisés bloqués avant build par l'échec Hyper-V du moteur.
- Résultats et limites dans lab/results/REPORT.md. Aucun parcours applicatif complet, rollback général ni gain de MTTR humain validé.

# v2.1 — seconde évaluation

Cinq défauts reproduits et corrigés : booléens de readiness, disponibilité des résolutions, disponibilité des modèles, filtrage des périodes et référence de configuration. Contrôles complémentaires sur fuseaux, observations, complétude des scans et maturité des labels. 11 tests logiciels réussis; aucune performance métier revendiquée.

# Corrections de l’audit

- Remplacement de la table commune pour l’entraînement propre par cinq contrats d’unité/features/cible distincts; refus explicite des autres entraîneurs injustifiés.
- Sources adaptées pour recherche textuelle, répétitions de tests, dossier de preuves, snapshots, findings IaC, couverture de lignes, graphe et statistique descriptive.
- Champs manquants déclarés inconnus; plus de zéro/default inventé dans l’inférence propre.
- Entraînement chronologique avec disponibilité des features/labels et purge des groupes apparentés. Validation puis test distincts; pas de prétention de suffisance statistique ou de calibration.
- Registres demo/propre séparés, versions conservées, aucun modèle réel préentraîné livré et aucun entraînement automatique.
- Endpoint web d’entraînement supprimé; entraînement uniquement par commande CLI explicite.
- Provenance et versions retournées; noms de scores distincts, pas de champ confidence partagé en mode propre.
- Calcul de chemin critique sur tout le DAG et contrôle de cycles dans toutes ses composantes. Source exclue de sa propre portée aval même en présence d’un cycle.
- Sept objectifs demeurent non implémentés et le signalent au lieu de présenter des classes synthétiques comme une capacité opérationnelle.

Tests logiciels sur fixtures uniquement. Aucun bénéfice métier ni résultat sur pipeline réel n’est établi.
