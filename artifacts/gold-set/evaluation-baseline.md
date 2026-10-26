# Évaluation de référence

Annotations humaines évaluées : N=14.

| Méthode | Hit@1 | Hit@3 | N |
|---|---:|---:|---:|
| 1.01 log complet | 0.2857 | 0.2857 | 14 |
| 1.01 fenêtres | 0.5000 | 0.7143 | 14 |
| Première ligne contenant « error » | 0.4286 | — | 14 |
| 1.01 hybride | 0.5714 | 0.7857 | 14 |

Déduplication par catégorie et texte de ligne décisive sans horodatage : N_groupes=10.

| Méthode | Hit@1 | Hit@3 | N_groupes |
|---|---:|---:|---:|
| 1.01 log complet | 0.1000 | 0.1000 | 10 |
| 1.01 fenêtres | 0.4000 | 0.7000 | 10 |
| Première ligne contenant « error » | 0.3000 | — | 10 |
| 1.01 hybride | 0.5000 | 0.8000 | 10 |

1.07 Recall@5 : non mesuré (N=0<10)

évaluation descriptive ; aucune causalité établie
Logs complets refusés par la limite 12 000 caractères : 10.
Fenêtres indisponibles : 0.
Les étiquettes proviennent uniquement de annotations.csv ; aucune cause n’est inférée par cette mesure.
