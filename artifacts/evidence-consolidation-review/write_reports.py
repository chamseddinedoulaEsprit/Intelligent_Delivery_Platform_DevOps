"""Generate review documents from code metadata and measured audit results."""
from pathlib import Path
import json
import os
import sys
from collections import Counter
OUT=Path(__file__).resolve().parent;ROOT=OUT.parents[1]
sys.path[:0]=[str(OUT/'proposed/devops_portal'),str(OUT),str(ROOT)]
from delivery.evidence_contracts import CONTRACTS, RESERVED, ALIASES, MESSAGES
from delivery.registry import SPECS
inv=json.loads((OUT/'02-inventory.json').read_text(encoding='utf-8'))
compat=json.loads((OUT/'02-compatibility.json').read_text(encoding='utf-8'))
def write(name,text): (OUT/name).write_text(text.strip()+'\n',encoding='utf-8',newline='\n')
def table(headers,rows):
    return '| '+' | '.join(headers)+' |\n| '+' | '.join('---' for _ in headers)+' |\n'+''.join('| '+' | '.join(str(x).replace('|','/') for x in row)+' |\n' for row in rows)

write('01-audit-technique.md', '''# 01 — Audit technique · 19 octobre 2026

[FAIT] Audit et proposition uniquement. Aucune application au portail, aucune installation, aucun entraînement, aucune consultation de test ML scellé. Base interrogée avec SQLite mode=ro et query_only. Les chiffres et hashes sont dans 02-inventory.json, before.json et verification.json.

## État vérifié

2 projets, 1 dépôt, 3 commits, 9 PipelineRun, 54 JobRun, 86 Artifact, 36 WorkflowEvent, 95 AnalysisRun, 0 InterventionProposal. États AnalysisRun : 71 WAITING_DATA, 16 READY, 4 SUCCEEDED, 3 FAILED, 1 QUEUED. Le succès technique ne prouve pas la pertinence métier.

Migrations applicatives observées : console 0001_initial ; workflow 0001_initial et 0002_pipeline_runs ; delivery 0001_evidence_workflow. La référence historique est 170 tests exécutés, 169 réussis et 1 ignoré pour symlink Windows.

## Responsabilités, contrats et contrôles existants

Les références ci-dessous portent sur les fichiers du portail ACTUEL, non sur la copie proposée.

| Composant / référence | Entrée → sortie | Contrôles actuels | Lacune / risque | Réutilisation |
|---|---|---|---|---|
| delivery/models.py:15 payload_check | objet JSON → accepté ou ValidationError | JSON canonique, 192 Kio, détection connue de secrets | Pas de schéma métier/version ; détection de secrets non exhaustive | Réutilisé sans modification |
| delivery/models.py:24 Artifact | pipeline/job/type/payload/provenance → ligne immuable ORM | hash, job du même pipeline, origine simulation | commit transitoire via pipeline ; SHA ne prouve pas l'authenticité | Réutilisé sans migration |
| delivery/models.py:47 WorkflowEvent | pipeline/job/kind/key → événement | scope job, unicité pipeline/event_key | Le type d'événement ne prouve pas les données requises | Réutilisé |
| delivery/models.py:61 AnalysisRun | événement/ID/input_snapshot → résultat | scope preuves, propriétaire backend, JSON borné | missing en texte ; garde-fous sémantiques dispersés | JSON existant pour rapport structuré |
| delivery/models.py:92 InterventionProposal | action_artifact/title → proposition | même pipeline, ACTION_PROPOSAL, aucune exécution | Données d'action parfois incomplètes | Conservation, validation de preuve avant analyse |
| delivery/services/evidence.py:15 put | données + producteur/origine → Artifact | hash, déduplication, modèle | Identité ne distingue pas date d'observation ; pas de version | Ajout enveloppe et déduplication versionnée |
| delivery/services/evidence.py:26 emit | événement/key → événement unique | recherche avant création + contrainte DB | Course concurrente possible à la création ; transaction/outbox hors phase | Conservation |
| delivery/services/evidence.py:31 collect_commit | utilisateur + run → manifeste/diff/stats | lecteur sécurisé, bornage, run pas démarré, historique fini avant demande | Identifiants des runs historiques absents ; root commit sans diff volontaire | Ajout historique sourcé et décision explicite |
| delivery/services/evidence.py:67 collect_finished | run terminal → logs/observations/durées/historique | durées mesurées, cohortes, pas de durée zéro inventée | Anciens producteurs historiques différents ; pas de rapport de tests par cas | Versionner nouvelles preuves, préserver anciennes |
| delivery/services/evidence.py:144 import_evidence | utilisateur/URL + JSON/date/synthetic → preuve | propriétaire, projet archivé, futur, contenu sensible | JSON importé non attesté, pas de job précis dans formulaire | Métadonnées de contexte vérifiées ; jamais autorité d'identité |
| delivery/services/dispatch.py:27 prepare | event/spec → inputs/IDs/missing | hash, champs, formes de base, 3 reruns, prédiction fermée après départ | fallback vers rapport sans job ; comparabilité et dates partiellement déléguées | assess déterministe + wrapper compatible |
| delivery/services/dispatch.py:88 refresh_plan | utilisateur/run → lignes READY/WAITING_DATA | analyses soumises gelées | motifs non structurés | reasons dans input_snapshot._evidence_report |
| delivery/services/dispatch.py:103 submit_analysis | utilisateur/session/analysis → demande liée à session | autorisation séparée, claim transactionnel | nouvelle enveloppe ne doit pas atteindre 8005 | Retrait métadonnées avant envoi ; auth intacte |
| delivery/forms.py:11 ; delivery/views.py:120 | formulaire → import ou refus | CSRF, identité, champs fermés ; erreur générique | Aide à la saisie des nouveaux schémas non fournie par UI | Aucune modification UI dans ce diff |
| delivery/views.py:135 | ID de preuve → affichage | propriétaire + hash | métadonnées legacy absentes | Consultation conservée |
| workflow/models.py:32,52,106 | propriétaire/dépôt/commit → modèles | identités, chemin canonique, SHA, appartenance | Git timestamp seul n'est pas preuve indépendante de disponibilité | Réutilisé |
| workflow/pipeline_models.py:38,110,212 | pipeline/jobs/DAG → état | commit du dépôt, REAL refusé en local, tentatives, dépendances | Pas un collecteur de CI externe | Intact |
| workflow/services/git_reader.py:66,117,164,269 | dépôt enregistré + requête fermée → données bornées | racines, allowlist, neutralisation Git, timeout | Pas de validation sémantique des futurs rapports externes | Intact, aucun Git libre ajouté |
| delivery/migrations/0001_evidence_workflow.py:9 | schéma → tables existantes | types/uniqueness/contraintes | nouveaux types = future migration explicite | Aucun changement |
| analysis_framework/pipeline.py:36 | faits → résultat validé/repli | schéma/références/nombres | validation de sortie ≠ provenance d'entrée | Moteur intact |

## Contrats réels des moteurs

delivery/registry.py:25 décrit les 16 routages. hybrid_analyzers/flaky_test.py:12 impose six clés de comparabilité ; delivery_agents/validation.py:31 filtre available_at ; pipeline_prototypes/dependencies.py:43 parse les versions verrouillées ; delivery_agents/operations.py:128 attend pipeline_graph.nodes comme dictionnaire et edges avec kind ; hybrid_analyzers/service.py:44 est le service couverture existant. Ces moteurs ne sont pas modifiés.

[FAIT] 3.06 reste bloqué explicitement à delivery/services/dispatch.py:63. 2.01, 2.08 et 4.02 peuvent produire des faits déterministes tout en demandant des données supplémentaires pour une prétention prédictive : pipeline_prototypes/operations.py:6,18,31. Un input admissible ne change pas ces limites.

## Risques et décisions

[INTERPRÉTATION] Valider le contexte et les dates AVANT de composer les entrées. Refuser un rapport invalide au lieu d'utiliser silencieusement un rapport plus ancien. Garder les cas historiques consultables, et les analyses déjà soumises figées. Une ancienne preuve de simulation doit être recoupée avec les lignes locales si on veut maintenir sa consommation.

[INCONNU] Authenticité indépendante des futures observations externes, disponibilité actuelle des modèles et du backend, performance prédictive sur projets réels. Aucun test de rôle live 8005 n'est effectué dans cette phase.
''')

