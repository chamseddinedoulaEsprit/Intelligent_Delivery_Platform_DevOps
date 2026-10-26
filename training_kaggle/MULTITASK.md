# Fine-tuning multitâche IDP — Qwen3

## Architecture retenue

Une base partagée `Qwen/Qwen3-4B-Instruct-2507` avec un adaptateur multitâche candidat. Les identifiants d'idée et de tâche sont des entrées explicites. Le LLM explique ou propose un diagnostic ; les outils spécialisés calculent les scores, règles et chemins. Une validation des sorties et une revue humaine suivent. Aucun actuateur n'est autorisé.

| ID | Supervision LLM envisagée | Calcul conservé hors LLM |
|---|---|---|
| 1.01 | Catégorie justifiée, ambiguïté et abstention | Références aux logs et contrôle des catégories |
| 1.02 | Explication du score fourni et de sa portée | Baseline supervisée et évaluation temporelle |
| 1.03 | Explication de la médiane restante et de la censure | Survie Kaplan–Meier, médiane éventuellement inconnue |
| 1.04 | Explication des tentatives comparables et reproduction | Regroupements et résultats mixtes |
| 2.01 | Explication des facteurs de risque et inconnues | Politique de risque, complétude distincte du succès |
| 2.02 | Faits, hypothèses et cause non confirmée | Chronologie et dossier de preuves |
| 2.03 | Localisation candidate avec preuves et contradictions | Classement spécialisé et références |
| 2.08 | Raisons du classement et des refus | Admissibilité par politique avant classement |
| 3.01 | Interprétation du score pré-déploiement | Modèle supervisé, cible incident après déploiement |
| 3.02 | Interprétation d'un score de module | Modèle de défauts et caractéristiques versionnées |
| 3.03 | Explication des findings réellement fournis | Scanner et politique de blocage |
| 3.04 | Explication de différences exactes | Diff structurel et référence approuvée |
| 4.01 | Explication des quantiles et hypothèses | Distribution de durées restantes sur DAG |
| 4.02 | Explication des dépendances et caches | Propagation sur arêtes fortes |
| 4.03 | Interprétation du signal et prochain contrôle | Baseline robuste et seuil métier |
| 4.04 | Résumé des cohortes et dénominateurs | Agrégations descriptives |

## Résultats effectivement récupérés

L'essai QLoRA est terminé et les artefacts sont dans `lab/results/qwen3-smoke-20261008-success02/`. Son test fictif contient deux exemples : JSON valide 2/2, décision exacte 0/2, références exactes 0/2. Ce sont des comptes techniques, pas des performances métier. Cet adaptateur n'est pas promu et ne remplace pas le modèle de l'application.

## Corpus public inspecté

Échantillon officiel GHALogs épinglé à `f1cc6685cb58585eb0c619ea01b06c25bb10e131`. Données brutes dans `datasets/raw/ghalogs/`. Source : https://github.com/D2KLab/gha-dataset.

Inspection : 194 fichiers, 20 ignorés par limites de type/taille, 14 extraits candidats, un seul run (`pytables/pytables`), conclusion `success`. Un message d'erreur ne constitue pas une annotation de panne. Les extraits ne sont pas approuvés pour entraînement et n'ont pas été téléversés sur Kaggle. La licence des données, les instants de disponibilité, le masquage et les annotations doivent être vérifiés. Aucune cause n'est inventée.

La file d'annotation et les empreintes sont enregistrées dans `lab/results/ghalogs-inspection-20261008/`. Une empreinte identifie un contenu ; elle ne valide pas sa vérité.

## Préparation reproductible du corpus admis

`build_reviewed_corpus.py` accepte uniquement des enregistrements annotés avec :

- `idea_id`, `task`, identités de sample/famille/dépôt et référence d'artefact ;
- `messages` system/user/assistant, réponse JSON avec `task`, `decision`, `authorizes_execution=false` ;
- `decision_at`, `available_at`, `label_available_at` avec fuseau ;
- `synthetic=false`, `training_approved=true`, `annotation_provenance=human_reviewed` ;
- `review_status=approved`, `reviewer`, `data_license_review=approved`, `privacy_review=approved` ;
- `split` explicite : train, validation ou test, figé avant entraînement.

La préparation refuse les annotations en attente, les champs requis absents, les observations futures, les familles communes entre splits et les fuites temporelles de labels. Les métadonnées d'approbation doivent être étayées par une vraie revue ; changer un booléen ne rend pas une donnée vérifiée.

Commandes depuis la racine :

```powershell
python -m unittest training_kaggle.test_training_contracts training_kaggle.test_prepare_run training_kaggle.test_reviewed_corpus
python -m training_kaggle.build_reviewed_corpus --source CHEMIN_DES_ANNOTATIONS_REELLES.jsonl --out CHEMIN_NOUVEAU_CORPUS
```

Les chemins en majuscules sont à remplacer par les fichiers réels, pas des fichiers déjà créés. Puis attacher les trois splits à un dataset Kaggle privé et préparer le notebook normal avec `prepare_run --dataset owner/slug --data-root /kaggle/input/... --out ...`. Ne pas utiliser `--lab-smoke` pour ce corpus.

## Blocages précis du fine-tuning métier

Pas encore de corpus indépendant suffisamment varié et annoté pour les 16 idées. L'échantillon public inspecté n'apporte qu'une famille et ne permet pas trois partitions indépendantes. Pas de diagnostics humains validés ni de conditions d'utilisation des logs confirmées. Les historiques de prédiction doivent être collectés et évalués séparément. Le pipeline de préparation est implémenté et huit tests locaux passent ; le fine-tuning multitâche métier n'est pas encore exécuté.

La prochaine campagne doit conserver toutes les réponses, compter les résultats par tâche, contrôler les références réellement consultées et faire revoir les explications et abstentions. Un résultat agrégé peut masquer une tâche absente. Aucun seuil métier ni score de confiance calibré n'est inventé.
