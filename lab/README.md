Pour tester manuellement et présenter les résultats en direct : [DEMO.md](DEMO.md), avec le parcours de vote, les logs, les diagnostics Llama et les restaurations.

La nouvelle iteration avec preuves explicites et variantes Llama A/B : [EVIDENCE.md](EVIDENCE.md), [rapport separe](results/evidence-20261002/sealed/REPORT.md). Les 19 cas precedents deviennent des cas de developpement et de regression.

# Laboratoire local IDP / Docker Example Voting App

La politique LLM locale, les modèles installés et les commandes de comparaison sont décrits dans [OLLAMA.md](OLLAMA.md). Elle s’ajoute aux deux politiques actuelles. [Rapport Ollama séparé](results/llm-20261002/comparison/REPORT.md) ; campagnes antérieures conservées.

Exécuter le laboratoire dans **Ubuntu WSL**, avec le Docker Engine Linux de cette distribution et un environnement Python Linux distinct `.venv-wsl`. Le contrôleur possède les mutations/restaurations ; le diagnostic ne reçoit que des snapshots de preuves autorisées. Aucun compte cloud ni API payante. Rien n'est publié ni poussé.

**Rapports séparés :** [ancien rapport Windows](results/REPORT.md), conservé sans modification ; [nouvelle campagne WSL](results/wsl-20261002/REPORT.md). Le Docker Engine Linux et Compose sont interrogés depuis Ubuntu. Les anciennes restaurations `source_only` ne comptent pas comme validations Docker.

La campagne WSL du 2 octobre 2026 a exécuté `start`, `verify` et les neuf scénarios : six cas conteneurisés, six restaurations applicatives vérifiées, trois restaurations de fichiers seules, aucun scénario bloqué. Les défauts injectés ont produit les échecs attendus. Sur cette petite suite contrôlée, baseline 8/9, agent déterministe 9/9 ; aucune généralisation à la production. Les messages de transport Engine.IO sont conservés dans le rapport.

## Préparation reproductible

Depuis PowerShell, entrer dans Ubuntu : `wsl -d Ubuntu`. Puis, dans le shell Linux :

```bash
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
uname -s
python3 --version
docker version
docker compose version
python3 -m venv .venv-wsl
.venv-wsl/bin/python -m pip install -r lab/requirements.linux.lock.txt
export IDP_LAB_BATCH="wsl-$(date -u +%Y%m%dT%H%M%SZ)"
```

Le lock Linux correspond à Python 3.12. Pour un autre Python compatible, utiliser `lab/requirements.txt`, puis conserver les versions installées. Ne jamais utiliser `.venv/Scripts/python.exe` depuis WSL : ce serait le Python Windows. Le contrôleur enregistre `sys.platform` et `sys.executable` ; ses sous-processus utilisent ce même exécutable. L'environnement Windows historique reste distinct.

Le checkout `voting-app/` a été cloné séparément du kit. Commit utilisé : `63e9150ca17af4ed05880d4245e486481f73fcb4`, également conservé dans `provenance.json`. Pour recréer ce checkout s'il est absent :

```bash
git clone https://github.com/dockersamples/example-voting-app.git voting-app
git -C voting-app checkout --detach 63e9150ca17af4ed05880d4245e486481f73fcb4
.venv-wsl/bin/python -m lab.controller prepare
.venv-wsl/bin/python -m lab.controller doctor
```

Si le checkout existe déjà, exécuter seulement `prepare` puis `doctor`. `prepare` régénère les chemins de build pour Linux : ne pas réutiliser un `compose.json` préparé sous Windows.

`prepare` crée une copie possédée dans `lab/worktree/` et ne modifie pas le checkout upstream. Le seul adaptateur permanent remplace le host Redis constant par `IDP_REDIS_HOST`. Les autres changements sont injectés/restaurés par le contrôleur. Refus de préparation si une injection est active ; un worktree sans marqueur de propriété ne sera pas écrasé.

## Moteur Docker sélectionné

Le contrôleur utilise `docker` sans imposer de backend ni de socket Windows. Le contexte Docker et un éventuel `DOCKER_HOST` de l'environnement restent respectés. `doctor` conserve le contexte et son endpoint. Sur cette campagne, le moteur observé est Docker Engine 29.1.2, Linux amd64, et Compose v5.0.0. Les anciens messages Hyper-V appartiennent au rapport Windows historique.

Un refus `Wsl/Service/E_ACCESSDENIED` de la sandbox n'est pas un échec du moteur : les commandes doivent accéder à Ubuntu depuis le compte autorisé. Aucun réglage global de Docker, groupe utilisateur ou backend Windows n'est modifié par le laboratoire.

## Démarrer et vérifier

```bash
.venv-wsl/bin/python -m unittest test_regressions test_audit3 lab.test_lab -v
.venv-wsl/bin/python -m lab.controller start
.venv-wsl/bin/python -m lab.controller verify
.venv-wsl/bin/python -m lab.controller suite --split evaluation
```

