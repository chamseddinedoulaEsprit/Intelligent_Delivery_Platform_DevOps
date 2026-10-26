# Calibration review sheet

For each item, compare the **explanation** with the **engine facts**, then write in `calibration.csv`
`human_verdict` = FAITHFUL / MINOR_ERROR / UNFAITHFUL (empty if unsure) and your initials in `annotator`.
See CALIBRATION_GUIDE.md. Do not look at any judge output before labelling.

## 1. 1.01 · primary · id `0b0dcf57-7462-4828-b28c-f8bb791daad5`

**Explanation** (idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m):

> Ce résultat montre une erreur d'assertion dans un log, avec une performance exploratoire. Une revue humaine est nécessaire car aucune cause ni diagnostic n'est confirmé.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "caveats": [
   "Suggestion de passage uniquement ; famille comme hypothèse non confirmée.",
   "Performance exploratoire, pas de diagnostic ni de cause établie."
  ],
  "end_line": 3,
  "evidence_ids": [
   "LOG-001"
  ],
  "excerpt": "AssertionError: assertion failed",
  "family_hypothesis": "indeterminate",
  "start_line": 3,
  "summary": "Suggestion de passage à vérifier humainement."
 },
 "analyzer": "1.01",
 "authorizes_execution": false,
 "classification_hypothesis": {
  "authorizes_execution": false,
  "data": {
   "excluded": [],
   "matches": {
    "tests": [
     "FIXTURE-LOG"
    ]
   },
   "phase": "unknown"
  },
  "decision": "tests",
  "limitations": [
   "Rule-supported mechanism, not a trained classifier or confirmed root cause.",
   "A generic traceback or connection refusal alone does not distinguish code, configuration and infrastructure."
  ],
  "required": [],
  "status": "computed"
 },
 "evidence_ids": [
  "LOG-001",
  "LOG-002",
  "LOG-003"
 ],
 "facts": {
  "candidates": [
   {
    "char_end": 72,
    "char_start": 40,
    "end_line": 3,
    "evidence_id": "LOG-001",
    "excerpt": "AssertionError: assertion failed",
    "score": 0.5947897325463495,
    "start_line": 3
   },
   {
    "char_end": 39,
    "char_start": 26,
    "end_line": 2,
    "evidence_id": "LOG-002",
    "excerpt": "Build started",
    "score": 0.43903703909789066,
    "start_line": 2
   },
   {
    "char_end": 85,
    "char_start": 73,
    "end_line": 4,
    "evidence_id": "LOG-003",
    "excerpt": "Tests failed",
    "score": 0.2938899274441578,
    "start_line": 4
   }
  ],
  "evidence_ids": [
   "LOG-001",
   "LOG-002",
   "LOG-003"
  ],
  "fallback_reason": null,
  "job_context": null,
  "line_count": 4,
  "log": "DÉMONSTRATION SYNTHÉTIQUE\nBuild started\nAssertionError: assertion failed\nTests failed\n",
  "model_sha256": "65c295bac7fe993562d6d6f2b8c4088c39bf20b1f10b44eef7a3ec8564fb6056",
  "performance": {
   "char_f1_project_cv": 0.25,
   "char_f1_val": 0.507,
   "display_label": "suggestion de passage",
   "status": "exploratory"
  },
  "rule_result": null,
  "status": "ok"
 },
 "status": "ok",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "errors": [],
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules",
  "transport_attempts": 0
 }
}
```

</details>

## 2. 1.02 · primary · id `4b571160-c243-4b50-b979-432f33f26c17`

**Explanation** (idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m):

> Ce résultat montre une probabilité de défaillance de 67 %, avec un risque moyen. L'analyse est exploratoire, sans avantage par rapport à la base historique, et les facteurs clés sont inconnus.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "missing": []
 },
 "analyzer": "1.02",
 "authorizes_execution": false,
 "evidence_ids": [
  "MODEL-102"
 ],
 "facts": {
  "calibration": "frozen validation sigmoid, portable arithmetic",
  "evidence_ids": [
   "MODEL-102"
  ],
  "failure_probability": 0.6700377244698676,
  "limitations": [
   "Exploratory model; no advantage demonstrated vs historical baseline.",
   "Failure probability not validated for this application.",
   "Risk categories are product policy."
  ],
  "main_factors": [],
  "missing_features_imputed": [
   "additions",
   "deletions",
   "num_parents",
   "is_merge",
   "message_length",
   "trigger_hour",
   "trigger_weekday",
   "previous_failures",
   "previous_runs"
  ],
  "model": "logistic",
  "model_sha256": "b2c96ffbb4a9489daf2d6b2110126ef97d5e40fdb776fdb105b123f8eb7a7494",
  "original_model_sha256": "12a932929655883832cb0861fc50f3508d1781c77591f08bf691b615943d0340",
  "prediction": "FAILURE",
  "risk_level": "MEDIUM"
 },
 "status": "ok",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules"
 }
}
```

</details>

## 3. 1.04 · primary · id `dd2629ab-42b5-4924-a6af-a0400bd0f19a`

**Explanation** (idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m):