rows=[]
for x in inv['by_type']:
    ds=[d for d in compat['artifacts'] if d['artifact_type']==x['kind']]
    allowed=sum(d['admissible'] for d in ds)
    rows.append((x['kind'],x['count'],'legacy / non versionné','MEASURED_SIMULATION',f"SHA {x['hash_ok']}/{x['count']}; "+str(x['issue_counts']),f'{allowed} admissibles / {len(ds)-allowed} bloqués','enveloppe, disponibilité, contexte explicite',
        'recoupement local, sans réécriture' if allowed else 'conserver ; nouvelle preuve versionnée requise'))
body='''# 02 — Inventaire et compatibilité

[FAIT] 86 lignes auditées réellement, sans lecture des sessions ni export des logs. 86 hashes valides. Toutes les origines stockées sont MEASURED_SIMULATION ; aucune n'a été changée. Cela décrit des mesures sur des dépôts de démonstration, pas une observation de production.

Les références pipeline/commit/job interrogées ne présentent pas de rupture structurelle détectée. Aucun timestamp observed_at supérieur à created_at n'a été trouvé. En revanche, 7 anciens PIPELINE_HISTORY contiennent au moins un run en dehors de l'intervalle semi-ouvert déclaré : RUN_OUTSIDE_REPORTED_PERIOD. Les chiffres ne doivent pas être confondus avec 7 hashes incorrects.

'''+table(['Artifact Type','Count','Schema','Provenance','Validity','Compatibility','Missing Fields','Recommendation'],rows)
body+='\n## Producteurs\n\n'+table(['Producteur','Nombre'],inv['by_producer'].items())
body+='\n## Pipelines et commits\n\n'+table(['Pipeline UUID (stockage SQLite)','Preuves'],inv['by_pipeline'].items())+'\n'+table(['Commit SHA','Preuves'],inv['by_commit'].items())
body+='\n## Types actuellement absents\n\n'+', '.join(compat['missing_types'])+'.\n'
body+='''
## Politique legacy et impact

[FAIT] Les validateurs proposés ont été exécutés en lecture seule sur les 86 lignes. '''+str(compat['admissible_count'])+''' restent admissibles par recoupement local explicite ; les autres restent consultables mais ne constituent pas des entrées admissibles. Voir 02-compatibility.json pour chaque ID et motif.

[FAIT] '''+str(compat['ready_would_block'])+''' des 16 analyses actuellement READY seraient bloquées à leur prochain refresh. Aucune modification n'a été effectuée. Les analyses soumises/terminées ne seront pas recalculées silencieusement.

[INTERPRÉTATION] Aucune migration rétroactive ni remplissage inventé. Les nouvelles collectes produisent des preuves v1 distinctes. Les imports legacy et schémas inconnus restent lisibles ; une version inconnue n'est jamais envoyée à un analyseur. Un champ producer renseigné par un utilisateur ne transforme pas son import en mesure attestée.

Compatibilité limitée : JOB_LOG, JOB_TIMINGS, WORKFLOW_DEFINITION et PIPELINE_MANIFEST legacy mesurés localement, issus des producteurs reconnus, sont recoupés avec les JobRun/manifeste. Les anciens GIT_DIFF, statistiques sans historique identifiable, OBSERVATIONS, METRIC_SERIES et PIPELINE_HISTORY sont bloqués par prudence, même si certains contenus sont plausibles. Un blocage ne signifie pas qu'ils sont tous faux.

Les détails de champs présents, dates, IDs, SHA et anomalies se trouvent dans 02-inventory.json. Aucun contenu sensible de log n'y est recopié.
'''
write('02-inventaire-compatibilite.md',body)

