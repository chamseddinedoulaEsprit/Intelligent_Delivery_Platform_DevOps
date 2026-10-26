# Profil 2.03 — revue guidée prête

État au 10 octobre 2026. Les rapports V2 à V4 et les pages de revue existantes restent conservés.

Deux pages locales interactives sont prêtes : `datasets/localization-answer-review-v2/review_app.html` pour 74 train, et `datasets/localization-validation-answer-review-v3/review_app.html` pour 18 validation. Elles affichent l’entrée réellement fournie au modèle, les preuves citées, l’audit par dossier et la référence patch dans un volet séparé. Elles permettent de corriger le JSON, marquer chaque décision, renseigner les revues de support/licence/confidentialité, sauvegarder dans le navigateur et exporter/importer un JSON lié aux empreintes. L’application refuse une réponse invalide au schéma ou un import d’une ancienne version, et ne pré-approuve aucun dossier. En cas de stockage local indisponible, les exports JSON réguliers préservent le travail.

Mode d’emploi et commandes post-revue : `LOCALIZATION_HUMAN_REVIEW_GUIDE.md`. Les tests vérifient que l’app encode l’empreinte de la version et ne pré-approuve pas de dossier. Résultat courant : 15 tests passent.

L’état scientifique n’a pas changé : 0 exemple humainement admis, aucun essai Kaggle ni entraînement. Les réponses candidates, la vérité causale, la compatibilité des licences et la confidentialité nécessitent une décision réellement prise par le relecteur. Quand les décisions train/validation sont exportées, elles peuvent être converties et inspectées ; Kaggle reste conditionné à la validation du corpus et au smoke test.
