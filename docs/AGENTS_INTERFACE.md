# Modèles personnalisés par idée — 4 octobre 2026

**5 octobre :** utiliser le [guide des profils V1/V2 et de leurs contrôles](REVIEW_V2_GUIDE.md) pour la dernière interface locale. Les campagnes historiques restent accessibles.

La nouvelle interface sur **http://localhost:8005** utilise 31 profils Ollama nommés, un par idée. Chaque modèle produit sa propre proposition, comparée séparément au calcul spécialisé. Voir [le parcours de démonstration](PERSONALIZED_MODELS_WORKFLOW.md). Les poids Llama sont partagés sans fine-tuning ; les observations Docker réelles et les données fictives sont distinguées.

# Nouvelle interface authentifiée — 4 octobre 2026

Le service sur **http://localhost:8003** utilise les contrats et le stockage du laboratoire durci. Pour son lancement, l’accès par jeton et le parcours devant le professeur, lire [EXPLOITATION.md](hardened/EXPLOITATION.md). Les résultats vérifiables sont dans [le nouveau bilan](hardened/BILAN.md). Le guide ci-dessous décrit l’interface historique sur 8002 ; ses modèles ajustés sur fixtures ne constituent pas le registre d’inférence de la nouvelle version.

# Tester et présenter les 31 agents — interface historique

Pour préparer les schémas de présentation, copier le [prompt détaillé des 31 architectures](PROMPT_IMAGES_31_AGENTS.md) dans ChatGPT. Il décrit les calculs, les sorties possibles, le rôle de Llama et un plan de 39 images, en distinguant l’intégration locale et le workflow prévu.

Depuis un terminal **Ubuntu WSL**, lancer :

```bash
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
bash lab/start_ollama_local.sh
.venv-wsl/bin/python server.py --port 8002
```

Garder ce terminal ouvert, puis ouvrir **http://localhost:8002** dans le navigateur Windows. Le serveur écoute uniquement sur la boucle locale. Si le port est occupé, choisir `--port 8003` et ouvrir la même adresse avec 8003. Arrêter avec Ctrl+C. Il faut le Python Linux `.venv-wsl/bin/python`, exécuté depuis le dossier du projet.

Chaque sélection d’agent affiche une fiche en français : statut sélectionné/de secours, fonctionnalité, moment d’intervention, place dans le workflow, avantages attendus et limites. Le JSON fictif correspondant se charge immédiatement, y compris pour le premier agent à l’ouverture. Le bouton « Réinitialiser le JSON fictif » restaure l’exemple si vous l’avez modifié. Changer d’agent remplace le JSON édité. Le workflow présenté situe l’agent dans un CI/CD prévu ; le prototype exécute aujourd’hui les contrats JSON locaux, sans connecteur automatique au pipeline. Les avantages sont attendus et restent à mesurer.

## Présentation de 10 minutes

1. **Objectifs (1 min).** Montrer BO1 à BO4 et les 31 idées sélectionnées/de secours. Chaque agent possède un rôle et un outil propres ; les agents partagent un même modèle local.
2. **Campagne complète des outils (2 min).** Garder « Outil spécialisé · rapide », cliquer « Tous les agents (31) ». La barre et le tableau affichent chaque résultat. Cette campagne utilise des exemples fictifs et vérifie des calculs, pas Docker ou les performances métier.
3. **Diagnostic avec IA (3 min).** Choisir 2.03, charger l’exemple, sélectionner « Outil + Llama · appel réel », puis « Tester cet agent ». Montrer le chemin `/services/vote/redis/db`, les signatures observées et la référence de preuve. Llama appelle l’outil de cet agent puis explique son résultat. Montrer les traces dans le panneau de droite.
4. **Sécurité et données manquantes (2 min).** Tester 2.09 : une action en production est refusée par la politique. Tester 3.12 : sans preuves de rollback, l’état reste `unknown`. Supprimer `logs` dans 1.01 : la sortie devient `needs_data`.
5. **Traçabilité (2 min).** Exporter le JSON. Les entrées, calculs et traces sont également conservés dans `lab/results/interface-agents31/<identifiant>/`, avec un dossier distinct pour chaque lancement.

« Tous les agents » utilise le mode actuellement sélectionné : en mode Llama, il effectue 31 tests séquentiels avec appels réels, pouvant durer longtemps. Préparer cette campagne avant la séance. Le bouton individuel utilise le JSON édité ; le bouton complet recharge les 31 exemples fictifs. Un rafraîchissement du navigateur reprend le suivi si le serveur reste actif.

## Lire les résultats sans confondre les validations

| Indication | Signification |
|---|---|
| `computed` | L’outil spécialisé a produit un résultat |
| `needs_data` / `unknown` | Données insuffisantes, résultat favorable non présumé |
| Llama `not_requested` | Aucun appel IA, mode outils |
| Llama `validated` | Schéma, référence et concordance de décision vérifiés ; qualité de l’explication à revoir humainement |
| Llama `invalid` | Référence ou décision du modèle incorrecte, sortie conservée |
| Llama `blocked` | Modèle absent, serveur inaccessible, délai dépassé ou appel d’outil invalide |
| `_fixture: true` | Exemple inventé pour démontrer le logiciel |

Les idées 1.02, 2.06, 3.01 et 3.02 entraînent une petite baseline locale sur l’historique fourni, avec groupes disjoints et holdout ultérieur. Sur les exemples fictifs, leurs scores n’ont aucune valeur de performance en production. 1.03 utilise une estimation de survie ; les graphes, les politiques, l’audit et les différences de configuration utilisent des outils déterministes. Les contrôles IaC sont limités aux règles documentées dans la sortie. 3.03 évalue un rapport de scanner fourni ; l’exemple n’est pas un véritable scan. 2.07 simule une copie de configuration et ne prouve pas la restauration d’une application.

## Montrer aussi le vrai pipeline Docker

Dans un second terminal WSL, utiliser un **nouveau** lot pour conserver les anciens rapports :

```bash
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
export IDP_LAB_BATCH="prof-$(date -u +%Y%m%dT%H%M%SZ)"
.venv-wsl/bin/python -m lab.controller start
.venv-wsl/bin/python -m lab.controller verify
```

Ouvrir le vote sur http://localhost:18080 et les résultats sur http://localhost:18081. `verify` teste vote → Redis → worker → PostgreSQL → résultats. Cette validation reste distincte des exemples de l’interface. Une ancienne restauration `source_only` ne valide pas Docker. Les commandes du contrôleur peuvent temporairement arrêter/redémarrer des composants du laboratoire ; préparer ce parcours avant la présentation.

## Vérifications reproductibles

```bash
.venv-wsl/bin/python -m unittest delivery_agents.test_agents
.venv-wsl/bin/python -m delivery_agents.interface_check --port 8002
.venv-wsl/bin/python -m delivery_agents.interface_check --port 8002 --llm
```

Le dernier contrôle appelle réellement Llama pour 2.03. Le premier couvre les 31 décisions attendues et plusieurs cas négatifs ; le deuxième passe par l’API HTTP et ses tâches asynchrones. Les anciens rapports restent accessibles dans leurs dossiers d’origine.