def typename(t): return '/'.join(x.__name__ for x in t) if isinstance(t,tuple) else t.__name__
catalogue={**CONTRACTS,**RESERVED}
schema_rows=[]
for k,c in catalogue.items():
    schema_rows.append((k,'idp.evidence.'+k,'1',', '.join(n+': '+typename(t) for n,t in c.required.items()),', '.join(c.optional) or 'aucun déclaré', 'stockage existant' if k in CONTRACTS else 'réservé : stockage NON activé'))
body='''# 03 — Contrats versionnés proposés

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

'''+table(['Type','Schema ID','Version','Champs obligatoires','Optionnels','Activation'],schema_rows)
body+='''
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

'''+table(['Code','Message sans contenu soumis'],MESSAGES.items())
body+='''
## Compatibilité

v0 = aucun _evidence : conservé et consultable, compatibilité limitée par recoupement local. v1 = contrat ci-dessus. Toute autre version est stockable pour consultation via l'import existant, mais bloquée pour analyse. L'activation ne réécrit aucun ancien payload ni SHA. La création d'une preuve v1 doit être une nouvelle collecte/import explicite. Les origines restent celles du SQL ; aucun utilisateur ne peut se déclarer producteur interne.

[INCONNU] Le SHA et les assertions d'un utilisateur ne prouvent pas à eux seuls l'origine d'un rapport externe. Un futur collecteur authentifié pourra augmenter le niveau de vérification sans confier cette décision au LLM.
'''
write('03-contrats-versionnes.md',body)
catalogue_json={k:{'schema_id':'idp.evidence.'+k,'schema_version':1,'required':{n:typename(t) for n,t in c.required.items()},
    'optional':list(c.optional),'storage_enabled':k in CONTRACTS,'max_bytes':196608} for k,c in catalogue.items()}