Ports réservés au labo : vote `127.0.0.1:18080`, résultat `127.0.0.1:18081`. Redis et Postgres ne sont pas publiés sur l'hôte. Le serveur du kit sur 8000 est indépendant. Les ports ont été vérifiés libres lors de l'inspection ; `doctor` les revérifie. Compose signalera un conflit si un autre processus les prend entre-temps.

`verify` suspend brièvement le worker du laboratoire, soumet un vote unique et observe son payload dans la vraie liste Redis. Il relance le worker, retrouve son log pour ce voter, vérifie la ligne Postgres puis l'événement `scores` réellement émis par Socket.IO. Le redémarrage est aussi tenté en sortie d'erreur. Les parcours des scénarios et restaurations ne suspendent pas le worker. Le test utilise le serveur réel via polling ; il vérifie le flux consommé par l'UI, sans certifier le rendu visuel du navigateur.

Projet Compose fixe : `idp-voting-lab`. Volume : celui de ce projet seulement. `stop` exécute `compose down` sur ce projet, **sans `--volumes`**, sans prune. Les images et bases contiennent les versions upstream de cette application de démonstration ; ce laboratoire n'est pas une validation de leur adéquation à la production.

## Injecter, exécuter et restaurer

Les noms de scénarios appartiennent au contrôleur. Les vues de diagnostic portent seulement un UUID opaque ; elles ne contiennent pas le nom du scénario ni la référence attendue.

```bash
.venv-wsl/bin/python -m lab.controller inject --scenario redis-config --split evaluation
.venv-wsl/bin/python -m lab.controller run
.venv-wsl/bin/python -m lab.controller restore --check-app
```

Pour les appels séparés, `run` collecte le pipeline, calcule les adaptateurs et produit les deux diagnostics ; `restore` reste une action explicite. `evaluate` compare les diagnostics déjà produits. La commande `suite` produit automatiquement diagnostics, adaptateurs et restauration. Pour rejouer le diagnostic d'un run collecté : `.venv-wsl/bin/python -m lab.controller diagnose --run-id <UUID>`.

| Scénario contrôleur | Injection / effet recherché | Exécution | Restauration |
|---|---|---|---|
| `healthy` | Aucune mutation, référence applicative | `inject --scenario healthy`, puis `run` | `restore --check-app` |
| `bad-dependency` | `Flask==0.0.0` dans le worktree, échec de résolution lors du build | `inject --scenario bad-dependency`, puis `run` | `restore --check-app` ; requirements remis à l'identique, parcours sain vérifié |
| `failing-test` | Contrat Flask réel avec queue factice, assertion contrôlée toujours fausse | `inject --scenario failing-test`, puis `run` | `restore` ; aucune modification des services |
| `flaky-test` | Même code et environnement, séquence pseudo-aléatoire seed 34 dans un processus | `inject --scenario flaky-test`, puis `run` | `restore` ; nouvelle invocation reprend la séquence |
| `redis-config` | Host `missing-redis` du service vote | `inject --scenario redis-config`, puis `run` | `restore --check-app` |
| `worker-stop` | Worker arrêté après déploiement, vote soumis mais traitement absent | `inject --scenario worker-stop`, puis `run` | `restore --check-app` ; worker relancé, backlog conservé |
| `broken-release` | Version trial lève une exception sur POST si activée par son environnement | `inject --scenario broken-release`, puis `run` | `restore --check-app` ; retour au tag sain construit précédemment |
| `slow-stage` | Pause mesurée de 3 s avant contrôle moteur/build | `inject --scenario slow-stage`, puis `run` | `restore --check-app` |
| `incomplete` | Vue intentionnellement privée des preuves discriminantes | `inject --scenario incomplete`, puis `run` | `restore` |

La restauration ne remet pas à zéro la base : conserver les votes antérieurs est intentionnel, et chaque test emploie un voter UUID. La restauration des fichiers est vérifiée séparément du retour applicatif. Si aucun moteur ou artefact sain n'est disponible, la restauration Compose est bloquée/échoue et n'est pas présentée comme réussie.

## Suites de développement et d'évaluation

```bash
.venv-wsl/bin/python -m lab.controller suite --offline --split development
.venv-wsl/bin/python -m lab.controller suite --offline --split evaluation
.venv-wsl/bin/python -m lab.controller suite --split evaluation
.venv-wsl/bin/python -m lab.controller evaluate
```

Offline exécute les deux défauts de tests et le cas incomplet. La suite complète tente les neuf scénarios ; les cibles non exécutées faute de moteur sont exclues des métriques de diagnostic. La pause peut avoir été réellement exécutée même lorsque l'étape Docker suivante est bloquée.

Le corpus provient uniquement de runs de développement antérieurs. Le même groupe de scénario est exclu pour le cas interrogé, les références privées ne sont jamais copiées, et la recherche filtre la date de disponibilité. Les cas de développement ne participent pas au scoring. Les premières exécutions ayant révélé un défaut du harnais ont été conservées ; elles ne constituent pas des validations des injections visées.

## Agent et baseline

