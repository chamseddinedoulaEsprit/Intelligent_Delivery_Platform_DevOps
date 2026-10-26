# Profil 2.03 — correction de la preuve de trace et première revue technique

État au 10 octobre 2026. Les artefacts `localization-answer-review-v1`, `localization-validation-answer-review-v2`, les résultats Kaggle et les reproductions Defects4J historiques restent conservés.

## Défaut découvert dans la sélection précédente

La sélection v1 omettait le titre `junit.framework.ComparisonFailure` dans 11 des 74 traces train, dont Cli-7. Elle gardait les frames de pile, mais retirait le message attendu/obtenu. Une réponse fondée sur cette entrée manquait donc la preuve principale. La sélection v2 reconnaît `Exception`, `Error` et `Failure` et conserve la signature de chaque bloc de test retenu. Elle ne consulte ni le correctif ni sa cible pour choisir le contexte.

Les lots corrigés sont `datasets/localization-answer-review-v2` (74 train) et `datasets/localization-validation-answer-review-v3` (18 validation). Chaque bloc de trace retenu contient désormais une signature d'échec ; toutes les propositions complètes tiennent dans 2048 tokens (maximum 1977 train, 1876 validation). Les anciennes pages ne doivent plus servir aux nouvelles décisions. Toute décision attachée à leur ancienne empreinte sera refusée par le convertisseur.

`datasets/localization-reviewed-v2/manifest.json` constate 0 exemple train et 0 validation admis. Quatorze tests du contrat et du convertisseur passent, dont un test de conservation de `ComparisonFailure`. Aucune campagne Kaggle n'est lancée.

## Cli-7 : première revue technique, sans approbation humaine

Dans la nouvelle entrée du modèle, `testRequiredOptions` échoue ligne 37 : le test attend `-h` en premier, mais obtient `-c <arg>`. L'extrait retenu de `PatternBuilder.create` montre une itération sur `options` pour construire le groupe ; le fichier est donc une piste de localisation. Le test complet et la déclaration `HashSet` ont été inspectés dans le checkout buggy, hors message utilisateur ; ils ne sont pas cités comme preuves contenues dans ce message. Le correctif historique touche `PatternBuilder.java`, référence faible qui ne démontre pas à elle seule la cause.

`datasets/localization-answer-review-v2/cli7_technical_note.json` contient une réponse plus précise, validée par le schéma et mesurée à 1717 tokens. Elle reste un **brouillon technique** : support causal, licence applicable à l'usage SFT, confidentialité et décision humaine sont encore à confirmer. Aucun nom de reviewer ni statut `approved` n'a été inscrit.

`datasets/localization-answer-review-v2/review_decisions_cli7_prefilled_pending.json` est une copie de travail : la réponse technique Cli-7 y est préremplie, mais son statut reste `pending`, sans reviewer, sans revue de licence ou confidentialité et sans admission. Les 73 autres dossiers restent également `pending`.

La revue prioritaire des 16 dossiers utilise maintenant `LOCALIZATION_PRIORITY_REVIEW_2_03.md` et la page `datasets/localization-answer-review-v2/review.html`. Pour poursuivre, examiner Cli-7 à partir de l'entrée corrigée et de la note, puis consigner une décision explicite dans une copie du nouveau `review_decisions_template.json`. Ensuite traiter les 15 autres dossiers prioritaires et le reste des 74 train, puis la validation. Seuls les dossiers réellement admis pourront alimenter l'essai Kaggle de deux étapes.