write('03-schema-catalogue.json',json.dumps(catalogue_json,indent=2,ensure_ascii=False))
example={'log':'EXEMPLE SYNTHETIQUE : assertion failed','job_context':{'job_key':'tests','attempt':1,'commit_sha':'a'*40,'exit_code':1},
    '_evidence':{'schema_id':'idp.evidence.JOB_LOG','schema_version':1,
    'context':{'repository_id':'11111111-1111-4111-8111-111111111111','commit_sha':'a'*40,'pipeline_id':'22222222-2222-4222-8222-222222222222','job_id':'33333333-3333-4333-8333-333333333333','attempt':1},
    'origin_kind':'SYNTHETIC','original_origin':'SYNTHETIC_TEST','synthetic':True,
    'source':{'producer':'django_user:EXAMPLE','reference':'synthetic-example-not-for-import','attestation':'user_claim'},
    'observed_at':'2026-10-01T10:00:00+00:00','available_at':'2026-10-01T10:00:00+00:00','collected_at':'2026-10-01T10:01:00+00:00'}}
write('03-exemple-synthetique.json',json.dumps(example,indent=2))

write('04-architecture.md','''# 04 — Architecture proposée

[INTERPRÉTATION] Extension des services existants, sans second backend ni nouveau superviseur.

```mermaid
flowchart TD
    U[Utilisateur Django] --> O[owned_pipeline]
    C[Collecteur local autorisé] --> P[put et enveloppe v1]
    O --> I[Import JSON et contrôle du contexte]
    I --> P
    P --> H[JSON canonique et SHA256]
    H --> A[Artifact immuable ORM]
    A --> E[WorkflowEvent idempotent]
    E --> D[assess : schéma, contexte, provenance, temps]
    D --> R[AnalysisRun : READY ou WAITING_DATA]
    D --> Q[capabilities : rapport structuré en lecture seule]
    R --> X[Demande explicite avec autorisation 8005]
    X --> B[Backend existant]
    A --> L[Consultation historique conservée]
```

## Stockage sans migration

Artifact.payload._evidence contient la version et le contexte, sous hash. Les colonnes existantes restent l'autorité de rattachement. AnalysisRun.input_snapshot._evidence_report conserve reasons/artifacts ; missing reste une liste de messages français pour le template existant. Aucune nouvelle valeur de statut.

La métadonnée _evidence_report est retirée des entrées BackendRun avant soumission. Le jeton et son contexte d'autorisation ne sont jamais placés dans ces données. Identité Django, TTL et refus backend restent inchangés.

## Interfaces déterministes pour le futur registre

`inspect_evidence(user, run_id, artifact_id, analyzer=None, expected_job_id=None)` : 404 pour ressource étrangère ; résultat avec admissible, reasons[], warnings[], origine conservée et schema_version.

`capabilities(user, run_id)` : analyses pertinentes, état stocké, preuves et raisons structurées, moteur configuré et observé. `engine_availability=unverified_without_authorized_backend_request` : aucune disponibilité inventée et aucun appel réseau. Pas de champ brut de log, pas de secret, pas d'action d'exécution.

`assess(event, spec)` : helper interne après contrôle d'accès. Même entrée et même temps d'évaluation donnent la même décision ; une expiration peut modifier l'admissibilité à un instant ultérieur.

Les analyses déjà soumises sont figées, le rapport calculé en lecture seule peut indiquer un blocage actuel sans changer leur état historique. Un ancien résultat reste historique, pas une nouvelle validation.

## Migration, activation et retour arrière proposés

Aucune migration de schéma ou de données. Tous les 86 artefacts restent inchangés. L'activation future nécessitera validation du diff, sauvegarde SQLite par API, vérification des hashes, tests appliqués, puis démarrage contrôlé. Ce document n'autorise ni n'exécute ces actions.

Rollback de code : restaurer les trois fichiers existants depuis une sauvegarde prise au moment de l'application et retirer les trois ajouts. Pas de suppression de lignes ; les payloads v1 restent lisibles avec les champs métier au même niveau. L'ancien code ignore les métadonnées ; il n'applique plus leurs contrôles. Pour cette raison suspendre les nouvelles soumissions pendant un rollback, garder la base et les preuves, et décider séparément de toute restauration complète. Une sauvegarde antérieure restaurée ferait perdre des écritures ultérieures : jamais automatiquement.
''')

