# Qwen3 — 8 octobre 2026

Modèle retenu pour l'essai : `Qwen/Qwen3-4B-Instruct-2507`, public sous Apache 2.0. Choix fondé sur l'accès sans approbation et la taille adaptée à un premier entraînement Kaggle et à une future démonstration quantifiée. Aucune supériorité sur les cas IDP n'est encore mesurée.

Le script d'entraînement utilise désormais ce modèle par défaut. Les outils spécialisés du projet restent inchangés. Le notebook Kaggle ne requiert plus de secret Hugging Face pour ce modèle public.

Essai privé soumis avec succès : https://www.kaggle.com/code/chamsdl/idp-qwen3-qlora-machinery-test

Périmètre : six exemples fictifs, deux par split, une époque QLoRA. Cet essai vérifie la mécanique ; il ne constitue ni un corpus métier ni une validation experte. La soumission ne prouve pas que l'entraînement a réussi : vérifier l'état Kaggle et récupérer les métriques ainsi que l'adaptateur avant de conclure.

Six tests locaux des contrats et de la préparation passent. Les sorties d'entraînement restent à récupérer. Aucun modèle entraîné n'est encore intégré à l'application locale.
