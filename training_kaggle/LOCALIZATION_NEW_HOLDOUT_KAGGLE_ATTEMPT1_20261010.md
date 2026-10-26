# Tentative Kaggle de reproduction 1 — 2026-10-10

[FAIT] Le kernel privé `chamsdl/idp-defects4j-new-holdout-reproduction-v1`
version 1 s'est arrêté pendant le précontrôle JDK, avant checkout ou
reproduction. `apt-get update` et l'installation des outils système ont réussi.
L'URL du binaire Temurin utilisée dans cette version répondait HTTP 404 ; aucun
résultat de bug n'a été produit.

[FAIT] Les sorties disponibles ont été récupérées dans
`results/defects4j-new-holdout-repro-attempt1/`. Le notebook a vérifié la file
réservée et le script avant d'essayer le téléchargement. Aucun patch ou label
n'a été ouvert, aucun modèle n'a été entraîné ou évalué.

[FAIT] L'unique correction technique pour la version 2 est l'URL officielle
Temurin du même JDK 11.0.32.1+1, vérifié par le SHA256 de l'archive Linux déjà
présente localement. La file, le script de reproduction, la révision Defects4J,
les commandes et les limites par checkout/compile/test restent identiques.