checks={
'1.01':'log exact du job et tentative ; hash ; commit ; recoupement local',
'1.02':'run non démarré ; décision=created_at ; historique strictement antérieur, IDs recoupés, compte cohérent',
'1.04':'>=3 execution_id/attempt distincts, même test/commit/environnement/artifact/seed/order, dates',
'1.07':'log du job ; documents historiques disponibles avant événement ; aucun incident inventé',
'2.01':'action et checks structurés, proposition exacte, date ; politique ne prédit pas un taux',
'2.02':'observations du job disponibles avant échec ; causes non confirmées',
'2.03':'logs du job ; carte des composants horodatée ; pas de chemins exécutés',
'2.08':'proposition exacte, candidats et politique présents ; classement ≠ efficacité',
'3.03':'manifeste parsé sans réseau, versions exactes ; couverture transitive signalée',
'3.04':'référence attendue distincte de l’état courant, reference_version ; provenance',
'3.05':'ressources normalisées horodatées, type/id ; moteur scoped inchangé',
'3.06':'même commit, ensembles de lignes cohérents ; connecteur toujours indisponible',
'4.02':'états horodatés, source, edges typés, DAG ; import ≠ observation vérifiée',
'4.03':'cohorte et >=3 historiques antérieurs, nombres finis ; pas d’historique fabriqué',
'4.04':'période semi-ouverte, annulations séparées, IDs/date/durée recoupés localement',
'4.09':'workflow et mesures du même commit ; aucune durée manquante remplacée par zéro'}
counts={x['kind']:x['count'] for x in inv['by_type']}
rows=[]
for id,s in SPECS.items():
    rows.append((id,s.event,', '.join(s.artifacts),checks[id],', '.join(k+':'+str(counts.get(k,0)) for k in s.artifacts),
        ', '.join(k for k in s.artifacts if not counts.get(k)) or 'provenance/version à examiner',
        'connecteur sécurisé hors phase' if id=='3.06' else 'contrat et contrôle ; aucun moteur modifié'))
