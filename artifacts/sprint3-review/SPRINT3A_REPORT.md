# Sprint 3a — 1.01 hybride et mesure dédupliquée

- **Fichiers** : `isolated-copy/devops_portal/ci_integration/hybrid_excerpt.py`, `test_hybrid_excerpt.py`, `artifacts/gold-set/measure.py`, `test_gold_set.py`, `evaluation-baseline.json`, `evaluation-baseline.md`, ce rapport.
- **Règles génériques** : `##[error]` sauf code de sortie ; ligne pytest `E   ` ; `Error:`/`error:` en début de message ; statut pre-commit `...Failed` ; dernier type d'exception après `Traceback` ; `FAILED <test>` ; résumés d'échecs et `exit code 1` exclus.
- **Ordre** : règles à priorité fixe, puis candidats du moteur 1.01 sur fenêtres bornées, renumérotés sur le log original et dédoublonnés. Aucun moteur ni portail réel modifié.
- **Tests** : `ci_integration` 75 exécutés, 75 OK, 0 ignoré ; gold-set 12 exécutés, 12 OK, 0 ignoré.
- **Mesure** : 14 annotations humaines CD ; 1.07 non mesuré (0 référence d'incident similaire) ; 10 logs complets refusés par la limite 12 000 caractères.

| Méthode | Brut Hit@1 | Brut Hit@3 | N | Dédupliqué Hit@1 | Dédupliqué Hit@3 | N_groupes |
|---|---:|---:|---:|---:|---:|---:|
| 1.01 log complet | 0.2857 | 0.2857 | 14 | 0.1000 | 0.1000 | 10 |
| 1.01 fenêtres | 0.5000 | 0.7143 | 14 | 0.4000 | 0.7000 | 10 |
| Première ligne contenant « error » | 0.4286 | — | 14 | 0.3000 | — | 10 |
| 1.01 hybride | 0.5714 | 0.7857 | 14 | 0.5000 | 0.8000 | 10 |

- **Décision** : hybride **retenu pour validation externe** selon la règle définie : Hit@1 supérieur aux fenêtres en brut (0.5714 > 0.5000) et en dédupliqué (0.5000 > 0.4000). Aucun déploiement.
- **Limites** : N=14 ; 8 types d'échec selon la relecture humaine, mais 10 groupes avec la règle stricte catégorie + texte exact sans horodatage (les libellés variables restent distincts). Le corpus était connu avant cette mesure : risque de sur-ajustement, aucun gain généralisable établi.
- **ACTION UTILISATEUR** : collecter un jeu de validation **neuf**, ≥ 15 logs provenant d'autres dépôts et jamais vus, puis refaire la comparaison avant toute adoption opérationnelle.

STOP — Sprint 3a terminé ; attendre un jeu indépendant.
