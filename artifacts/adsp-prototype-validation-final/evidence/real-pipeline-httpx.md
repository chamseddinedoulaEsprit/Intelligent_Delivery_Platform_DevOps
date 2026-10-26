# Pipeline réel — encode/httpx

Run GitHub `37009481166` · tentative 1 · commit `7aee79f4f0b19c517fe9091bf556e4ba14c5ce62` · statut **FAILED**
Reçu d'import SHA-256 : `e2da88f40c4f11a54b76bef466f0ea8cdbc20a57f34290a84065dcacb6967f03`

## Jobs observés

| Job | Statut | Durée |
|---|---|---|
| gha-110845502341 | CANCELLED | 44 s |
| gha-110845502533 | CANCELLED | 62 s |
| gha-110845502631 | FAILED | 42 s |
| gha-110845502632 | CANCELLED | 54 s |

## Preuves enregistrées

| Type | Origine | Producteur | SHA-256 |
|---|---|---|---|
| DEPENDENCY_MANIFEST | USER_IMPORT | django_user:1 | `d3a646371c232115…` |
| DEPENDENCY_MANIFEST | USER_IMPORT | git_show_requirements_txt | `b076af57a054d764…` |
| JOB_LOG | USER_IMPORT | github_actions_public_v1 | `8c5427147f856ea0…` |
| JOB_LOG | USER_IMPORT | github_actions_public_v1 | `a91a63b8f1c61a03…` |
| JOB_LOG | USER_IMPORT | github_actions_public_v1 | `77585bbc1811fbde…` |
| JOB_LOG | USER_IMPORT | github_actions_public_v1 | `b8fec100bbd395a0…` |
| JOB_LOG | USER_IMPORT | bounded_log_tail_v1 | `4a6f3f06ba161dd6…` |
| JOB_TIMINGS | USER_IMPORT | github_actions_public_v1 | `c8158cf71e164f0b…` |
| PIPELINE_HISTORY | USER_IMPORT | github_actions_public_v1 | `b5891abba62900c7…` |

## Analyses

| Idée | État | Résultat |
|---|---|---|
| 1.01 | FAILED | backend_refused_unavailable_or_result_missing |
| 1.01 | SUCCEEDED | [job_failed:110845502631:log-tail] 3 passages candidats (TF-IDF), famille : indeterminate |
| 1.02 | WAITING_DATA | Preuve absente. Type : GIT_DIFF_STATS; Prédiction pré-exécution fermée : le pipeline a déjà démarré. |
| 1.07 | WAITING_DATA | Dates incohérentes ou données non disponibles à la décision. Type : JOB_LOG; Preuve absente. Type : INCIDENT_HISTORY |
| 1.07 | WAITING_DATA | Preuve absente. Type : INCIDENT_HISTORY |
| 2.02 | WAITING_DATA | Preuve absente. Type : OBSERVATIONS |
| 2.02 | WAITING_DATA | Preuve absente. Type : OBSERVATIONS |
| 2.03 | WAITING_DATA | Dates incohérentes ou données non disponibles à la décision. Type : JOB_LOG; Preuve absente. Type : COMPONENT_MAP |
| 2.03 | WAITING_DATA | Preuve absente. Type : COMPONENT_MAP |
| 3.03 | NEEDS_DATA | 17 avis OSV · paquets {'mkdocs-material': 2, 'cryptography': 13, 'pytest': 2} · gravités {'MODERATE': 4, 'UNKNOWN': 8, 'HIGH': 4, 'LOW': 1} · graphe transitif absent (résultat partiel) |
| 3.05 | WAITING_DATA | Preuve absente. Type : IAC_RESOURCES |
| 4.02 | WAITING_DATA | Preuve absente. Type : PIPELINE_STATES |
| 4.03 | WAITING_DATA | Preuve absente. Type : METRIC_SERIES Fournir trois exécutions antérieures comparables. |
| 4.04 | SUCCEEDED | Cohortes : {"github_workflow_1110601": {"count": 1, "failure_rate_excluding_cancelled": 1.0, "median_duration_min": 1.3666666666666667, "statuses": {"failed": 1}}} |
| 4.09 | WAITING_DATA | Preuve absente. Type : WORKFLOW_DEFINITION |

### 1.01 — passages candidats proposés (log réel, fin de 11 995 caractères)

```
ligne 50 · score 0.913 · reraise: type[BaseException] | tuple[type[BaseException], ...] | None = None,
ligne 127 · score 0.794 · ##[error]Process completed with exit code 1.
ligne 5 · score 0.66 · def finalizer(agen: AsyncGeneratorType[object, NoReturn]) -> None:
```

### 4.04 — explication du modèle idp-qwen3-code-localization-base:q4_k_m

```
{"authorizes_execution": false, "decision": "descriptive", "evidence_ids": ["Eae2b25f3bb7503f3"], "explanation": "L'analyse est descriptive et ne permet pas de faire de déclaration sur une grande échelle de performance ou de tendances causales. Le calcul fourni ne prédit rien ni ne confirme aucune cause. Les données indiquent un taux de défaillance de 100 % pour le workflow GitHub 1110601, avec une durée médiane de 1,37 minutes, mais aucune action n'est autorisée à ce stade.", "next_check": "Vérifier les preuves et les limites du calcul avec un opérateur avant toute action.", "task": "4.04"}
```

## Limites

- Observation en lecture seule de GitHub Actions ; aucune exécution du dépôt.
- 1.01 : la 1re tentative a été refusée par le 8005 (limite de 12 000 caractères ; log réel ≈ 65 700). La 2e porte sur une preuve dérivée et étiquetée (bounded_log_tail_v1) : les 11 995 derniers caractères du même log, le log complet restant stocké.
- 1.01 est exploratoire (F1 caractère 0,507 en validation, 0,250 en CV projet) : le passage le mieux classé n’est pas forcément la ligne décisive ; revue humaine requise.
- 3.03 interroge OSV à la date de l’analyse ; versions directes uniquement (pas de graphe transitif).
- 4.04 porte sur un seul run : statistiques descriptives, aucune tendance.
- Les idées en WAITING_DATA n’ont pas reçu la preuve requise ; aucune donnée n’a été inventée.
