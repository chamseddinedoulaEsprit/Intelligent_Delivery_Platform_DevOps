# Profil 2.03 — revue des réponses avant fine-tuning

État au 10 octobre 2026. Les anciens résultats Kaggle et les sorties Defects4J historiques restent inchangés.

## Livrables

- Train : `datasets/localization-answer-review-v1/review.html` présente les 74 entrées sélectionnées, les preuves disponibles, les anciennes réponses séparées et les nouvelles réponses proposées. Le lot contient 59 propositions `candidate` et 15 `insufficient_evidence`. Les 13 anciennes réponses incompatibles avec le nouveau contexte ont chacune une proposition conforme au schéma ; conformité ne signifie ni support sémantique ni vérité causale.
- Validation : `datasets/localization-validation-answer-review-v2/review.html` présente 18 cas distincts de Chart, JxPath et Mockito, avec 12 propositions `candidate` et 6 abstentions. Aucun cas train n'a été réaffecté à cette partition.
- Les 12 timeouts des 86 cas train et les 6 cas indisponibles sur les 24 cas validation prévus restent hors de ces pages. Leur exclusion n'est pas une validation de leur difficulté ou de leur étiquette.
- `convert_localization_reviews.py` exige une décision explicite et actuelle pour chaque dossier, la réponse relue, sa justification, une revue des licences et de la confidentialité, puis produit `localization-reviewed-v1`. Les fichiers `review_decisions_template.json` restent intégralement `pending`. Une décision portant sur une ancienne empreinte est refusée.
- `datasets/localization-reviewed-v1/manifest.json` constate **0 train et 0 validation admis**. Le trainer refuse effectivement ce corpus vide. Aucun essai GPU ni fine-tuning complet n'a été lancé.

## Contrôles

Le tokenizer Qwen sauvegardé localement confirme les longueurs de **74/74** propositions train (maximum 1977 tokens) et **18/18** validation (maximum 1876), réponse comprise, sous la limite de 2048. Le calcul avait besoin d'une correction de compatibilité Transformers : `apply_chat_template` peut rendre un `BatchEncoding` au lieu d'une liste. `train_qlora.encode` accepte désormais les deux formes et refuse toute troncature silencieuse.

Les 13 tests du contrat et du convertisseur passent. Ils couvrent notamment les brouillons, les décisions périmées, les citations inconnues, les projets hors partition et un exemple trop long. Ces tests vérifient les garde-fous techniques, pas la justesse des annotations.

## Différences de traces

`datasets/localization-curated-review-v1/message_difference_review.json` conserve les neuf écarts officiels/locaux. Six sont compatibles avec des différences de formulation JVM, sans preuve d'équivalence causale : Codec-1, Codec-8, Csv-6, Gson-3, Lang-6, Math-3. JacksonCore-1, Lang-8 et Math-2 requièrent un examen approfondi ; `datasets/localization-targeted-reproduction-v1` conserve une nouvelle reproduction isolée et bornée pour ces trois cas. Comparer les traces et leurs environnements avant toute décision de support sémantique.

Les trois reproductions ciblées sont terminées (`run-status.json` : exit_code 0, complete true) et comparées dans `targeted_message_review.json`, avec empreintes des nouvelles traces. JacksonCore-1 échoue de nouveau avec le message local `Character N...`, alors que la trace officielle dit `null`. Lang-8 échoue de nouveau sur l'écart de fuseau `ICT`/`PST`, mais l'heure est encore différente (6:01PM au lieu de 2:43PM officiel et 10:42AM lors du précédent run local). Math-2 échoue de nouveau avec `sample=-49`, tandis que la trace officielle dit `sample=-50`. Les tests restent défaillants ; ces observations ne rendent pas leurs messages ni leurs causes équivalents. Ces trois dossiers restent à examiner avant admission.

## Revue humaine concrète

Commencer par `LOCALIZATION_PRIORITY_REVIEW_2_03.md` : 16 dossiers prioritaires regroupent les 13 réponses corrigées au niveau du schéma et les trois traces ciblées. Le document est régénérable par `python -m training_kaggle.prepare_localization_priority_review` et ne modifie aucune décision.

Pour chaque entrée des deux pages de revue, comparer la proposition aux preuves citées et à l'entrée réellement sélectionnée. Corriger ou rejeter le texte causal non démontré. Renseigner dans une **copie** du fichier `review_decisions_template.json` : `response`, `status`, `support_label` (`SUPPORTED`, `PARTIALLY_SUPPORTED` ou `INSUFFICIENT_EVIDENCE`), `justification`, `license_review`, `privacy_review`, `reviewer` et `reviewed_at` avec fuseau horaire. Ne pas approuver automatiquement les 13 réparations de schéma ni les cas de trace ambiguë. Les noms de relecteur et les approbations doivent refléter une revue réellement effectuée.

Une fois les décisions train **et** validation disponibles, lancer le convertisseur avec les deux fichiers de dossiers et les deux décisions, puis `train_localization_qlora --inspect-only`. Faire ensuite un essai Kaggle de deux étapes, contrôler gradients, mémoire et adaptateur sauvegardé, et seulement alors lancer la campagne complète. Comparer au Qwen de base sur une validation figée et garder le test déjà observé hors sélection des paramètres. Aucun statut « expert » ne découle de ces préparatifs.
