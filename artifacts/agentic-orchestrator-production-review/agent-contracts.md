# Contrats des agents

| Rôle | Modèle Ollama | Capacités autorisées | Décision faisant autorité |
|---|---|---|---|
| Developer | `idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m` | 1.01, 1.02, 1.04, 1.07 | Outils et contrats de preuve |
| Investigation | `idp-qwen3-code-localization-base:q4_k_m` | 2.01, 2.02, 2.03, 2.08 | Politique, références et analyseurs |
| Security | `idp-qwen3-iac-305:contract-v2-q4_k_m` | 3.03, 3.04, 3.05, 3.06 | Scan, diff et règles |
| Delivery | `idp-qwen3-anomaly-403:nab-v1-q4_k_m` | 4.02, 4.03, 4.04, 4.09 | Graphes et statistiques |

Le contrat actuel de chaque étape est `InvestigationStep` : rôle, analyseur,
événement, preuves, résultat, état, durée et dépendances. La nouvelle
évaluation retourne `step`, `agent_role`, `capability_id`, `status`, les cinq
contrôles, les `evidence_ids` admis, le digest et
`authorizes_execution=false`. Un résultat refusé ne reçoit aucune citation
promue ni aucun digest promu.

`ACCEPTED` signifie uniquement que l'identité de l'analyse, les citations,
les contrats et le digest concordent. Le champ
`semantic_review_required=true` est systématique. Une conclusion causale
ou une recommandation reste soumise à une vérification humaine.
