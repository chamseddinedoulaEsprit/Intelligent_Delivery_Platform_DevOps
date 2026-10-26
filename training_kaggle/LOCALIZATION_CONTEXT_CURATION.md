# Sélection de contexte et revue des signatures

Le lot `datasets/localization-curated-review-v1` conserve 74 dossiers train.
Les originaux de `localization-train-review-v2` sont inchangés.

Politique de sélection v1 : trois premiers candidats de l'outil, extraits de
code de douze lignes, deux premiers blocs de test avec six frames chacun.
Les contenus de code ne sont pas dupliqués dans les candidats et les preuves.
Le budget inclut une réserve de réponse ; les candidats de rang inférieur
sont retirés si nécessaire. Aucune référence de correctif ou cible proposée
n'est utilisée pour sélectionner l'entrée. La politique et les lignes
retenues, hashes originaux, nombres de tests/candidats retirés sont enregistrés.

74/74 conversations sélectionnées respectent le budget de 2048 tokens avec
réserve. Ce budget ne garantit pas qu'une future annotation plus longue
tiendra : le trainer vérifiera encore sa longueur réelle. Les changements
peuvent réduire la couverture ; ils nécessitent une nouvelle revue sémantique.

13 anciennes propositions ne satisfont plus le schéma après sélection des
preuves. Elles restent consultables, mais aucune nouvelle cible n'est
inventée. Toutes les propositions ont été retirées de l'admission :
`expected_output=null`, réponse proposée nouvelle null, statut pending.

Les neuf différences de messages sont conservées intégralement dans
`message_difference_review.json`. Six sont compatibles avec des formulations
JVM plus détaillées : Codec-1, Codec-8, Csv-6, Gson-3, Lang-6, Math-3.
C'est une interprétation des textes, pas une reproduction supplémentaire.
JacksonCore-1 diffère sur le message attendu/obtenu ; Lang-8 sur l'heure
affichée ; Math-2 sur une valeur numérique d'échantillon. Ces trois cas
nécessitent une vérification de contexte et, si nécessaire, une reproduction
ciblée avant admission. Les tests déclencheurs et types d'exception restent
identiques ; cela ne suffit pas à prouver la même cause.

Contrôles réussis : les fichiers restent dans la liste originale, les hashes
de source sont conservés, chaque ligne de preuve provient du contenu initial,
aucune référence de patch n'est introduite dans l'entrée, aucune approbation
n'est créée. La page `review.html` expose l'entrée sélectionnée, les retraits
et l'ancienne proposition séparée.

La prochaine action requise est une revue explicite des réponses sur les
entrées sélectionnées, notamment les 13 incompatibilités et les neuf messages.
Le fichier `review_decisions_template.json` contient les décisions pending.
Le protocole demandé par l'utilisateur impose cette revue avant entraînement.
0 exemple admis, aucune nouvelle campagne Kaggle lancée dans cette étape.
