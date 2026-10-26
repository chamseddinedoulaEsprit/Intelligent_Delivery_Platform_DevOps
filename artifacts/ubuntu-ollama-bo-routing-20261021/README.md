# Routage des quatre profils BO vers Ollama Ubuntu

Cette proposition conserve l’architecture existante : portail Django, Evidence Layer, Workflow Events, Supervisor, backend 8005 et moteurs spécialisés. Elle remplace uniquement le routage LLM unique par quatre profils consultatifs.

| BO / rôle | Modèle Ollama Ubuntu | Capacités sélectionnées |
|---|---|---|
| BO1 / developer | `idp-qwen3-incident-retrieval-107:gitbugs-v3-q4_k_m` | 1.01, 1.02, 1.04, 1.07 |
| BO2 / investigation | `idp-qwen3-code-localization-base:q4_k_m` | 2.01, 2.02, 2.03, 2.08 |
| BO3 / security | `idp-qwen3-iac-305:contract-v2-q4_k_m` | 3.03, 3.04, 3.05, 3.06 |
| BO4 / delivery | `idp-qwen3-anomaly-403:nab-v1-q4_k_m` | 4.02, 4.03, 4.04, 4.09 |

Les profils peuvent sélectionner ou prioriser uniquement les identifiants autorisés de leur BO. Les règles, modèles ML, statistiques, graphes, OSV, diff et chemin critique restent responsables des calculs et des faits. Une réponse LLM n’autorise aucune exécution.

Le connecteur Ollama est limité à `http://localhost:11434` ou `http://127.0.0.1:11434`, ce qui correspond au service Ubuntu exposé localement. Aucun log métier, jeton ou preuve brute n’est envoyé lors du classement du Supervisor.

## Livrables

- `integration-proposee.diff` : diff complet pour le portail principal, non appliqué.
- `files-sha256.json` : empreintes avant/après des huit fichiers concernés.
- `test-report.md` : tests isolés et appels réels aux quatre modèles.
- `make_review.py` : génération reproductible du diff depuis la copie testée.

## Validation et application future

```powershell
git apply --check artifacts/ubuntu-ollama-bo-routing-20261021/integration-proposee.diff
git apply artifacts/ubuntu-ollama-bo-routing-20261021/integration-proposee.diff
```

L’application au portail principal doit être validée explicitement avant la seconde commande.