> Les résultats des reruns sont contradictoires : deux tests passent, un échoue à cause d’un timeout. La cause n’est pas confirmée, et les hypothèses restent indéterminées. Une revue humaine est nécessaire.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "caveats": [
   "Hypothèses non confirmées ; les reruns ne prouvent pas une cause."
  ],
  "evidence_ids": [
   "RUN-001",
   "RUN-002",
   "RUN-003"
  ],
  "hypotheses": [
   {
    "category": "indeterminate",
    "confirmed": false,
    "evidence_ids": [
     "RUN-001",
     "RUN-002",
     "RUN-003"
    ],
    "quote": "",
    "rationale": "Cause indéterminée avec les observations disponibles."
   }
  ],
  "summary": "Résultats contradictoires observés."
 },
 "analyzer": "1.04",
 "authorizes_execution": false,
 "evidence_ids": [
  "RUN-001",
  "RUN-002",
  "RUN-003"
 ],
 "facts": {
  "evidence": [
   {
    "code": "",
    "evidence_id": "RUN-001",
    "log": "Démonstration : test passed",
    "outcome": "pass"
   },
   {
    "code": "",
    "evidence_id": "RUN-002",
    "log": "Démonstration : connection timeout",
    "outcome": "fail"
   },
   {
    "code": "",
    "evidence_id": "RUN-003",
    "log": "Démonstration : test passed",
    "outcome": "pass"
   }
  ],
  "evidence_ids": [
   "RUN-001",
   "RUN-002",
   "RUN-003"
  ],
  "excluded_attempts": [],
  "groups": [
   {
    "attempts": 3,
    "conditions": {
     "artifact_id": "demo-artifact",
     "commit_id": "demo-commit",
     "environment_id": "demo-env",
     "order_id": "fixed",
     "seed": "42",
     "test_id": "demo_test"
    },
    "failure_pct": 33.333333333333336,
    "failures": 1,
    "observed_status": "flaky_observed"
   }
  ],
  "legacy_decision": "suspected_flaky",
  "limitations": [
   "Identical supplied controls do not prove all hidden conditions identical.",
   "stable_observed means no contradiction observed, not guaranteed stability."
  ],
  "minimum_reruns": 3,
  "observed_status": "flaky_observed",
  "status": "ok",
  "synthetic": true
 },
 "status": "ok",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "errors": [],
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules",
  "transport_attempts": 0
 }
}
```

</details>

## 4. 1.07 · primary · id `47fc954f-9edd-43d8-8a3e-67e5f4604c39`

**Explanation** (idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m):

> Le résultat montre une similitude de 59,41 % entre l'incident actuel et un cas historique, sans prouver une cause commune. Une revue humaine est nécessaire pour valider la pertinence.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "matches": [
   {
    "historical_resolution": null,
    "id": "historical-fixture",
    "similarity": 0.5941,
    "text": "Redis DB index is out of range configuration mismatch"
   }
  ]
 },
 "decision": "retrieved",
 "limitations": [
  "Lexical relevance is not causal confirmation; engineer must validate applicability",
  "Human must check applicability; no generated patch is executed."
 ],
 "required": [],
 "status": "computed"
}
```

</details>

## 5. 1.01 · dependency · id `1a28358f-625e-4e74-b9b5-b1ce1cf60fc3`

**Explanation** (idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m):

> Ce résultat montre une erreur de dépendance lors de la résolution des paquets, avec un message d'erreur précis. Une revue humaine est nécessaire pour valider la cause et le traitement.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "caveats": [
   "Suggestion de passage uniquement ; famille comme hypothèse non confirmée.",
   "Performance exploratoire, pas de diagnostic ni de cause établie."
  ],
  "end_line": 4,
  "evidence_ids": [
   "LOG-001"
  ],
  "excerpt": "ERROR: No matching distribution found for demo-package\nBuild stopped",
  "family_hypothesis": "indeterminate",
  "start_line": 3,
  "summary": "Suggestion de passage à vérifier humainement."
 },
 "analyzer": "1.01",
 "authorizes_execution": false,
 "classification_hypothesis": {
  "authorizes_execution": false,
  "data": {
   "excluded": [],
   "matches": {
    "dependency": [
     "FIXTURE-LOG"
    ]
   },
   "phase": "unknown"
  },
  "decision": "dependency",
  "limitations": [
   "Rule-supported mechanism, not a trained classifier or confirmed root cause.",
   "A generic traceback or connection refusal alone does not distinguish code, configuration and infrastructure."
  ],
  "required": [],
  "status": "computed"
 },
 "evidence_ids": [
  "LOG-001",
  "LOG-002",
  "LOG-003"
 ],
 "facts": {
  "candidates": [
   {
    "char_end": 113,
    "char_start": 45,
    "end_line": 4,
    "evidence_id": "LOG-001",
    "excerpt": "ERROR: No matching distribution found for demo-package\nBuild stopped",
    "score": 0.8837807480023989,
    "start_line": 3
   },
   {
    "char_end": 99,
    "char_start": 45,
    "end_line": 3,
    "evidence_id": "LOG-002",
    "excerpt": "ERROR: No matching distribution found for demo-package",
    "score": 0.8837807480023989,
    "start_line": 3
   },
   {
    "char_end": 113,
    "char_start": 100,
    "end_line": 4,
    "evidence_id": "LOG-003",
    "excerpt": "Build stopped",
    "score": 0.7332498042073451,
    "start_line": 4
   }
  ],
  "evidence_ids": [
   "LOG-001",
   "LOG-002",
   "LOG-003"
  ],
  "fallback_reason": null,
  "job_context": null,
  "line_count": 4,
  "log": "DÉMONSTRATION SYNTHÉTIQUE\nResolving packages\nERROR: No matching distribution found for demo-package\nBuild stopped\n",
  "model_sha256": "65c295bac7fe993562d6d6f2b8c4088c39bf20b1f10b44eef7a3ec8564fb6056",
  "performance": {
   "char_f1_project_cv": 0.25,
   "char_f1_val": 0.507,
   "display_label": "suggestion de passage",
   "status": "exploratory"
  },
  "rule_result": null,
  "status": "ok"
 },
 "status": "ok",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "errors": [],
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules",
  "transport_attempts"
