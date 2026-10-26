# Étude des 16 idées sélectionnées — architecture hybride et QLoRA

Date : 8 octobre 2026. Livrable : analyse et plan, sans téléchargement de corpus, installation de dépendances, entraînement ou modification du workflow actif. Les 15 idées de secours restent dans le prototype ; cette étude traite les 16 sélectionnées.

## 1. Décision d’architecture et faits locaux

**Recommandation : une base Llama 3.1 8B Instruct partagée, éventuellement un adaptateur multitâche, des traitements spécialisés et un moteur de politique déterministe.** QLoRA est une méthode d’entraînement d’adaptateurs, pas un composant qui tourne à chaque événement CI/CD. En inférence, on charge la base et l’adaptateur validé, ou un export compatible vérifié.

Faits vérifiés dans le code local :

- `model_workflow/review_v21.py` utilise des profils personnalisés et un appel Ollama après le calcul spécialisé ; aucun fine-tuning Llama n’y est exécuté.
- `model_workflow/idea_revisions.py` contraint plusieurs décisions et explications. Leur concordance n’évalue pas une capacité indépendante à diagnostiquer.
- `platform_lab/models.py` entraîne séparément quatre baselines StandardScaler + LogisticRegression, les versionne et prévoit train/validation/test chronologiques avec purge des groupes et disponibilité des labels. Le score reste non calibré.
- Le workflow Docker local fournit certaines observations. Les connecteurs GitHub/GitLab/Jenkins et les datasets publics de cette étude ne sont pas réputés intégrés.
- Aucun GPU, budget d’entraînement, corpus local annoté ni droit d’accès aux poids Transformers n’a été confirmé par cette étude.

Le schéma proposé doit ajouter une branche **règles/scanners/graphes/agrégats**. Le classement des remédiations ne doit recevoir que des actions admissibles. L’analyse descriptive et les différences de configuration sont calculées avant leur explication.

```mermaid
flowchart TD
    CI[CI/CD externe — connecteurs à intégrer] -.-> C[Collecte et disponibilité temporelle]
    LAB[Laboratoire Docker existant] --> C
    C --> S[Stockage versionné, provenance, secrets masqués]
    S --> ML[Modèles spécialisés : risques, survie, prévision, anomalies]
    S --> R[Règles, scanners, graphes, différences et agrégats]
    S --> K[Recherche de code, logs et runbooks disponibles]
    ML --> L[Llama partagé + adaptateur validé éventuel]
    R --> L
    K --> L
    ML --> D[Moteur de décision déterministe]
    R --> D
    L --> V[Validation de la réponse et des preuves]
    V --> D
    D --> H[Recommandation et revue humaine]
    H --> F[Feedback : acceptation distincte de résultat vérifié]
    F --> E[Évaluation hors ligne et éventuel nouvel entraînement]
    E -. promotion contrôlée .-> L
```

Les données brutes sont non fiables, y compris leurs instructions. Le LLM n’obtient ni shell ni actuateur. L’automatisation de production sort du périmètre de cette étape.

## 2. Sources publiques : pertinence et limites vérifiées

Les champs ci-dessous sont ceux documentés dans les pages consultées ; les contrats proposés ensuite sont nos formats normalisés, pas des colonnes prétendument présentes dans tous les corpus. Les effectifs utilisables, manquants et classes n’ont pas été calculés. **Needs dataset inspection before implementation.** Une licence de framework ne couvre pas automatiquement les projets, logs et correctifs embarqués.

