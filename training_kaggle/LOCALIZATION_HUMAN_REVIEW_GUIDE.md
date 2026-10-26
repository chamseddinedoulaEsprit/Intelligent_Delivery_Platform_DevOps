# Revue humaine et préparation de l’essai Kaggle — profil 2.03

Les pages de revue sont locales au PC et n’envoient pas les dossiers vers un service.

1. Ouvre **datasets/localization-answer-review-v2/review_app.html** dans le navigateur pour les 74 dossiers train. Inscris ton nom dans le champ relecteur.
2. Ouvre chaque cas, lis les preuves citées et l’entrée du modèle. La référence patch est repliée et ne prouve pas la cause. Corrige le JSON de la réponse ou choisis **insufficient_evidence** si les preuves ne suffisent pas. Enregistre un statut **approved**, **needs_revision** ou **rejected**.
3. Pour approuver, l’outil demande une justification, le support (**SUPPORTED**, **PARTIALLY_SUPPORTED** ou **INSUFFICIENT_EVIDENCE**), et les revues de licence et de confidentialité. **approved** signifie que toi, relecteur, as pris ces décisions ; le programme ne l’écrit pas à ta place.
4. Télécharge régulièrement le JSON des décisions. En cas de fermeture ou de changement de navigateur, réimporte le dernier export ; l’application vérifie l’empreinte globale et chaque dossier. Télécharge l’état final sous **train-review-decisions.json**.
5. Répète dans **datasets/localization-validation-answer-review-v3/review_app.html** pour les 18 cas validation, et télécharge **validation-review-decisions.json**. Garde les deux exports dans un dossier de travail local.
6. Si tu changes une réponse après approbation, enregistre à nouveau le dossier et refais sa revue. Ne marque pas **approved** pour une simple correction de JSON si tu n’as pas vérifié le contenu.

Après cette revue, place les deux JSON dans le dépôt, par exemple sous **training_kaggle/review-decisions/**, puis lance les commandes :

    python -m training_kaggle.convert_localization_reviews --train-packets training_kaggle/datasets/localization-answer-review-v2/review_packets.jsonl --train-decisions training_kaggle/review-decisions/train-review-decisions.json --validation-packets training_kaggle/datasets/localization-validation-answer-review-v3/review_packets.jsonl --validation-decisions training_kaggle/review-decisions/validation-review-decisions.json --out training_kaggle/datasets/localization-reviewed-human-v1

Puis vérifie le corpus admis :

    python -m training_kaggle.train_localization_qlora --data training_kaggle/datasets/localization-reviewed-human-v1 --out training_kaggle/experiments/localization-smoke --inspect-only

Si le convertisseur ou l’inspection refuse une ligne, corrige la revue correspondante. L’essai Kaggle de deux étapes vient seulement après une inspection réussie ; le run complet suit uniquement si l’essai vérifie gradients, mémoire et sauvegarde de l’adaptateur.