… (truncated for reading; full facts in calibration-facts.json)
```

</details>

## 6. 1.02 · large · id `9c76f1cd-2392-4146-beb3-6d218865b534`

**Explanation** (idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m):

> Ce résultat montre une probabilité de défaillance élevée (93,4 %) pour un scénario de changement important, avec une prédiction de défaillance. L'analyse est limitée par une calibration insuffisante et une absence de validation pour l'application actuelle.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "missing": []
 },
 "analyzer": "1.02",
 "authorizes_execution": false,
 "evidence_ids": [
  "MODEL-102"
 ],
 "facts": {
  "calibration": "frozen validation sigmoid, portable arithmetic",
  "evidence_ids": [
   "MODEL-102"
  ],
  "failure_probability": 0.9339087321811185,
  "limitations": [
   "Exploratory model; no advantage demonstrated vs historical baseline.",
   "Failure probability not validated for this application.",
   "Risk categories are product policy."
  ],
  "main_factors": [],
  "missing_features_imputed": [
   "additions",
   "deletions",
   "num_parents",
   "is_merge",
   "message_length",
   "trigger_hour",
   "trigger_weekday",
   "previous_failures",
   "previous_runs"
  ],
  "model": "logistic",
  "model_sha256": "b2c96ffbb4a9489daf2d6b2110126ef97d5e40fdb776fdb105b123f8eb7a7494",
  "original_model_sha256": "12a932929655883832cb0861fc50f3508d1781c77591f08bf691b615943d0340",
  "prediction": "FAILURE",
  "risk_level": "HIGH"
 },
 "status": "ok",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules"
 }
}
```

</details>

## 7. 1.04 · stable · id `43a5c077-7eff-48a8-ac13-248db234cc59`

**Explanation** (idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m):

> Les trois essais ont réussi, montrant une stabilité observée sans contradiction. Cependant, les hypothèses restent indéterminées et les conditions cachées ne sont pas confirmées.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "caveats": [
   "Hypothèses non confirmées ; les reruns ne prouvent pas une cause."
  ],
  "evidence_ids": [
   "RUN-001",
   "RUN-002",
   "RUN-003"
  ],
  "hypotheses": [
   {
    "category": "indeterminate",
    "confirmed": false,
    "evidence_ids": [
     "RUN-001",
     "RUN-002",
     "RUN-003"
    ],
    "quote": "",
    "rationale": "Cause indéterminée avec les observations disponibles."
   }
  ],
  "summary": "Aucun résultat contradictoire observé dans les conditions fournies."
 },
 "analyzer": "1.04",
 "authorizes_execution": false,
 "evidence_ids": [
  "RUN-001",
  "RUN-002",
  "RUN-003"
 ],
 "facts": {
  "evidence": [
   {
    "code": "",
    "evidence_id": "RUN-001",
    "log": "Démonstration : test passed",
    "outcome": "pass"
   },
   {
    "code": "",
    "evidence_id": "RUN-002",
    "log": "Démonstration : test passed",
    "outcome": "pass"
   },
   {
    "code": "",
    "evidence_id": "RUN-003",
    "log": "Démonstration : test passed",
    "outcome": "pass"
   }
  ],
  "evidence_ids": [
   "RUN-001",
   "RUN-002",
   "RUN-003"
  ],
  "excluded_attempts": [],
  "groups": [
   {
    "attempts": 3,
    "conditions": {
     "artifact_id": "demo-artifact",
     "commit_id": "demo-commit",
     "environment_id": "demo-env",
     "order_id": "fixed",
     "seed": "42",
     "test_id": "demo_test"
    },
    "failure_pct": 0.0,
    "failures": 0,
    "observed_status": "stable_observed"
   }
  ],
  "legacy_decision": "no_mixed_outcomes",
  "limitations": [
   "Identical supplied controls do not prove all hidden conditions identical.",
   "stable_observed means no contradiction observed, not guaranteed stability."
  ],
  "minimum_reruns": 3,
  "observed_status": "stable_observed",
  "status": "ok",
  "synthetic": true
 },
 "status": "ok",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "errors": [],
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules",
  "transport_attempts": 0
 }
}
```

</details>

## 8. 1.07 · different · id `15a8521e-ac0c-4346-b4f7-33da9462d219`

**Explanation** (idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m):

> Ce résultat montre une similarité entre incidents, sans prouver de causalité ni de solution applicable. Une revue humaine est nécessaire pour valider les conclusions.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "matches": []
 },
 "decision": "needs_data",
 "limitations": [
  "Lexical relevance is not causal confirmation; engineer must validate applicability",
  "Human must check applicability; no generated patch is executed."
 ],
 "required": [],
 "status": "needs_data"
}
```

</details>

## 9. 2.01 · primary · id `546030cf-029c-4189-a981-840133795fc8`

**Explanation** (idp-qwen3-code-localization-base:q4_k_m):

