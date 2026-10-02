# Schéma de données local

Une ligne représente un run de pipeline ou un incident. Toutes les colonnes d’entrée doivent être numériques et renseignées pour les modèles supervisés. Les valeurs d’indicateurs booléens sont 0/1.

## Caractéristiques obligatoires

| Colonne | Sens | Exemple |
|---|---|---:|
| `severity` | gravité de l’incident, 1 à 5 | 3 |
| `duration_min` | durée du run / déploiement en minutes | 24 |
| `retries` | nombre de relances ou d’échecs récents | 2 |
| `changed_files` | nombre de fichiers modifiés | 11 |
| `module_failure_rate` | taux historique d’échec du module, 0 à 1 | 0.13 |
| `dependency_alert` | advisory de dépendance connu | 0 |
| `config_drift` | dérive déjà observée | 0 |
| `coverage_pct` | couverture de tests en pourcentage | 78 |
| `rollback_available` | artefact de rollback disponible | 1 |
| `rollback_tested` | rollback testé avec succès | 0 |
| `schema_compatible` | schéma compatible avec le retour arrière | 1 |
| `queue_growth` | file d’attente en hausse | 0 |
| `downstream_count` | nombre de pipelines aval | 4 |
| `deploy_failures` | échecs récents de déploiement | 1 |
| `open_incidents` | incidents ouverts dans l’équipe | 2 |
| `error_rate` | taux d’erreur du service, en pourcentage | 1.8 |
| `iac_risk` | signal de risque IaC déjà extrait | 0 |
| `sla_minutes` | seuil SLA en minutes | 60 |
| `env_delta` | mesure normalisée de différence config, 0 à 1 | 0.07 |
| `sensitive_files` | fichiers sensibles touchés | 0 |
| `test_fail_rate` | taux d’échec de tests, 0 à 1 | 0.12 |
| `security_criticality` | criticité sécurité, 1 à 5 | 2 |
| `workers_busy` | occupation normalisée des runners, 0 à 1 | 0.55 |

## Cibles supervisées

Les cibles doivent être issues de résultats confirmés, pas des prédictions produites par le modèle.

| Objectif | Colonne cible | Type / exemples |
|---|---|---|
| 1.01 | `target_1_01` | classe panne : `test`, `dependency`, `configuration`, `infrastructure`, `code` |
| 1.02 | `target_1_02` | binaire : pipeline a échoué (0/1) |
| 1.03 | `target_1_03` | MTTR observé, minutes |
| 1.04 | `target_1_04` | test instable confirmé (0/1) |
| 1.08 | `target_1_08` | action de correction validée, par ex. `pin_dependency` |
| 1.09 | `target_1_09` | changement identifié comme cause (0/1) |
| 2.01 | `target_2_01` | action finalement sûre : `high`, `medium`, `low` ou classes définies par l’équipe |
| 2.02 | `target_2_02` | cause racine confirmée |
| 2.03 | `target_2_03` | composant localisé |
| 2.06 | `target_2_06` | rollback a restauré le service (0/1) |
| 2.07 | `target_2_07` | résultat de la simulation d’action (0/1) |
| 2.11 | `target_2_11` | décision humaine : acceptée (0/1) |
| 3.01 | `target_3_01` | niveau de risque pré-déploiement : `low`, `medium`, `high` |
| 3.02 | `target_3_02` | défaut ultérieur dans le module (0/1) |
| 3.06 | `target_3_06` | lacune de tests confirmée (0/1) |
| 4.01 | `target_4_01` | durée réelle de livraison, minutes |
| 4.02 | `target_4_02` | mesure réelle de propagation du retard/risque |
| 4.05 | `target_4_05` | SLA dépassé (0/1) |

`1.07`, `4.03` et `4.04` sont non supervisés : leurs modèles s’entraînent sur les caractéristiques, sans cible. Les contrôles 3.03, 3.04, 3.05, 3.12, 4.09 et 4.10 utilisent des règles, des prérequis ou un graphe. Pour 4.09 / 4.10, le JSON `pipeline_graph` de l’interface accepte `source`, `nodes` (nœud vers durée) et `edges` (paires de nœuds parent → aval).
