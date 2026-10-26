# 03 — Contrats versionnés proposés

[INTERPRÉTATION] Enveloppe réservée payload._evidence dans le JSON existant. Les clés métier restent au même niveau pour compatibilité ; l'enveloppe et le rapport de validation ne sont jamais envoyés aux moteurs. SHA256 existant couvre le JSON canonique COMPLET, enveloppe incluse ; aucun hash auto-référent dans le payload.

## Enveloppe v1 commune

| Champ | Type / règle |
|---|---|
| schema_id | chaîne exacte idp.evidence.TYPE |
| schema_version | entier 1, booléen refusé |
| context.repository_id | UUID string égal au dépôt du pipeline autorisé |
| context.commit_sha | SHA Git complet égal au commit du pipeline |
| context.pipeline_id | UUID string égal au pipeline autorisé |
| context.job_id | UUID string ou null ; job du pipeline ; job exact requis pour une preuve liée à un événement de job |
| context.attempt | entier >=1 correspondant au JobRun, ou null si aucune tentative concernée |
| original_origin | origine SQL exacte, jamais réécrite |
| origin_kind | OBSERVED / MEASURED / CALCULATED / MODEL_OUTPUT / SYNTHETIC ; MODEL_OUTPUT non admissible comme fait primaire |
| synthetic | bool ; vrai pour une simulation ou un test synthétique ; ce champ ne change pas l'origine SQL |
| source.producer | producteur SQL exact ; import = django_user:ID côté serveur |
| source.reference | référence publique non vide, <=240 caractères ; pas d'URL avec identifiants |
| source.attestation | local_record pour mesures internes ; user_claim pour imports ; ce n'est pas une attestation indépendante |
| observed_at | ISO-8601 avec fuseau, égal à la colonne Artifact.observed_at |
| available_at | ISO-8601 avec fuseau ; date déclarée de disponibilité à la source |
| collected_at | ISO-8601 avec fuseau ; collecte effective |
| expires_at | optionnel ; expiration explicite, sinon aucune TTL universelle inventée |

Dates : observed <= available <= collected <= created <= now. Une date décision métier ne peut pas dépasser la collecte. Les historiques de prédiction doivent être strictement antérieurs à la décision. Pour 1.02 la décision est PipelineRun.created_at, pas l'heure arbitraire du client. Un fait Git du commit peut être collecté après cette décision s'il correspond au commit immuable déjà sélectionné ; les résultats futurs restent interdits. Une information après le commit mais avant une demande MANUAL peut être admissible ; le contrat doit annoncer cette cible, pas prétendre prédire au moment du commit.

Le producteur secure_diff_and_prior_runs conserve les identifiants et dates des runs historiques et le validateur les recoupe. Les nouveaux imports non corroborés ne peuvent pas fournir ces statistiques à 1.02 dans ce diff.

Taille totale : 196608 octets UTF-8 JSON canonique, métadonnées comprises. Listes génériques : 1000 éléments maximum ; historiques/reruns/candidats : 100 ; packages : 200 ; jobs : 100 ; lignes de couverture : 10000 par ensemble. Les sorties de logs restent également bornées par le runner existant. Nombres : booléens refusés comme nombres, valeurs finies uniquement. Aucun parseur n'exécute le contenu.

## Catalogue