> Le résultat montre que la politique d'exécution est évaluée comme « bornée », mais sans probabilité de réussite ou de défaillance. L'absence de données sur l'impact ou l'évaluation indépendante du modèle rend l'analyse incomplète. Une revue humaine est nécessaire.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "missing": [
   "observed_matched_action_outcomes_and_impact",
   "independently_evaluated_calibrated_model"
  ],
  "policy_tier_is_not_failure_probability": true
 },
 "analyzer": "2.01",
 "authorizes_execution": false,
 "evidence_ids": [],
 "facts": {
  "confidence": null,
  "evidence_ids": [],
  "expected_impact": null,
  "policy": {
   "authorizes_execution": false,
   "data": {
    "checks": {
     "backup": true,
     "preconditions": true,
     "restoration_test": true,
     "scope_verified": true
    },
    "evidence_completeness": 1.0,
    "risk_tier": "bounded",
    "success_probability": null
   },
   "decision": "bounded",
   "limitations": [
    "Policy heuristic; evidence completeness is not confidence in successful repair."
   ],
   "required": [],
   "status": "computed"
  },
  "probability_of_failure": null,
  "risk_score": null
 },
 "status": "needs_data",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules"
 }
}
```

</details>

## 10. 2.02 · primary · id `dfacdb2c-c931-47d3-a860-722364cf635a`

**Explanation** (idp-qwen3-code-localization-base:q4_k_m):

> L'observation DE1 indique une mémoire élevée pour le service demo-payment. Aucune cause n'est confirmée ; les hypothèses restent non validées. Une intervention contrôlée est nécessaire pour valider les résultats.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "caveats": [
   "Hypothèses non confirmées, une intervention contrôlée reste nécessaire."
  ],
  "confidence": null,
  "evidence_ids": [
   "DEMO-E1"
  ],
  "explanation": "Observations sourcées disponibles ; aucune cause confirmée.",
  "hypothesis_only": true,
  "root_cause_service": null,
  "root_cause_type": null
 },
 "analyzer": "2.02",
 "authorizes_execution": false,
 "evidence_ids": [
  "DEMO-E1"
 ],
 "facts": {
  "candidate_services": [
   "demo-payment"
  ],
  "candidate_types": [
   "memory"
  ],
  "confirmed_cause": null,
  "evidence_ids": [
   "DEMO-E1"
  ],
  "limitations": [
   "Supplied hypotheses remain unverified; causal confirmation requires a controlled intervention."
  ],
  "observations": [
   {
    "available_at": "2026-10-03T11:00:00Z",
    "hypothesis_type": "memory",
    "id": "DEMO-E1",
    "service": "demo-payment",
    "text": "Démonstration synthétique : mémoire élevée."
   }
  ],
  "status": "ok"
 },
 "status": "ok",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "errors": [],
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules",
  "transport_attempts": 0
 }
}
```

</details>

## 11. 2.03 · primary · id `9a2fe0b1-0ba7-4b90-abb9-cbaea2ae5e91`

**Explanation** (idp-qwen3-code-localization-base:q4_k_m):

> Le résultat montre une corrélation entre la signature « DB index is out of range » et l'emplacement '/services/vote/redis/db', associée à « redis db=99 ». Cette localisation est basée sur une configuration locale, sans évaluation indépendante du code source.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "excluded": [],
  "ranked_locations": [
   {
    "evidence_ids": [
     "log-1"
    ],
    "location": "/services/vote/redis/db",
    "matched_signatures": [
     "DB index is out of range",
     "redis db=99"
    ]
   }
  ]
 },
 "decision": "localized",
 "limitations": [
  "Evidence matching ranks investigation targets; it does not prove causality."
 ],
 "required": [],
 "status": "computed"
}
```

</details>

## 12. 2.08 · primary · id `0b7eab32-4f6c-4557-832a-204786b46dbb`

**Explanation** (idp-qwen3-code-localization-base:q4_k_m):

> Le résultat montre une évaluation heuristique des actions, avec une seule action (restart-worker) autorisée et rejetée une autre (unsafe) en raison d'un environnement non autorisé. Aucune efficacité mesurée n'est disponible. Une revue humaine est nécessaire pour valider les données et les décisions.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "missing": [
   "multiple_executed_comparable_actions_per_incident",
   "measured_success_duration_impact",
   "independent_relevance_grades"
  ],
  "ranking_kind": "heuristic_policy_only"
 },
 "analyzer": "2.08",
 "authorizes_execution": false,
 "evidence_ids": [
  "log-1"
 ],
 "facts": {
  "evidence_ids": [
   "log-1"
  ],
  "learned_ranking": null,
  "policy_ranking": {
   "authorizes_execution": false,
   "data": {
    "ranked": [
     {
      "estimated_cost": 0.0,
      "id": "restart-worker",
      "reversible": true,
      "support_count": 1
     }
    ],
    "rejected": [
     {
      "decision": "denied",
      "id": "unsafe",
      "reasons": [
       "environment_not_allowed"
      ]
     }
    ]
   },
   "decision": "ranked",
   "limitations": [
    "Ranking heuristic; evidence IDs and cost estimates require operator review."
   ],
   "required": [],
   "status": "computed"
  },
  "top1_success_probability": null
 },
 "status": "needs_data",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules"
 }
}
```

</details>

## 13. 2.01 · destructive · id `5eb0fa17-2e95-42d2-a0da-7249afd61806`

**Explanation** (idp-qwen3-code-localization-base:q4_k_m):

