# Architecture cible

```mermaid
flowchart LR
  G[GitHub Actions, lecture seule] --> C[Collecteur borné]
  C --> P[PipelineRun / JobRun / CIImport]
  P --> E[Artifact et contrats versionnés]
  E --> V[SHA-256, contexte, propriétaire]
  V --> S[Supervisor déterministe]
  S --> D[Agent développeur]
  S --> I[Agent investigation]
  S --> Q[Agent sécurité]
  S --> L[Agent livraison]
  D --> X[Analyseurs existants]
  I --> X
  Q --> X
  L --> X
  X --> R[Évaluateur indépendant]
  R --> H[Synthèse et revue humaine]
```

Le Supervisor détient les permissions, les budgets, les transitions et la
persistance. Chaque rôle voit uniquement ses quatre capacités. Les moteurs
existants calculent ; les modèles Ollama peuvent ordonner et expliquer les
résultats autorisés. Le conseil LLM ne soumet jamais une analyse.

L'implémentation de cette revue ajoute `supervisor/evaluation.py`. Elle
réévalue les artefacts liés au pipeline, compare les identifiants de preuves
et les digests, puis expose `agent_results`, `evaluation_summary` et
`evidence_matrix` dans la synthèse. L'état terminal dépend désormais du
nombre de résultats effectivement admis. Les données de collecte refusées,
manquantes ou erronées restent séparées.

Le parallélisme entre rôles et une machine à états plus fine sont prévus pour
une itération ultérieure : le Supervisor actuel fonctionne séquentiellement
dans une transaction Django et aucune exécution parallèle n'est revendiquée.
