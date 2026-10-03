Interface de présentation des **31 agents** : [guide pour le professeur](docs/AGENTS_INTERFACE.md). Sous Ubuntu WSL, lancer `.venv-wsl/bin/python server.py --port 8002`, puis ouvrir http://localhost:8002. Tester individuellement ou lancer la campagne complète, suivre les résultats et exporter le rapport. Le mode outils utilise des exemples fictifs ; le mode Llama effectue des appels réels au modèle local installé. Les estimations sur exemples fictifs ne prouvent pas une performance métier.

Évaluation des 31 idées : [audit complet, fiches, architecture et protocole de validation](docs/ideas31/README.md). Le nouveau paquet `delivery_agents` couvre 31 contrats spécialisés. Les descriptions ci-dessous du catalogue à 27 idées concernent l’API historique `model_lab`, conservée pour les régressions ; l’interface utilise maintenant `/api/agents`.

Nouvelle evaluation des diagnostics Ollama avec preuves identifiees : [protocole](lab/EVIDENCE.md), [rapport separe](lab/results/evidence-20261002/sealed/REPORT.md).

# Delivery Lab v2.2 — laboratoire local Voting App

L’intégration locale des modèles Ollama et la comparaison des trois politiques sont documentées dans [lab/OLLAMA.md](lab/OLLAMA.md). Les diagnostics LLM, erreurs et traces sont enregistrés dans une campagne distincte.

Le laboratoire Voting App et les corrections du troisième audit sont décrits dans [lab/README.md](lab/README.md). Rapports séparés : [historique Windows](lab/results/REPORT.md) et [reprise sous Ubuntu WSL](lab/results/wsl-20261002/REPORT.md). Les contrats de diff utilisent JSON Pointer ; la checklist exige contexte cible et dates de preuve.

Le catalogue conserve les 15 idées sélectionnées et les 12 idées de secours. **Le kit ne prétend plus que 27 modèles entraînés sur une même table réalisent les 27 objectifs.**

## Lancer localement

Python 3.10+. Sous Windows PowerShell, dans ce dossier :

```powershell
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe server.py
```

Sous Linux / WSL :

```bash
python3 -m venv .venv-wsl
source .venv-wsl/bin/activate
python -m pip install -r requirements.txt
python server.py
```

Ouvrir http://127.0.0.1:8000. Choisir un agent, charger un exemple **fictif** ou coller ses sources JSON, puis exécuter. Les quatre baselines supervisées du nouveau paquet sont ajustées localement sur l’historique fourni pendant le calcul, avec holdout chronologique ; aucun modèle de production n’est publié. Aucune clé API n’est requise. Le mode Llama demande aussi les dépendances de `lab/requirements.ollama.lock.txt` et le serveur Ollama local. L’installation initiale des dépendances nécessite Internet ; l’exécution ensuite est locale.

## Périmètre précis

- 15 capacités ont un prototype local fondé sur leurs sources spécifiques : documents, tests, preuves, snapshots, rapports de scanners, couverture, graphe ou séries numériques. Certaines restent partielles; voir `CONTRACTS.md`.
- 5 objectifs ont un entraîneur de baseline spécifique : 1.01, 1.02, 3.01, 3.02 et 2.06. Ils exigent des labels et timestamps fournis par l’équipe. Aucun modèle réel préentraîné n’est livré en l’absence de vos données.
- 7 objectifs signalent `not_implemented`, plutôt qu’une prédiction fictive : 1.03, 1.09, 2.01, 2.03, 2.07, 4.01 et 4.05. Leur réalisation nécessite les contrats spécialisés décrits dans `CONTRACTS.md`.

## Entraîner un modèle sur vos données

Les fichiers `templates/*.csv` contiennent seulement les en-têtes attendus. Une table par objectif; chaque ligne correspond à l’unité propre à cet objectif. `entity_id` identifie l’exemple et `group_id` regroupe relances/versions/checkpoints apparentés.

```bash
python train.py --idea 1.01 --csv YOUR_LABELLED_FAILURES.csv --dataset-as-of 2026-09-01T00:00:00Z
```

Les instants sont ISO-8601 avec fuseau : `decision_at`, `features_available_at`, `label_available_at`. Le formateur rejette les features futures, les champs requis manquants et les unités dupliquées. Il effectue une séparation chronologique train/validation/test, exclut les groupes apparentés dans les blocs antérieurs et n’utilise que des labels connus au moment de construire le train/validation. Les proportions 70/15/15 sont un défaut logiciel à adapter aux périodes métier; elles ne garantissent ni taille suffisante ni représentativité. Il faut encore effectuer des validations à origine glissante et une revue du protocole avant un pilote.

Les versions sont conservées dans `models/real/<version>/`. Les sorties fournissent la provenance, la version et la signification du score. Les scores de classification ne sont pas calibrés et n’autorisent pas d’action.

## Démonstration numérique séparée

Pour conserver un test du parcours numérique historique, **sans l’utiliser comme preuve de validité métier** :

```bash
python train.py --demo
```

Le générateur et ses modèles sont isolés dans `models/demo/<version>/`. Chaque entraînement crée une nouvelle version, sans effacer ni remplacer les versions propres. Il faut explicitement choisir le mode démo dans l’interface. Les proxies de contrôles à règles ne sont plus exécutés dans ce mode. L’API ne propose aucun endpoint d’entraînement.

## Vérifications et limites

Les tests couvrent les bugs de graphe relevés dans l’audit, la séparation demo/propre, les champs inconnus et la chronologie. Ils ne mesurent aucun MTTR, risque opérationnel ni bénéfice utilisateur. Les sources fictives servent à vérifier les algorithmes locaux, pas à valider leurs résultats sur votre environnement. Aucun connecteur CI, scanner externe, sandbox de remédiation ou modèle causal n’est installé par ce kit.

Voir `CONTRACTS.md` pour les limites de chacune des 27 idées et `test_regressions.py` pour les vérifications exécutables.

## Corrections de la seconde évaluation (v2.1)

- 3.12 : seuls les booléens JSON `true` et `false` sont reconnus. Une chaîne ou un nombre laisse le contrôle inconnu. Une preuve et une expiration valide restent nécessaires.
- 1.08 : une résolution n’est renvoyée que si `resolution_available_at` est renseigné et antérieur ou égal à la décision. Sans cette date, le texte de résolution reste masqué.
- 3.04 : `reference_version` est obligatoire.
- 4.04 : sélection des exécutions terminées dans `[period_start, period_end)`, avec compte des exclusions. Les états admis sont `success`, `failed` et `cancelled`; les annulations ne comptent pas comme échecs.
- Les timestamps utilisés par ces contrôles doivent porter un fuseau explicite. Le dossier 2.02 impose `observed_at <= available_at <= decision_at` pour ses faits retenus.
- `--dataset-as-of` est obligatoire pour l’entraînement propre : aucun résultat dont le label est encore futur à cette date ne participe au split. Le manifeste conserve la date limite, la disponibilité du modèle, les empreintes du CSV et du formateur et les versions des dépendances.
- L’inférence refuse les décisions antérieures à `eligible_from`. Un modèle entraîné aujourd’hui ne peut pas servir de modèle déjà disponible hier. Les anciens modèles sans cette information doivent être réentraînés. Le kit ne fournit pas encore un moteur de replay à origine glissante.

11 tests logiciels passent. Les agrégats historiques déclarés par l’utilisateur ne sont pas vérifiés à partir des événements bruts. Restent à réaliser : protocole métier daté, revue des labels et horizons, calibration, replay hors ligne, collecte CI en lecture seule et implémentation des sept objectifs manquants.