| Type | Schema ID | Version | Champs obligatoires | Optionnels | Activation |
| --- | --- | --- | --- | --- | --- |
| JOB_LOG | idp.evidence.JOB_LOG | 1 | log: str, job_context: dict | aucun déclaré | stockage existant |
| GIT_DIFF | idp.evidence.GIT_DIFF | 1 | base: str, head: str, diff: str | aucun déclaré | stockage existant |
| GIT_DIFF_STATS | idp.evidence.GIT_DIFF_STATS | 1 | additions: int, deletions: int, previous_runs: int, previous_failures: int, history: list, decision_at: str | num_parents, is_merge, message_length, trigger_hour, trigger_weekday | stockage existant |
| TEST_EXECUTIONS | idp.evidence.TEST_EXECUTIONS | 1 | test_attempts: list, decision_at: str | synthetic | stockage existant |
| COVERAGE_REPORT | idp.evidence.COVERAGE_REPORT | 1 | commit_sha: str, format: str, files: list | aucun déclaré | stockage existant |
| JOB_TIMINGS | idp.evidence.JOB_TIMINGS | 1 | duration_statistics: dict, metadata: dict | aucun déclaré | stockage existant |
| PIPELINE_HISTORY | idp.evidence.PIPELINE_HISTORY | 1 | runs: list, period_start: str, period_end: str, decision_at: str | aucun déclaré | stockage existant |
| PIPELINE_STATES | idp.evidence.PIPELINE_STATES | 1 | pipeline_graph: dict, decision_at: str | aucun déclaré | stockage existant |
| OBSERVATIONS | idp.evidence.OBSERVATIONS | 1 | observations: list, decision_at: str | hypotheses | stockage existant |
| DEPENDENCY_MANIFEST | idp.evidence.DEPENDENCY_MANIFEST | 1 | manifest_type: str, manifest_text: str | packages, roots, dependencies | stockage existant |
| EXPECTED_CONFIG | idp.evidence.EXPECTED_CONFIG | 1 | expected_config: dict, reference_version: str | approved_changes | stockage existant |
| OBSERVED_CONFIG | idp.evidence.OBSERVED_CONFIG | 1 | current_config: dict | aucun déclaré | stockage existant |
| METRIC_SERIES | idp.evidence.METRIC_SERIES | 1 | context: str, history: list, observed_value: int/float, decision_at: str | minimum_delta, metadata | stockage existant |
| IAC_RESOURCES | idp.evidence.IAC_RESOURCES | 1 | iac_resources: list, decision_at: str | aucun déclaré | stockage existant |
| ACTION_PROPOSAL | idp.evidence.ACTION_PROPOSAL | 1 | action: dict, checks: dict, decision_at: str | candidates | stockage existant |
| ACTION_POLICY | idp.evidence.ACTION_POLICY | 1 | policy: dict, decision_at: str | aucun déclaré | stockage existant |
| INCIDENT_HISTORY | idp.evidence.INCIDENT_HISTORY | 1 | documents: list, decision_at: str | aucun déclaré | stockage existant |
| COMPONENT_MAP | idp.evidence.COMPONENT_MAP | 1 | components: list, decision_at: str | aucun déclaré | stockage existant |
| PIPELINE_MANIFEST | idp.evidence.PIPELINE_MANIFEST | 1 | version: int, jobs: list | aucun déclaré | stockage existant |
| WORKFLOW_DEFINITION | idp.evidence.WORKFLOW_DEFINITION | 1 | workflow_yaml: str | aucun déclaré | stockage existant |
| GIT_COMMIT_METADATA | idp.evidence.GIT_COMMIT_METADATA | 1 | commit_sha: str, parents: list, committed_at: str, message: str | aucun déclaré | réservé : stockage NON activé |
| SBOM | idp.evidence.SBOM | 1 | format: str, packages: list, dependencies: list | aucun déclaré | réservé : stockage NON activé |
| PIPELINE_DEPENDENCIES | idp.evidence.PIPELINE_DEPENDENCIES | 1 | nodes: list, edges: list, decision_at: str | aucun déclaré | réservé : stockage NON activé |
| IAC_SOURCE | idp.evidence.IAC_SOURCE | 1 | commit_sha: str, relative_path: str, format: str, content: str | aucun déclaré | réservé : stockage NON activé |
| REMEDIATION_CANDIDATES | idp.evidence.REMEDIATION_CANDIDATES | 1 | candidates: list, decision_at: str | aucun déclaré | réservé : stockage NON activé |

## Sémantique des champs imbriqués

