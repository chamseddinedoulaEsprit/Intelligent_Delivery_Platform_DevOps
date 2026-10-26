# Revue de l'orchestrateur Agentic AI

Cette proposition part de la copie exacte du prototype de démonstration dans
`../adsp-prototype-validation-final/demo/`. `isolated-copy/` est une copie de
travail indépendante. Le portail principal, le backend 8005, les seize
analyseurs et les données historiques ne sont pas modifiés.

Le changement implémenté ajoute un contrôle déterministe des résultats du
Supervisor : les preuves sont revalidées, les citations et le digest du
résultat doivent correspondre, et seules les analyses admises figurent dans la
synthèse. La page d'investigation affiche les contrôles et la matrice des
preuves. Le contrôle indique explicitement que l'exactitude sémantique n'a pas
été évaluée. Il ne confère aucune autorisation d'exécution.

**Décision : NON VALIDABLE pour la production.** Les 361 tests combinés ont
réussi à l'exception d'un test ignoré. Les prérequis GitHub App, l'évaluation
humaine des réponses et les services de production ne sont pas disponibles
dans cette copie ; le patch diverge du portail principal.

Documents : [audit](audit-current-state.md), [architecture](target-architecture.md),
[rapport final](final-report.md),
[contrats](agent-contracts.md), [états](orchestration-state-machine.md),
[évaluation](response-evaluation.md), [GitHub](github-actions-integration.md),
[sécurité](security-review.md), [tests](tests-report.md),
[limites](limitations.md), [retour arrière](rollback.md).

Le patch `application-diff.patch` est incrémental sur le prototype isolé
du 24 octobre 2026. Il n'est pas un patch prêt à appliquer directement au
portail principal, dont les fichiers diffèrent déjà. Aucune migration n'est
proposée : les évaluations sont des dérivés de lecture enregistrés dans le
champ `Investigation.summary` existant.

La copie de revue conserve sa métadonnée `.git` et des fichiers de diagnostic
`runtime` non livrés par le manifeste. Les copies de la clé locale et de la
base SQLite contenant des sessions ont été retirées après les tests.
