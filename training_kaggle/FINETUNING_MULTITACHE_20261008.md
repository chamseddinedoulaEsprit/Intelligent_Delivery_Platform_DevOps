# Fine-tuning multitâche Qwen — campagne du 8 octobre 2026

## Ce qui est entraîné

Base partagée : `Qwen/Qwen3-4B-Instruct-2507`, révision `cdbee75f17c01a7cc42f958dc650907174af0554`. Adaptateur QLoRA rank 8, alpha 16, projections q/k/v/o, NF4 double quantification, longueur maximale 1536, taux d'apprentissage 1e-4, deux époques. Ces valeurs sont un point de départ, pas un optimum démontré. Un seul GPU est visible pour éviter le crash multi-GPU de la première recette.

L'objectif est de lire un résultat spécialisé déjà calculé et de produire une explication structurée : `task`, `decision`, `evidence_ids`, `explanation`, `next_check`, `authorizes_execution=false`. Les scores de prévision restent calculés par les modèles spécialisés. Le LLM ne reçoit aucun actuateur.

## Données et limites

Le corpus `datasets/tool-distillation-v1/` contient 384 exemples train, 64 validation et 64 test. Les seize idées sélectionnées ont chacune 24/4/4 exemples. Les calculs sont réellement exécutés par `delivery_agents.operations.compute` sur des entrées synthétiques. Les cibles textuelles sont produites par des gabarits français décrivant la décision et les limites. Elles ne sont pas des annotations humaines.

Chaque ligne porte `synthetic=true`, `training_approved=false`, `annotation_provenance=specialist_tool_generated`, une référence d'outil et une famille de gabarit. L'entraînement exige explicitement `--tool-distillation`. Le mode de corpus réel continue de refuser ces lignes.

Les partitions partagent des gabarits : ce sont des variantes paramétrées, pas des incidents indépendants. Il existe donc un risque de mémorisation et de fuite de structure. Les comptes sur ce test ne démontrent aucune généralisation métier. Le corpus contient des résultats nominaux, des données manquantes et des variations défavorables ; il ne représente pas exhaustivement toutes les branches ni les erreurs de format des outils.

L'échantillon public GHALogs et sa file d'annotation restent exclus : la disponibilité temporelle, les droits et les diagnostics de référence ne sont pas encore vérifiés. Aucun log réel n'a été transformé en cause fictive pour augmenter artificiellement le corpus.

## Exécution

Notebook privé : https://www.kaggle.com/code/chamsdl/idp-qwen3-multitask-tool-review

La première soumission de 1,76 Mo a été refusée par l'API Kaggle (HTTP 400). La soumission suivante, avec le même corpus compacté dans le notebook, a été acceptée. La cause précise du refus initial n'est pas attestée. Aucune donnée n'a été supprimée de la campagne pour contourner une erreur d'évaluation.

Le notebook conserve `training.log`, `process_result.json`, le manifeste, les checkpoints, l'adaptateur, les réponses brutes et les métriques globales/par tâche. Une soumission acceptée n'est pas un entraînement réussi. Le statut final et les fichiers doivent être contrôlés avant toute conclusion.

## Validation et intégration

Onze tests locaux passent : contrats, séparation des familles, dates, masquage du prompt, admission du corpus, concordance entre cible et outil et validation du résultat. Une réponse en désaccord ou utilisant une référence inventée est conservée comme invalide, sans réparation silencieuse.

`tool_review.py` fournit la frontière de construction des messages et de validation pour un adaptateur candidat. Ce module ne charge pas l'adaptateur et n'est pas branché sur le serveur existant. Un résultat conforme reste `review_required`, avec revue sémantique en attente. Aucun score ni texte ne peut autoriser une exécution.

L'adaptateur de l'essai précédent a obtenu 2/2 JSON valides, mais 0/2 décisions et références exactes. Il reste archivé et n'est pas promu. Le nouvel adaptateur ne sera pas présenté comme expert, même si les contrôles synthétiques passent.

## Reproduction depuis la racine

```powershell
python -m training_kaggle.build_tool_corpus --out CHEMIN_NOUVEAU_CORPUS
python -m training_kaggle.build_multitask_notebook --data CHEMIN_NOUVEAU_CORPUS --out CHEMIN_NOUVELLE_SOUMISSION
python -m unittest training_kaggle.test_training_contracts training_kaggle.test_prepare_run training_kaggle.test_reviewed_corpus training_kaggle.test_tool_distillation training_kaggle.test_tool_review
```

Les deux chemins en majuscules sont des paramètres à remplacer. La soumission distante se fait ensuite avec `kaggle kernels push -p CHEMIN_NOUVELLE_SOUMISSION`, après authentification privée. Ne jamais placer de jeton dans le notebook ou le dépôt.

Prochaine qualification : évaluation par idée, exactitude des références, revue des explications, contrôle des abstentions et test indépendant sur incidents réels annotés. L'historique de restauration, les labels de défauts et les résultats de déploiement nécessaires aux modèles numériques doivent être recueillis et évalués séparément.