write('05-matrice-analyseurs.md', '# 05 — Matrice des 16 analyseurs\n\n[FAIT] Comptes calculés sur les 86 artefacts, pas des scores de modèle. Aucun analyseur exécuté par le nouvel évaluateur de preuves.\n\n'+table(['Analyzer ID','Trigger','Required Artifacts','Validation Rules','Current Coverage','Missing Data','Required Changes'],rows)+'''

[INTERPRÉTATION] Préparer l'admissibilité n'entraîne aucun appel automatique. 2.01/2.08/4.02 conservent leurs résultats partiels et besoins de données prédictives. 1.01 conserve F1 val0,507/CV0,250 et statut exploratoire. 1.02 ne devient pas meilleur que sa baseline grâce à une enveloppe. 1.04 n'apprend aucune cause. Les tests ML scellés restent fermés.
''')

v=json.loads((OUT/'verification.json').read_text(encoding='utf-8')) if (OUT/'verification.json').exists() else {}
log=(OUT/'tests.log').read_text(encoding='utf-8') if (OUT/'tests.log').exists() else ''
summary=[l for l in log.splitlines() if l.startswith(('Ran ','OK (','FAILED ('))]
write('06-tests-preuves.md','''# 06 — Tests et preuves

[FAIT] Les commandes sont exécutées sur proposed/devops_portal, avec SQLite en mémoire, un SECRET_KEY de test, des chemins temporaires, des clients backend simulés. Aucune migration n'est appliquée à runtime/portal.sqlite3. Les migrations affichées par Django concernent uniquement la base en mémoire.

La suite historique de 170 tests est conservée. Un seul test existant adapte sa fixture ACTION_PROPOSAL au contrat v1 : test_26_proposals_retain_their_own_action. Son assertion d'isolation de proposition est inchangée. Les autres tests restent inchangés. Nouveaux tests : delivery/test_evidence_contracts.py. Voir le nombre exact et le statut dans le journal ci-dessous.

```text
'''+ '\n'.join(summary)+'''
```

Vérifications :

'''+table(['Commande / journal','Code retour'],[(r['log'],r['exit_code']) for r in v.get('checks',[])])+'''

## Cas couverts

Bon contexte ; autre commit/repository/pipeline/job/attempt ; utilisateur B ; hash incorrect ; schéma inconnu consultable ; JSON invalide et taille ; timezone et dates ; historique futur ; comptes historiques et identifiants inventés ; trois reruns distincts comparables ; mélange de commits/conditions ; couverture d'un autre commit et chemins relatifs ; dépendances non résolues ; états absents/cycle ; legacy consultable et origine conservée ; import idempotent et événement unique ; rapport plus récent invalide sans retour silencieux à l'ancien ; aucune commande sur REAL (tests historiques) ; autorisation séparée et aucune soumission implicite ; métadonnées non transmises au backend ; aucun contenu secret recopié dans les motifs.

Les tests utilisent unittest / Django TestCase. Les fixtures nouvelles sont explicitement synthétiques ; elles ne constituent ni données d'apprentissage ni mesures du monde réel. Aucun paquet installé.

## Mesures de protection

before.json et after.json recensent les sources protégées et la base SQLite ; verification.json compare les empreintes. Ces contrôles n'affirment pas que tous les fichiers du disque ont été audités. Ils couvrent les composants concernés, dont le runner, l'authentification, les moteurs et 8005. Aucun secret de session n'est exporté.

## Limites de test

Pas de test réseau réel 8005/Ollama/Jenkins ; aucun score ML réévalué ; aucun test de charge concurrente sur SQLite ; une seule machine Windows ; symlink selon privilèges OS. L'admissibilité des déclarations importées n'est pas une attestation externe. La sérialisation canonique et le SHA ne détectent pas un administrateur qui réécrit contenu ET hash.
''')

