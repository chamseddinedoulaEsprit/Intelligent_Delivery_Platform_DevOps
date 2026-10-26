# Intégration des architectures 3.06 et 4.09 — 13 octobre 2026

[FAIT] Intégration autorisée par la demande « utilise ces deux architectures dans l'application pour les deux idées ».

[FAIT] `model_workflow/server.py` enregistre les mixins d'analyse sur le Runtime et le Handler existants. Le worker traite les analyses avec la file et le stockage existants. Endpoints authentifiés : `POST /analysis/critical-path` et `POST /analysis/change-coverage`. Les jobs se consultent via `/api/jobs/{job_id}`.

[FAIT] `model_workflow/dashboard.html` charge le module local qui affiche les deux panneaux. La directive CSP script-src autorise maintenant aussi `'self'`, nécessaire à cet import. Le module emploie le helper API authentifié de la page et affiche les badges « Explication IA » / « Gabarit automatique ».

[FAIT] Calcul déterministe des faits, explication LLM validée avec repli automatique. Aucun modèle installé, entraîné ou remplacé. Le transport et les alias configurés de l'application sont réutilisés ; LLM_MODEL permet un choix explicite. Aucun changement au calcul de delivery_agents/operations.py ni au garde-fou de localisation de code.

[FAIT] Vérifications exécutées avec Python Anaconda : `python -m unittest discover -s tests_explainers -v` : 46 tests, OK. Les nouveaux tests exercent les classes réellement enregistrées, la page servie et sa CSP, le module servi et la branche du worker. Aucun appel réseau réel dans ces tests. Import du serveur et compilation Python réussis. Syntaxe du module JavaScript vérifiée avec Node.

[FAIT] Dans la .venv Windows inspectée, jsonschema, yaml et fcntl sont absents. Aucune installation effectuée. Le serveur existant utilise fcntl à l'initialisation de son Runtime ; son fonctionnement Windows natif n'a pas été ajouté. Pour les dépendances Python autorisées, commande à exécuter par l'opérateur : `python -m pip install -r requirements-explainers.txt`, dans l'environnement Ubuntu/WSL qui sert l'application.

[INCONNU] Aucun redémarrage du service, appel LLM réel, collecte GitHub réelle ou vérification visuelle dans un navigateur n'a été exécuté pour cette intégration. Le fonctionnement de bout en bout dans l'environnement Ubuntu reste à vérifier. Une couverture réelle et les révisions Git correspondantes sont nécessaires pour 3.06 ; des exécutions GitHub avec durées exploitables sont nécessaires pour 4.09. Statut : prototype.

## SHA256 après intégration

| Fichier | SHA256 |
| --- | --- |
| model_workflow/server.py | aff95766229c3c31f6e88b49a9b8d856cf46e5ca26046e2a0a295b4e8b780ad4 |
| model_workflow/dashboard.html | 61027c81d5fcb4eded7b6741b649dbaa99970edac1f1ff18c8399a58d4d37c9c |
| analysis_services/dashboard.js | cf145544d109d16b8a8426fa2f640353d9aa9789f16a9aa2e88b4936b96f7900 |
| tests_explainers/test_application_registration.py | 6106926fdd1f33867532f1bebe528b66223ef33c7fc8a4dd1fa1939554bf4dc0 |

[FAIT] Le diff proposé et le rapport de préparation antérieurs sont conservés comme documents historiques ; ce rapport décrit l'intégration effectivement appliquée.
