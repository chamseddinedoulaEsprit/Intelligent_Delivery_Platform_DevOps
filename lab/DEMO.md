# Démonstration manuelle devant le professeur

Le traitement réel d’un vote et les diagnostics se présentent séparément. `lab.presentation` exécute de nouveaux appels Llama sur des preuves archivées : ce n’est pas une nouvelle panne Docker ni un nouveau test indépendant. Les rapports précédents sont conservés.

## 1. Préparer Ubuntu

Depuis PowerShell :

```powershell
wsl -d Ubuntu
```

Toutes les commandes suivantes sont **dans Ubuntu / bash** :

```bash
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
export IDP_LAB_BATCH="demo-$(date -u +%Y%m%dT%H%M%SZ)"
echo "$IDP_LAB_BATCH"
.venv-wsl/bin/python --version
docker compose version
docker compose -p idp-voting-lab -f lab/compose.json ps
bash lab/start_ollama_local.sh
ollama list
mkdir -p "lab/results/$IDP_LAB_BATCH"
```

Garder ce terminal pour les tests et diagnostics. Le Python Linux existe déjà ; utiliser `.venv-wsl/bin/python`. Si les services sont arrêtés, les redémarrer avec les images locales :

```bash
docker compose -p idp-voting-lab -f lab/compose.json up -d --no-build --pull never --wait
```

Si les images manquent, `.venv-wsl/bin/python -m lab.controller start` les construit et démarre les services. Cela prend plus de temps. Le contrôleur doit avoir été préparé comme expliqué dans [README.md](README.md).

## 2. Montrer un vrai vote

