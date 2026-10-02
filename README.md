# Modèles locaux Intelligent Delivery Platform

Ce kit contient **27 modèles ou moteurs spécialisés**, un par idée sélectionnée ou de secours. Les modèles supervisés sont de vrais estimateurs scikit-learn; quelques objectifs sont des contrôles déterministes ou des opérations sur graphes lorsqu’un modèle appris serait inadapté.

## Démarrage sur le PC

Prérequis : Python 3.10 ou plus récent. Le kit fonctionne localement; aucune clé API, connexion Internet pendant l’exécution, ni compte cloud ne sont nécessaires.

### Windows PowerShell

```powershell
cd local_delivery_models
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe train.py
.venv\Scripts\python.exe server.py
```

### Linux / WSL / macOS

```bash
cd local_delivery_models
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python train.py
python server.py
```

Ouvre ensuite <http://127.0.0.1:8000>. Le modèle choisi ou les 27 modèles peuvent être testés sur les entrées modifiables. Le bouton de comparaison envoie exactement le même scénario à chaque objectif. Les modèles entraînés sont enregistrés localement sous `models/*.joblib`.

On peut aussi démarrer directement avec `python server.py`; si les fichiers de modèles sont absents, le serveur lance automatiquement l’entraînement de démonstration.

## Ce que les modèles font réellement

- Classification, régression, détection d’anomalies, clustering et recherche des cas voisins reposent sur des estimateurs scikit-learn exécutés sur le PC.
- Les idées 3.03 (advisory CVE), 3.04 (dérive), 3.05 (contrôles IaC) et 3.12 (préparation rollback) utilisent des règles vérifiables, car ces décisions ont des conditions explicites.
- 4.09 et 4.10 utilisent le graphe JSON fourni dans l’interface pour calculer un chemin le plus long et les nœuds aval atteignables.
- Aucun agent n’exécute de déploiement, ne modifie un dépôt ou n’appelle un service externe.

## Données et limites du premier test

Le jeu fourni est synthétique. Il sert à vérifier l’installation, la prédiction, les interfaces et le cycle de travail; les scores n’indiquent pas la qualité sur vos pipelines. Après `python train.py`, les fichiers locaux sont de vraies instances de modèles entraînées sur ces exemples générés, mais elles doivent être réentraînées sur des incidents et résultats labellisés de votre projet avant toute conclusion métier.

Le script `generate_demo_csv.py` recrée `data/demo_pipeline_runs.csv`. Pour entraîner à partir de données réelles, construis un CSV qui contient toutes les colonnes de caractéristiques décrites dans `data/SCHEMA.md`, puis lance :

```bash
python train.py --csv data/my_pipeline_runs.csv
```

Un agent supervisé ne sera entraîné que si sa colonne cible vérifiée est présente et compte au moins 40 lignes étiquetées. Les modèles sans étiquette sont signalés `needs_labels`; aucun modèle synthétique ne sera conservé en remplacement après cet entraînement réel. Les objectifs non supervisés utilisent les caractéristiques et les règles/graphes continuent à fonctionner sans cibles.

## Fichiers utiles

- `model_lab.py` : registre, entraînement et prédiction des 27 objectifs.
- `train.py` : entraînement synthétique ou depuis un CSV labellisé.
- `server.py`, `index.html` : interface web servie uniquement sur `127.0.0.1`.
- `data/SCHEMA.md` : caractéristiques et colonnes cibles attendues.
