# Sprint 3a — hold-out, mesure stricte et hybride v1.0.1

11 logs annotés par CD sur 24 collectés ; 13 sans ligne d'erreur exclus. Déduplication stricte : 8 groupes (environ 6 types d'échec au sens humain), 4 dépôts. Le mode strict compte chaque exception comme Hit@1=Hit@3=0 pour la méthode et conserve le log dans N. Version hybride initiale figée : 5 plantages sur 11 ; les autres méthodes : 0.

| Méthode | Strict brut H@1 / H@3 (N=11) | Strict dédupliqué H@1 / H@3 (8 groupes) | Plantages |
|---|---:|---:|---:|
| 1.01 log complet | 0,0000 / 0,0000 | 0,0000 / 0,0000 | 0 |
| 1.01 fenêtres | 0,0000 / 0,2727 | 0,0000 / 0,2083 | 0 |
| Référence « error » | 0,0909 / — | 0,1250 / — | 0 |
| 1.01 hybride figé | 0,3636 / 0,3636 | 0,2500 / 0,2500 | 5 |

Correctif v1.0.1 : une seule ligne de contrôle `splitlines()` → `split('\n')`, aucune règle de classement modifiée ; [diff vérifié](hybrid-v1.0.1.diff). L'ancienne version est reconstituée à l'octet près en inversant cette seule ligne (SHA-256 ancien conforme à `FROZEN.json.history`). Tests : 19/19 gold-set et 76/76 `ci_integration` OK. Non-régression du jeu initial : 4 méthodes, scores bruts et dédupliqués exactement conformes au rapport Sprint 3a, N=14/10 groupes. Les SHA-256 du harnais et de l'hybride ont été re-gelés avec historique ; `log_windows.py` est inchangé.

| Méthode | v1.0.1 brut H@1 / H@3 (N=11) | v1.0.1 dédupliqué H@1 / H@3 (8 groupes) |
|---|---:|---:|
| 1.01 log complet | 0,0000 / 0,0000 | 0,0000 / 0,0000 |
| 1.01 fenêtres | 0,0000 / 0,2727 | 0,0000 / 0,2083 |
| Référence « error » | 0,0909 / — | 0,1250 / — |
| 1.01 hybride v1.0.1 | 0,3636 / 0,3636 | 0,2500 / 0,2500 |

**Décision : hybride ADOPTÉ** selon la règle figée : Hit@1 brut et dédupliqué supérieurs aux fenêtres, diff limité au contrôle de longueur. Le score strict identique malgré 5 plantages révèle un défaut de robustesse réel, sans gain mesuré attribuable au correctif lui-même. Limites : N=11, environ 6 types, 4 dépôts ; la différence de score reste descriptive.
