# 02 — Inventaire et compatibilité

[FAIT] 86 lignes auditées réellement, sans lecture des sessions ni export des logs. 86 hashes valides. Toutes les origines stockées sont MEASURED_SIMULATION ; aucune n'a été changée. Cela décrit des mesures sur des dépôts de démonstration, pas une observation de production.

Les références pipeline/commit/job interrogées ne présentent pas de rupture structurelle détectée. Aucun timestamp observed_at supérieur à created_at n'a été trouvé. En revanche, 7 anciens PIPELINE_HISTORY contiennent au moins un run en dehors de l'intervalle semi-ouvert déclaré : RUN_OUTSIDE_REPORTED_PERIOD. Les chiffres ne doivent pas être confondus avec 7 hashes incorrects.

| Artifact Type | Count | Schema | Provenance | Validity | Compatibility | Missing Fields | Recommendation |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GIT_DIFF | 4 | legacy / non versionné | MEASURED_SIMULATION | SHA 4/4; {} | 0 admissibles / 4 bloqués | enveloppe, disponibilité, contexte explicite | conserver ; nouvelle preuve versionnée requise |
| GIT_DIFF_STATS | 4 | legacy / non versionné | MEASURED_SIMULATION | SHA 4/4; {} | 0 admissibles / 4 bloqués | enveloppe, disponibilité, contexte explicite | conserver ; nouvelle preuve versionnée requise |
| JOB_LOG | 39 | legacy / non versionné | MEASURED_SIMULATION | SHA 39/39; {} | 39 admissibles / 0 bloqués | enveloppe, disponibilité, contexte explicite | recoupement local, sans réécriture |
| JOB_TIMINGS | 5 | legacy / non versionné | MEASURED_SIMULATION | SHA 5/5; {} | 5 admissibles / 0 bloqués | enveloppe, disponibilité, contexte explicite | recoupement local, sans réécriture |
| METRIC_SERIES | 5 | legacy / non versionné | MEASURED_SIMULATION | SHA 5/5; {} | 0 admissibles / 5 bloqués | enveloppe, disponibilité, contexte explicite | conserver ; nouvelle preuve versionnée requise |
| OBSERVATIONS | 3 | legacy / non versionné | MEASURED_SIMULATION | SHA 3/3; {} | 0 admissibles / 3 bloqués | enveloppe, disponibilité, contexte explicite | conserver ; nouvelle preuve versionnée requise |
| PIPELINE_HISTORY | 8 | legacy / non versionné | MEASURED_SIMULATION | SHA 8/8; {'RUN_OUTSIDE_REPORTED_PERIOD': 7} | 0 admissibles / 8 bloqués | enveloppe, disponibilité, contexte explicite | conserver ; nouvelle preuve versionnée requise |
| PIPELINE_MANIFEST | 9 | legacy / non versionné | MEASURED_SIMULATION | SHA 9/9; {} | 9 admissibles / 0 bloqués | enveloppe, disponibilité, contexte explicite | recoupement local, sans réécriture |
| WORKFLOW_DEFINITION | 9 | legacy / non versionné | MEASURED_SIMULATION | SHA 9/9; {} | 9 admissibles / 0 bloqués | enveloppe, disponibilité, contexte explicite | recoupement local, sans réécriture |

## Producteurs

| Producteur | Nombre |
| --- | --- |
| secure_git_reader | 4 |
| secure_diff_and_prior_runs | 4 |
| bounded_pipeline_runner | 47 |
| same_cohort_history | 4 |
| same_execution_shape_history_v2 | 1 |
| same_repo_mode_manifest_history | 7 |
| same_repo_mode_manifest_history_v2 | 1 |
| pipeline_manifest | 9 |
| manifest_adapter | 9 |

## Pipelines et commits

| Pipeline UUID (stockage SQLite) | Preuves |
| --- | --- |
| 464b0b64fff448d09ed5b1b291984470 | 9 |
| 561f738f75224d0295554652c285eafc | 12 |
| 2cdc9b676a854ee990fdc128ea3976cf | 10 |
| be13ef1af34640669ac4a9edabb04c08 | 10 |
| f989b3929e164d0da1edcc898c5ced4f | 10 |
| 94735cf60a8947c989ed5d2309d06f4f | 11 |
| 4d6867c435b6407baeda8f57fdd34452 | 11 |
| 7eabae3b3a1e4668a1f9cbeedf5b7eb3 | 11 |
| 7aa0e1a837364e0194b8d98a8b0ef3e2 | 2 |

| Commit SHA | Preuves |
| --- | --- |
| b9164a4644df71b41fe044832b9203f47c0479a8 | 29 |
| 97921297b2dc7c06a89cfb5255001077afd0812d | 12 |
| d1d354adcbc5d7f60b905a9204aebe96569f3e55 | 45 |

## Types actuellement absents

ACTION_POLICY, ACTION_PROPOSAL, COMPONENT_MAP, COVERAGE_REPORT, DEPENDENCY_MANIFEST, EXPECTED_CONFIG, IAC_RESOURCES, INCIDENT_HISTORY, OBSERVED_CONFIG, PIPELINE_STATES, TEST_EXECUTIONS.

## Politique legacy et impact

[FAIT] Les validateurs proposés ont été exécutés en lecture seule sur les 86 lignes. 62 restent admissibles par recoupement local explicite ; les autres restent consultables mais ne constituent pas des entrées admissibles. Voir 02-compatibility.json pour chaque ID et motif.

[FAIT] 10 des 16 analyses actuellement READY seraient bloquées à leur prochain refresh. Aucune modification n'a été effectuée. Les analyses soumises/terminées ne seront pas recalculées silencieusement.

[INTERPRÉTATION] Aucune migration rétroactive ni remplissage inventé. Les nouvelles collectes produisent des preuves v1 distinctes. Les imports legacy et schémas inconnus restent lisibles ; une version inconnue n'est jamais envoyée à un analyseur. Un champ producer renseigné par un utilisateur ne transforme pas son import en mesure attestée.

Compatibilité limitée : JOB_LOG, JOB_TIMINGS, WORKFLOW_DEFINITION et PIPELINE_MANIFEST legacy mesurés localement, issus des producteurs reconnus, sont recoupés avec les JobRun/manifeste. Les anciens GIT_DIFF, statistiques sans historique identifiable, OBSERVATIONS, METRIC_SERIES et PIPELINE_HISTORY sont bloqués par prudence, même si certains contenus sont plausibles. Un blocage ne signifie pas qu'ils sont tous faux.

Les détails de champs présents, dates, IDs, SHA et anomalies se trouvent dans 02-inventory.json. Aucun contenu sensible de log n'y est recopié.
