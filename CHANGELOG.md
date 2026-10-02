# Preuves explicites et comparaison A/B — 2026-10-02

- Analyse des traces historiques, IDs de preuves stables et sortie simplifiée avec validation stricte.
- Deux variantes locales Llama : choix adaptatif des outils et collecte fixe sans prédiction préalable.
- Qwen réservé à l’investigation des références ; 19 anciens cas reclassés développement/régression.
- Nouveau lot figé de probes et transformations, traces réelles et revue humaine séparées des tests simulés.
# Intégration Ollama et comparaison figée — 2026-10-02

- Politique LLM distincte avec vrais appels natifs, outils en lecture seule, schéma final validé, budget, délai, bornes de résultats, refus des appels invalides/répétés et absence de fallback déterministe.
- Ollama 0.30.11 et modèles existants `qwen2.5:3b` / `llama3.1:8b` réutilisés dans Ubuntu, serveur limité au loopback. Aucun modèle téléchargé ou remplacé.
- 37 tests logiciels réussis ; clients simulés clairement distincts des probes et diagnostics Ollama réellement exécutés.
- 9 vues historiques bornées et 10 cas nouveaux contrôlés figés avant évaluation ; corpus commun, ordre randomisé des politiques, chargements séparés, 38 diagnostics LLM et 114 traces comparatives.
- Agent déterministe : 9/9 connus, 5/10 nouveaux. Llama : 2/9 connus, 6/10 nouveaux avec catégorie/schéma/citations valides. Qwen : 0/19 diagnostics corrects et valides, 8/19 catégories brutes correctes. Aucun timeout dans la comparaison ; un timeout Llama de développement est conservé séparément.
- La baseline passe de l’ancien 8/9 à 9/9 sur les vues historiques projetées : la troncature commune supprime le traceback qui déclenchait son ancienne erreur Redis. Scores non assimilables à un replay des logs complets.
- Campagnes précédentes inchangées ; résultats, matrices, traces et grille humaine dans `lab/results/llm-20261002/comparison/`. Aucun gain de MTTR humain ni validation des modèles supervisés.

# Reprise du laboratoire sous Ubuntu WSL — 2026-10-02

- Docker Engine Linux 29.1.2 et Compose v5.0.0 vérifiés ; socket Windows imposé retiré, chemins Compose régénérés sous Linux.
- Venv Python 3.12 distinct `.venv-wsl`, dépendances Linux enregistrées séparément. 21 tests de régression réussis, dont l’isolation des campagnes et l’exclusion des restaurations source_only des validations Docker.
- `start`, `verify` puis `suite` exécutés : vote observé dans Redis, log worker corrélé, ligne PostgreSQL et score Socket.IO vérifiés.
- Neuf scénarios exécutés, dont six conteneurisés auparavant bloqués ; six restaurations applicatives vérifiées, trois restaurations de fichiers seules, aucun scénario bloqué.
- Sur neuf cas injectés : baseline 8/9 (configuration Redis classée code), agent déterministe inchangé 9/9, abstention sur le cas incomplet. Aucun résultat de production ni gain de MTTR humain établi.
- Rapport historique conservé inchangé ; nouveau rapport et JSON/CSV dans `lab/results/wsl-20261002/`. Messages Engine.IO conservés et documentés.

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
