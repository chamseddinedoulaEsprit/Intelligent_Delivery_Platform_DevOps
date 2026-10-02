# Laboratoire local IDP / Docker Example Voting App

Depuis la racine du workspace, utiliser PowerShell et Python de `.venv`. Le contrôleur possède les mutations/restaurations ; le diagnostic ne reçoit que des snapshots de preuves autorisées. Aucun compte cloud ni API payante. Rien n'est publié ni poussé.

**État de cette machine :** consulter `results/environment.json` et `results/REPORT.md`. Lors de la construction, le moteur Docker a échoué au démarrage Hyper-V. Les scénarios sans Docker ont été exécutés ; les scénarios conteneurisés ont été tentés mais bloqués avant build. Les commandes ci-dessous permettent leur reprise une fois le moteur disponible. Ne pas considérer le parcours Redis→worker→Postgres→résultat comme testé sans résultat `application.status=passed`.

## Préparation reproductible

```powershell
cd C:\Users\chams\OneDrive\Bureau\projetPIDEV\Intelligent_Delivery_Platform_DevOps
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r lab/requirements.lock.txt
```

Le checkout `voting-app/` a été cloné séparément du kit. Commit utilisé : `63e9150ca17af4ed05880d4245e486481f73fcb4`, également conservé dans `provenance.json`. Pour recréer ce checkout s'il est absent :

```powershell
git clone https://github.com/dockersamples/example-voting-app.git voting-app
git -C voting-app checkout --detach 63e9150ca17af4ed05880d4245e486481f73fcb4
.\.venv\Scripts\python.exe -m lab.controller prepare
.\.venv\Scripts\python.exe -m lab.controller doctor
```

`prepare` crée une copie possédée dans `lab/worktree/` et ne modifie pas le checkout upstream. Le seul adaptateur permanent remplace le host Redis constant par `IDP_REDIS_HOST`. Les autres changements sont injectés/restaurés par le contrôleur. Refus de préparation si une injection est active ; un worktree sans marqueur de propriété ne sera pas écrasé.

## Blocage Docker et reprise manuelle

Docker CLI 24.0.5 et Compose 2.20.2 sont présents. Les journaux constatent `Failed to create or configure Hyper-V VM: Espace de noms non valide`, puis `Hyper-V not supported`. Le backend ne répond pas, y compris hors sandbox. WSL répond à `--status` et annonce une version par défaut 2 ; cela ne prouve pas que le backend Docker WSL fonctionne.

Le laboratoire n'a ni modifié les fonctionnalités Windows, ni changé le backend global de Docker. Intervention manuelle proposée : ouvrir Docker Desktop, vérifier les prérequis WSL puis sélectionner **Settings → General → Use the WSL 2 based engine**, et appliquer/redémarrer si cette option est disponible. Si Docker/WSL requiert une réparation ou mise à jour, suivre la documentation officielle et les règles d'administration de la machine ; aucune désinstallation, réinitialisation de données ou suppression de distribution n'est effectuée par le laboratoire.

Vérifications en PowerShell :

```powershell
wsl --status
wsl --version
wsl --list --verbose
Start-Process -FilePath 'C:\Program Files\Docker\Docker\Docker Desktop.exe' -WindowStyle Hidden
.\.venv\Scripts\python.exe -m lab.controller doctor
```

