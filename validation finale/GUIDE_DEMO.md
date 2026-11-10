# Guide de démonstration finale

## Préparation

1. Démarrer le backend WSL décrit dans `devops_portal/README-local-demo.md`.
2. Vérifier le service :

   ```powershell
   & .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py check_local_readiness --network
   ```

3. Lancer une seule instance du portail :

   ```powershell
   .\devops_portal\start_local.ps1
   ```

4. Ouvrir `http://127.0.0.1:8006`, se connecter, associer le jeton backend
   personnel sans jamais l'afficher.
5. Préparer le dépôt de démonstration et le commit `regression`.

## Scénario à montrer

1. Ouvrir le pipeline lié à `regression`.
2. Montrer l'`AssertionError` du `JOB_LOG` et les jobs suivants `SKIPPED`.
3. Ouvrir les preuves rattachées au pipeline.
4. Lancer `2.02` avec les `OBSERVATIONS` disponibles.
5. Montrer décision, références de preuves et explication.
6. Montrer un cas préparé `WAITING_DATA` ou `needs_data` pour prouver que le
   système s'abstient lorsque les preuves manquent.
7. Souligner qu'il n'existe pas de correction automatique.

## LLM advisor : seulement si prêt

Le LLM propose un ordre parmi des identifiants déjà autorisés. Un modèle absent
ou une réponse invalide déclenche le repli déterministe : c'est le comportement
attendu, pas un succès à simuler.

## Plan de secours

| Incident | Réponse |
|---|---|
| Backend indisponible | Montrer captures, flux et résultats de tests. |
| Ollama absent | Montrer le repli déterministe. |
| Jeton refusé | Ne pas afficher de secret ; expliquer la séparation des accès. |
| Migration en erreur | Ne pas migrer en direct ; utiliser la capture préparée. |

## Vérifications préalables

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py test workflow console delivery --settings=delivery.review_settings -v 2
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py makemigrations --check --dry-run --settings=delivery.review_settings
```