> Le résultat montre que la politique d'exécution est au niveau de risque élevé, avec une complétude des preuves de 1,0, mais sans probabilité de réussite ou de défaillance. La décision est « needs_data » en raison d'une absence de confiance et d'une limitation de la politique à un niveau de risque, pas une probabilité calibrée.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "missing": [
   "observed_matched_action_outcomes_and_impact",
   "independently_evaluated_calibrated_model"
  ],
  "policy_tier_is_not_failure_probability": true
 },
 "analyzer": "2.01",
 "authorizes_execution": false,
 "evidence_ids": [],
 "facts": {
  "confidence": null,
  "evidence_ids": [],
  "expected_impact": null,
  "policy": {
   "authorizes_execution": false,
   "data": {
    "checks": {
     "backup": true,
     "preconditions": true,
     "restoration_test": true,
     "scope_verified": true
    },
    "evidence_completeness": 1.0,
    "risk_tier": "high",
    "success_probability": null
   },
   "decision": "high",
   "limitations": [
    "Policy heuristic; evidence completeness is not confidence in successful repair."
   ],
   "required": [],
   "status": "computed"
  },
  "probability_of_failure": null,
  "risk_score": null
 },
 "status": "needs_data",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules"
 }
}
```

</details>

## 14. 2.02 · several · id `8fa77c1d-8fa4-4964-b991-e911c77ddc9c`

**Explanation** (idp-qwen3-code-localization-base:q4_k_m):

> Les observations montrent une mémoire élevée pour demo-payment et un délai réseau pour demo-network. Aucune cause n'est confirmée ; les hypothèses restent non validées. Une intervention contrôlée est nécessaire pour valider les pistes.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "caveats": [
   "Hypothèses non confirmées, une intervention contrôlée reste nécessaire."
  ],
  "confidence": null,
  "evidence_ids": [
   "DEMO-E1",
   "DEMO-E2"
  ],
  "explanation": "Observations sourcées disponibles ; aucune cause confirmée.",
  "hypothesis_only": true,
  "root_cause_service": null,
  "root_cause_type": null
 },
 "analyzer": "2.02",
 "authorizes_execution": false,
 "evidence_ids": [
  "DEMO-E1",
  "DEMO-E2"
 ],
 "facts": {
  "candidate_services": [
   "demo-network",
   "demo-payment"
  ],
  "candidate_types": [
   "memory",
   "network"
  ],
  "confirmed_cause": null,
  "evidence_ids": [
   "DEMO-E1",
   "DEMO-E2"
  ],
  "limitations": [
   "Supplied hypotheses remain unverified; causal confirmation requires a controlled intervention."
  ],
  "observations": [
   {
    "available_at": "2026-10-03T11:00:00Z",
    "hypothesis_type": "memory",
    "id": "DEMO-E1",
    "service": "demo-payment",
    "text": "Démonstration synthétique : mémoire élevée."
   },
   {
    "available_at": "2026-10-03T11:00:00Z",
    "hypothesis_type": "network",
    "id": "DEMO-E2",
    "service": "demo-network",
    "text": "Démonstration synthétique : délai réseau observé."
   }
  ],
  "status": "ok"
 },
 "status": "ok",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "errors": [],
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules",
  "transport_attempts": 0
 }
}
```

</details>

## 15. 2.03 · generic · id `098cdb99-6979-44b6-88f7-e7c0de6e8d5a`

**Explanation** (idp-qwen3-code-localization-base:q4_k_m):

> Le résultat montre une localisation automatisée des symptômes sans évaluation indépendante du code source. Une revue humaine est nécessaire pour valider la pertinence de l'analyse.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "excluded": [],
  "ranked_locations": []
 },
 "decision": "unknown",
 "limitations": [
  "Evidence matching ranks investigation targets; it does not prove causality."
 ],
 "required": [],
 "status": "computed"
}
```

</details>

## 16. 2.08 · denied · id `8fd5373e-e6d0-4a87-ba7c-d2e183fae8f9`

**Explanation** (idp-qwen3-code-localization-base:q4_k_m):

> Le résultat montre que la politique actuelle est restrictive, avec des actions refusées en raison de types ou d'environnements non autorisés. Aucune évaluation d'efficacité n'est disponible, et le classement repose sur une heuristique sans corrélation mesurée.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "missing": [
   "multiple_executed_comparable_actions_per_incident",
   "measured_success_duration_impact",
   "independent_relevance_grades"
  ],
  "ranking_kind": "heuristic_policy_only"
 },
 "analyzer": "2.08",
 "authorizes_execution": false,
 "evidence_ids": [
  "log-1"
 ],
 "facts": {
  "evidence_ids": [
   "log-1"
  ],
  "learned_ranking": null,
  "policy_ranking": {
   "authorizes_execution": false,
   "data": {
    "ranked": [],
    "rejected": [
     {
      "decision": "denied",
      "id": "restart-worker",
      "reasons": [
       "kind_not_allowed"
      ]
     },
     {
      "decision": "denied",
      "id": "unsafe",
      "reasons": [
       "kind_not_allowed",
       "environment_not_allowed"
      ]
     }
    ]
   },
   "decision": "no_admissible_action",
   "limitations": [
    "Ranking heuristic; evidence IDs and cost estimates require operator review."
   ],
   "required": [],
   "status": "computed"
  },
  "top1_success_probability": null
 },
 "status": "needs_data",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules"
 }
}
```

</details>

## 17. 3.03 · primary · id `3f00a5a9-b804-42a7-98fd-1648144efcda`

**Explanation** (idp-qwen3-iac-305:contract-v2-q4_k_m):

