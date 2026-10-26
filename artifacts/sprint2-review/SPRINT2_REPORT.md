# Sprint 2 — jeu de référence et métriques

- **Statut** : collecte réelle effectuée ; 14 annotations validées par CD et mesure de référence réalisée le 2026-10-25.
- **Fichiers créés** : `artifacts/gold-set/collect_candidates.py`, `make_annotation_sheet.py`, `measure.py`, `test_gold_set.py`, `ANNOTATION_GUIDE.md` et ce rapport.
- **Tests initiaux** : `python -B -m unittest artifacts/gold-set/test_gold_set.py` → **10 exécutés, 10 réussis, 0 ignoré, 0 échec** ; logs de test explicitement synthétiques. Aucune suite de tests relancée pour cette mesure.
- **Logs collectés** : **14 logs réels** ; voir le détail de collecte ci-dessous.
- **Dépôts utilisés** : `encode/httpx`, `psf/requests`, `pydantic/pydantic`, `psf/black`, `pytest-dev/pytest`.
- **Collecte** : GET GitHub en lecture seule, jobs en échec, logs ≤ 128 Ko, SHA-256, provenance et refus d’écraser un fichier existant ; aucune écriture SQLite.
- **Mesure 1.01** : Hit@1/Hit@3 du moteur sur log complet et fenêtres renumérotées, avec référence « première ligne error » ; N est toujours indiqué.
- **Mesure 1.07** : Recall@5 sur le corpus collecté seulement avec ≥ 10 références humaines `similar_incident` ; sinon « non mesuré (N<10) ».
- **Limites** : le moteur 1.01 local refuse aussi les logs > 12 000 caractères ; ces refus sont comptés séparément dans le rapport. Sans annotations, `measure.py` refuse de produire des métriques. Le workflow GitHub et les causes réelles ne sont pas validés par ces tests synthétiques.
- **Suite** : élargir ultérieurement le jeu avec davantage de types d'échec indépendants avant toute conclusion de performance.

STOP — mesure descriptive terminée ; aucune conclusion de performance généralisable.

## Collecte réelle (exécutée le 2026-10-25)
- 42 runs en échec vérifiés ; **14 logs réels collectés** : encode/httpx 4, psf/requests 2, pydantic/pydantic, psf/black, pytest-dev/pytest (8 au second passage).
- 30 refus : logs de runs de plus de 90 jours supprimés par GitHub (rétention) ; pallets/click et pytest-dev/pluggy sans log exploitable récent.
- `annotations.csv` : 14 lignes annotées et validées par CD le 2026-10-25.

## Mesure de référence (2026-10-25)

Annotations humaines évaluées : N=14.

| Méthode | Hit@1 | Hit@3 | N |
|---|---:|---:|---:|
| 1.01 log complet | 0.2857 | 0.2857 | 14 |
| 1.01 fenêtres | 0.5000 | 0.7143 | 14 |
| Première ligne contenant « error » | 0.4286 | — | 14 |

1.07 Recall@5 : non mesuré (N=0<10). Dix logs complets ont été refusés par la limite de 12 000 caractères ; aucune fenêtre indisponible. Le jeu couvre 8 échecs distincts seulement : tendance non significative, les doublons peuvent gonfler les scores. Source : `artifacts/gold-set/evaluation-baseline.md`.