- JOB_LOG : job_context={job_key:str,attempt:int,commit_sha:str,exit_code:int|null,output_truncated:bool optionnel}. Le contexte doit correspondre au job. Une mesure locale est comparée aux stdout/stderr stockés.
- GIT_DIFF : base/head SHA complets, head identique au contexte ; diff:str. Pas de lecture de chemin ni ré-exécution Git par le validateur.
- GIT_DIFF_STATS : history=[{id:UUID,status:statut terminal,finished_at:timestamp,available_at:timestamp}], max100 ; nombres previous_runs/failures recalculés depuis ces lignes ; lignes recoupées avec la base pour 1.02.
- TEST_EXECUTIONS : chaque ligne exige test_id,commit_id,environment_id,artifact_id,seed,order_id,attempt>=1,execution_id distinct,outcome=pass|fail,available_at ; log/code et observed_at optionnels. Un paquet v1 représente un seul groupe comparable, minimum3 ; plusieurs groupes doivent être séparés. La comparaison déclarée ne prouve pas que toutes les conditions cachées étaient identiques.
- COVERAGE_REPORT : format=coverage.py|cobertura|jacoco|lcov ; files=[{path:chemin relatif,executable_lines:[int>=1],covered_lines:[int>=1]}]. covered est un sous-ensemble sans doublons. Les lignes absentes de executable_lines sont non exécutables/indéterminées selon le producteur, pas automatiquement couvertes. Le commit est strictement identique. Normalisation du format brut et connecteur 8005 non implémentés ici.
- JOB_TIMINGS : duration_statistics={job_key:{duration_s:float>=0,samples:int>=1,min_s/max_s/stddev_s optionnels}} ; metadata.commit_sha ; low_confidence=true si moins de3 échantillons. En simulation locale les valeurs sont recoupées avec duration_ms ; aucune durée absente remplacée par0.
- PIPELINE_HISTORY : runs=[{id,pipeline_type,status:success|failed|cancelled,duration_min>=0,finished_at,available_at}]. Période [start,end), IDs uniques, fin antérieure à décision. Mesures locales recoupées avec dépôt/mode/manifeste.
- PIPELINE_STATES : pipeline_graph={nodes:{id:{state,available_at,...}},edges:[{from,to,kind}],source:id}. Etats autorisés success/failed/running/queued/cancelled/blocked ; kind=hard|soft|artifact|trigger ; DAG, références connues. Preuves déclarées d'un import ≠ observation du cluster vérifiée.
- OBSERVATIONS : observations=[{id,statement,available_at,observed_at optionnel,...}], decision_at. Mesures du runner recoupées avec le job ; causes proposées dans hypotheses restent distinctes des faits.
- DEPENDENCY_MANIFEST : manifest_type requirements.txt ou package-lock.json v2/v3 ; manifest_text ; parseur existant sans OSV. Versions exactes obligatoires ; pom.xml non résolu refusé. Le manque de graphe transitif de requirements.txt reste une limitation, pas un certificat de sécurité.
- EXPECTED_CONFIG : expected_config:objet,reference_version:str,approved_changes optionnel. OBSERVED_CONFIG : current_config:objet. Les types restent distincts ; un état observé ne remplace jamais la référence attendue.
- METRIC_SERIES : history=[{value>=0,context,available_at}], >=3 ; observed_value>=0 ; même context ; historique strictement antérieur. En simulation, observations historiques antérieures au début du run. metadata optionnelle conserve les limites de comparabilité.
- IAC_RESOURCES : liste de ressources {id,type,properties optionnel,available_at}. La validation de provenance ne certifie pas les propriétés de sécurité ; moteur existant inchangé.
- ACTION_PROPOSAL : action destructive/reversible booléens, checks objet, decision_at ; candidates optionnelle. ACTION_POLICY : policy objet, decision_at. Les règles internes de politique restent évaluées par l'analyseur, pas par le registre de preuves.
- INCIDENT_HISTORY / COMPONENT_MAP : listes d'objets horodatés disponibles avant decision_at ; sens précis et pertinence restent vérifiés par l'analyseur existant.
- PIPELINE_MANIFEST : validateur existant des commands_id, dépendances, budget. WORKFLOW_DEFINITION : YAML en texte, comparé au manifeste local ; aucune évaluation YAML dans le validateur.
- Types réservés : GIT_COMMIT_METADATA (parents<=32, SHA, date), SBOM (format CycloneDX/SPDX, packages normalisés id/name/version/ecosystem, edges), PIPELINE_DEPENDENCIES (nodes/edges horodatés), IAC_SOURCE (chemin relatif, hcl/yaml/json/dockerfile), REMEDIATION_CANDIDATES (id,evidence_ids,available_at). Leur validation pure est conçue ; aucune nouvelle valeur de choix SQL ni route n'est activée.

