# Vérifications de l’interface — 3 octobre 2026

Nouvelle interface locale à 31 agents, avec exemples éditables, tests individuels, campagne séquentielle, progression, sélection des résultats et export JSON. Les anciennes campagnes restent conservées.

| Vérification réellement exécutée | Résultat | Portée |
|---|---|---|
| Tests `delivery_agents.test_agents` | 11 tests passent, dont les 31 décisions attendues en sous-tests | Exemples fictifs, chronologie, groupes, graphes, audit, contrôles négatifs |
| Régression historique | 53 tests passent | Logiciel ; aucun nouveau test Docker |
| Campagne HTTP `b1f3cbf2bfc744178e88d0e095008fbe` | 31 résultats attendus, aucune exception | Mode outils, exemples fictifs, aucun appel Llama |
| Diagnostic HTTP `3a2888451103480b9aa1ac6198ef8110` | Agent 2.03, Llama réellement appelé, décision et référence validées, 84,74 s | Un seul agent IA testé dans cette vérification, revue humaine du texte encore nécessaire |
| Événements du JavaScript contre l’API locale | 31 choix, exemple, test individuel, campagne, progression, sélection et export activé vérifiés | Harness DOM minimal ; ne simule pas le modèle |
| Rendu Edge headless | Capture inspectée, catalogue chargé et mise en page visible | `lab/results/interface-agents31/interface.png` |
| Vérification de la campagne historique scellée | 16 cas, artefacts inchangés | Conservation et intégrité, pas une nouvelle mesure de diagnostic |

Les rapports HTTP sont sous `lab/results/interface-agents31/<identifiant>/report.json`. Les entrées et sorties sont conservées par idée. Les 31 appels réels au modèle sont disponibles via le bouton de campagne en mode Llama, mais **n’ont pas tous été exécutés dans cette vérification**. Aucun résultat fictif ou contrôle de fichiers n’est compté comme une validation Docker ou un bénéfice métier. Le protocole de démonstration du pipeline réel est fourni séparément dans [le guide](AGENTS_INTERFACE.md).