Sources : [backend Docker WSL 2](https://docs.docker.com/desktop/features/wsl/) et [installation/prérequis Windows](https://docs.docker.com/desktop/setup/install/windows-install/). La version installée est ancienne ; vérifier les options réellement disponibles avant toute intervention. Les lectures Docker peuvent aussi être refusées dans une sandbox ; lancer les commandes du laboratoire depuis le compte autorisé à Docker, sans changer les groupes ou ACL globales pour cet agent.

## Démarrer et vérifier

```powershell
.\.venv\Scripts\python.exe -m unittest test_regressions test_audit3 lab.test_lab -v
.\.venv\Scripts\python.exe -m lab.controller start
.\.venv\Scripts\python.exe -m lab.controller verify
```

Ports réservés au labo : vote `127.0.0.1:18080`, résultat `127.0.0.1:18081`. Redis et Postgres ne sont pas publiés sur l'hôte. Le serveur du kit sur 8000 est indépendant. Les ports ont été vérifiés libres lors de l'inspection ; `doctor` les revérifie. Compose signalera un conflit si un autre processus les prend entre-temps.

`verify` soumet un vote unique, vérifie ce voter dans Postgres puis observe l'événement `scores` réellement émis par le serveur résultat Socket.IO. Ce test utilise le serveur réel via polling, pas un navigateur automatisé ; il vérifie l'apparition dans le flux consommé par l'UI, sans certifier le rendu visuel du navigateur.

Projet Compose fixe : `idp-voting-lab`. Volume : celui de ce projet seulement. `stop` exécute `compose down` sur ce projet, **sans `--volumes`**, sans prune. Les images et bases contiennent les versions upstream de cette application de démonstration ; ce laboratoire n'est pas une validation de leur adéquation à la production.

## Injecter, exécuter et restaurer

Les noms de scénarios appartiennent au contrôleur. Les vues de diagnostic portent seulement un UUID opaque ; elles ne contiennent pas le nom du scénario ni la référence attendue.

```powershell
.\.venv\Scripts\python.exe -m lab.controller inject --scenario redis-config --split evaluation
.\.venv\Scripts\python.exe -m lab.controller run
.\.venv\Scripts\python.exe -m lab.controller restore --check-app
```

Pour les appels séparés, `run` collecte le pipeline, calcule les adaptateurs et produit les deux diagnostics ; `restore` reste une action explicite. `evaluate` compare les diagnostics déjà produits. La commande `suite` produit automatiquement diagnostics, adaptateurs et restauration. Pour rejouer le diagnostic d'un run collecté : `.\.venv\Scripts\python.exe -m lab.controller diagnose --run-id <UUID>`.

| Scénario contrôleur | Injection / effet recherché | Exécution | Restauration |
|---|---|---|---|
| `healthy` | Aucune mutation, référence applicative | `inject --scenario healthy`, puis `run` | `restore --check-app` |
| `bad-dependency` | `Flask==0.0.0` dans le worktree, échec de résolution lors du build | `inject --scenario bad-dependency`, puis `run` | `restore` ; requirements remis à l'identique |
| `failing-test` | Contrat Flask réel avec queue factice, assertion contrôlée toujours fausse | `inject --scenario failing-test`, puis `run` | `restore` ; aucune modification des services |
| `flaky-test` | Même code et environnement, séquence pseudo-aléatoire seed 34 dans un processus | `inject --scenario flaky-test`, puis `run` | `restore` ; nouvelle invocation reprend la séquence |
| `redis-config` | Host `missing-redis` du service vote | `inject --scenario redis-config`, puis `run` | `restore --check-app` |
| `worker-stop` | Worker arrêté après déploiement, vote soumis mais traitement absent | `inject --scenario worker-stop`, puis `run` | `restore --check-app` ; worker relancé, backlog conservé |
| `broken-release` | Version trial lève une exception sur POST si activée par son environnement | `inject --scenario broken-release`, puis `run` | `restore --check-app` ; retour au tag sain construit précédemment |
| `slow-stage` | Pause mesurée de 3 s avant contrôle moteur/build | `inject --scenario slow-stage`, puis `run` | `restore --check-app` |
| `incomplete` | Vue intentionnellement privée des preuves discriminantes | `inject --scenario incomplete`, puis `run` | `restore` |

La restauration ne remet pas à zéro la base : conserver les votes antérieurs est intentionnel, et chaque test emploie un voter UUID. La restauration des fichiers est vérifiée séparément du retour applicatif. Si aucun moteur ou artefact sain n'est disponible, la restauration Compose est bloquée/échoue et n'est pas présentée comme réussie.

## Suites de développement et d'évaluation

```powershell
.\.venv\Scripts\python.exe -m lab.controller suite --offline --split development
.\.venv\Scripts\python.exe -m lab.controller suite --offline --split evaluation
.\.venv\Scripts\python.exe -m lab.controller suite --split evaluation
.\.venv\Scripts\python.exe -m lab.controller evaluate
```

Offline exécute les deux défauts de tests et le cas incomplet. La suite complète tente les neuf scénarios ; les cibles non exécutées faute de moteur sont exclues des métriques de diagnostic. La pause peut avoir été réellement exécutée même lorsque l'étape Docker suivante est bloquée.

Le corpus provient uniquement de runs de développement antérieurs. Le même groupe de scénario est exclu pour le cas interrogé, les références privées ne sont jamais copiées, et la recherche filtre la date de disponibilité. Les cas de développement ne participent pas au scoring. Les premières exécutions ayant révélé un défaut du harnais ont été conservées ; elles ne constituent pas des validations des injections visées.

## Agent et baseline

Le moteur livré est un **agent déterministe à consultations adaptatives**, version `deterministic-tool-policy-v1`. Aucun LLM n'a été exécuté. La baseline est un ensemble documenté de signatures, version `signature-baseline-v1`. Les deux reçoivent exactement la même vue initiale et peuvent lire les mêmes preuves.

Outils : logs du run, rapports de tests, changements Git/config, état+logs de services, recherche dans le corpus. Lecture de snapshots locaux ; le contrôleur interroge les vrais outils et services lorsqu'ils sont disponibles. L'agent ne possède pas d'outil shell/Docker d'exécution. Budget par défaut : 7 appels, arrêt après consultations pertinentes/recherche, abstention et demande de preuve si insuffisant. Les logs/documents ne sont jamais exécutés comme instructions.

La frontière est une API de fichiers explicitement autorisés, pas un sandbox OS pour un modèle hostile. Aucun chemin arbitraire n'est accepté par les outils. Un futur agent LLM nécessite une isolation supplémentaire, un modèle local configurable, un profil de matériel et une évaluation dédiée ; aucune qualité LLM n'est attribuée à la politique actuelle. L'inspection n'a détecté ni exécutable standard ni serveur répondant sur Ollama/LM Studio aux emplacements/ports consultés ; elle ne prouve pas l'absence de tout modèle ailleurs sur disque. Avec environ 3,9 Go libres de RAM initialement, aucun modèle n'a été téléchargé spéculativement.

## Adaptateurs et rollback

- 1.04 : tentatives réelles du harnais, empreinte de l'artefact et environnement, suspicion pass/fail ; queue factice, donc pas test d'intégration Redis/worker.
- 3.04 : état attendu/observé de la configuration du host Redis ; diff structurel JSON Pointer.
- 3.12 : contexte environnement/artefact/procédure, dates et expiration. Seules preuves réellement observées renseignées ; conditions restantes inconnues. La simple disponibilité d'une image n'autorise pas un rollback.
- 4.09 : graphe rétrospectif des étapes CI sérialisées et durées observées ; aucune prévision ETA.
- 4.10 : graphe statique de dépendances opérationnelles de services, distinct des précédences CI ; impact potentiel seulement.

Le retour à la version saine teste, si Docker fonctionne, le remplacement du service vote et le parcours d'un nouveau vote. Aucune migration de données n'est simulée ; aucun snapshot production ni test de compatibilité général. Un rollback réussi ici ne prouve pas une sûreté générale. Les sept objectifs spécialisés non implémentés et prévisions supervisées sans historique pertinent restent explicitement non évalués.

## Résultats et conventions

- `results/environment.json` : inspection, erreurs de démarrage et disponibilité des moteurs.
- `runs/<UUID>/pipeline.json` : étapes, timestamps UTC, durées, statuts, commit, tentative, références d'images.
- `runs/<UUID>/view/` : seules sources lisibles par les outils du diagnostic.
- `runs/<UUID>/baseline.json`, `agent.json` : catégories, preuves, hypothèses, contradictions, manques, traces et latences.
- `runs/<UUID>/capabilities.json`, `restoration.json` : contrôles et restauration distincts.
- `controller/references/` : causes et attentes cachées au diagnostic ; uniquement contrôleur/évaluateur.
- `results/evaluation.json`, `cases.csv`, `REPORT.md` : comparaison, erreurs, effectifs, exclusions et limites.

Les métriques d'affirmations contrôlent l'intégrité d'extraits et références, pas la vérité causale. La pertinence documentaire et les erreurs d'hypothèses demandent des jugements humains et restent non mesurées tant qu'ils manquent. Aucun gain de MTTR humain n'est revendiqué. Les répétitions partagent leur groupe de scénario ; elles ne constituent pas des incidents indépendants.

## Convention de configuration et preuves

3.04 utilise JSON Pointer : `/a.b` est une clé littérale, `/a/b` un chemin imbriqué, `~1` encode `/`, `~0` encode `~`. Objets vides préservés, absent distinct de null, tableaux comparés atomiquement et types JSON distingués. `approved_paths` et `ignored_paths` utilisent des pointeurs exacts. Leur autorisation reste à vérifier par le propriétaire.

3.12 exige `decision_at`, `target_context {environment, artifact, procedure}`, et pour chaque check : `passed` booléen strict, `evidence_id`, même `target_context`, `observed_at`, `available_at`, `valid_until`. Règle : `observed_at <= available_at <= decision_at < valid_until`. Ces contrôles de cohérence ne certifient pas le contenu d'une preuve déclarée ; les opérateurs doivent pouvoir la consulter.
