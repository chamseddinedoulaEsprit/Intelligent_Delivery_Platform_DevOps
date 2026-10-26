# Architecture hybride ? ?tape 1 ? 13 octobre 2026

[FAIT] Statut : prototype. ?tape 1 r?alis?e uniquement. Nouveaux fichiers dans analysis_framework/ : __init__.py, analyzer.py, client.py, numbers.py, pipeline.py, README.md ; tests dans tests_analysis_framework/test_framework.py. Aucun analyseur de production enregistr?, aucun endpoint/front modifi?, aucune installation, aucun appel r?seau r?el, aucun fine-tuning. Test 1.01 ferm?.

[FAIT] R?utilisation du parsing, clients abstrait et fictif, exceptions, sch?ma, r?f?rences, parcours JSON, contr?le num?rique sans unit? et journaux SHA256 de explainer_core. Adaptateur r?seau vers lab.llm.OllamaClient, sans copie du transport. Nouveau pipeline n?cessaire pour la consigne propre ? chaque analyseur, les unit?s et les compteurs s?par?s ; le pipeline historique reste intact. delivery_agents/operations.py non touch?.

[FAIT] Interface Analyzer et registre sans ?crasement ; contrat stable ; deux r?ponses invalides maximum ; transport s?par? avec un retry par d?faut ; arr?t par limite rejet? ; gabarit soumis aux m?mes contr?les ; erreur de gabarit/journal renvoy?e en status=error sans exception propag?e. Donn?es absentes : needs_data. Aucun mod?le s?lectionn? implicitement.

[FAIT] 22 tests du nouveau socle passent (0,504 s), ainsi que 18 tests du socle historique (0,494 s). Fixtures artificielles de tests unitaires uniquement. R?seau bloqu? dans les tests du nouveau socle. V?rifications : r?ponse valide, JSON cass?, sch?ma invalide, preuve invent?e, nombre invent?, transport, repli, unit?s, arrondis, absence de donn?es, validateur de domaine, autorisation d?ex?cution interdite, troncature, mod?le et SHA256 dans les journaux.

[FAIT] Commandes ex?cut?es :

```powershell
python -m unittest discover -s tests_analysis_framework -v
python -m unittest discover -s tests_explainers -p test_core.py -v
```

[FAIT] Le contr?le git status a ?chou? : ownership du d?p?t diff?rent de l?utilisateur sandbox (dubious ownership). Aucune configuration globale Git modifi?e. Les deux commandes unittest ont r?ussi ind?pendamment de cet ?chec. L??dition de cette ?tape a ajout? uniquement les fichiers ci-dessus et ce dossier de livraison.

[FAIT] Tol?rances document?es dans analysis_framework/README.md : secondes ?0,005 ; minutes ?0,005 (?0,3 seconde apr?s conversion) ; pourcentages ?demi-unit? du dernier chiffre affich?. Dates ISO, identifiants, num?ros d??tapes explicites, lignes, code et citations exclus des quantit?s et confi?s aux futurs validateurs de domaine.

[INTERPR?TATION] Des contr?les m?caniques ne prouvent ni causalit? ni pertinence de l?explication. Les quatre analyseurs, leurs validateurs sp?cifiques et les tests r?els API/front restent ? r?aliser apr?s validation des ?tapes suivantes. Aucune fiabilit? produit ou qualit? LLM mesur?e ici.

[INCONNU] Disponibilit? et performance d?Ollama : pas de sondage r?seau ? cette ?tape. Comptes de repli r?els : non mesur?s ; les tests unitaires ne servent pas d?estimation produit.

[FAIT] D?pendances existantes : requirements-explainers.txt inchang?. Commande ? ex?cuter uniquement si n?cessaire : python -m pip install -r requirements-explainers.txt. Rien install? par l?agent.

[FAIT] Arr?t apr?s ?tape 1. ?tape suivante propos?e : analyseur 4.09, sans modification du serveur ni de operations.py.
