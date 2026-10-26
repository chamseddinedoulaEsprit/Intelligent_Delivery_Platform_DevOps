# Profil 2.03 — audit complet des dossiers

État au 10 octobre 2026. Cet audit porte uniquement sur fault localization Defects4J.

## Résultats des contrôles

Les 74 cas train et 18 cas validation sont présents dans leurs partitions séparées. La curation v2 garde les signatures de tous les blocs de trace sélectionnés. Les empreintes SHA256 sont cohérentes pour les 92 traces et les 124 extraits de code. Les 92 conversations passent le schéma, ne contiennent pas de clé de référence détectée dans l'entrée et respectent la limite de 2048 tokens (maximum 1977). Aucun motif d'email, de clé privée ou de secret courant n'est détecté par le filtre automatisé.

Ces contrôles ne décident pas si le fichier proposé est la vraie cause. Pour chacune des 71 propositions `candidate`, une preuve de trace et un extrait de code appuient une piste d'investigation ; aucune revue automatique ne valide la causalité. Les 21 propositions d'abstention doivent aussi être relues pour confirmer que le contexte retenu est réellement insuffisant.

Sur 92 propositions, 46 mentionnent un fichier également touché par le correctif de référence (39 train, 7 validation). Comme l'ordre du patch ne prouve pas la cause, ces cas comportent un risque de supervision faible ou de fuite de cible. L'audit expose ces références à part, sans les utiliser comme preuve ni comme entrée du modèle.

Le scan des métadonnées de dépôt trouve des licences principalement Apache 2.0 et LGPL/GPL pour Chart, avec plusieurs notices de tiers sur Mockito. Ces fichiers sont conservés avec leurs empreintes dans `datasets/localization-technical-audit-v8/case_audit.jsonl`. Ce repérage n'est pas un avis juridique sur l'autorisation de fine-tuning. La revue humaine de compatibilité doit rester explicite pour chaque projet.

## Dossier de revue

`datasets/localization-technical-audit-v9/review.html` fournit, pour les 92 cas, la réponse proposée, ses preuves citées, la justification technique et les limites, les contrôles automatiques, les indices de licence, le résultat de recherche de motifs privés et la référence de patch isolée. `summary.json` donne les agrégats et `case_audit.jsonl` les détails machine. Les versions d'audit V4 à V8 restent conservées.

Le scan des fichiers de licence retrouve 13 projets couverts par ces partitions : 12 ont une mention Apache, Chart expose une licence LGPL/GPL, et Mockito inclut aussi des notices BSD/MIT. La présence de textes de licence tiers ne dit pas si leur code peut être utilisé pour cet entraînement ; chaque projet nécessite une décision de compatibilité documentée. Les 46 réponses recoupant le patch doivent être examinées en priorité, car leurs cibles candidates peuvent refléter la supervision faible du patch.

Les treize anciennes réponses train non valides au nouveau contexte ont une proposition corrigée au niveau du schéma : Cli-7, Collections-1/4/7/8, Gson-4/5/7, JacksonCore-5, JacksonXml-3 et Math-4/6/7. Elles restent à revoir sémantiquement. Les 16 cas prioritaires figurent dans `LOCALIZATION_PRIORITY_REVIEW_2_03.md`.

Cli-7 a une proposition technique plus détaillée dans `datasets/localization-answer-review-v2/cli7_technical_note.json`; elle reste pending. Le fichier `review_decisions_cli7_prefilled_pending.json` conserve explicitement le statut pending.

## Statut d'admission et suite

Les 74 décisions train et 18 décisions validation sont encore pending ; aucune annotation humaine n'est admise. Les garde-fous refusent les dossiers en attente, les empreintes périmées, les citations inconnues, les partitions mélangées et les exemples trop longs. Quatorze tests passent. `train_localization_qlora --inspect-only` échoue comme prévu sur le corpus vide (« No admitted localization rows: train ») ; aucun essai Kaggle ni entraînement complet n'a été soumis.

La revue humaine doit accepter, corriger ou rejeter chaque réponse, confirmer séparément le support sémantique, le droit d'usage et la confidentialité. Lorsque le candidat ne peut pas être défendu à partir du prompt, l'annotateur doit utiliser `insufficient_evidence` ou réviser les preuves par un nouveau dossier et une nouvelle empreinte. Après les décisions, convertir le corpus, vérifier `--inspect-only`, lancer l'essai Kaggle de deux étapes, puis le run complet uniquement si gradients, mémoire et adaptateur sauvegardé sont corrects. Le test déjà observé ne sert pas au choix des paramètres.
