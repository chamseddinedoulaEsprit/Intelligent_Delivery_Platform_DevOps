# Preuves explicites : nouvelle itération locale

**Vérification idée par idée du 7 octobre :** voir le [bilan des 31 idées](../docs/VERIFICATION_31_IDEES_20261007.md), le [rapport détaillé](results/all-ideas-20261007/REPORT.md) et la [matrice CSV](results/all-ideas-20261007/MATRICE_31.csv). 31 appels initiaux puis 21 reprises réelles sont conservés, soit 52 réponses Ollama. Les dernières réponses des 31 idées passent les contrôles ciblés ; les 31 profils actifs/installés correspondent aux profils testés. Les 231 cas fonctionnels, 101 variantes de contrats, 38 tests logiciels et 9 contrôles DOM simulés passent. Les formulations et décisions contrôlées sont explicitement distinguées de propositions indépendantes de Llama. 3.03 et 3.06 restent en manque de données attendu ; aucune validation métier, nouvelle collecte Docker ou readiness de production n'est déduite de cette campagne.

**Correction bounded — profil 2.4 :** les nouveaux appels HTTP [bounded](results/action-risk-fix-20261007/http-v24-bounded.json) et [backup inconnu](results/action-risk-fix-20261007/http-v24-unknown.json) ont terminé avec Ollama. L'explication bounded est une formulation contrôlée fournie avant inférence, explicitement affichée dans l'interface. Le cas inconnu conserve `unknown`. Les 31 tests logiciels et huit contrôles DOM simulés passent ; un nouveau contrôle détecte la contradiction de preuve manquante dans bounded. Les anciennes erreurs restent conservées et aucune validation métier n'est déduite de ces tests.

