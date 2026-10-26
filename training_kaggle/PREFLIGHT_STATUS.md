# Diagnostic Kaggle — 8 octobre 2026

La lecture authentifiée des notebooks de `chamsdl` a réussi. Le jeton est chargé depuis le fichier utilisateur dans l'environnement du processus uniquement ; il n'est pas inclus dans les notebooks.

Un diagnostic privé, sans GPU, a été soumis avec succès :
https://www.kaggle.com/code/chamsdl/idp-llama-access-preflight

Ce diagnostic vérifie la disponibilité du secret Kaggle `HF_TOKEN` et l'accès au fichier de configuration des poids Llama. Il ne télécharge pas les poids et n'entraîne aucun modèle. Son résultat est enregistré dans `preflight.json`.

Résultat distant récupéré dans `lab/results/kaggle-preflight-20261008/preflight.json` : `hf_secret_available=false`, `llama_access=missing_or_unauthorized_HF_TOKEN_secret`, aucune source de données attachée. L'accès aux poids n'a donc pas pu être testé. L'utilisateur doit créer ou autoriser ce secret dans Kaggle ; le jeton Kaggle ne remplace pas un jeton Hugging Face.

Le notebook d'entraînement est `IDP_QLORA_KAGGLE.ipynb`. Avant son lancement : autoriser le secret `HF_TOKEN`, obtenir l'accès Meta/Hugging Face, attacher les splits du corpus et renseigner `DATA_ROOT`. Le jeu fictif peut uniquement tester explicitement la mécanique avec `LAB_SMOKE=True` ; il ne valide aucune expertise.

Les quatre tests locaux des contrats de données et du masquage des tokens de prompt passent. La compatibilité GPU et l'entraînement restent à vérifier sur Kaggle. Aucun adaptateur entraîné n'est livré à ce stade.

## Nouvelle vérification et paquet d'essai

La version 2 du diagnostic a été exécutée puis récupérée dans `lab/results/kaggle-preflight-20261008-v2/`. Le secret reste absent ou non autorisé. La liste authentifiée des datasets du compte contient uniquement `chamsdl/mes-images-test`, sans corpus IDP identifié.

`submission-smoke/` contient un notebook privé prêt pour un essai technique explicite (six exemples fictifs). Le générateur `prepare_run.py` refuse de préparer un entraînement normal sans dataset et chemin de données, préserve les dossiers précédents et n'intègre aucun jeton. Six tests locaux passent au total.

Pour recréer le paquet depuis la racine :

```powershell
python -m training_kaggle.prepare_run --out training_kaggle/submission-smoke-next --lab-smoke
```

Le lancement distant reste conditionné au secret `HF_TOKEN`, à l'accès aux poids et au quota GPU. Le secret doit être autorisé pour chaque notebook concerné, y compris le notebook d'entraînement. Aucun lancement GPU n'a été soumis tant que ces prérequis sont absents.
