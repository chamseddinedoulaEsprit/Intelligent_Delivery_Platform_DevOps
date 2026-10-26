# Sept prototypes DevOps — résultats et limites — 13 octobre 2026

[FAIT] Travail réalisé **additivement**, dans pipeline_prototypes/, tests_pipeline_prototypes/ et ce dossier d'artefacts. Aucun fichier existant de l'application ou operations.py modifié, aucune installation, aucun fine-tuning LLM, aucune action de remédiation exécutée. Le test de 21 de 1.01 reste fermé. Cette livraison ne signifie pas que sept nouveaux modèles sont validés ou activés.

## État par idée

| Idée | Exécuté | Reste bloqué / non exécuté |
|---|---|---|
| 1.02 | GADFPD téléchargé/vérifié, features pré-run, quatre modèles, calibration, test unique, bootstrap, modèle sauvegardé | SHAP incompatible ; modèle moins bon que l'historique en AP ; pas d'activation |
| 2.01 | contrôles de politique importés, contrat/API préparé, garde de labels | aucune table d'actions exécutées + échecs + impacts ; pas de modèle ni score inventé |
| 2.02 | baseline métrique RCAEval sur 90 cas locaux, dossier sourcé + validation FakeLLM | test indépendant multi-système, autres baselines, RAG/LLM réel et annotations d'explication absents |
| 2.08 | politique existante importée, métriques ranking testées, contrat/API préparé | alternatives exécutées et grades indépendants manquants ; pas de Ranker entraîné |
| 3.03 | version matching OSV réel sur quatre dépendances, parsing lock npm et chemins testés | scan transitif complet, Maven résolu, exploitation/exposition réelles, métriques indépendantes |
| 3.04 | corpus cfgdrift vérifié, diff structurel réutilisé sur 174 cas, règles et autorisation séparées | seulement 69 consensus humains ; cible autorisation/sévérité non alignée ; pas de ML |
| 4.02 | propagation typée importée, GraphSAGE candidat et garde de données | snapshots/labels downstream manquants : aucune comparaison classique/GNN exécutée |

[INTERPRÉTATION] Les moteurs exacts 3.03/3.04 ne justifient pas automatiquement un GNN ou une régression. Les probabilités 2.01/4.02 et les succès de remédiation 2.08 ne se déduisent pas de règles, de la réversibilité ou d'un label de cause RCA.

## 1.02 — données, disponibilité et fuite