files=v.get('files',[])
write('07-diff-et-impact.md','''# 07 — Diff proposé, non appliqué

Le diff complet est integration-proposee.diff. La copie proposée contient les sources de contexte inchangées, mais seuls les fichiers listés ici appartiennent au patch.

'''+table(['Fichier','Opération','SHA256 proposé'],[(r['path'],'modifier' if r['before'] else 'ajouter',r['after']) for r in files])+'''

Justifications : evidence.py ajoute l'enveloppe aux nouvelles mesures et vérifie les imports v1 ; dispatch.py expose assess/capabilities et stocke les motifs structurés sans nouveau statut ; tests.py adapte uniquement la fixture de proposition ; evidence_contracts.py décrit et valide les schémas ; provenance.py contrôle les références et compatibilité ; test_evidence_contracts.py couvre ces comportements.

Aucun modèle, migration, formulaire, vue, template, réglage de production, authentification, moteur, runner ou serveur 8005 modifié. Trois fichiers existants et trois ajouts attendus. Les outils de revue à la racine de ce dossier et review_settings.py ne font pas partie du diff d'application.

Comportements volontairement plus stricts : imports legacy non documentés bloqués pour analyse ; job/attempt précis ; historiques sourcés ; pas de fallback vers une ancienne preuve valide après une preuve invalide ; 10 READY historiques bloqués après revalidation. Les analyses soumises et leurs résultats restent figés. La conservation d'un artefact n'implique pas son admissibilité.

Migration : aucune. Les nouveaux types réservés ne sont PAS ajoutés à ARTIFACT_TYPES. Une activation ultérieure nécessitera sa propre justification de migration. Ne pas lancer build_proposal.py sur une copie déjà modifiée : les gardes d'édition exacte refuseront la répétition.
''')

write('08-decision-et-reproduction.md','''# 08 — Décision et reproduction

[FAIT] Proposition isolée ; rien appliqué. Consulter 06-tests-preuves.md et verification.json pour les résultats exécutés, sans confondre un premier essai échoué et la dernière validation.

[INTERPRÉTATION] Valider uniquement ce diff si le blocage explicite des anciennes preuves insuffisantes est acceptable. Aucun effacement, aucune requalification ni migration. Les contrats aident le futur superviseur mais aucun agent n'est créé.

## Reproduction depuis la racine du projet, PowerShell

```powershell
& .\\devops_portal\\.venv\\Scripts\\python.exe -B .\\artifacts\\evidence-consolidation-review\\verify.py
& .\\devops_portal\\.venv\\Scripts\\python.exe -B .\\artifacts\\evidence-consolidation-review\\review_compatibility.py
```

Le premier exécute la suite historique et nouvelle sur copie, check Django et makemigrations --check --dry-run, génère le diff et contrôle les hashes. Le second relit uniquement les tables métier en mode lecture seule et régénère l'étude d'impact ; un changement concurrent de la base sera signalé par les hashes.

Pour reproduire seulement les nouveaux tests :

```powershell
& .\\devops_portal\\.venv\\Scripts\\python.exe -B .\\artifacts\\evidence-consolidation-review\\verify.py --targeted
```

## Décision attendue

Validation du diff complet et de son impact de compatibilité AVANT application. Ni l'application, ni une migration, ni le redémarrage de services ne sont réalisés par les scripts de revue. La phase Supervisor Agent reste hors périmètre.

## Ce qui restera à vérifier

- Authenticité des futurs imports externes et liens commit/rapports indépendamment attestés.
- Expiration adaptée à chaque source réelle ; aucune durée universelle inventée ici.
- Interface utilisateur facilitant la saisie des métadonnées v1 et les re-collectes ; hors diff minimal.
- Collecteurs de tests et couverture et connexion sécurisée 3.06 ; absents, non simulés comme fonctionnels.
- Atomicité/idempotence concurrente complète des collecteurs ; les contraintes SQL existent mais la gestion de conflit concurrent est une amélioration distincte.
- Disponibilité des moteurs : toujours inconnue sans appel autorisé au backend.
- Validations métier internes de policies/resources/components : restent dans leurs moteurs, aucun remplacement.
''')
print('Eight review documents written from measured inventory and current verification')