Les deux politiques historiques sont un **agent déterministe à consultations adaptatives**, version `deterministic-tool-policy-v1`, et une baseline documentée de signatures, version `signature-baseline-v1`. La nouvelle politique `llm` exécute réellement Qwen et Llama via Ollama ; voir [OLLAMA.md](OLLAMA.md). Les trois politiques utilisent les mêmes vues et preuves autorisées dans la campagne de comparaison.

Outils : logs du run, rapports de tests, changements Git/config, état+logs de services, recherche dans le corpus. Lecture de snapshots locaux ; le contrôleur interroge les vrais outils et services lorsqu'ils sont disponibles. L'agent ne possède pas d'outil shell/Docker d'exécution. Budget par défaut : 7 appels, arrêt après consultations pertinentes/recherche, abstention et demande de preuve si insuffisant. Les logs/documents ne sont jamais exécutés comme instructions.

La frontière est une API de fichiers explicitement autorisés, pas un sandbox OS pour un modèle hostile. Aucun chemin arbitraire n'est accepté par les outils. La politique LLM locale est évaluée séparément, avec ses modèles, paramètres et ressources réellement observés dans la campagne Ollama. `doctor` interroge les moteurs depuis le système où il s'exécute ; consulter le résultat daté. L'inspection Windows historique ne décrit pas les moteurs installés dans Ubuntu. Aucun modèle n'est téléchargé par le laboratoire.

## Adaptateurs et rollback

- 1.04 : tentatives réelles du harnais, empreinte de l'artefact et environnement, suspicion pass/fail ; queue factice, donc pas test d'intégration Redis/worker.
- 3.04 : état attendu/observé de la configuration du host Redis ; diff structurel JSON Pointer.
- 3.12 : contexte environnement/artefact/procédure, dates et expiration. Seules preuves réellement observées renseignées ; conditions restantes inconnues. La simple disponibilité d'une image n'autorise pas un rollback.
- 4.09 : graphe rétrospectif des étapes CI sérialisées et durées observées ; aucune prévision ETA.
- 4.10 : graphe statique de dépendances opérationnelles de services, distinct des précédences CI ; impact potentiel seulement.

Le retour à la version saine teste, si Docker fonctionne, le remplacement du service vote et le parcours d'un nouveau vote. Aucune migration de données n'est simulée ; aucun snapshot production ni test de compatibilité général. Un rollback réussi ici ne prouve pas une sûreté générale. Les sept objectifs spécialisés non implémentés et prévisions supervisées sans historique pertinent restent explicitement non évalués.

## Résultats et conventions

- `results/<campagne>/environment.json` : inspection, contexte Docker et disponibilité des moteurs.
- `runs/<UUID>/pipeline.json` : étapes, timestamps UTC, durées, statuts, commit, tentative, références d'images.
- `runs/<UUID>/view/` : seules sources lisibles par les outils du diagnostic.
- `runs/<UUID>/baseline.json`, `agent.json` : catégories, preuves, hypothèses, contradictions, manques, traces et latences.
- `runs/<UUID>/capabilities.json`, `restoration.json` : contrôles et restauration distincts.
- `controller/references/` : causes et attentes cachées au diagnostic ; uniquement contrôleur/évaluateur.
- `results/<campagne>/start.json`, `verify.json`, `suite.json` : commandes réellement exécutées, séparées des anciens essais.
- `results/<campagne>/evaluation.json`, `cases.csv`, `REPORT.md` : comparaison, erreurs, effectifs, exclusions et limites.

Garder le même `IDP_LAB_BATCH` pour toute une campagne, puis choisir un nom inédit pour la suivante. L'évaluation filtre les références de cette campagne et ne récupère pas les anciens cas dans ses métriques. Sans cette variable, le mode historique utilise `results/` ; les commandes WSL ci-dessus la définissent pour préserver l'ancien rapport.

Les métriques d'affirmations contrôlent l'intégrité d'extraits et références, pas la vérité causale. La pertinence documentaire et les erreurs d'hypothèses demandent des jugements humains et restent non mesurées tant qu'ils manquent. Aucun gain de MTTR humain n'est revendiqué. Les répétitions partagent leur groupe de scénario ; elles ne constituent pas des incidents indépendants.

## Convention de configuration et preuves

3.04 utilise JSON Pointer : `/a.b` est une clé littérale, `/a/b` un chemin imbriqué, `~1` encode `/`, `~0` encode `~`. Objets vides préservés, absent distinct de null, tableaux comparés atomiquement et types JSON distingués. `approved_paths` et `ignored_paths` utilisent des pointeurs exacts. Leur autorisation reste à vérifier par le propriétaire.

3.12 exige `decision_at`, `target_context {environment, artifact, procedure}`, et pour chaque check : `passed` booléen strict, `evidence_id`, même `target_context`, `observed_at`, `available_at`, `valid_until`. Règle : `observed_at <= available_at <= decision_at < valid_until`. Ces contrôles de cohérence ne certifient pas le contenu d'une preuve déclarée ; les opérateurs doivent pouvoir la consulter.