Ouvrir côte à côte [Vote](http://localhost:18080) et [Résultats](http://localhost:18081).

Dans un **deuxième terminal Ubuntu**, revenir dans le même répertoire, puis :

```bash
docker compose -p idp-voting-lab -f lab/compose.json logs -f --tail 20 vote worker result
```

Cliquer sur un choix dans Vote. Le worker affiche le traitement et le graphique se met à jour. Un cookie identifie le votant : revoter depuis le même navigateur peut modifier un vote existant. Utiliser une nouvelle session privée pour ajouter un autre votant. `Ctrl+C` arrête seulement le suivi des logs.

Dans le premier terminal, vérifier le parcours avec un nouveau votant unique :

```bash
.venv-wsl/bin/python -m lab.controller verify > "lab/results/$IDP_LAB_BATCH/verify-console.json"
echo "Code de sortie : $?"
cat "lab/results/$IDP_LAB_BATCH/verify-console.json"
```

Attendre `status: passed`, `redis_queued_vote`, `worker_processing`, `database_vote: a` et `socket_scores`. Le vérificateur suspend brièvement le worker pour observer la file, puis le relance. Une file vide en fonctionnement normal peut simplement signifier que le worker a déjà consommé le vote.

Pour consulter Redis et PostgreSQL manuellement :

```bash
docker compose -p idp-voting-lab -f lab/compose.json exec -T redis redis-cli PING
docker compose -p idp-voting-lab -f lab/compose.json exec -T redis redis-cli LRANGE votes 0 -1
docker compose -p idp-voting-lab -f lab/compose.json exec -T db psql -U postgres -c 'SELECT vote, COUNT(*) FROM votes GROUP BY vote;'
```

## 3. Exécuter Llama en direct

Lister les cas disponibles puis comparer baseline, agent déterministe et Llama avec collecte fixe sur une configuration PostgreSQL incorrecte :

```bash
.venv-wsl/bin/python -m lab.presentation --list
set -o pipefail
.venv-wsl/bin/python -m lab.presentation --case pg-port --mode fixed | tee "lab/results/$IDP_LAB_BATCH/llama-fixed-console.log"
echo "Code de sortie : $?"
```

Le terminal montre les sources et IDs fournis, les appels réels à Ollama, la catégorie, la justification, les preuves citées, les erreurs et la durée. La référence attendue est révélée après le diagnostic. `passed` indique une réponse validée automatiquement ; la comparaison avec la référence est séparée, et la justification demande une revue humaine. Code 2 : réponse incorrecte ou rejetée. Montrer cet échec sans le remplacer par un résultat historique.

Les nouveaux fichiers sont dans `lab/results/<demo>/presentation/<UUID>/`. `fixed.json` ou `adaptive.json` contient la réponse complète et les traces d’outils/API. `source-integrity.json` contrôle que les preuves restent identiques. L’affichage avance par phase ; le JSON final apparaît à la fin de l’appel, sans diffusion token par token.

Pour montrer les outils choisis par le modèle, lancer ensuite, **sans exécution concurrente** :

```bash
.venv-wsl/bin/python -m lab.presentation --case redis-index --mode adaptive | tee "lab/results/$IDP_LAB_BATCH/llama-adaptive-console.log"
```

Pour montrer ses limites avec des preuves insuffisantes :

```bash
.venv-wsl/bin/python -m lab.presentation --case passed-tests-missing-runtime --mode fixed | tee "lab/results/$IDP_LAB_BATCH/ambigu-console.log"
```

La référence de ce cas est `unknown`, mais le modèle peut se tromper. La campagne précédente n’a pas validé la collecte fixe sur les trois cas ambigus. Ne pas présenter une abstention comme garantie. Prévoir le chargement puis jusqu’au délai de diagnostic configuré (180 s). La durée mesurée auparavant ne garantit pas celle de la prochaine démonstration.

## 4. Injecter une panne réelle et restaurer

Cette séquence arrête le worker du laboratoire. Exécuter dans un seul terminal, sans autre suite ou vérification concurrente. Le sous-shell restaure à sa sortie, y compris après une interruption normale :

```bash
(
  trap '.venv-wsl/bin/python -m lab.controller restore --check-app' EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  .venv-wsl/bin/python -m lab.controller inject --scenario worker-stop --split evaluation &&
  .venv-wsl/bin/python -m lab.controller run &&
  .venv-wsl/bin/python -m lab.controller diagnose
)
.venv-wsl/bin/python -m lab.controller verify
```

`run` exécute la pipeline et les diagnostics déterministes ; `diagnose` permet de les afficher. L’échec de la pipeline injectée est attendu. La restauration réussie et le nouveau parcours applicatif réussi sont des preuves distinctes. Conserver le `run_id` affiché : étapes, diagnostics et `restoration.json` sont dans `lab/runs/<run_id>/`. Ce `diagnose` n’est pas le nouveau diagnostic Llama, montré séparément à l’étape 3.

Le trap ne protège pas d’une fermeture forcée de WSL ou d’un arrêt de la machine. Après une interruption, exécuter `.venv-wsl/bin/python -m lab.controller restore --check-app`, puis `verify`. Après recréation d’un conteneur, relancer `logs -f` pour reprendre le suivi.

## 5. Tester l’ensemble et présenter les résultats

Avant la présentation, pour rejouer les neuf scénarios avec leurs restaurations automatiques :

```bash
.venv-wsl/bin/python -m lab.controller start
.venv-wsl/bin/python -m lab.controller verify
.venv-wsl/bin/python -m lab.controller suite --split evaluation
.venv-wsl/bin/python -m lab.evidence_validate
```

La suite prend plusieurs minutes et perturbe temporairement l’application ; la finir avant la démonstration navigateur. `source_only` signifie validation/restauration de fichiers, sans validation Docker. Les tests logiciels de `evidence_validate` ne mesurent pas la qualité du modèle.

Ouvrir [le rapport final](results/evidence-20261002/sealed/REPORT.md) et [cases.csv](results/evidence-20261002/sealed/cases.csv) dans VS Code ou un tableur. Sur les 16 instances contrôlées, selon le critère accepté et correct : baseline 10/16, agent déterministe 10/16, Llama adaptatif 9/16, Llama avec collecte fixe 10/16. Ce petit lot ne permet pas de conclure à une supériorité de l’IA. La revue humaine et les gains métier ne sont pas mesurés. Qwen reste suspendu pour le diagnostic principal.

Déroulé conseillé : vote et logs, vérification Redis/worker/PostgreSQL/Socket.IO, diagnostic fixe, éventuellement diagnostic adaptatif, puis rapport et exemple d’échec. Réserver l’injection et la suite complète à une répétition préalable ou une séance plus longue. Les pages Vote/Résultats affichent l’application ; les diagnostics sont visibles dans le terminal et les JSON, sans dashboard automatique entre les deux.
