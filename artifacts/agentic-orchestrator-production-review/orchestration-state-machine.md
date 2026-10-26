# États et transitions

La machine persistée existante comprend `RUNNING`, `WAITING_APPROVAL`,
`WAITING_RESULTS`, `COMPLETED`, `PARTIAL`, `BLOCKED`, `TIMED_OUT` et
`CANCELLED`. Les étapes portent aussi `PENDING`, `REQUESTING`, `SUCCEEDED`,
`FAILED` et `SKIPPED`. Cette revue conserve ces états pour éviter une
migration des historiques.

```mermaid
stateDiagram-v2
  [*] --> RUNNING: POST explicite
  RUNNING --> WAITING_APPROVAL: preuves admissibles
  RUNNING --> BLOCKED: aucune preuve utilisable
  WAITING_APPROVAL --> REQUESTING: POST autorisé
  REQUESTING --> WAITING_RESULTS: soumission enregistrée
  WAITING_RESULTS --> PARTIAL: résultat admis et lacunes
  WAITING_RESULTS --> COMPLETED: résultats admis sans lacune
  WAITING_RESULTS --> BLOCKED: aucun résultat admis
  RUNNING --> TIMED_OUT: budget écoulé
  WAITING_APPROVAL --> CANCELLED: POST explicite
```

L'évaluation se produit au moment de la synthèse, après lecture des résultats
existants. Un GET ne déclenche ni collecte ni analyse. Les futures phases
`COLLECTING`, `VALIDATING_EVIDENCE`, `EVALUATING` et `REVISING` nécessiteraient
un modèle de persistance et une migration à examiner séparément.