Les champs métier additionnels peuvent être conservés sous la limite globale, mais le dispatcher transmet seulement spec.fields. Aucun champ inconnu ne devient une permission. Le registre conserve OBSERVATIONS et IAC_RESOURCES : INCIDENT_OBSERVATIONS et IAC_NORMALIZED_RESOURCES sont des alias DOCUMENTÉS, non des conversions automatiques.

## Erreurs stables

| Code | Message sans contenu soumis |
| --- | --- |
| MISSING | Preuve absente. |
| INVALID | Format ou contenu de preuve invalide. |
| SCHEMA_UNSUPPORTED | Schéma ou version incompatible ; preuve conservée pour consultation. |
| LEGACY_UNDOCUMENTED | Preuve legacy sans provenance suffisante pour cette analyse ; fournir un rapport versionné. |
| HASH_MISMATCH | Intégrité de la preuve refusée. |
| SIZE_LIMIT | Preuve au-delà de 192 Kio ou de la limite de lignes. |
| WRONG_REPOSITORY | Preuve associée à un autre dépôt. |
| WRONG_COMMIT | Preuve associée à un autre commit. |
| WRONG_PIPELINE | Preuve associée à un autre pipeline. |
| WRONG_JOB | Preuve associée à un autre job. |
| WRONG_ATTEMPT | Preuve associée à une autre tentative. |
| TEMPORAL_INVALID | Dates incohérentes ou données non disponibles à la décision. |
| EXPIRED | Preuve expirée pour la décision demandée. |
| PROVENANCE_INSUFFICIENT | Provenance insuffisante ou assertion non corroborée. |
| ORIGIN_MISMATCH | Origine incompatible ; aucune requalification automatique autorisée. |
| RERUNS_NOT_COMPARABLE | Fournir au moins trois tentatives distinctes et comparables du même commit. |
| DEPENDENCIES_UNRESOLVED | Versions exactes non résolues ; fournir un manifeste verrouillé admissible. |
| STATES_MISSING | États horodatés ou dépendances de pipeline manquants. |
| CAPABILITY_UNAVAILABLE | Connecteur sécurisé de couverture vers 8005 non activé ; aucun chemin local transmis. |
| EVENT_NOT_RELEVANT | Analyse non pertinente pour cet événement. |
| PREDICTION_CLOSED | Prédiction pré-exécution fermée : le pipeline a déjà démarré. |

## Compatibilité

v0 = aucun _evidence : conservé et consultable, compatibilité limitée par recoupement local. v1 = contrat ci-dessus. Toute autre version est stockable pour consultation via l'import existant, mais bloquée pour analyse. L'activation ne réécrit aucun ancien payload ni SHA. La création d'une preuve v1 doit être une nouvelle collecte/import explicite. Les origines restent celles du SQL ; aucun utilisateur ne peut se déclarer producteur interne.

[INCONNU] Le SHA et les assertions d'un utilisateur ne prouvent pas à eux seuls l'origine d'un rapport externe. Un futur collecteur authentifié pourra augmenter le niveau de vérification sans confier cette décision au LLM.
