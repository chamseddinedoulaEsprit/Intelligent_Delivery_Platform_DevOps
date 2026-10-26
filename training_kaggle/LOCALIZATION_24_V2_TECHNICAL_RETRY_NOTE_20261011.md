# Note de correction technique - soumission Kaggle v2

Date: 2026-10-11. La premiere soumission Kaggle du notebook v2 est terminee en erreur durant le preflight Python, avant chargement des poids et avant toute generation. Le journal Kaggle contient `ModuleNotFoundError: No module named training_kaggle.evaluate_frozen_localization`, importe par `model_workflow.localization_guard`.

Correction limitee: ajouter au paquet du notebook le module existant `training_kaggle/evaluate_frozen_localization.py` sans le modifier. SHA256 source: `668df19f4005989b1fce389bb8fd4dbee11c3278e9c0332cb1788983bc072d17`.

Les entrees v2, leur manifeste, la consigne B, le modele, NF4, temperature, graine, max_new_tokens, la limite de prompt, le garde-fou et les messages ne sont pas modifies. La tentative 1 est preservee sous `results/localization-v2-one-shot-attempt1/`; elle n'a produit aucune generation. Cette relance technique suit l'exception fixee par l'addendum n?4. Si une generation commence, aucune autre relance n'aura lieu sauf correction d'un probleme technique explicitement couvert par le protocole.