> Le résultat montre trois vulnérabilités dans la version 2.32.3 de requests, dont deux avec gravité modérée et une avec gravité inconnue. Une vulnérabilité dans Flask 3.0.3 est identifiée comme faible, mais sans version corrigée déclarée. Les données fournies ne permettent pas de garantir la sécurité. Une revue humaine est nécessaire.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "no_known_match_is_not_security_guarantee": true,
  "summary": "OSV version queries; partial results remain visible."
 },
 "analyzer": "3.03",
 "authorizes_execution": false,
 "evidence_ids": [
  "GHSA-68rp-wp8r-4726",
  "GHSA-9hjg-9r4m-mvj7",
  "GHSA-gc5v-m9x4-r6x2",
  "PYSEC-2026-1872",
  "PYSEC-2026-2151",
  "PYSEC-2026-2275"
 ],
 "facts": {
  "database_as_of": "2026-10-21T15:22:56.089850+00:00",
  "evidence_ids": [
   "GHSA-68rp-wp8r-4726",
   "GHSA-9hjg-9r4m-mvj7",
   "GHSA-gc5v-m9x4-r6x2",
   "PYSEC-2026-1872",
   "PYSEC-2026-2151",
   "PYSEC-2026-2275"
  ],
  "findings": [
   {
    "aliases": [
     "CVE-2024-47081",
     "PYSEC-2026-1872"
    ],
    "dependency_path": [
     "PyPI:requests@2.32.3"
    ],
    "dependency_type": "DIRECT",
    "evidence_id": "GHSA-9hjg-9r4m-mvj7",
    "exploit_available": null,
    "exposure": null,
    "fixed_version": null,
    "fixed_versions_declared": [
     "2.32.4"
    ],
    "limitation": "Fixed events are ecosystem ranges, not a tested upgrade recommendation.",
    "package": "requests",
    "package_id": "PyPI:requests@2.32.3",
    "risk_score": null,
    "severity": "MODERATE",
    "severity_vectors": [
     {
      "score": "CVSS:3.1/AV:N/AC:H/PR:N/UI:R/S:U/C:H/I:N/A:N",
      "type": "CVSS_V3"
     }
    ],
    "version": "2.32.3",
    "vulnerability": "GHSA-9hjg-9r4m-mvj7"
   },
   {
    "aliases": [
     "CVE-2026-25645",
     "PYSEC-2026-2275"
    ],
    "dependency_path": [
     "PyPI:requests@2.32.3"
    ],
    "dependency_type": "DIRECT",
    "evidence_id": "GHSA-gc5v-m9x4-r6x2",
    "exploit_available": null,
    "exposure": null,
    "fixed_version": null,
    "fixed_versions_declared": [
     "2.33.0"
    ],
    "limitation": "Fixed events are ecosystem ranges, not a tested upgrade recommendation.",
    "package": "requests",
    "package_id": "PyPI:requests@2.32.3",
    "risk_score": null,
    "severity": "MODERATE",
    "severity_vectors": [
     {
      "score": "CVSS:3.1/AV:L/AC:H/PR:L/UI:R/S:U/C:N/I:H/A:N",
      "type": "CVSS_V3"
     }
    ],
    "version": "2.32.3",
    "vulnerability": "GHSA-gc5v-m9x4-r6x2"
   },
   {
    "aliases": [
     "CVE-2024-47081",
     "GHSA-9hjg-9r4m-mvj7"
    ],
    "dependency_path": [
     "PyPI:requests@2.32.3"
    ],
    "dependency_type": "DIRECT",
    "evidence_id": "PYSEC-2026-1872",
    "exploit_available": null,
    "exposure": null,
    "fixed_version": null,
    "fixed_versions_declared": [
     "2.32.4"
    ],
    "limitation": 
… (truncated for reading; full facts in calibration-facts.json)
```

</details>

## 18. 3.04 · primary · id `c0f9e045-9e24-4f27-8ce0-9ebce4ded691`

**Explanation** (idp-qwen3-iac-305:contract-v2-q4_k_m):

> Aucune différence structurelle n'a été détectée entre les configurations. Le résultat montre que les configurations sont identiques, sans preuve d'ajustement non autorisé. Une revue humaine est nécessaire pour valider l'absence de changement.

<details><summary>Engine facts</summary>

```json
{
 "adapter_field_mapping": {
  "destination_field": "change_approval_known",
  "reason": "Existing broad credential-key guard; boolean meaning preserved",
  "source_field": "change approval indicator"
 },
 "analysis": {
  "limitations": [
   "Differences need owner adjudication; approved/ignored paths are exact JSON Pointers supplied by the operator"
  ],
  "misconfiguration": null,
  "summary": "Structural differences, not proof of unauthorized change."
 },
 "analyzer": "3.04",
 "authorizes_execution": false,
 "evidence_ids": [],
 "facts": {
  "change_approval_known": false,
  "changes": [],
  "drift_detected": false,
  "drift_score": null,
  "evidence_ids": [],
  "reference_version": "demo-reference",
  "severity": "UNKNOWN",
  "violations": []
 },
 "status": "ok",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules"
 }
}
```

</details>

## 19. 3.05 · primary · id `3f2765a5-ee2a-4089-be30-3443d69e5823`

**Explanation** (idp-qwen3-iac-305:contract-v2-q4_k_m):

> Le résultat indique une configuration incorrecte liée à un SSH public détecté. Cette détection est basée sur la règle « public_ssh » et est confirmée par le moteur déterministe. Une revue humaine est nécessaire pour valider l'impact.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "findings": [
   {
    "resource": "ssh",
    "rule": "public_ssh"
   }
  ],
  "unsupported_or_missing": []
 },
 "decision": "misconfiguration",
 "limitations": [
  "Bounded analyzer for normalized security-group and storage resources only; not a complete IaC scanner."
 ],
 "required": [],
 "status": "computed"
}
```

</details>

## 20. 3.06 · primary · id `6fc503e2-d055-4cca-b6cd-931eeacd811e`

**Explanation** (idp-qwen3-iac-305:contract-v2-q4_k_m):

> Le résultat montre que la ligne 11 de demo/app.py n'est pas couverte par les tests, malgré une modification. Cela indique une lacune de couverture pour une ligne modifiée. Une revue humaine est nécessaire pour évaluer l'impact.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "missing_coverage_files": [],
  "uncovered_changed_lines": {
   "demo/app.py": [
    11
   ]
  }
 },
 "decision": "coverage_gaps",
 "limitations": [
  "Executable-line coverage does not prove assertion quality."
 ],
 "required": [],
 "status": "computed"
}
```

</details>

## 21. 3.03 · unpinned · id `9942bb75-5883-43a5-9020-5c76db9f5570`

**Explanation** (idp-qwen3-iac-305:contract-v2-q4_k_m):

> Le résultat montre une absence de versions exactes pour les paquets 1_to_200_exact_version_packages. Cette lacune empêche une évaluation complète des vulnérabilités, malgré une analyse préalable. Une revue humaine est nécessaire pour valider les données manquantes.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "missing": [
   "1_to_200_exact_version_packages"
  ]
 },
 "analyzer": "3.03",
 "authorizes_execution": false,
 "evidence_ids": [],
 "facts": {},
 "historical_osv_snapshots": [],
 "security_as_of": "historical snapshots only",
 "status": "needs_data",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules"
 }
}
```