**Correction de 2.01 du 7 octobre :** voir le [bilan du risque d'action](../docs/ACTION_RISK_FIX_20261007.md). Le moteur de règles détermine explicitement le risque et Llama explique les booléens et contrôles. Les erreurs intermédiaires sont conservées dans `results/action-risk-fix-20261007/` ; aucune concordance contrainte n'est présentée comme une prédiction indépendante du LLM.

La reprise `profiles-v2.3-action-risk` corrige le cas backup inconnu : [appel HTTP réel](results/action-risk-fix-20261007/http-v23-unknown.json), décision `unknown`, booléen destructive=false conservé. Six décisions et contrôles ciblés passent dans `v23-all/`, mais une affirmation incorrecte de preuve de portée absente reste dans le texte nominal, détectée par lecture humaine. Les résultats ne constituent pas six explications validées ; les anciennes réponses restent conservées.

**Correction des scores du 7 octobre :** voir le [bilan ciblé](../docs/SCORE_FIX_20261007.md). Affichage du score sur la carte ; disponibilité numérique décidée par le registre et explication Llama explicite pour les quatre capacités supervisées. Un essai réel 1.02 corrigé retourne `scored` ; le premier essai échoué reste conservé.

La [vérification HTTP finale de 1.02](results/score-fix-20261007/http-1.02-final.json) a terminé avec `scored`, un score de classe fictif non calibré de 0.9691052301304871 et une explication française. Les 28 tests Python ciblés passent ; l’interface servie affiche le score et le rôle d’explication de Llama. Cette vérification ne constitue pas une nouvelle évaluation complète des 31 idées.

Les [quatre vérifications HTTP numériques](results/score-fix-20261007/verification-numeric-all.json) de 1.02, 2.06, 3.01 et 3.02 ont terminé avec une réponse Ollama réelle chacune, `scored` et `profiles-v2.1`. Les scores restent fictifs et non calibrés. Les contrôles ciblés passent ; les explications de 2.06 et 3.02 gardent des formulations ambiguës détaillées dans le bilan. Aucune nouvelle campagne des 31 idées ni validation métier n’est revendiquée.

**Présentation du 7 octobre 2026 :** l’interface 8005 utilise les profils actuels : `profiles-v2.1` pour les quatre capacités numériques et `profiles-v2` pour les autres idées. Les contrôles spécialisés et la revue humaine restent affichés ; les options de comparaison avec V1 sont retirées. Huit contrôles de DOM simulé passent avec `python model_workflow/check_latest_ui.py` (aucune nouvelle inférence, aucun nouveau résultat métier). Les campagnes et résultats historiques ci-dessous restent conservés.

Pour une présentation complète du projet, lire le [rapport de synthèse du 5 octobre 2026](../docs/RAPPORT_PROJET_IDP_20261005.md) ou sa [version imprimable](../docs/RAPPORT_PROJET_IDP_20261005.html) : 31 idées, architectures, images Docker, lancement, résultats et limites. Le rapport décrit les traces existantes ; sa rédaction n’ajoute aucune validation des modèles.

**Extension du 5 octobre 2026 — comparaison V1/V2 et contrôles sémantiques :** les anciennes campagnes restent conservées. Lire le [guide de démonstration V1/V2](../docs/REVIEW_V2_GUIDE.md), le [rapport avant/après](results/review-v2-20261005/final01/REPORT.md), la [matrice des 31 idées](results/review-v2-20261005/final01/MATRICE_31.csv) et la [grille de revue humaine à compléter](results/review-v2-20261005/final01/HUMAN_REVIEW.csv). L’interface [localhost:8005](http://localhost:8005) propose V1 avec contrôles ciblés et V2 expérimentale avec claims ; les propositions originales, contradictions et désaccords restent visibles. Aucun fine-tuning Llama ni actuateur de production.

Les [231 cas fonctionnels](results/review-v2-20261005/final01/functional.json) et [27 tests logiciels](results/review-v2-20261005/qualification-final.log) passent. Les [vérifications HTTP et DOM simulé](results/review-v2-20261005/interface-final.json) couvrent les 31 JSON, le choix de version et l’absence de validation verte sur le seul accord ; ce n’est pas un test de rendu dans un navigateur réel. Les [38 fichiers scellés historiques](results/review-v2-20261005/preservation-final.json) sont préservés.

La nouvelle [comparaison figée](results/review-v2-20261005/final01/comparison.json) contient **72 réponses réelles** sur 36 cas fictifs appariés : **29/36 décisions attendues en V1, 18/36 en V2**, avec 13 régressions et 2 corrections. V2 est donc expérimentale. Les formats et références sont valides dans les deux versions ; ce constat ne valide ni les explications ni la causalité. Les contrôles ciblés détectent 12 réponses V2 comportant des problèmes sémantiques, avec une couverture de vérification différente de V1. Les erreurs originales sont conservées ; les scores humains restent non renseignés.

Une [comparaison supplémentaire par l’API authentifiée](results/review-v2-20261005/interface-comparison-real.json) a terminé ses deux appels réels V1/V2 sur le même JSON 1.01 issu de la probe Docker historique. Elle vérifie le parcours HTTP et l’enregistrement des deux réponses ; elle est séparée des 72 appels sur fixtures et ne constitue pas une seconde campagne complète des 31 idées.

Le [trajet Docker](results/review-v2-20261005/docker01/journey.json), le [redémarrage Redis isolé et son nettoyage](results/review-v2-20261005/docker01/isolated_restart_restoration.json) et le [trajet après collecte](results/review-v2-20261005/post-collection/integration.json) ont été exécutés. La [vérification des sources](results/review-v2-20261005/source-checks.json) confirme les bytes du handler, mais aucun diff réel de lignes modifiées : 3.06 reste limité. Trivy est absent : aucun scan réel de vulnérabilités validé. Ces preuves Docker sont distinctes des cas fictifs de la comparaison des modèles. La revue humaine et les validations sur données pertinentes restent nécessaires ; les régressions V2 empêchent une promotion globale.

**Extension du 4 octobre 2026 — modèles personnalisés :** 31 profils Ollama distincts configurés à partir des mêmes poids Llama, sans fine-tuning. L’interface dédiée est sur [localhost:8005](http://localhost:8005) ; lire le [guide de présentation du workflow](../docs/PERSONALIZED_MODELS_WORKFLOW.md). La nouvelle campagne et ses traces sont conservées séparément dans `results/personalized-workflow-20261004/run01/`. Les propositions du modèle et les contrôles spécialisés restent séparés ; les phases CI sont rejouées en simulation, avec une collecte Docker réellement exécutée et une provenance explicite des données fictives. Cette extension ne remplace pas les preuves historiques ci-dessous.

Le [rapport des 31 modèles](results/personalized-workflow-20261004/run01/REPORT.md) et la [matrice CSV](results/personalized-workflow-20261004/run01/MODELS_31.csv) attestent 31 réponses Ollama, 27 concordances et 4 désaccords conservés. Onze tests logiciels passent ; un test supplémentaire via l’API a répondu `configuration` pour 1.01. Les trajets applicatifs avant/après probes, le redémarrage Redis jetable et les 31 profils installés sont vérifiés séparément. Les erreurs sémantiques de modèles, le scanner absent et les données fictives empêchent toute déclaration de validation en production.

**Mise à jour du 4 octobre 2026 :** la nouvelle version du laboratoire ajoute une interface authentifiée sur [localhost:8003](http://localhost:8003), des contrats stricts, un stockage SQLite et un registre hors ligne. Voir le [bilan vérifiable](results/hardened-20261003/REPORT.md), la [matrice des 31 idées](../docs/hardened/MATRICE_31.md), les [architectures et maturités](../docs/hardened/ARCHITECTURE.md) et le [guide d’exploitation et de présentation](../docs/hardened/EXPLOITATION.md). Les preuves sont dans `results/hardened-20261003/` ; les campagnes historiques ci-dessous sont conservées.

La qualification livrée compte **81 tests logiciels et 155 cas fonctionnels réussis**. Dix exécutions de diagnostic/explication Llama réelles sont conservées, avec leurs erreurs et la correction du schéma d’explication. La restauration Voting App a été vérifiée séparément par son trajet complet. Aucun entraînement Llama, aucun résultat métier ni statut de production n’est revendiqué. Les quatre entraînements logistiques restent explicitement fictifs et hors ligne.

Pour tester les 31 agents depuis une interface avec progression et un parcours de présentation, voir le [guide pour le professeur](../docs/AGENTS_INTERFACE.md). Les nouvelles exécutions sont enregistrées dans `results/interface-agents31/`, séparément de la campagne historique décrite ci-dessous.

La baseline et l’agent déterministe restent les références. Qwen est suspendu pour le diagnostic principal et conservé uniquement pour l’investigation des références. Llama est comparé en mode adaptatif et avec une collecte fixe de six sources. Aucun modèle n’est téléchargé ou entraîné.

Depuis PowerShell, entrer dans Ubuntu avec `wsl -d Ubuntu`, puis exécuter ces commandes dans **bash Linux** :

```bash
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
test "$(uname -s)" = Linux
.venv-wsl/bin/python --version
docker compose version
bash lab/start_ollama_local.sh
export IDP_LAB_BATCH=evidence-20261002
.venv-wsl/bin/python -m lab.evidence_audit
.venv-wsl/bin/python -m lab.evidence_validate
.venv-wsl/bin/python -m lab.evidence_campaign develop
.venv-wsl/bin/python -m lab.evidence_campaign develop --iteration filtered
.venv-wsl/bin/python -m lab.evidence_campaign prepare
.venv-wsl/bin/python -m lab.evidence_campaign verify
.venv-wsl/bin/python -m lab.evidence_campaign run
.venv-wsl/bin/python -m lab.evidence_report
.venv-wsl/bin/python -m lab.evidence_findings
```

La campagne livrée est déjà exécutée ; `run` reprend uniquement les diagnostics absents et conserve les erreurs. Ne pas relancer `audit` pour remplacer les empreintes d’une campagne existante. Pour une nouvelle campagne, choisir un autre `IDP_LAB_BATCH`. `prepare` refuse une campagne déjà préparée ou figée. Un changement de code, de prompt, de preuve, de corpus ou de paramètres après le gel bloque `verify` : reclasser le lot en développement et créer un autre lot avant une nouvelle mesure finale.

Les traces `development/diagnostics` correspondent à la première version v4 archivée dans `runtime/evidence_llm-v4.py`. La version livrée v4.1 est retestée dans `development/filtered`. Relancer aujourd’hui `develop` sur un nouveau batch exécute v4.1 ; cela ne reproduit pas à l’identique l’ancien code v4. Les erreurs et timeouts de cette première étape sont conservés. Après l’accumulation observée de cache/swap, le protocole v4.1 décharge et précharge le modèle avant chaque diagnostic, puis le décharge. Les ressources et durées de préchargement sont tracées séparément et ajoutées au coût total exporté.

Le Python utilisé est `.venv-wsl/bin/python`, distinct de `.venv/Scripts/python.exe`. Les dépendances locales sont dans `requirements.ollama.lock.txt`. Docker utilise le contexte Linux courant et le socket Unix de WSL ; aucune commande ne dépend de Hyper-V ou d’un chemin Windows `npipe`.

Les fichiers `evidence_llm.py`, `evidence_campaign.py`, `evidence_report.py` et `test_evidence.py` constituent une nouvelle version. Les anciennes politiques `llm.py` et `agent.py` ainsi que leurs rapports restent inchangées.

Une observation fournie contient `evidence_id`, `origin`, `timestamp`, `available_at`, `timestamp_kind` et `content`. Un ID est stable pour le même run, la même origine et le même contenu/datage. Une date absente est explicitement la disponibilité du snapshot, sans prétendre connaître l’heure de l’événement. Les dates avec fuseau sont comparées en UTC ; les observations postérieures à la décision sont écartées. Les six outils sont limités aux fichiers de la vue du run, avec validation des arguments, protection des liens symboliques, budget et délai global. Les contrôleurs privés et labels ne sont jamais des outils.

La sortie finale ne contient que `category`, `evidence_ids`, `justification`, `missing_information`, `next_check`, `abstention_reason`. Aucun remplacement de référence, fallback déterministe ou réparation automatique. Les requêtes API et réponses brutes sont conservées ; les traces ne demandent ni n’enregistrent un raisonnement privé. La validité d’un ID ne suffit pas à valider une justification : `HUMAN_REVIEW.md` définit la revue à effectuer.

Le lot précédent de 19 cas est entièrement reclassé développement/régression. Les appels réels sélectionnés servent à reproduire ses défauts, les tests à client simulé à vérifier les limites du logiciel. Le nouveau lot contient 16 instances de probes/transformation, avec des familles apparentées documentées : contraintes pip, paramètres Redis/PostgreSQL, erreurs du handler, assertions avec queue factice, parcours sain, GET sain, manque/corrélation des preuves et processus isolés arrêtés. Les six tentatives d’un contrat ne sont pas six incidents.

Le corpus contient exclusivement des documents de développement antérieurs ; les résolutions non vérifiées sont retirées du texte structuré. Aucune solution du nouveau scénario ni prédiction de la baseline n’entre dans la collecte fixe. Le test est créé après le développement, avec snapshots figés et disponibles au moment de décision. Il mesure un transfert entre instances contrôlées de familles déjà connues, pas une généralisation à des familles entièrement nouvelles. Une future évaluation doit réserver des incidents chronologiquement ultérieurs et des groupes indépendants, exclure doublons et documents contenant leurs solutions, puis faire vérifier les labels par les responsables de service.

Les probes sont des conteneurs jetables sur les images locales avec `--pull=never`, sans changement des services principaux. Un probe sain vérifie un nouveau vote jusqu’au worker, PostgreSQL et au flux Socket.IO ; le second ne valide que GET. Aucun nouveau déploiement ni restauration applicative n’est revendiqué. Les anciennes validations `source_only` restent des validations de fichiers.

Artefacts : [rapport séparé](results/evidence-20261002/sealed/REPORT.md), `audit-before-changes.json`, `software-validation.json`, `development/diagnostics/`, `sealed/manifest.json`, `sealed/config.json`, `sealed/order.json`, `sealed/controller/executions/`, `sealed/diagnostics/`, `sealed/evaluation.json`, `sealed/cases.csv`, `sealed/human-review.csv`.

Campagne exécutée : 53 tests logiciels passent, Compose est valide, 64 diagnostics sont enregistrés sur 16 instances contrôlées, sans timeout dans le lot final. Scores de catégorie et validation complète : baseline 10/16, agent déterministe 10/16, Llama adaptatif 9/16, collecte fixe avec Llama 10/16. Les deux variantes Llama ont chacune 16 schémas et listes d’IDs valides, mais seulement 14 réponses acceptées par toutes les règles. La collecte fixe échoue sur les trois cas ambigus. La revue humaine reste non mesurée ; aucun gagnant final n’est choisi.

`evidence_findings` ajoute uniquement une lecture après scoring : les tentatives refusées, les abstentions brutes/acceptées et les liens de provenance. Il ne modifie ni les labels ni les politiques ni les scores. Les 12 noms de familles forment 8 composantes lorsqu’on réunit les transformations avec leurs sources, sans les assimiler à des incidents indépendants. Les fichiers `findings.json` et le complément du rapport explicitent ces limites.

Protocole natif : [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling). Schéma structuré, paramètres et compteurs : [API chat](https://docs.ollama.com/api/chat).
