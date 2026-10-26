[FAIT] Présentation préparée : exactement 16 idées sélectionnées, trois scénarios distincts chacune, 48 au total.

[FAIT] Huit tests dédiés passent (dont simulateur DOM Node hors réseau), ainsi que les 104 tests existants avant application du diff.

[FAIT] Les exemples ont une provenance déclarée et ne constituent ni corpus d’apprentissage ni évaluation de performance. Les scénarios 3.06 demandent un rapport de couverture réel ; 4.09 utilise une collecte GitHub et 3.03 des requêtes OSV selon le scénario.

[FAIT] Fichiers existants inchangés pour cette étape. Branchement et redémarrage en attente de validation du diff integration-proposee.diff.

[INTERPRÉTATION] Les scénarios illustrent des situations contrastées et des données manquantes ; leur nombre ne valide pas la qualité des modèles.

[INCONNU] Affichage en navigateur réel et exécution des 48 analyses : non effectués. Aucun appel LLM ni entraînement effectué pour cette préparation.

Commandes : python -m unittest discover -s tests_selected_presentation -v ; python -m pipeline_prototypes.run_integration_tests