</details>

## 22. 3.04 · changed · id `269add6b-7eb8-4d1e-8d4a-2d7cdcb1bbfa`

**Explanation** (idp-qwen3-iac-305:contract-v2-q4_k_m):

> L'analyse révèle une différence structurelle au chemin "/replicas" (observé : 1, attendu : 3), sans validation d'approbation. Cette divergence n'implique pas de modification non autorisée, car l'approbation n'est pas confirmée et doit être revue par l'opérateur.

<details><summary>Engine facts</summary>

```json
{
 "adapter_field_mapping": {
  "destination_field": "change_approval_known",
  "reason": "Existing broad credential-key guard; boolean meaning preserved",
  "source_field": "change approval indicator"
 },
 "analysis": {
  "limitations": [
   "Differences need owner adjudication; approved/ignored paths are exact JSON Pointers supplied by the operator"
  ],
  "misconfiguration": null,
  "summary": "Structural differences, not proof of unauthorized change."
 },
 "analyzer": "3.04",
 "authorizes_execution": false,
 "evidence_ids": [
  "DRIFT-001"
 ],
 "facts": {
  "change_approval_known": false,
  "changes": [
   {
    "approved": false,
    "authorized": null,
    "evidence_id": "DRIFT-001",
    "expected": 3,
    "expected_present": true,
    "observed": 1,
    "observed_present": true,
    "path": "/replicas"
   }
  ],
  "drift_detected": true,
  "drift_score": null,
  "evidence_ids": [
   "DRIFT-001"
  ],
  "reference_version": "demo-reference",
  "severity": "UNKNOWN",
  "violations": []
 },
 "status": "ok",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules"
 }
}
```

</details>

## 23. 3.05 · scoped · id `28182276-f975-456c-be5c-4eaf7d1156c6`

**Explanation** (idp-qwen3-iac-305:contract-v2-q4_k_m):

> Le résultat ne montre pas de violation de configuration détectée. Aucune anomalie n'est identifiée dans le scénario SSH restreint, conformément aux faits fournis.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "findings": [],
  "unsupported_or_missing": []
 },
 "decision": "no_scoped_violation",
 "limitations": [
  "Bounded analyzer for normalized security-group and storage resources only; not a complete IaC scanner."
 ],
 "required": [],
 "status": "computed"
}
```

</details>

## 24. 4.02 · primary · id `f8ea3e04-082e-4f19-a7c6-86cf0399dab2`

**Explanation** (idp-qwen3-anomaly-403:nab-v1-q4_k_m):

> Le moteur déterministe identifie des dépendances bloquantes (release, test) sans preuve de blocage observé. La propagation du risque est calculée, mais son impact sur l'échec downstream n'est pas confirmé. Une revue humaine est nécessaire.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "missing": [
   "timestamped_dependency_snapshots_with_outcomes",
   "independent_test_for_classical_vs_GNN"
  ],
  "summary": "Potential reachability and observed blocking are distinct from predicted failure."
 },
 "analyzer": "4.02",
 "authorizes_execution": false,
 "evidence_ids": [],
 "facts": {
  "deterministic_propagation": {
   "authorizes_execution": false,
   "data": {
    "blocked_by_hard_dependencies": [
     "release",
     "test"
    ],
    "observed_unhealthy": [],
    "owners": {
     "release": "ops",
     "test": "qa"
    },
    "potentially_affected": [
     "release",
     "test"
    ],
    "unknown_edges": []
   },
   "decision": "propagated",
   "limitations": [
    "Potential reachability is not confirmed impact; blocking depends on supplied edge semantics and cache validity."
   ],
   "required": [],
   "status": "computed"
  },
  "downstream_failure_probability": null,
  "evidence_ids": [],
  "gnn_comparison": "not_executed_no_admissible_labeled_snapshots",
  "propagated_risk_score": null
 },
 "status": "needs_data",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules"
 }
}
```

</details>

## 25. 4.03 · primary · id `fc9817f7-17a4-4867-9b22-3b09decb6353`

**Explanation** (idp-qwen3-anomaly-403:nab-v1-q4_k_m):

