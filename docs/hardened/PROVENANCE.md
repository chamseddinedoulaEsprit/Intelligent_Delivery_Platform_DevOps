# Provenance du passage de 27 à 31 idées

La comparaison historique est documentée dans [l'audit du catalogue](../ideas31/README.md). Il recensait 27 idées et quatre absences. Le catalogue actuel `delivery_agents/catalog.py` expose 31 contrats : 16 sélectionnés et 15 de secours.

Les quatre ajouts proviennent de la colonne BO2 de l'image fournie par l'utilisateur « Image ChatGPT 30 sept. 2026, 19_57_36.png ». Cette image constitue la sélection métier, pas une preuve d'implémentation ou d'évaluation.

| Ajout | Sélection métier | Implémentation actuelle |
|---|---|---|
| 2.04 Human Approval Threshold | Secours | Politique d'approbation liée à l'action, reviewer déclaré et validité temporelle ; identité non authentifiée |
| 2.08 AI Remediation Ranking | Sélectionnée | Filtre de politique puis classement heuristique des candidates admissibles ; coûts et preuves à revoir |
| 2.09 Policy-Based Automation Guardrails | Secours | Liste autorisée et refus par défaut ; aucun actuateur |
| 2.14 Action Audit Trail | Secours | Journal local avec masquage, doublons, verrou et chaîne de hachage ; aucun ancrage externe |

Les fichiers `delivery_agents/catalog.py`, `operations.py`, `presentation.py` et leurs tests existaient au début de cette itération. Le durcissement est ajouté dans `platform_lab/` sans remplacer le catalogue historique ou les campagnes gelées. Le statut par idée, les limites et les traces sont dans [la matrice](MATRICE_31.md).

Aucun `AGENTS.md` n'a été trouvé dans le dépôt ou les répertoires parents inspectés. Les directives applicables à cette réalisation sont celles de la demande utilisateur et de l'environnement courant.
