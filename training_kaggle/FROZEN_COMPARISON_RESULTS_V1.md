# Résultats de la comparaison figée — version 6

Les trois expériences ont terminé. Résultats récupérés dans
`comparison-v6-results/frozen-comparison`. Ce run est une évaluation,
pas un entraînement.

| Expérience | JSON valide | Schéma valide | Top-1 strict sur 18 |
|---|---:|---:|---:|
| Base Qwen | 18/18 | 5/18 | 3/18 |
| Adaptateur synthétique | 18/18 | 0/18 | 0/18 |
| Adaptateur RCAEval | 18/18 | 0/18 | 0/18 |

L'audit des générations montre une seule catégorie d'erreur de schéma :
`invalid_status` (13 réponses de base, 18 synthétiques, 18 RCAEval).
Le prompt présentait `"status":"candidate or insufficient_evidence"`
comme exemple JSON. Les adaptateurs ont recopié littéralement cette valeur,
alors que le validateur exige une seule valeur de l'énumération. C'est une
ambiguïté introduite par le protocole d'évaluation, pas une preuve que ces
modèles ne savent jamais localiser un fichier. Les autres contrôles de
schéma n'ont pas signalé d'erreur ; cela ne valide pas le sens des explications.

Les scores stricts historiques restent inchangés. Ne pas convertir ce statut
ambigu en une décision a posteriori pour améliorer les résultats.
Les six timeouts de reproduction restent dans les 24 cas prévus.

Suite : définir un exemple JSON avec une seule valeur de statut et décrire
l'autre option séparément. Tester cette nouvelle consigne sur validation,
pas sur ce test déjà observé. Toute nouvelle campagne doit porter une version
distincte et signaler que ce benchmark a déjà été consulté. Un autre test
non observé sera nécessaire pour une conclusion finale robuste.