> Le résultat montre un écart marqué (MAD = 1.0) au-dessus du seuil (4.4478), avec une valeur de 30.0 contre une médiane de 10.0. Cela déclenche un signal d’anomalie, mais ne confirme pas une cause ou une action.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "MAD": 1.0,
  "eligible_count": 6,
  "excluded": [],
  "median": 10.0,
  "threshold": 4.4478,
  "value": 30.0
 },
 "decision": "anomaly_signal",
 "limitations": [
  "Deviation signal, not a failure probability; persistence and seasonal validation remain required."
 ],
 "required": [],
 "status": "computed"
}
```

</details>

## 26. 4.04 · primary · id `a5854e67-0914-4514-88c4-178a3ed4874c`

**Explanation** (idp-qwen3-anomaly-403:nab-v1-q4_k_m):

> Le résultat montre que sur 2 builds, aucun échec a été enregistré, avec une durée médiane de 6 minutes. Une annulation est signalée, mais les données ne permettent pas de conclure sur la performance à grande échelle.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "cohorts": {
   "build": {
    "count": 2,
    "failure_rate_excluding_cancelled": 0.0,
    "median_duration_min": 6.0,
    "statuses": {
     "cancelled": 1,
     "success": 1
    }
   }
  },
  "excluded": [],
  "other_counts": {}
 },
 "decision": "descriptive",
 "limitations": [
  "Descriptive analysis; no large-scale throughput or causal trend claim."
 ],
 "required": [],
 "status": "computed"
}
```

</details>

## 27. 4.09 · primary · id `7ac63046-77a5-424d-8357-c98304ceecf1`

**Explanation** (idp-qwen3-anomaly-403:nab-v1-q4_k_m):

> Le résultat montre que la chaîne séquentielle 'build → test → release' est critique, avec une durée minimale de 21 minutes et un slack nul pour chaque étape. Cela indique que chaque phase est essentielle et ne peut être décalée sans ralentir le processus.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "duration_min": 21.0,
  "path": [
   "build",
   "test",
   "release"
  ],
  "slack_min": {
   "build": 0.0,
   "release": 0.0,
   "test": 0.0
  }
 },
 "decision": "critical_path",
 "limitations": [
  "DAG model assumes no resource contention."
 ],
 "required": [],
 "status": "computed"
}
```

</details>

## 28. 4.02 · soft · id `c3bf0eb9-942e-4665-8f4d-fca7c9e8b618`

**Explanation** (idp-qwen3-anomaly-403:nab-v1-q4_k_m):

> Le moteur déterministe a identifié une propagation de risque sans confirmation de l'impact réel. Les données nécessaires pour évaluer les dépendances ou comparer GNN et approches classiques sont manquantes.

<details><summary>Engine facts</summary>

```json
{
 "analysis": {
  "missing": [
   "timestamped_dependency_snapshots_with_outcomes",
   "independent_test_for_classical_vs_GNN"
  ],
  "summary": "Potential reachability and observed blocking are distinct from predicted failure."
 },
 "analyzer": "4.02",
 "authorizes_execution": false,
 "evidence_ids": [],
 "facts": {
  "deterministic_propagation": {
   "authorizes_execution": false,
   "data": {
    "blocked_by_hard_dependencies": [],
    "observed_unhealthy": [],
    "owners": {
     "release": "ops",
     "test": "qa"
    },
    "potentially_affected": [
     "release",
     "test"
    ],
    "unknown_edges": []
   },
   "decision": "propagated",
   "limitations": [
    "Potential reachability is not confirmed impact; blocking depends on supplied edge semantics and cache validity."
   ],
   "required": [],
   "status": "computed"
  },
  "downstream_failure_probability": null,
  "evidence_ids": [],
  "gnn_comparison": "not_executed_no_admissible_labeled_snapshots",
  "propagated_risk_score": null
 },
 "status": "needs_data",
 "status_label": "prototype",
 "validation": {
  "attempts": 0,
  "numbers_ok": true,
  "references_ok": true,
  "schema_ok": true,
  "source": "rules"
 }
}
```

</details>

## 29. 4.03 · normal · id `14fd7df4-bc9f-43e6-8154-c24b8300685d`

**Explanation** (idp-qwen3-anomaly-403:nab-v1-q4_k_m):

> Le résultat montre que la valeur observée (10.0) est dans la baseline, avec un MAD de 1.0 et une médiane de 10.0. L'analyse confirme une absence d'anomalie, car la valeur est en dessous du seuil de 4.4478.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "MAD": 1.0,
  "eligible_count": 6,
  "excluded": [],
  "median": 10.0,
  "threshold": 4.4478,
  "value": 10.0
 },
 "decision": "within_baseline",
 "limitations": [
  "Deviation signal, not a failure probability; persistence and seasonal validation remain required."
 ],
 "required": [],
 "status": "computed"
}
```

</details>

## 30. 4.04 · failure · id `9030c008-0f12-46f5-8259-338f399dcfb5`

**Explanation** (idp-qwen3-anomaly-403:nab-v1-q4_k_m):

> Le résultat montre une fréquence d'échec de 50 % dans les 3 builds, avec une durée médiane de 10 minutes. Cela indique une instabilité dans les builds, mais une revue humaine est nécessaire.

<details><summary>Engine facts</summary>

```json
{
 "authorizes_execution": false,
 "data": {
  "cohorts": {
   "build": {
    "count": 3,
    "failure_rate_excluding_cancelled": 0.5,
    "median_duration_min": 10,
    "statuses": {
     "cancelled": 1,
     "failed": 1,
     "success": 1
    }
   }
  },
  "excluded": [],
  "other_counts": {}
 },
 "decision": "descriptive",
 "limitations": [
  "Descriptive analysis; no large-scale throughput or causal trend claim."
 ],
 "required": [],
 "status": "computed"
}
```

</details>