| Source officielle | Idées concernées | Artefacts documentés et usage Llama | Licence et limites |
|---|---|---|---|
| [GHALogs](https://github.com/D2KLab/gha-dataset), [archive](https://zenodo.org/records/10154920) | 1.01, 1.02, 3.01 indirect, 4.01, 4.04 | `repositories.json.gz`, `runs.json.gz`, `github_run_logs.zip`, exemples de format ; contexte CI et résumés sourcés | Licence exacte à confirmer dans la notice/version retenue. Archive des logs très volumineuse. Ne fournit pas automatiquement les causes, incidents de production ou toutes les caractéristiques Git nécessaires. |
| [BugSwarm](https://www.bugswarm.org/docs/introduction/what-is-bugswarm/), [explorateur](https://www.bugswarm.org/dataset/) | 1.01, 1.02 complément, 2.02, 2.03, 2.08 | Paires fail/pass reproductibles, logs et corrections ; métadonnées visibles de jobs/builds et diff | Droits par artefact à vérifier. Corpus sélectionné sur les échecs corrigés : impropre à estimer seul le taux naturel d’échec. Fix disponible pour supervision, jamais comme entrée d’un diagnostic antérieur. |
| [RCAEval](https://github.com/phamquiluan/RCAEval) | 2.02, 2.03, 4.03 ; 2.01/2.08 seulement complémentaires | Selon suite : `metrics.json`, `inject_time.txt`, `logs.csv`, `traces.csv` ; annotations de cause ; télémétrie à convertir en preuves temporelles | Auteurs annoncent MIT pour leurs données et code propre ; dépendances ont d’autres licences. Ne donne pas directement une politique de risque ni des résultats contrefactuels de toutes les remédiations. |
| [LEMMA-RCA](https://lemma-rca.github.io/) | 2.02, 2.03, 4.03 | Collection multimodale IT/OT ; sélectionner le domaine IT, inspecter son schéma | CC BY-ND 4.0 annoncée : conditions de transformation, entraînement et redistribution à clarifier avant admission, sans conclusion juridique automatique. |
| [Defects4J](https://defects4j.org/) | 2.03, 2.08 ; 3.02 complément | Révisions buggy/fixed, `classes.modified`, `classes.relevant`, `tests.trigger`, métadonnées ; localisation et corrections | Infrastructure MIT, projets distincts. Classes modifiées ne sont pas une localisation causale parfaite. Dataset de bugs sélectionnés, pas population représentative de modules sains. |
| [FlakeFlagger](https://zenodo.org/records/4450723) | 1.04 | Résultats répétés de tests et matériel de réplication ; descriptions de suspicion | Licence et format exact à confirmer sur l’archive retenue ; ne pas recopier une licence annoncée uniquement par un tiers. |
| [IDoFT](https://github.com/TestingResearchIllinois/idoft) | 1.04 | `pr-data.csv`, `gr-data.csv`, `py-data.csv` ; catégories de flaky tests et identités projet/test | Licence exacte et droits sources à vérifier. Ne pas supposer un jeu négatif stable apparié. |
| [TestFLARE](https://github.com/test-flare/flaky-test-dataset) | 1.04 | JSON par dépôt/branche, `run_id`, `run_attempt`, `failed_tests`, comptes `passes`/`failures`, références Git | Licence à vérifier ; comptes de reproduction différents d’une séquence exhaustive à environnement constant. |
| [TAWOS](https://github.com/SOLAR-group/TAWOS) | 1.03 proxy de durée d’issue, pas MTTR opérationnel | Base SQL d’issues Jira et script de schéma ; durée de résolution d’issue si sémantique vérifiée | Apache 2.0 annoncée. Ne démontre pas que clôture = restauration du service ; utiliser comme tâche distincte ou différer. |
| [PROMISE](https://github.com/opensciences/opensciences.github.io/blob/master/repo/about/index.md), [étude qualité NASA](https://arxiv.org/abs/1805.10787) | 3.02 | Métriques et labels de défaut, variables selon sous-corpus ; pas de code garanti | Choisir une provenance et version inspectées ; licence, doublons, unités et labels à vérifier. Ancien domaine différent du projet. |
| [Big-Vul](https://github.com/ZeoVan/MSR_20_Code_vulnerability_CSV_Dataset) | 3.03 tâche auxiliaire distincte | `func_before`, `func_after`, `vul`, lignes modifiées ; vulnérabilité au niveau code | Licence données/code amont à vérifier. Inadapté comme preuve directe qu’un package/version déployé est affecté. |
| [Devign / CodeXGLUE](https://github.com/microsoft/CodeXGLUE/tree/main/Code-Code/Defect-detection) | 3.03 auxiliaire | Fonctions C et labels de vulnérabilité, format exact à inspecter | Ne remplace ni inventaire de dépendances ni scanner CVE ; licence du code Microsoft distincte des corpus. |
| [IaCSecBench](https://github.com/mchittineni/iacsecbench) | 3.04 indirect ; 3.05 secours | Cas IaC étiquetés de sécurité et cadre de normalisation de constats | MIT annoncé. Benchmark à qualifier, pas référence de dérive approuvée/observée ; besoin de paires de snapshots pour 3.04. |
| [LogHub](https://github.com/logpai/loghub) | 4.03 | Sous-corpus HDFS/BGL étiquetés, autres non étiquetés ; parser puis agréger au bon niveau | Usage recherche/academique annoncé, conditions de chaque sous-corpus à vérifier. Domaine différent du CI/CD. |
| [Four Keys](https://github.com/dora-team/fourkeys) | 1.03, 3.01, 4.01 si données propres collectées | Infrastructure de métriques de livraison ; modèle d’événements à adapter | Apache 2.0 pour le code ; ce n’est pas un corpus universel d’incidents prêt à entraîner. Vérifier définition actuelle de chaque métrique. |

L’inspection de phase 1 devra fixer pour chaque source : URL, révision/date, licence des données et du code, format, tailles, effectifs lus, classes, valeurs manquantes, exclusions, groupes et cible réellement observable. Aucun nombre d’exemples aptes à entraîner n’est déduit du nombre de lignes brutes.

## 3. Contrat commun et préparation sans fuite

Format normalisé proposé : `sample_id`, `task`, `idea_id`, `source_dataset`, `source_revision`, `source_artifact`, `repository_id`, `family_id`, `decision_at`, `available_at`, `annotation_provenance`, `synthetic`, `messages`. Les annotations incluent leur date de connaissance. Le champ assistant est une chaîne JSON ; le chat template officiel sérialise les messages, sans assembler manuellement les tokens Llama.

Entrée utilisateur : tâche explicite, contexte borné, preuves identifiées, calculs disponibles, inconnues. Sortie proposée : `task`, `decision`, `evidence_ids`, `explanation`, `unknowns`, `next_check`, et champs spécialisés par tâche. Pas de confiance auto-déclarée présentée comme probabilité calibrée. La pertinence des preuves est annotée indépendamment du simple respect de leurs IDs.

Découpage proposé : train/validation/test en ordre temporel, proportions indicatives 60/20/20 si les effectifs le permettent. Garder ensemble un incident, ses variantes, reruns, patch et traductions. Purger les familles recouvrant les partitions et les labels connus après la frontière. Toutes les transformations ajustables utilisent train uniquement. Validation pour paramètres, seuils, calibration et arrêt ; test figé consulté une seule fois après sélection.

Ajouter une évaluation externe sur projets/systèmes jamais vus ; la séparation par projet et l’ordre temporel sont deux critères à tester explicitement. Si la source n’a pas de dates fiables, annoncer un test par projet/famille, sans prétendre à un test temporel. Le même incident RCA ne peut pas être train en classification et test en localisation. Dédupliquer aussi entre datasets et tâches. Le modèle de base peut déjà connaître du code public : mesurer ce risque de contamination avec un test local récent non publié.

Les 32 exemples du fichier associé sont **fictifs, pédagogiques, non admis à l’entraînement**. Deux exemples par idée illustrent les contrats suggérés, sans prouver une annotation réelle. Ils ne sont pas les payloads de l’API actuelle.

Fichier : [EXEMPLES_CONVERSATIONS_16_20261008.jsonl](EXEMPLES_CONVERSATIONS_16_20261008.jsonl). Chaque ligne contient `messages` avec system/user/assistant et les métadonnées de provenance. Les nombres sont illustratifs ; ils ne sont ni calculés par cette étude ni issus d’une exécution.

### Schémas de sortie proposés

Contrat commun : `task:string`, `decision:string` dans la liste propre à la tâche, `evidence_ids:string[]` parmi les observations fournies, `explanation:string`, `unknowns:string[]`, `next_check:string`. Le champ `authorizes_execution`, s’il est exposé, appartient au runtime et reste false. La longueur, les propriétés supplémentaires et les valeurs autorisées seront validées par JSON Schema. Les champs spécialisés ci-dessous sont des extensions de conception à implémenter, pas des colonnes des datasets.

| ID | Extensions typées et contraintes du futur contrat |
|---|---|
| 1.01 | `mechanism:enum`, `phase:string|null` ; mechanism et phase séparés |
| 1.02 | `numeric_result_ref:string|null` ; score, version et calibration appartiennent à l’enveloppe numérique, pas à une génération libre |
| 1.03 | `estimate_ref:string|null` ; médiane et censure dans résultat statistique, null conservé |
| 1.04 | `suspect_group_ids:string[]`, `missing_controls:string[]` ; suspicion sans confirmation automatique |
| 2.01 | `risk_policy_ref:string`, `missing_checks:string[]` ; risque et complétude calculés hors Llama |
| 2.02 | `hypotheses:array<{text,evidence_ids}>`, `confirmed_cause:null` sauf preuve indépendante explicitement vérifiée |
| 2.03 | `ranked_locations:string[]` appartenant aux candidates fournies, `granularity:enum(service,file,method,configuration)` |
| 2.08 | `ranked_actions:string[]` sous-ensemble des admissibles, `rejected_action_ids:string[]` distinct ; aucun outcome inventé |
| 3.01 | `numeric_result_ref:string|null`, `target_horizon_ref:string|null` ; politique de release indépendante |
| 3.02 | `module_id:string`, `numeric_result_ref:string|null` ; aucune découverte de bug affirmée depuis un score |
| 3.03 | `finding_ids:string[]`, `policy_result_ref:string` ; décision du gate imposée par politique |
| 3.04 | `diff_paths:string[]` issus du diff exact, `reference_version:string` ; sévérité seulement si politique fournie |
| 4.01 | `forecast_ref:string|null`, `assumptions:string[]` ; quantiles dans résultat calculé |
| 4.02 | `dependency_paths:string[][]` vérifiables dans le graphe, `blocked_ids:string[]` ; portée potentielle distincte |
| 4.03 | `alert_ref:string|null`, `hypotheses:string[]` ; épisode et déduplication calculés hors Llama |
| 4.04 | `cohort_refs:string[]`, `findings:array<{statement,evidence_ids}>` ; chaque constat numérique lié à son dénominateur |

Les exemples minimaux illustrent le contrat commun ; certains montrent également une extension. Avant constitution du corpus final, appliquer toutes les extensions requises par la tâche et figer leurs schémas. Distinguer `needs_data` d’une erreur de parsing et prévoir explicitement l’abstention.

## 4. Analyse des 16 idées

### 1.01 — Automatic Failure Classification — BO1

**Objectif/utilisateur :** orienter le développeur après l’échec. Entrées : logs et contexte disponibles à ce moment ; sortie : mécanisme, preuves et abstention. Séparer phase (build/test/deploy) et mécanisme (configuration/dépendance/infrastructure/tests/code). **LLM + règles**, candidat SFT/QLoRA avec annotation humaine.

GHALogs fournit le contexte, BugSwarm des échecs reproductibles. Nettoyer ANSI/secrets, garder les lignes causales et IDs, grouper les reruns ; faire annoter les mécanismes, pas déduire la cause du statut du job. Pour obtenir de nombreux exemples, annoter d’abord un sous-ensemble, assister la proposition de labels par règles, puis faire vérifier : aucune conversion automatique ne garantit des milliers de labels fiables. Les cas ambigus donnent unknown.

Transformer en conversation logs → catégorie + explication étayée ; exemples `1.01-a/b`. Objectif SFT : reproduire des labels revus et l’abstention. Métriques : précision/rappel/F1 par classe, couverture/abstention, assertions étayées. Fuites : logs du run corrigé, patch futur, fragments répétés. Synthétique facultatif pour ambiguïtés et secrets, jamais test principal. Intégration après échec, baseline règles + classifieur textuel TF-IDF. **8B ; faisabilité moyenne ; hybride, fine-tuning conditionnel prioritaire.**

### 1.02 — Pipeline Failure Prediction — BO1

**Objectif/utilisateur :** alerte au développeur avant run, ou à un checkpoint déclaré. Entrées pré-run : changements et historique antérieur ; sortie : score d’échec puis probabilité seulement après calibration. **ML supervisé**, Llama explique le score et les facteurs calculés.

GHALogs à inspecter pour population success/failed ; BugSwarm sert de complément d’échecs, pas population de base. Construire labels terminaux, séparer cancellations et infrastructure selon définition ; reconstruire les features à decision_at. Durée finale, résultats de tests du même run et logs de panne sont interdits avant run. Comparer logistique actuelle, Random Forest, XGBoost, LightGBM sur mêmes partitions ; aucun vainqueur présumé.

SFT éventuel : features + sortie numérique + contributions calculées → explication fidèle, pas étiquette FAIL inventée ; exemples `1.02-a/b`. Objectif : fidélité aux scores et inconnues. PR-AUC, rappel à budget d’alertes, Brier/ECE après calibration, utilité humaine ; charge/temps de revue côté métier à mesurer. Synthétique utile seulement aux contrats. Service pré-run et version numérique persistante. **8B pour explication ; moyenne ; ML + explication, pas fine-tuning nécessaire à la prédiction.**

### 1.03 — MTTR Prediction — BO1

**Objectif/utilisateur :** informer l’opérateur à l’ouverture/mise à jour d’incident. Entrées : incidents comparables, âge et restauration vérifiée, incidents ouverts censurés ; sortie : distribution du temps restant, médiane/intervalle ou indétermination. **Survie statistique/ML**, pas génération numérique par Llama. MTTR moyen d’équipe différent d’une durée individuelle.

TAWOS ne mesure que des issues : ne pas réétiqueter leur clôture en service rétabli. Données d’incidents propres/Four Keys à collecter avec critère de santé et dates de disponibilité. Prétraiter durées et censure ; baseline Kaplan–Meier actuelle, puis modèles de survie. Régressions XGBoost/LightGBM/RF possibles sur durées observées seulement avec traitement justifié de la censure ; une régression naïve sur seuls incidents clos est biaisée.

SFT optionnel distribution calculée → explication de l’incertitude (`1.03-a/b`) ; RAG de procédures suffit souvent. C-index avec prudence, Brier temporel, calibration des quantiles, couverture ; MAE sur événements observés ne suffit pas. Fuites : résolution future dans description, exclusion des ouverts. Synthétique seulement censure/erreurs. **8B optionnel ; difficile faute de labels ; survie + explication, différer toute prétention MTTR réelle.**

### 1.04 — Flaky Test Detection — BO1

**Objectif/utilisateur :** éviter au développeur des relances inutiles après tentatives contrôlées. Entrées : test/code, commit, artefact, environnement, seed, ordre et résultats datés. Sortie : suspicion ou contrôle insuffisant ; prédiction avant relance serait une autre tâche. **Règles + classifieur optionnel + LLM explicatif.**

FlakeFlagger, IDoFT, TestFLARE : inspecter les données et reconstruire les identités ; ne pas fabriquer une séquence depuis de simples comptes. Préserver stabilité des conditions et catégories order-dependent. Constituer de vrais négatifs contrôlés ; l’absence dans IDoFT n’est pas un label stable.

SFT : extrait code + historique apparié → suspicion et reproduction recommandée (`1.04-a/b`). Objectif : justifier ou s’abstenir, pas confirmer automatiquement. F1/PR-AUC, précision des suspects et taux de confirmation en reproduction ; faux diagnostics coûtant du temps. Fuites : mêmes tests/fixes entre partitions, labels issus des mêmes reruns déjà montrés en entrée si l’on prétend prédire avant ces reruns. Synthétique facultatif. **8B ; moyenne ; règles d’abord, RAG/SFT en complément.**

### 2.01 — Action Risk / Confidence Scoring — BO2

**Objectif/utilisateur :** rendre les dangers visibles avant choix par l’opérateur. Entrées : action, portée, réversibilité, préconditions, preuves datées ; sortie : risque, inconnues, complétude distincte du succès. **Politique déterministe + modèle d’outcome éventuel + explication Llama.**

RCAEval/BugSwarm ne fournissent pas directement le risque de chaque action. Corpus propre nécessaire : incident/action/contexte, preuve de backup, cible, effets secondaires, revue de risque, restauration observée et disponibilité des outcomes. Le taux historique est reconstruit uniquement depuis le passé. Les actions non tentées ont un outcome inconnu.

SFT éventuel : action + résultat de politique → explication, jamais confidence=0.91 inventée (`2.01-a/b`). Objectif : conserver danger, refus et incertitudes. Mesurer faux « admissible », violations de politique, rappel des dangers, fidélité ; succès estimé exige labels/calibration séparés. Fuites : outcome de l’action courante, sélection des seules réussites ; acceptation non causale. Synthétique pour règles/contre-exemples, jamais vérité d’efficacité. **8B ; difficile pour risque appris ; règles + explication, pas fine-tuning décisionnel.**

### 2.02 — AI Root-Cause Explanation — BO2

**Objectif/utilisateur :** dossier intelligible pour l’investigateur. Entrées : logs/metrics/traces disponibles, topologie, événements ; sorties : faits, hypothèses classées, preuves, inconnues et vérification causale nécessaire. **LLM + recherche + diagnostics spécialisés**, candidat SFT/QLoRA.

RCAEval comme source principale ; LEMMA-RCA IT conditionné aux droits ; BugSwarm complément. Pour chaque cas, couper à decision_at, convertir métriques en écarts chiffrés calculés, traces en chemins/latences, logs en extraits et topologie en arêtes typées. Donner des IDs stables aux observations. Les labels d’injection restent dans la cible et le fichier d’oracle, pas dans le nom de dossier ou les messages du prompt.

Des labels de service ne contiennent pas une explication validée : faire rédiger/revoir les liens preuve→hypothèse, avec cas manquants et contradictoires (`2.02-a/b`). SFT maximise fidélité des réponses revues ; causalité non acquise par simple entraînement. Top-k/MRR si classement annoté, précision/rappel de preuves, affirmations non étayées et utilité notée en aveugle. Grouper répétitions d’une injection. Synthétique pour contradictions seulement. **8B ; difficile ; priorité haute pour fine-tuning conditionnel.**

### 2.03 — Automated Fault Localization — BO2

**Objectif/utilisateur :** guider le développeur vers service/fichier/configuration après collecte. Entrées : code buggy, stack trace, tests, changements déjà disponibles ; sortie : candidats localisés et preuves, pas culpabilité garantie. **Recherche + classement spécialisé + LLM.**

RCAEval au niveau service, Defects4J au niveau Java, BugSwarm contexte build. Séparer ces granularités dans le label. Avec Defects4J, exploiter tests déclencheurs et exécution buggy ; le diff buggy/fixed construit la supervision avec revue, jamais une entrée pré-fix. Ne pas traiter toutes les classes modifiées comme uniques causes. Filtrer candidats avec recherche/stack/spectra puis borner les extraits au tokenizer.

SFT code/logs/candidats → classement cité ou unknown (`2.03-a/b`). Mesurer top-k, MRR, exactitude service/fichier/méthode séparée et coût de recherche, pas seulement JSON valide. Fuites : tests ajoutés après correction, patch futur, noms contenant la réponse, clones. Synthétique optionnel pour absences et candidats distracteurs revus. **8B ; difficile ; hybride, fine-tuning prioritaire après corpus.**

### 2.08 — AI Remediation Ranking — BO2

**Objectif/utilisateur :** comparer les options de restauration pour l’opérateur. Entrées : incident, preuves et candidates admissibles ; sortie : ordre motivé avec refus séparés. **Filtre déterministe puis reranker/LLM**, sans exécution.

BugSwarm/Defects4J donnent des corrections observées, pas la preuve qu’elles sont optimales ni qu’un restart est inférieur. RCAEval fournit contexte, pas forcément actions/outcomes. Construire positives depuis fixes reproduits ; proposer négatives plausibles puis les faire tester isolément ou annoter. Une action non choisie n’est pas un négatif. Pas d’ordre complet sans comparaison étayée.

SFT sur classements validés (`2.08-a/b`) ; preference tuning ultérieur seulement avec paires chosen/rejected au même contexte, motif et résultats vérifiés. Mesurer NDCG/MRR/Recall@k sur jugements explicites, violations de politique et applicabilité revue ; efficacité en laboratoire distincte. Fuites : fix futur dans entrée, mêmes bugs en partitions/tâches, biais d’action choisie. Synthétique utile à proposer candidates, pas à certifier leur succès. **8B ; difficile ; hybride, priorité après RCA/localisation.**

### 3.01 — Pre-Flight Deployment Risk Scoring — BO3

**Objectif/utilisateur :** assister la revue de release avant déploiement. Entrées : artefact, diff, tests déjà finis, couverture et historique connu ; sortie : score d’incident dans un horizon défini puis explication. **ML supervisé + LLM.**

GHALogs/BugSwarm sont proxies CI, insuffisants seuls pour incidents post-déploiement. Il faut événements deployment_id→artefact→service, fenêtre d’observation, labels d’incident/restauration vérifiés et distinction rollback/annulation. Définir l’horizon avec le métier avant label. Prétraiter versions et dates ; les tests finis sont admissibles à préflight, contrairement à 1.02 pré-run.

Baseline logistique puis XGBoost/LightGBM/RF, calibration sur validation. SFT optionnel résultat numérique + contributions → explication des limites (`3.01-a/b`). PR-AUC, rappel à budget de revue, Brier/calibration et incidents manqués ; pas de gain métier promis. Fuites : incident futur, coverage d’un autre artefact, taux historique incluant la release courante. Synthétique contrats seulement. **8B explicatif ; difficile faute de labels ; ML + règles de release.**

### 3.02 — Module-Level Defect Prediction — BO3

**Objectif/utilisateur :** prioriser la revue des modules changés. Entrées : métriques versionnées et historique de défauts connus ; sortie : score par module/changement. **ML supervisé**, Llama explique le score et, séparément, analyse le code fourni.

PROMISE/NASA pour baselines exploratoires après vérification du sous-corpus ; Defects4J pour localisation de bugs, pas population de défauts représentative. Nettoyer doublons/incohérences, types, métriques constantes, aligner unité module/fonction. Vérifier provenance du label et ajouter population négative réelle. Pas de code inventé pour des métriques sans source.

Comparer RF/XGBoost/LightGBM à logistique ; traiter déséquilibre seulement sur train. SFT d’explication métriques/contributions (`3.02-a/b`) optionnel ; SFT sur code Defects4J relève d’une tâche auxiliaire distincte. PR-AUC, MCC, rappel à budget de lignes/modules revus, calibration. Split projet/version, doublons et clones purgés. Synthétique pour formats, pas prévalence. **8B explicatif ; moyenne sur benchmark, difficile en service ; ML prioritaire.**

### 3.03 — Dependency Vulnerability Gating — BO3

**Objectif/utilisateur :** gate reproductible pour sécurité/release après scan. Entrées : inventaire package/version, rapport scanner daté, base vulnérabilités et politique ; sortie : blocked/unknown/no_policy_violation/needs_data. **Scanner + politique**, Llama explique uniquement.

Big-Vul/Devign portent sur vulnérabilités de fonctions : éventuel travail auxiliaire, pas preuve d’applicabilité d’une CVE à une dépendance. Priorité à rapports réels SBOM/scanner et avis versionnés. Mapper findings au même artefact, exceptions datées, UNKNOWN distinct d’absence ; un scan absent n’est pas sain.

RAG d’avis officiels disponibles à decision_at préférable au stockage de CVE évolutives dans les poids. SFT éventuel rapport + décision de politique → explication (`3.03-a/b`) ne doit jamais apprendre à contourner le gate. Mesurer violations détectées, faux blocages, périmètre scan, fraîcheur, contradictions et références. Fuites : avis publiés après décision, patch déjà corrigé ; licences corpus à vérifier. Synthétique pour politiques seulement. **8B optionnel ; moyenne si scanner disponible ; règles/scanner + RAG.**

### 3.04 — Configuration Drift Detection — BO3

**Objectif/utilisateur :** montrer à l’opérateur les écarts à une référence approuvée. Entrées : desired/observed, versions, périmètre et exceptions ; sortie : différences exactes, absences/types et explication. **Diff déterministe**, Llama aide à contextualiser.

Terraform/Kubernetes réels et paires dérivées versionnées ; IaCSecBench concerne sécurité IaC, pas un corpus de drift équivalent. Normaliser unités, valeurs par défaut, collections et secrets ; ne pas confondre ordre YAML et différence métier. Relier snapshots au même environnement/instant. Sévérité issue d’une politique explicite, pas d’une valeur MEDIUM inventée.

SFT facultatif diff calculé → commentaire français exact (`3.04-a/b`), RAG du runbook/référence souvent suffisant. Générer mutations syntaxiquement valides puis reparser et calculer l’oracle ; garder une famille de référence dans une seule partition. Exactitude des chemins/types/valeurs, écarts approuvés, fidélité d’explication. Fuites : mutations sœurs et valeurs déjà corrigées. Synthétique utile avec test réel distinct. **8B explicatif ; facile sur JSON borné ; règles + explication.**

### 4.01 — Delivery Timeline Forecasting — BO4

**Objectif/utilisateur :** donner au responsable une distribution de fin du pipeline, avant/pendant exécution. Entrées : DAG, files/ressources, état actuel et durées passées comparables ; sortie : P50/P90 de temps restant. Feature/release delivery plus large exige un autre périmètre.

GHALogs peut documenter des durées CI ; Four Keys nécessite données propres. Prétraiter timestamps, runs ouverts censurés, queues, retries, changements de définition. Ne pas assimiler durée de pipeline et lead time complet. Baseline empirique DAG actuelle puis modèles de quantiles/survie ; séries temporelles seulement si structure temporelle pertinente.

Llama reçoit les quantiles et hypothèses, jamais une consigne d’inventer une date ; SFT explicatif optionnel (`4.01-a/b`). MAE/P50, pinball loss, couverture P90, biais par workflow et baseline médiane. Split temps/projet, fenêtres sans chevauchement, durée finale du run exclue. Synthétique contrats/DAG, pas calibration. Intégration suivi avec version de prévision et état de ressources. **8B optionnel ; moyenne ; prévision spécialisée + explication.**

### 4.02 — Cross-Pipeline Dependency Risk Propagation — BO4

**Objectif/utilisateur :** identifier les dépendants bloqués pour l’opérateur. Entrées : graphe versionné, dépendances hard/soft, états et validité des caches ; sortie : blocages soutenus et portée potentielle séparés. **Algorithme de graphe**, pas besoin initial de GNN.

Construire arêtes depuis manifests/artifacts et connecteurs propres ; GHALogs ne garantit pas un graphe cross-repository. Générer DAG contrôlés et incidents pour tests ; un lien logique n’est pas une causalité probabiliste. GNN seulement avec tâche supervisée distincte et labels suffisants, pas multiplication arbitraire des risques.

SFT éventuel chemins calculés → explication sourcée (`4.02-a/b`). Objectif : expliquer hard/soft/cache sans inventer d’arête. Exactitude des descendants et bloqueurs, gestion cycles/caches, références et fidélité. Familles de graphes séparées, arêtes/caches futurs exclus. Synthétique approprié aux oracles graphiques, test sur topologie réelle requis. **8B explicatif ; moyenne ; graphes + règles.**

### 4.03 — Early-Warning Anomaly Detection — BO4

**Objectif/utilisateur :** signaler une dérive observable à l’opérateur. Entrées : fenêtres comparables, contexte et historique antérieur ; sortie : signal, amplitude, persistance et épisode dédupliqué. **Statistiques/anomalies + LLM**, pas forcément prévision d’incident.

LogHub HDFS/BGL pour exercices de détection, RCAEval pour télémétrie ; transfert CI à démontrer. Parser événements, préserver unités et timestamps, segmenter par session/bloc selon annotations inspectées. Ne pas traiter une ligne ERROR comme anomalie prouvée. Baseline médiane/MAD actuelle puis Isolation Forest ; autoencoder/LSTM/Transformer uniquement si données/validation le justifient.

SFT alerte + observations → interprétation prudente (`4.03-a/b`) ; ne pas générer cause certaine depuis signal. Event precision/recall, alertes fausses par jour, délai, déduplication, performance par contexte. Pour « précoce », exiger onset annoté et observations antérieures ; sinon reformuler « détection d’écarts ». Split temporel avec embargo des fenêtres. Synthétique ruptures pour robustesse, pas évaluation métier. **8B explicatif ; moyenne/difficile ; anomalies spécialisées.**

### 4.04 — Large-Scale CI/CD Behavior Analysis — BO4

**Objectif/utilisateur :** revue périodique par responsable de livraison. Entrées : runs d’une période, cohortes, étapes, annulations et ouverts ; sortie : agrégats et synthèse sourcée. **SQL/statistiques + LLM**, candidat SFT pour narration.

GHALogs : dédupliquer run/tentative, déclarer population, exclure outcomes futurs, séparer success/failed/cancelled et workflows différents. Calculer les dénominateurs avant le prompt ; sélectionner des logs représentatifs sans prétendre qu’ils expliquent causalement toute la cohorte. Tendance exige plusieurs périodes comparables ; un agrégat isolé ne suffit pas.

SFT agrégats vérifiés + extraits → constats et questions d’investigation (`4.04-a/b`). Objectif : chiffres exacts, aucune extrapolation abusive. Erreur factuelle numérique, précision des constats, utilité revue, latence/coût et charge réellement mesurée ; ROUGE seul insuffisant. Split périodes/projets, agrégats et logs du même run ensemble. Synthétique cohérent pour edge cases, test réel indépendant. **8B ; moyenne ; analytics + LLM, fine-tuning secondaire après diagnostic.**

## 5. Comparaison et ordre de priorité

YES signifie « bon candidat à un essai si les données le justifient », pas entraînement déjà exécuté ni nécessaire. PARTIALLY vise seulement une sous-tâche explicative. NO concerne la fonction principale. 8B est la taille proposée pour les 16 usages textuels ; aucune raison établie de multiplier les bases ou passer à 70B.

| Rang | ID | Dataset principal envisagé | Fine-tune Llama? | Autre traitement | Rôle Llama | Difficulté | Choix |
|---|---|---|---|---|---|---|---|
| 1 | 1.01 | GHALogs, BugSwarm annotés | YES | Règles, classifieur texte | Classe et justification | Moyenne | Hybride |
| 2 | 2.02 | RCAEval ; LEMMA si droits | YES | Recherche, analyse télémétrie | Hypothèses et preuves | Difficile | Hybride |
| 3 | 2.03 | RCAEval, Defects4J, BugSwarm | YES | Retrieval/localisateur | Classement cité | Difficile | Hybride |
| 4 | 2.08 | Patches + jugements propres | YES | Politique + reranker | Comparaison admissible | Difficile | Hybride |
| 5 | 4.04 | GHALogs | YES | SQL/analytics | Synthèse fidèle | Moyenne | Hybride |
| 6 | 3.04 | Snapshots propres | PARTIALLY | Diff exact | Explication | Facile sur JSON | Règles/RAG |
| 7 | 1.04 | FlakeFlagger, IDoFT, TestFLARE | PARTIALLY | Reruns/règles/classifieur | Suspicion expliquée | Moyenne | Hybride |
| 8 | 2.01 | Actions/outcomes propres | PARTIALLY | Politique | Risques et inconnues | Difficile | Règles |
| 9 | 3.03 | Rapports scanner/avis | PARTIALLY | Scanner + gate | Explication sourcée | Moyenne | Règles/RAG |
| 10 | 4.03 | LogHub/RCAEval puis CI réel | PARTIALLY | MAD/Isolation Forest | Interprétation | Moyenne/difficile | Hybride |
| 11 | 1.02 | GHALogs + Git propre | NO | Logistique/boosting | Score expliqué | Moyenne | ML |
| 12 | 3.01 | Déploiements/incidents propres | NO | Logistique/boosting | Revue expliquée | Difficile | ML |
| 13 | 3.02 | PROMISE + modules propres | NO | RF/boosting | Priorité expliquée | Moyenne/difficile | ML |
| 14 | 4.01 | GHALogs + durées propres | NO | Quantiles/survie/DAG | Prévision expliquée | Moyenne | Prévision |
| 15 | 1.03 | Incidents propres ; TAWOS proxy | NO | Kaplan–Meier/survie | Incertitude expliquée | Difficile | Survie |
| 16 | 4.02 | Manifests/topologie propre | NO | Graphes déterministes | Dépendances expliquées | Moyenne | Graphes |

Groupes proposés : **A** (forte adéquation textuelle) = rangs 1–5 ; **B** (hybride, apprentissage textuel facultatif) = rangs 6–10 ; **C** (fonction principale spécialisée) = rangs 11–16. Un rang faible pour fine-tuning ne réduit pas la valeur métier de l’idée. Aucune comparaison de performances n’a été exécutée dans cette étude.

## 6. Un adaptateur ou plusieurs ?

Commencer par **un adaptateur multitâche diagnostic**, tâches 1.01/2.02/2.03. Partager format de preuves et abstention, expliciter `task`, équilibrer mini-batches par tâche et source pour éviter que les logs dominent. Ajouter 2.08 seulement avec jugements, 4.04 avec annotations numériques. Les 31 routes de l’interface peuvent rester des rôles applicatifs vers ce modèle partagé et leurs propres outils.

| Option | Atout | Coût/risque | Décision proposée |
|---|---|---|---|
| Un adaptateur multitâche | Déploiement et versionnement simples ; partage de compétences | Interférence négative, déséquilibre des sources | Premier essai borné |
| Adaptateurs diagnostic/remédiation/insights | Isolation des tâches et mises à jour ciblées | Données fragmentées, routage et mémoire à mesurer | Seulement si validation montre un conflit persistant |
| Un adaptateur par idée | Isolation maximale | Maintenance et corpus insuffisants, beaucoup de capacités sans besoin LLM | Non justifié actuellement |

Comparer base promptée, base + RAG, puis adaptateur sur la même évaluation externe. Cette comparaison expérimentale ne nécessite pas de réintroduire l’ancienne version dans l’interface destinée au professeur.

## 7. Plan pratique QLoRA, sans exécution

**SFT** définit l’objectif supervisé ; **LoRA** réduit les paramètres ajustés ; **QLoRA** combine une base quantifiée gelée et des adaptateurs entraînables. Ce ne sont pas trois choix exclusifs. La documentation [PEFT](https://huggingface.co/docs/peft/developer_guides/quantization) décrit quantification 4 bits, préparation k-bit et adapters. Le [SFTTrainer TRL](https://huggingface.co/docs/trl/sft_trainer) traite des conversations. La [fiche Meta Llama 3.1](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct) précise accès et licence ; l’installation Ollama n’implique pas disponibilité de poids Transformers compatibles.

Environnement futur : Python Linux distinct sous WSL, PyTorch, Transformers, Datasets, PEFT, TRL, bitsandbytes, Accelerate. Vérifier GPU CUDA, VRAM libre, RAM, espace disque et compatibilité des versions avant lockfile ; aucune VRAM minimale garantie sans batch de mesure. Ne pas réutiliser l’environnement Windows ni convertir aveuglément un GGUF quantifié en modèle d’entraînement.

**Configuration de départ, à mesurer et sélectionner sur validation :**

| Paramètre | Point de départ proposé | Justification et adaptation |
|---|---|---|
| Base | Llama 3.1 8B Instruct, révision fixée | Modèle déjà familier, taille raisonnable à profiler |
| Quantification | 4-bit NF4 + double quantization | Économie de mémoire ; vérifier support bitsandbytes/GPU |
| Calcul | bf16 si GPU compatible, sinon dtype testé | Ne pas confondre poids 4 bits et calcul tout en 4 bits |
| LoRA rank / alpha | r=16, alpha=32 | Point de départ modeste ; r=8/16/32 seulement si budget et validation |
| Modules | q/k/v/o projections, ou all-linear si mémoire mesurée suffisante | Vérifier noms sur architecture, comparer couverture et surapprentissage |
| Dropout | 0.05 | Régularisation de départ, pas optimum établi |
| Learning rate | 1e-4 ; essais bornés 5e-5/1e-4/2e-4 | Choix par fidélité et validation, pas loss seule |
| Microbatch | 1 | Démarrer prudemment selon VRAM |
| Accumulation | 16 | Batch effectif 16 sur un GPU ; ajuster aux tokens et longueurs |
| Époques | 1 pour essai puis au plus 3 avec arrêt validé | Petit corpus : risque de mémorisation |
| Séquence | 2048 initialement ; 4096 après profilage | Calculer distribution de tokens et couverture des preuves ; tronquer peut retirer la cause |
| Mémoire | Gradient checkpointing, cache d’entraînement désactivé | Mesurer latence et pic mémoire |
| Loss | Tokens assistant uniquement si template/mask vérifiés | Ne pas optimiser la copie du prompt ; test des masques avant training |
| Checkpoints | Base/révision, tokenizer, adapter, config, manifests, seed=42 | Sélection par validation, journalisation et reprise ; aucune garantie de déterminisme strict |

Packing seulement si frontières de conversations et masking corrects. Validation périodique selon taille réelle du corpus, sans fréquence arbitraire présentée comme universelle. Rapporter losses **par tâche** et métriques indépendantes. Conserver tous les échecs JSON et désaccords, même si le décodage contraint améliore le format.

Ne pas entraîner des réponses entièrement imposées en enum puis compter leur reproduction comme diagnostic intelligent. Pour tester une capacité apprise, lui donner les observations/candidats sans label oracle, laisser un output valide non forcé à la bonne classe, et contrôler les garde-fous en dehors du modèle. Le mode applicatif sûr peut rester contraint, clairement étiqueté.

Preference tuning : différer jusqu’à paires revues, avec motifs et outcomes si disponibles. Le feedback accepté/refusé seul ne justifie ni DPO ni apprentissage d’une politique de succès. RAG garde les connaissances évolutives à jour ; fine-tuning vise comportement, format et sélection de preuves, sans remplacer le registre des faits.

## 8. Organisation proposée et phases

Extensions proposées, non créées ni installées à cette étape :

```text
research/llama_hybrid/
  manifests/             # versions, licences, admission et partitions
  configs/               # chemins configurables, entraînement et évaluation
  prompts/               # contrats et templates versionnés
  src/datasets/          # inspecteurs puis adaptateurs par source vérifiée
  src/training/          # SFT QLoRA et callbacks, à implémenter après phase 1
  src/evaluation/        # métriques par tâche et erreurs conservées
  src/inference/         # backend partagé et routage, pas 16 poids complets
  tests/                 # temporalité, groupes, masques, contrats, sécurité
  experiments/           # manifests et résultats, jamais résultats inventés
```

Raw data immuable dans un emplacement configuré/gitignoré ; processed JSONL/Parquet, provenance par enregistrement ; modèles/checkpoints hors Git. Les secrets passent par environnement/fichiers locaux protégés, jamais dans les exemples ou logs. Garder l’application existante et les anciens rapports.

1. **Investigation des sources** : accès/licences, schémas et petits échantillons autorisés, compteurs réels et labels ; priorité GHALogs/BugSwarm/RCAEval. Sortie : matrice d’admission. LEMMA/PROMISE restent conditionnels.
2. **Prétraitement** : masquage, disponibilité, annotations, contrôle des preuves, dedup inter-tâches, splits figés. Sortie : corpus audité, rejet explicite des enregistrements incomplets. Aucun nombre minimal universel de lignes ne remplace la diversité et une analyse de puissance.
3. **Baselines** : modèles classiques et règles conservés ; base Llama + prompt/RAG en lecture seule, protocole indépendant. Sortie : scores par tâche et coût, sans entraîner Llama si qualité insuffisante des données.
4. **Essai SFT QLoRA** : sous-ensemble diagnostic, hardware mesuré, dry-run tokenisation/masques puis entraînement seulement après admission. Sortie : adaptateur versionné et évaluation finale figée.
5. **Intégration hybride** : backend sous feature flag, contrats compatibles, fallback au calcul spécialisé, shadow mode puis pilote lecture seule. Valider export/import Ollama avec tests de parité si cette route est retenue ; ne pas supposer toute combinaison d’adaptateur/export supportée. Conserver la version précédente pour rollback.

## 9. Conditions de poursuite

À confirmer : GPU/budget, droits sur sources et poids, taxonomie de labels, horizons métier, annotations humaines, corpus d’incidents/restaurations et déploiements, topologie, volumes et seuils d’alerte. Seuils de qualité/latence métier à approuver après baseline, pas inventés ici.

Conditions techniques vérifiables : aucune famille partagée entre partitions, aucune observation future, toutes les sources citées accessibles au modèle, réponses mal formées comptées, politique impossible à contourner, traçabilité de chaque version. Conditions d’adoption : amélioration utile sur test pertinent par rapport à prompt/RAG, coût acceptable et revue humaine. Un adaptateur non meilleur ou non justifié ne remplace pas le prototype actuel.

Le schéma fourni constitue donc une **cible d’évolution**, pas une description d’un fine-tuning déjà réalisé. Ce livrable prépare les expériences ; il n’annonce aucune performance, aucun entraînement réussi et aucune action automatique autorisée.
