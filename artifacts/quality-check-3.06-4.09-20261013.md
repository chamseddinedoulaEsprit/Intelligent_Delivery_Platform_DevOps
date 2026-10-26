# Contrôle qualité initial — profils 3.06 et 4.09

Date : 2026-10-13

## Résultat

| Profil | Répertoire attendu | Exemples train | val | test | Statut |
|---|---|---:|---:|---:|---|
| 3.06 | `data/3_06/` | 0 | 0 | 0 | corpus non construit |
| 4.09 | `data/4_09/` | 0 | 0 | 0 | corpus non construit |

## Vérifications exécutées

- `data/` contient seulement `demo_pipeline_runs.csv` et `SCHEMA.md`.
- Aucun répertoire `data/3_06/` ou `data/4_09/` n'existe.
- Les dossiers Defects4J présents sous `training_kaggle/datasets/` sont des
  reproductions, réservations ou jeux d'évaluation historiques ; ils ne sont
  pas admis comme corpus d'entraînement 3.06 par ce protocole.
- Aucun corpus public de graphes `needs` et de durées de jobs n'est présent
  pour 4.09.
- Aucun contrôle de doublons, de chevauchement de projets, de licences ou de
  SHA256 des futurs exemples ne peut être concluant avant construction.

## Décision

Le seuil minimal d'environ 200 exemples train n'est pas atteint (0 pour les
deux profils). Aucun notebook Kaggle, entraînement, génération de modèle ou
installation ne doit être lancé à partir de cet état.

## Données manquantes

- 3.06 : dépôts/bugs Defects4J à commits buggy et fixed épinglés, couverture
  réellement exécutée par `defects4j coverage`, licences et partitions par
  projet.
- 4.09 : dépôts publics avec workflows GitHub Actions versionnés, YAML,
  dépendances `needs`, identifiants de jobs et durées API
  `started_at`/`completed_at` complètes.

Ce rapport ne contient aucune donnée de substitution et aucun label produit
par un LLM.
