# Architecture hybride — quatre analyseurs consultatifs

[FAIT] Statut **prototype**, aucune exécution déclenchée. Collecte et calculs
par code ; explications facultatives via `analysis_framework` ; schéma,
références, quantités puis repli contrôlé. Aucun fine-tuning.

| ID | Moteur de faits réutilisé | Explication / limite |
|---|---|---|
| 4.09 | `cicd_critical_path.algorithm` → `delivery_agents.operations.critical` | DAG sans concurrence de ressources ; scénarios hypothétiques |
| 3.06 | `change_coverage` → `delivery_agents.operations.compute` | couverture des lignes exécutables, pas qualité des assertions |
| 1.01 | pickle train-only figé + helpers TF-IDF existants | suggestion de passage, F1 val 0,507 / CV 0,250 |
| 1.04 | `delivery_agents.operations.compute('1.04')` | contradiction observable, causes possibles non confirmées |

[FAIT] Fonctions publiques dans `service.py` : `analyze`, `analyze_critical_path`,
`analyze_change_coverage`, `analyze_failure_excerpt`, `analyze_flaky_test`.
Même contrat pour toutes, `authorizes_execution=false`, exceptions traitées.
Sans `LLM_MODEL` ni client explicite : règles/gabarit, pas de sélection implicite.
Un client explicite permet la comparaison de modèles sans changer les faits.

```powershell
python -m hybrid_analyzers.run_tests
python -m hybrid_analyzers.cli --analyzer 1.01 --input observations.json --rules-only
```

[FAIT] 4.09 collecte jusqu'aux dix derniers runs réussis demandés, exclut les
forks et workflows différents, exige les timings de tous les jobs, médiane des
maxima de chaque matrix par run. Statistiques médiane/min/max/écart-type ; faible
confiance si moins de trois mesures ou workflows exclus. Cache et rate limit
réutilisés. L'adaptateur de noms relie uniquement une correspondance unique
entre noms de matrix observés et axes YAML originaux ; aucune durée inventée.
Workflow dynamique, réutilisable non développé ou noms ambigus : needs_data.

[FAIT] 3.06 lit un vrai `git diff -U0` et un rapport existant. Couverture JSON,
Cobertura, JaCoCo, LCOV réutilisés. Les lignes absentes des ensembles exécutables
d'un fichier connu sont rapportées comme non exécutables, sous réserve que le
rapport énumère complètement les lignes exécutables. Fichier absent : needs_data.
Suppression seule ou aucun changement exécutable : needs_data. Révision de
couverture non prouvée si le rapport n'est pas lié au SHA. Imports des tests
inspectés (au plus 200), pas de garantie d'exécution. LLM uniquement pour gaps.
Code de test proposé : `ast.parse` uniquement, jamais exécution.

[FAIT] 1.01 charge uniquement les bytes locaux de SHA256 vérifié, puis vérifie
le hash de `train.jsonl`. Aucun réentraînement ni lecture du test. Le premier
passage conserve le bloc contigu de la baseline mesurée ; les suivants sont
les lignes scorées, sans doublon. Scores non calibrés. Plafond : 12 000 caractères,
refus au-delà, pas de troncature implicite. Liste de familles documentée dans
`failure_excerpt.FAMILIES` : hypothèses uniquement, aucun label appris.
En cas d'indisponibilité, les règles actuelles sont appelées seulement si les
observations horodatées sont fournies ; sinon needs_data. Aucun span inventé.

[FAIT] 1.04 exige **trois reruns** minimum par groupe identique
(test, commit, environnement, artefact, seed, ordre), datés et disponibles à la
décision. Ces conditions sont celles fournies, pas toutes les conditions cachées.
`flaky_observed`, `stable_observed`, `needs_data` sont dans les faits ; le statut
externe garde le contrat ok/needs_data/error. Sans citation justifiant une piste :
indeterminate. Même une citation valide ne confirme pas la cause.

[FAIT] Les schémas 4.09, 1.01 et 1.04 résident dans leurs nouveaux modules.
3.06 réutilise le schéma existant avec des champs facultatifs en mémoire ;
aucun schéma sur disque modifié. Les validations de domaine existantes 3.06/4.09
sont importées et complétées. Le service journalise aussi le contrat final,
notamment le repli 1.01 renommé rules.

## Branchement proposé, non appliqué

[FAIT] `api_extension.py` utilise la file SQLite, le contrôle d'accès et le
worker existants. Pas de second serveur ni file parallèle. Timeouts GitHub/git
et LLM finis, annulation coopérative entre opérations ; **pas de garantie de
deadline globale stricte** pour un grand dépôt. La collecte peut cumuler des
opérations git. Le client doit être propre à chaque analyse. Couverture confinée
au dépôt configuré via `IDP_ANALYSIS_REPO`.

[FAIT] Le panneau se place après « Accès local » : mêmes conventions HTML/JS,
token déjà en mémoire, résultats consultatifs, preuves dépliables, états attente,
erreur et résultat. Aucun HTML issu des logs interprété. Le diff ajoute les
mixins, le branchement du worker et un script ; CSP autorise les scripts locaux.

```powershell
python -m hybrid_analyzers.prepare_diff --out artifacts/hybrid-architecture-review
```

[FAIT] Les modifications de `platform_lab/api.py` et
`platform_lab/dashboard.html` nécessitent l'accord préalable ; aucun diff appliqué.
Sans cet accord, les tests handler/file sont exécutés en mémoire, **pas un
bout en bout sur l'application ni dans un vrai navigateur**.

## Démonstration de couverture bloquée sans paquet

[FAIT] Aucun paquet installé par l'agent. Paquet vérifié : coverage 7.10.7,
Python >=3.9, source officielle https://pypi.org/pypi/coverage/7.10.7/json.
Commande proposée dans un environnement créé dans le dépôt :

```powershell
python -m venv .venv-hybrid-demo
.\.venv-hybrid-demo\Scripts\python.exe -m pip install coverage==7.10.7
```

[FAIT] Les versions déjà utilisées sont consignées dans le rapport ; ne pas
changer l'environnement de l'application pour cette démonstration. Après
installation choisie par l'utilisateur, exécuter coverage depuis le mini-dépôt
avec ce Python absolu, puis fournir le JSON réel. Ne pas écrire le rapport à
la main. Script de préparation reproductible, dans un **nouveau** dossier :

```powershell
python -m hybrid_analyzers.prepare_coverage_demo --out artifacts/coverage-demo-reproduction
```