[FAIT] Source versionnée : [GADFPD v1](https://data.mendeley.com/datasets/mggwn7rj9f/1), Joshua Faruna / Funmilayo Sanusi, DOI 10.17632/mggwn7rj9f.1. **CC BY 4.0 données**. Taille publiée et téléchargée : 194638363 octets ; SHA256 publié et vérifié : b6a89418e39e6144f4ac71496256474c7bc27651e099557fe074d7798da1e73e. **303079 lignes réellement comptées**, conforme au total publié. La source mélange TravisTorrent et GitHub Actions ; cela limite les comparaisons. Les versions exactes des dépôts source de chaque run sont conservées via commit_sha, sans affirmer une récupération intégrale de ces dépôts.

[FAIT] 153538 lignes exclues pour résultat hors cible/missing, dépôt, date ou SHA manquant/invalide ; 149541 lignes retenues, 364 dépôts. Outcomes admis : success/failure/failed ; les statuts cancelled/skipped/errored/passed ne sont pas remappés automatiquement. Zéro doublon de run et zéro conflit de labels par ID comptés après ce filtre. Colonnes personnelles du CSV non utilisées et non copiées dans les partitions.

[FAIT] 13 features numériques : files_changed, commit_size, additions, deletions, num_parents, is_merge, message_length, trigger_hour, trigger_weekday, previous_failure_rate, previous_failures, previous_runs, previous_duration. Les métriques de commit ne sont disponibles que si committed_date <= created_at. Les historiques utilisent uniquement des runs terminés/updated_at <= trigger, conservateur ; aucune durée/conclusion du run courant. Jobs/steps/langage ne sont pas disponibles avec provenance pré-run suffisante dans ce CSV. Branche, texte du message et identité auteur ne sont pas intégrés dans cette première expérience ; aucune étude exhaustive de ces features n'est revendiquée.

[FAIT] Le protocole PROTOCOL.md a été écrit avant fit : seed 42, dates ['2026-03-27T21:02:43+00:00', '2026-04-08T17:20:04+00:00'], SHA256(repo) modulo 100 et fenêtres temporelles croisés. Comptes avant caps : {"train": 71791, "excluded_by_split": 69090, "val": 8620, "test": 40}. **50 000 train / 8 620 validation / 40 test** utilisés. Aucun chevauchement de dépôt ni de commit entre partitions. Les autres lignes restent comptées, exclues du scoring. Les 21 791 train au-delà du cap sont conservés dans le compte du split, pas utilisés. Le protocole a été hashé à la clôture, pas prétendu hashé avant le run.

[FAIT] Imputation médiane + indicateurs entraînés sur train, standardisation train, poids de classes train, hyperparamètres fixes. Calibration sigmoid sur première moitié chronologique de val ; choix sur seconde moitié (4310 cas, 129 échecs). Threshold=0,5, risque LOW <0,3 / MEDIUM <0,7 / HIGH sinon, catégories de politique non validées en tant que risques. Choix fixé par AP val, puis F1, puis ordre des modèles ; logistic sélectionnée. Aucun réglage sur test.

| Modèle | Precision val | Recall val | F1 val | ROC-AUC val | AP val | Durée fit+calibration s |
|---|---:|---:|---:|---:|---:|---:|
| logistic | 0.000 | 0.000 | 0.000 | 0.704 | 0.073 | 0.302 |
| random_forest | 0.000 | 0.000 | 0.000 | 0.735 | 0.065 | 5.262 |
| xgboost | 0.000 | 0.000 | 0.000 | 0.719 | 0.062 | 1.074 |
| lightgbm | 0.000 | 0.000 | 0.000 | 0.725 | 0.065 | 0.846 |

[FAIT] Le test de 40 cas n'a été inféré qu'après ce choix, une seule fois dans la campagne. Comparaisons par projet sur **2 dépôts seulement**, 14 échecs / 26 succès :

| Condition | Precision | Recall | F1 | ROC-AUC | AP | Brier |
|---|---:|---:|---:|---:|---:|---:|
| Logistic sélectionnée | 0.579 | 0.786 | 0.667 | 0.747 | 0.524 | 0.230 |
| Prior constant train | 0.000 | 0.000 | 0.000 | 0.500 | 0.350 | 0.284 |
| Taux historique observable | 0.800 | 0.571 | 0.667 | 0.861 | 0.730 | 0.136 |

[FAIT] Matrice logistic [[TN, FP], [FN, TP]] : **[[18,8],[3,11]]**. AP est average precision ; la PR-AUC trapézoïdale est aussi conservée dans evaluation.json, elle ne doit pas être confondue avec AP. Le bootstrap initial vs constant est conservé. Analyse appariée complémentaire vs taux historique, sur les **prédictions déjà gelées**, sans nouvelle inférence : différence AP -0.205, IC 95 % [-0.20516892669172349, 0.0359189421689422]. Avec deux clusters, ces intervalles sont fragiles ; aucune conclusion scientifique ou de transférabilité.

[INTERPRÉTATION] **Aucun avantage démontré face à la baseline historique.** Elle obtient AP 0,730 contre 0,524 pour le meilleur modèle ML retenu sur val. Ne pas activer automatiquement ce classifieur dans la plateforme. Le changement massif de prévalence val/test et le petit holdout renforcent la prudence.

[FAIT] Modèle calibré sauvegardé : pipeline-failure-ml-attempt2/model.pkl, SHA256 12a932929655883832cb0861fc50f3508d1781c77591f08bf691b615943d0340, manifest vérifié (8 artefacts initiaux). Première tentative interrompue avant entraînement sur une clé NaN d'un rapport JSON ; logs conservés. Correction de sérialisation uniquement. La seconde tentative a produit tous les artefacts, même si PowerShell a renvoyé un statut non nul en traitant les warnings stderr comme erreurs natives. Les manifests et résultats finaux ont été vérifiés ; ce détail n'est pas masqué.

## Environnement et SHAP

[FAIT] La distribution installée et les modules importés ne concordent pas : NumPy chargé **2.4.4** / metadata **1.26.4** ; sklearn chargé **1.7.2** / metadata **1.5.2**. Les autres versions et traces sont dans actual-environment.json. L'enregistrement initial des metadata seules dans evaluation.json ne suffit pas à décrire cet environnement ; ce constat correctif est conservé ici sans altérer les résultats gelés.

[FAIT] SHAP 0.48.0 est présent mais son import échoue : Numba 0.60.0 exige NumPy <=2.0. Pas d'explications SHAP exécutées, pas de facteurs individuels inventés. Le code SHAP est préparé ; le rapport shap-blocked.json conserve l'ImportError. Aucun paquet changé. Un environnement propre, avec les versions de requirements-optional.txt, est proposé ; pas installé.

## 2.02 — RCAEval

[FAIT] [RCAEval](https://zenodo.org/records/14590730) : licence CC BY 4.0 vérifiée dans le snapshot Zenodo local ; index officiel à révision HF afeacb11bcc94dadfd1c8f483ee4377b2b8b614e, **735 lignes comptées**. Les labels sont des services/fautes injectées, pas des explications humaines. Index téléchargé, raw telemetry déjà présente réutilisée, aucun ancien corpus SFT généré utilisé.

[FAIT] Baseline fixe : médiane et MAD des 300 secondes avant l'injection, déviation dans les 300 secondes après ; repli relatif lorsque MAD=0. Aucun nom de dossier, label causal ou ID de cas dans la fonction de classement. Onset fourni par le benchmark : ce n'est pas un détecteur de début d'incident. 90 cas de Sock Shop disponibles, 645 cas absents localement rapportés. Service cible premier : **81/90** ; Top-3 **90/90** ; MRR **0.948**. Pas de type causal, confiance ou qualité d'explication évalués. Diagnostic sur sous-ensemble historique d'un seul système, pas nouveau test indépendant.

[FAIT] OpenRCA source officielle épinglée à c1bd4af7f635171a1c31cdd567c07d698dff6abc : README et licence du code lus. Télémetrie sur Google Drive, pas téléchargée (guide annonce 80 Go disque et 32 Go mémoire). Licence des données distincte non établie par la licence MIT du dépôt ; aucun entraînement OpenRCA. [Source officielle](https://github.com/microsoft/OpenRCA/tree/c1bd4af7f635171a1c31cdd567c07d698dff6abc).

## 2.01 / 2.08 / 4.02 — labels manquants

[FAIT] [AIOpsLab](https://github.com/microsoft/AIOpsLab/tree/ccf08d0d1d5fa5b30f120e2e8549662d44411b35) fournit un framework d'expérimentation et d'évaluation d'agents, pas une table déjà vérifiée de probabilités d'échec d'action, impacts, alternatives comparables et grades. Aucun environnement K8s déployé, aucune faute injectée, aucune action exécutée. RCAEval ne fournit pas ces résultats d'actions. SWE-bench fournit tâches/patches testables, pas les résultats de plusieurs remédiations opérationnelles comparables ; aucune réutilisation comme faux ranking.

[FAIT] validate_rows exige source/révision/licence/projet/incident, timestamps features/décision/outcome et origine exécutée ou humaine. Toute cible LLM/règle est rejetée. L'utilité de ranking doit être fixée avant collecte : succès observé, durée, impact et effets de bord, avec weights déclarés. Pas de grades fabriqués ici. Le risque réel exige un événement adverse et une échelle d'impact mesurés ; sans cela probability_of_failure, expected_impact, risk_score, confidence restent null, needs_data.

[FAIT] 4.02 réutilise la propagation typée de operations.py : portée potentielle et blocages hard observés séparés. Aucun score upstream de l'exemple n'est propagé en probabilité inventée. GraphSAGE candidat de code disponible (torch_geometric non nécessaire), pas entraîné. Comparaison logistique/XGB/GNN bloquée par l'absence de snapshots horodatés, features avant décision et échecs downstream observés.

## 3.03 — OSV et dépendances

[FAIT] Le [service OSV](https://google.github.io/osv.dev/api/) détermine les versions touchées. Exécution réelle sur quatre versions déclarées dans platform_lab/requirements.lock.txt (hash dans osv-observed-result.json) : Flask==3.0.3, Jinja2==3.1.6, redis==5.0.8, requests==2.32.3. **4 requêtes réussies, 6 fiches d'avis**, sans les présenter comme six CVE distinctes (aliases/redondance possibles). Aucun token ni installation. La sortie reste needs_data car seul un sous-ensemble direct est interrogé, sans graphe transitif complet ni preuve des versions réellement installées.

[FAIT] requirements.txt accepte uniquement == ; npm package-lock v2/v3 résout chemins imbriqués/hoistés et parcourt le graphe ; unresolved/workspace/unreachable => partiel. pom.xml seul ne résout pas les versions héritées, profils ou transitives : needs_data jusqu'à un dependency tree réel. Les fixed events OSV sont exposés comme déclarations, pas comme upgrade sûr testé. CVSS/exploits/exposition manquants : pas de risk score inventé. Cache SHA256 et borne temporelle de scan.

[FAIT] [SecureChain v2](https://zenodo.org/records/17092543) existe, archive publiée 20,4 Go ; non téléchargée. [CVEfixes v1.0.8](https://zenodo.org/records/13118970) existe, 11873 CVE / 12107 commits selon publication, pas comptés localement. Ces sources ne sont pas revendiquées comme intégrées ; licence/data et sous-ensemble approprié restent à vérifier. Aucun GNN de sécurité ni métrique précision/rappel sans benchmark indépendant.

## 3.04 — corpus réel et autorisation

[FAIT] Source [cfgdrift corpus-v1](https://github.com/Dongzhiyu0402/cfgdrift/tree/3a9345ec2f0d251b6eaaacbdd2976cd512452b06/benchmark/corpus-v1), révision épinglée. **232 instances et 224 annotations comptées** ; CC BY 4.0 pour collecte/annotation, licences des contenus sous-jacents distinctes selon NOTICE. Sous-sources BSL exclues, pas assimilées à des données permissives. Exclusions réelles : {"missing_or_scalar_semantic_tree_outside_adapter_scope": 17, "underlying_BSL_source_not_used_for_training": 41}. **174 arbres analysables, 10 dépôts, 69 consensus humains** (62 normal, 5 minor, 2 severe). Ils ne permettent pas 200 train, même avant partition.

[FAIT] Le moteur importé compare les JSON Pointers, arrays atomiques, conserve présence vs null, ignore l'ordre des clés. Différence ≠ changement non autorisé ≠ erreur de configuration. approved_changes explicite ou unknown ; règles explicites ou severity=UNKNOWN. Les labels normal/minor/severe ne sont pas des autorisations humaines ; pas de F1 d'autorisation ni d'IsolationForest présenté comme validé. Benchmark Kubernetes demandé sans référence exacte identifiable : non utilisé, aucune source alternative inventée.

## API, UI et tests

[FAIT] Sept fonctions et sept endpoints FastAPI préparés dans pipeline_prototypes/api.py. FastAPI/uvicorn absents, donc **serveur non lancé et aucun essai HTTP FastAPI réel**. Les tests de factory/middleware utilisent des stubs hors réseau, pas une preuve du fonctionnement FastAPI installé. Bearer min 32 caractères, taille bornée, origin vérifié, sorties consultatives. Le panneau standalone montre les résultats et un graphe fourni sans inventer ses probabilités. Pas d'intégration au serveur 8005, aucun autre profil retouché.

[FAIT] **18 tests unittest passent**, log unittest-complete.log (0,331 s) : fuite temporelle, références, absence de labels, graphes lock, cache OSV, labels non LLM, diff, auth/origin/body limit et contrats. Syntaxe des nouveaux scripts vérifiée. Les fixtures sont artificielles pour tests unitaires seulement ; aucune donnée d'apprentissage inventée. Tests de l'architecture hybride antérieure non relancés car ses fichiers sont inchangés.

```powershell
python -m pipeline_prototypes.run_tests
python -m venv .venv-seven-prototypes
.\.venv-seven-prototypes\Scripts\python.exe -m pip install -r pipeline_prototypes/requirements-optional.txt
```

[FAIT] Les deux dernières commandes sont **proposées, non exécutées**. Définir IDP_PROTOTYPE_API_TOKEN dans l'environnement local sans le publier, puis lancer uvicorn en loopback seulement ; commande complète dans README.md. Ne pas charger le pickle dans un environnement à versions différentes sans refaire le contrôle de parité.

## Ce qui manque pour poursuivre

[FAIT] 1.02 : environnement propre pour SHAP, test plus large multi-dépôts futur (les 40 cas déjà observés ne peuvent pas devenir un test neuf), comparaison contre historique retenue ; aucune activation ML justifiée. 2.01/2.08 : résultats d'actions exécutées et contrefactuels comparables, licence/provenance. 2.02 : télémétrie des autres systèmes et labels indépendants, licence OpenRCA, pas d'explications LLM utilisées comme vérités. 3.03 : lock/SBOM résolu complet et benchmark indépendant, données exploit/exposition si score souhaité. 3.04 : politique d'autorisation et annotations indépendantes en volume suffisant. 4.02 : graphes temporels inter-pipelines et outcomes, avant toute comparaison GNN. FastAPI/uvicorn : installation volontaire dans un environnement séparé.

[INCONNU] Performances de production, bénéfice des GNN, calibration transférée, qualité sémantique des explications, limites de licence des corpus non téléchargés : non établis. Aucun jeton ne peut suppléer des labels d'actions absents. Aucun score de l'exemple utilisateur n'est présenté comme mesuré.

[INTERPRÉTATION] Les résultats disponibles justifient des prototypes différenciés, pas sept entraînements artificiels. La baseline historique est la meilleure référence AP 1.02 observée ; les autres décisions restent bloquées tant que leurs données ne permettent pas une évaluation honnête. Statut de tout : **prototype consultatif**.
