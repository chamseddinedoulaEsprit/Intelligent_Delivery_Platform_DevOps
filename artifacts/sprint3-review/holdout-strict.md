# Évaluation de référence

Annotations humaines évaluées : N=11.

| Méthode | Hit@1 | Hit@3 | N | Crashes |
|---|---:|---:|---:|---:|
| 1.01 log complet | 0.0000 | 0.0000 | 11 | 0 |
| 1.01 fenêtres | 0.0000 | 0.2727 | 11 | 0 |
| Première ligne contenant « error » | 0.0909 | — | 11 | 0 |
| 1.01 hybride | 0.3636 | 0.3636 | 11 | 5 |

Déduplication par catégorie et texte de ligne décisive sans horodatage : N_groupes=8.

| Méthode | Hit@1 | Hit@3 | N_groupes |
|---|---:|---:|---:|
| 1.01 log complet | 0.0000 | 0.0000 | 8 |
| 1.01 fenêtres | 0.0000 | 0.2083 | 8 |
| Première ligne contenant « error » | 0.1250 | — | 8 |
| 1.01 hybride | 0.2500 | 0.2500 | 8 |

1.07 Recall@5 : non mesuré (N=0<10)

évaluation descriptive ; aucune causalité établie
Logs complets refusés par la limite 12 000 caractères : 11.
Fenêtres indisponibles : 0.
Les étiquettes proviennent uniquement de annotations.csv ; aucune cause n’est inférée par cette mesure.
