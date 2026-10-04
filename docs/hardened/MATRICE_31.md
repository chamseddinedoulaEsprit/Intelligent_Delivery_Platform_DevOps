# Matrice des 31 idées — qualification locale du 4 octobre 2026

16 sélectionnées, 15 de secours. « Partiellement évalué » désigne les cas fonctionnels et observations limitées ; aucune capacité n’est déclarée validée en production.
Les objectifs/utilisateurs ci-dessous sont issus des documents ou constituent leur interprétation opérationnelle ; leur confirmation par un responsable métier reste requise.

| ID | Idée | Statut | Méthode | Tests | Décision | Maturité |
|---|---|---|---|---|---|---|
| 1.01 | Automatic Failure Classification | sélectionnée | evidence_rules | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 1.02 | Pipeline Failure Prediction | sélectionnée | supervised_logistic ; entraînement hors ligne 60/20/20 purgé, registre local, aucune adaptation à la requête | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 1.03 | MTTR Prediction | sélectionnée | kaplan_meier | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 1.04 | Flaky Test Detection | sélectionnée | matched_attempts | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 1.07 | Similar Incident Retrieval | secours | temporal_tfidf | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 1.08 | Recommended Fix Generation | secours | runbook_retrieval | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 1.09 | Culprit Commit Detection | secours | candidate_ranking | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | reformuler | utilisable dans le laboratoire, périmètre limité |
| 2.01 | Action Risk / Confidence Scoring | sélectionnée | action_risk_rules | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | reformuler | utilisable dans le laboratoire, périmètre limité |
| 2.02 | AI Root-Cause Explanation | sélectionnée | evidence_dossier | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | reformuler | utilisable dans le laboratoire, périmètre limité |
| 2.03 | Automated Fault Localization | sélectionnée | evidence_localization | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 2.04 | Human Approval Threshold | secours | approval_policy | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 2.06 | Rollback Success Prediction | secours | supervised_logistic ; entraînement hors ligne 60/20/20 purgé, registre local, aucune adaptation à la requête | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 2.07 | Dry-Run Action Simulation | secours | isolated_state_simulation | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | reformuler | utilisable dans le laboratoire, périmètre limité |
| 2.08 | AI Remediation Ranking | sélectionnée | admissible_ranking | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | reformuler | utilisable dans le laboratoire, périmètre limité |
| 2.09 | Policy-Based Automation Guardrails | secours | policy_guard | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 2.11 | Human Override Learning | secours | feedback_learning | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 2.14 | Action Audit Trail | secours | append_only_audit | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 3.01 | Pre-Flight Deployment Risk Scoring | sélectionnée | supervised_logistic ; entraînement hors ligne 60/20/20 purgé, registre local, aucune adaptation à la requête | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 3.02 | Module-Level Defect Prediction | sélectionnée | supervised_logistic ; entraînement hors ligne 60/20/20 purgé, registre local, aucune adaptation à la requête | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 3.03 | Dependency Vulnerability Gating | sélectionnée | scanner_policy | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 3.04 | Configuration Drift Detection | sélectionnée | structural_diff | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 3.05 | IaC Misconfiguration Detection | secours | iac_static_rules | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | reformuler | utilisable dans le laboratoire, périmètre limité |
| 3.06 | Test Coverage Gap Detection | secours | versioned_coverage_diff | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 3.12 | Rollback Readiness Score | secours | three_state_readiness | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 4.01 | Delivery Timeline Forecasting | sélectionnée | empirical_dag_forecast | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 4.02 | Cross-Pipeline Dependency Risk Propagation | sélectionnée | typed_dependency_graph | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 4.03 | Early-Warning Anomaly Detection | sélectionnée | robust_temporal_threshold | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 4.04 | Large-Scale CI/CD Behavior Analysis | sélectionnée | cohort_analytics | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 4.05 | SLA Breach Prediction | secours | forecast_tail | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | différer | données ou validations insuffisantes |
| 4.09 | Critical Path Detection | secours | dag_longest_path | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |
| 4.10 | Incident Impact Mapping | secours | graph_impact_ownership | 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré | poursuivre | candidate au pilote en lecture seule, sous conditions |

## 1.01 — Automatic Failure Classification

- **bo :** BO1
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Distingue les mécanismes soutenus par les logs : configuration, dépendance, infrastructure, tests ou code. Retourne unknown si les preuves se contredisent.
- **utilisateur :** Développeur / opérateur CI
- **decision attendue :** Une catégorie de mécanisme par épisode, éventuellement plusieurs causes, avec preuves et abstention. Séparer `phase=build/test/deploy` de `cause=dependency/configuration/infrastructure/code/test/unknown` : un build peut échouer à cause d’une dépendance. Le statut terminal est un troisième champ.
- **entrees :** decision_at, logs
- **instant :** Après l’échec d’un job
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** evidence_rules
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Exporter les jobs échoués et faire annoter cause et phase par deux ingénieurs, avec arbitrage. Les injections donnent des labels contrôlés, mais ne remplacent pas les incidents réels.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Macro-F1, rappel par cause, matrice de confusion, exactitude parmi réponses acceptées, couverture/risque d’abstention, références et assertions vérifiées. Métier : délai de premier diagnostic utile et taux de routage correct.
- **decision projet :** poursuivre
- **justification :** Règles de signatures locales ; une catégorie ne prouve pas la cause racine.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/1.01-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 1.02 — Pipeline Failure Prediction

- **bo :** BO1
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Calcule un score de classe à partir des changements et de l’historique étiqueté disponible avant la décision.
- **utilisateur :** Développeur / opérateur CI
- **decision attendue :** `P(run_failed avant état terminal | informations à t)`, avec définition des relances et annulations. Un échec déjà constaté n’est plus une prédiction de ce même échec.
- **entrees :** decision_at, history, features
- **instant :** Avant le démarrage du pipeline
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** supervised_logistic ; entraînement hors ligne 60/20/20 purgé, registre local, aucune adaptation à la requête
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Webhooks début/fin et snapshots horodatés. Inclure succès, échecs et annulations ; définir ces dernières séparément plutôt que les transformer en succès. Registre entraîné sur historique pertinent, labels revus, validation temporelle externe et calibration.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** PR-AUC, rappel à budget fixe d’alertes, Brier/log-loss et courbe de calibration, délai d’anticipation. Métier : échecs évités ou temps économisé, coût des alertes inutiles et délai ajouté.
- **decision projet :** différer
- **justification :** Baseline ajustée sur les données fournies ; score non calibré, aucune performance métier démontrée.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/1.02-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 1.03 — MTTR Prediction

- **bo :** BO1
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Estime la médiane du temps restant à partir des incidents rétablis et encore ouverts, en tenant compte de la censure.
- **utilisateur :** Développeur / opérateur CI
- **decision attendue :** Distribution du temps jusqu’au rétablissement vérifié, ou temps restant conditionnel à l’incident encore ouvert. Le MTTR est une moyenne agrégée ; une estimation pour un incident doit être nommée durée de restauration estimée. Clôture administrative et rétablissement sont distincts.
- **entrees :** decision_at, incidents
- **instant :** À l’ouverture ou à la mise à jour d’un incident
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** kaplan_meier
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Rapprocher incidents et monitoring de santé ; conserver les incidents ouverts avec date de censure et changements de statut. Faire valider la définition du rétablissement par le SRE.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Brier dépendant du temps avec censure, concordance adaptée, calibration des quantiles, couverture/largeur des intervalles. Métier : précision des communications et escalades ; MAE sur cas clos seule est biaisée.
- **decision projet :** différer
- **justification :** Estimation de survie sur incidents comparables ; la médiane peut rester indéterminée.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/1.03-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 1.04 — Flaky Test Detection

- **bo :** BO1
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Recherche des résultats pass/fail différents avec le même commit, artefact, environnement, seed et ordre.
- **utilisateur :** Développeur / opérateur CI
- **decision attendue :** Suspicion d’instabilité pour un test dans un contexte comparable, avec preuves. Une confirmation exige de distinguer instabilité du test, concurrence applicative et environnement variable.
- **entrees :** decision_at, test_attempts
- **instant :** Après plusieurs tentatives du même test
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** matched_attempts
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Rapports JUnit détaillés et relances contrôlées ; journaliser la politique qui déclenche les retries. Label confirmé après reproduction et revue du propriétaire du test.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Précision des suspicions revues, rappel sur tests instables connus, intervalle du taux d’échec, coût des retries. Métier : relances et temps de blocage évités, faux tests mis en quarantaine.
- **decision projet :** poursuivre
- **justification :** Signale une instabilité suspectée ; une reproduction est nécessaire pour confirmer.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/1.04-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 1.07 — Similar Incident Retrieval

- **bo :** BO1
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Recherche les incidents historiques disponibles à la date de décision par similarité lexicale.
- **utilisateur :** Développeur / opérateur CI
- **decision attendue :** Top-k documents et passages sourcés avec score de pertinence. Le score de similarité n’est ni une probabilité de même cause ni de succès d’un correctif.
- **entrees :** decision_at, documents, query_text
- **instant :** Pendant le diagnostic
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** temporal_tfidf
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Incidents et runbooks datés ; ingénieurs jugent pertinence et applicabilité sur des paires requête/document. Pas d’entraînement requis pour le premier index lexical.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Recall@k, MRR/nDCG sur jugements, fraîcheur et violation d’ACL, latence. Métier : temps jusqu’au document utile et proportion de recherches utiles.
- **decision projet :** différer
- **justification :** La similarité ne prouve ni la même cause ni la pertinence de la réparation.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/1.07-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 1.08 — Recommended Fix Generation

- **bo :** BO1
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Propose des procédures issues de résolutions historiques déjà disponibles, avec leur source.
- **utilisateur :** Développeur / opérateur CI
- **decision attendue :** Candidats d’action avec préconditions, source, contexte compatible, risques et test de santé. La réussite d’une action non tentée reste inconnue.
- **entrees :** decision_at, documents, query_text
- **instant :** Après l’identification des symptômes
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** runbook_retrieval
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Journaliser candidats affichés, actions choisies, préconditions et issues. Conserver les actions non tentées comme inconnues, pas comme échecs.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Applicabilité@k jugée, exactitude des citations, erreurs dangereuses, réussite vérifiée parmi actions réellement tentées. Métier : temps jusqu’à une action utile et dommages induits.
- **decision projet :** différer
- **justification :** Applicabilité à vérifier ; aucune génération de patch validé ni exécution de réparation.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/1.08-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 1.09 — Culprit Commit Detection

- **bo :** BO1
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Classe les commits candidats selon leur recouvrement avec les fichiers associés aux symptômes.
- **utilisateur :** Développeur / opérateur CI
- **decision attendue :** Classement de commits candidats, puis premier commit faisant basculer un test reproductible ; plusieurs causes et commit non testable restent possibles.
- **entrees :** decision_at, commits, symptom_files
- **instant :** Après une régression observée
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** candidate_ranking
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** utilisable dans le laboratoire, périmètre limité
- **donnees integrations manquantes :** Traces de bisection et reproductions revues ; conserver commits ignorés et problèmes d’environnement. Éviter de traiter un simple lien ticket-commit comme vérité certaine. Reproduction d’une mutation d’adaptateur exécutée ; pas de bisect de véritables commits.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Recall@k/MRR, exactitude des commits confirmés, nombre et durée des builds. Métier : temps d’investigation évité.
- **decision projet :** reformuler
- **justification :** Le classement ne confirme pas la responsabilité d’un commit ; aucun bisect n’est exécuté.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/1.09-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 2.01 — Action Risk / Confidence Scoring

- **bo :** BO2
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Sépare le niveau de risque, la complétude des preuves et la probabilité de succès, laissée inconnue.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Séparer probabilité de restauration, probabilité/gravité des dommages et incertitude de l’estimation. Au MVP : risques factuels et `unknown` ; la confiance du diagnostic n’est pas le risque d’une action.
- **entrees :** decision_at, action, checks
- **instant :** Avant une action de remédiation
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** action_risk_rules
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** utilisable dans le laboratoire, périmètre limité
- **donnees integrations manquantes :** Historique action–contexte–version–issue, incluant échecs et dommages ; décisions humaines et politiques de sélection. Les actions refusées n’ont pas d’issue expérimentale.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Calibration séparée succès/dommage, Brier/log-loss, rappel des actions nuisibles, couverture et coût pondéré. Métier : incidents induits et temps de restauration après action.
- **decision projet :** reformuler
- **justification :** Heuristique de politique ; la complétude des preuves n’est pas une confiance dans le succès.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/2.01-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 2.02 — AI Root-Cause Explanation

- **bo :** BO2
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Prépare un dossier de faits datés et d’hypothèses ; Llama peut expliquer les éléments fournis.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Faits sourcés, hypothèses, contradictions et prochaine vérification. Une cause est « confirmée » seulement selon une procédure d’investigation définie, par exemple reproduction/intervention probante.
- **entrees :** decision_at, observations
- **instant :** Pendant l’investigation de l’incident
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** evidence_dossier
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** utilisable dans le laboratoire, périmètre limité
- **donnees integrations manquantes :** Post-mortems et explications revues, avec jugements par assertion : supportée, hypothétique, contradictoire, absente. Préserver la version des preuves.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Proportion d’assertions supportées, erreurs causales, contradictions omises, qualité de l’abstention ; compréhension et temps de vérification par les ingénieurs.
- **decision projet :** reformuler
- **justification :** La cause reste non confirmée tant qu’une vérification causale n’a pas été menée.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/2.02-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 2.03 — Automated Fault Localization

- **bo :** BO2
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Classe les chemins de configuration, fichiers ou composants dont les signatures correspondent aux preuves.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Top-k services, modules, fichiers, lignes ou paramètres suspects, à granularité déclarée et avec justification. Le composant affecté n’est pas nécessairement l’initiateur.
- **entrees :** decision_at, logs, components
- **instant :** Après la collecte des logs
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** evidence_localization
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Corrections confirmées et preuves de reproduction, matrice test-ligne, IDs de services persistants ; distinguer fichier réparé et vraie origine.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Recall@k, MRR, effort d’inspection avant objet pertinent, précision par granularité. Métier : temps et nombre de composants examinés.
- **decision projet :** poursuivre
- **justification :** Les signatures sont fournies dans le JSON ; la correspondance ne démontre pas la causalité.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/2.03-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 2.04 — Human Approval Threshold

- **bo :** BO2
- **selection :** secours
- **provenance :** Ajout au catalogue 27 → 31 : image BO2 fournie par utilisateur ; delivery_agents/catalog.py et audit docs/ideas31
- **objectif :** Détermine si la politique exige une approbation et contrôle sa liaison à l’action et sa validité temporelle.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** `deny`, `needs_evidence`, `requires_approval` ou `allowed_by_policy`, avec règles déclenchées. Un seuil de score seul ne définit pas l’autorisation.
- **entrees :** decision_at, action, policy
- **instant :** Avant l’exécution envisagée d’une action
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** approval_policy
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Politique approuvée, cas d’autorisation, décisions et issues. Aucun entraînement requis pour appliquer la politique.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Conformité à la table, faux permis, sollicitations inutiles et délai d’approbation. Métier : charge de revue et incidents induits.
- **decision projet :** poursuivre
- **justification :** L’identité du signataire n’est pas authentifiée par ce prototype ; aucune autorisation d’exécution délivrée.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/2.04-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 2.06 — Rollback Success Prediction

- **bo :** BO2
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Calcule un score de restauration à partir d’exemples historiques étiquetés et du contexte de rollback.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Restauration vérifiée dans une fenêtre définie après cette action ; distinguer succès du déploiement, santé applicative, réapparition de panne et dommages aux données.
- **entrees :** decision_at, history, features
- **instant :** Avant d’envisager un retour arrière
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** supervised_logistic ; entraînement hors ligne 60/20/20 purgé, registre local, aucune adaptation à la requête
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Historique de rollbacks tentés, versions, checks et issues ; intervalle d’observation complet pour un label négatif. Pas de label succès pour un rollback jamais exécuté. Registre entraîné sur historique pertinent, labels revus, validation temporelle externe et calibration.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** PR-AUC, calibration, Brier, faux succès prédits et couverture ; métier : rollbacks inutiles, dommages et durée réelle de restauration.
- **decision projet :** différer
- **justification :** Score non calibré ; ne remplace ni les preuves de disponibilité ni une approbation.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/2.06-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 2.07 — Dry-Run Action Simulation

- **bo :** BO2
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Applique les remplacements JSON à une copie isolée de l’état et évalue les assertions attendues.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Plan des changements ou résultat d’une exécution en sandbox : étapes, effets observés, tests de santé et écarts avec la cible réelle. Une probabilité ne simule pas une action.
- **entrees :** decision_at, state, changes, assertions
- **instant :** Avant une modification de configuration
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** isolated_state_simulation
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** utilisable dans le laboratoire, périmètre limité
- **donnees integrations manquantes :** Enregistrer inputs, plan, commandes, effets et tests ; un dataset de plans ne prouve pas les issues réelles. Aucun entraînement initial. Redémarrage Redis isolé exécuté ; effets des autres familles d’action inconnus.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Couverture des préconditions, fidélité observée, divergences répétition/réel, faux passages, durée/coût. Métier : échecs évités et délai ajouté.
- **decision projet :** reformuler
- **justification :** Simulation de configuration uniquement ; aucun service Docker ni rétablissement applicatif testé.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/2.07-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 2.08 — AI Remediation Ranking

- **bo :** BO2
- **selection :** sélectionnée
- **provenance :** Ajout au catalogue 27 → 31 : image BO2 fournie par utilisateur ; delivery_agents/catalog.py et audit docs/ideas31
- **objectif :** Filtre les actions interdites, puis classe les candidates admissibles selon réversibilité, preuves et coût.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Liste ordonnée des actions admissibles, avec raisons et incertitude ; possibilité « aucune action suffisamment étayée ».
- **entrees :** decision_at, candidates, policy
- **instant :** Avant le choix d’une réparation
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** admissible_ranking
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** utilisable dans le laboratoire, périmètre limité
- **donnees integrations manquantes :** Conserver toute la liste présentée, l’ordre, les choix, motifs, politique et résultats. Les actions non choisies n’ont pas de succès/échec observé ; l’évaluation hors politique nécessite hypothèses et données de sélection.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** nDCG et regret sur jugements, taux de candidat admissible@k, succès et dommage parmi actions tentées, temps jusqu’à restauration. Évaluer séparément sélection de candidats et classement.
- **decision projet :** reformuler
- **justification :** Classement heuristique ; coûts et références fournis doivent être vérifiés.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/2.08-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 2.09 — Policy-Based Automation Guardrails

- **bo :** BO2
- **selection :** secours
- **provenance :** Ajout au catalogue 27 → 31 : image BO2 fournie par utilisateur ; delivery_agents/catalog.py et audit docs/ideas31
- **objectif :** Contrôle le type d’action, l’environnement et les paramètres selon une liste autorisée.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Décision d’autorisation argumentée, obligations et périmètre permis ; application effective de cette décision par l’exécuteur.
- **entrees :** decision_at, action, policy
- **instant :** Avant toute remédiation envisagée
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** policy_guard
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Règles écrites/revues par propriétaires et scénarios d’abus ; logs des décisions. Les logs ne deviennent pas une autorité autoapprise.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Décisions conformes, tentatives bloquées, contournements réussis, faux refus et latence. Métier : violations et périmètre maximal réellement accessible.
- **decision projet :** poursuivre
- **justification :** Politique fournie dans le JSON ; branchement à un actuateur authentifié encore nécessaire.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/2.09-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 2.11 — Human Override Learning

- **bo :** BO2
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Agrège les préférences par contexte et distingue acceptation de l’action et restauration vérifiée.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** D’abord statistiques de motifs ; ensuite préférences contextualisées et résultats vérifiés. Acceptation n’est ni efficacité ni sûreté.
- **entrees :** decision_at, feedback
- **instant :** Après les retours sur une recommandation
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** feedback_learning
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Journaliser aussi recommandations non affichées/non tentées quand leur statut est connu, contexte d’exposition et motifs libres normalisés avec validation.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Complétude du feedback, accord sur motifs, ranking hors ligne, amélioration de l’issue à risque constant. Métier : suggestions utiles et effort de correction humaine.
- **decision projet :** différer
- **justification :** Agrégation empirique sujette au biais de sélection ; aucune politique modifiée automatiquement.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/2.11-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 2.14 — Action Audit Trail

- **bo :** BO2
- **selection :** secours
- **provenance :** Ajout au catalogue 27 → 31 : image BO2 fournie par utilisateur ; delivery_agents/catalog.py et audit docs/ideas31
- **objectif :** Ajoute un événement structuré avec masquage des secrets, identifiant unique et chaîne de hachage vérifiée.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Chronologie interrogeable avec provenance, statut et liens aux artefacts ; distinguer proposé, autorisé, tenté, achevé et vérifié.
- **entrees :** decision_at, event
- **instant :** Lors de l’enregistrement d’une décision
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** append_only_audit
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Émettre depuis chaque composant et joindre par IDs ; consigner aussi refus, timeouts et résultats absents. Ce journal prépare les datasets des autres idées.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Complétude, événements orphelins, doublons, délai d’ingestion, reconstitution et exposition de secrets. Métier : temps d’investigation et décisions auditables.
- **decision projet :** poursuivre
- **justification :** Stockage local ; ne constitue pas un registre externe inviolable.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/2.14-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 3.01 — Pre-Flight Deployment Risk Scoring

- **bo :** BO3
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Calcule un score d’incident après déploiement à partir des changements, tests, couverture et historique.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Définir séparément échec de l’opération de déploiement et incident attribué à la release dans une fenêtre H après exposition. Le contrat actuel entraîne `post_deploy_incident`. H, exposition minimale et attribution doivent être validés par l’équipe.
- **entrees :** decision_at, history, features
- **instant :** À la revue précédant le déploiement
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** supervised_logistic ; entraînement hors ligne 60/20/20 purgé, registre local, aucune adaptation à la requête
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Joindre release, image, environnement, heure réelle d’exposition et incidents revus. Une release non déployée n’est pas un exemple négatif de bon fonctionnement. Registre entraîné sur historique pertinent, labels revus, validation temporelle externe et calibration.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** PR-AUC, rappel à budget de blocages, calibration, coût des faux blocages. Métier : incidents par release exposée, retards ajoutés et échecs évités dans un protocole comparatif.
- **decision projet :** différer
- **justification :** Cible distincte d’un échec de pipeline ; labels réels requis et score non calibré.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/3.01-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 3.02 — Module-Level Defect Prediction

- **bo :** BO3
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Calcule un score de défaut confirmé pour un module à partir du churn, de la complexité et de la couverture.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Défaut confirmé et attribué à un module-change dans un horizon d’observation défini ; classement des modules à inspecter. Un ticket non lié de manière fiable ne constitue pas un label certain.
- **entrees :** decision_at, history, features
- **instant :** Lors de la revue d’un changement de module
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** supervised_logistic ; entraînement hors ligne 60/20/20 purgé, registre local, aucune adaptation à la requête
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Historique Git, PR, tickets confirmés et corrections revues ; rapprochements automatiques seulement comme labels faibles. Conserver provenance et confiance de l’attribution. Registre entraîné sur historique pertinent, labels revus, validation temporelle externe et calibration.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** PR-AUC, recall@k, défauts trouvés à budget de lignes inspectées, calibration. Métier : défauts interceptés par heure de revue et charge de test ajoutée.
- **decision projet :** différer
- **justification :** Baseline sur historique fourni ; un score ne prouve pas l’existence d’un défaut.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/3.02-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 3.03 — Dependency Vulnerability Gating

- **bo :** BO3
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Évalue un rapport complet de scanner, la fraîcheur de sa base et les sévérités bloquées par la politique.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Findings applicables, couverture/limites du scan, puis `allow`, `deny` ou `needs_review` selon politique. Absence de match connu n’est pas absence de vulnérabilité.
- **entrees :** decision_at, scan, policy
- **instant :** Après un scan et avant une release
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** scanner_policy
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Conserver SBOM, digest, version du scanner et snapshot/date de sa base ; revue des faux positifs et exceptions. Pas d’entraînement initial. BLOQUÉ : exécutable Trivy et base absents ; aucun scan de vulnérabilités réel.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Concordance sur corpus connu, couverture de SBOM/écosystèmes, faux blocages, fraîcheur et latence. Métier : releases non conformes empêchées et délai de traitement des exceptions.
- **decision projet :** différer
- **justification :** Le laboratoire lit le rapport fourni ; l’exemple fictif n’est pas un scan réel.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/3.03-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 3.04 — Configuration Drift Detection

- **bo :** BO3
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Compare structurellement une configuration observée à une référence versionnée et expose les différences.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Diff structural exact, statut d’approbation, contexte et preuve. La dangerosité du diff demande une politique ou une revue distincte.
- **entrees :** decision_at, expected_config, observed_config, reference_version
- **instant :** Avant déploiement ou lors d’une comparaison d’état
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** structural_diff
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Export GitOps/Compose/Kubernetes autorisé et références attendues signées/versionnées ; aucun entraînement initial, revue des exemptions.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Exactitude des diffs sur corpus de références, faux écarts par champ, délai de détection et fraîcheur. Métier : incidents de configuration évités et bruit de revue.
- **decision projet :** poursuivre
- **justification :** Les snapshots et les chemins approuvés sont fournis ; aucune collecte automatique du runtime.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/3.04-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 3.05 — IaC Misconfiguration Detection

- **bo :** BO3
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Inspecte des ressources normalisées avec des règles sur SSH public et stockage public ou non chiffré.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Findings par ressource/règle/ligne, sévérité de politique, preuves et champs inconnus ; déclaration et état réellement appliqué restent distincts.
- **entrees :** decision_at, iac_resources
- **instant :** Avant l’application de l’infrastructure
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** iac_static_rules
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** utilisable dans le laboratoire, périmètre limité
- **donnees integrations manquantes :** Manifests et findings versionnés, corpus bon/mauvais minimal, revue sécurité ; pas d’entraînement pour appliquer les règles. Seules règles Compose ciblées exécutées ; Checkov non installé et IaC cloud non fourni.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Violations détectées/manquées par règle, faux positifs, règles couvertes, scan incomplet et temps CI. Métier : erreurs empêchées et charge d’exceptions.
- **decision projet :** reformuler
- **justification :** Règles limitées ; les ressources non prises en charge restent inconnues, pas déclarées sûres.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/3.05-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 3.06 — Test Coverage Gap Detection

- **bo :** BO3
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Compare les lignes exécutables modifiées et couvertes dans la même révision, avec état inconnu si un fichier manque.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** Ensemble des lignes/branches modifiées non couvertes et scope des tests. Une ligne couverte ne prouve pas la qualité des assertions.
- **entrees :** decision_at, commit_id, coverage_commit_id, changed_lines, covered_lines
- **instant :** Après les tests du commit modifié
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** versioned_coverage_diff
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Rapports LCOV/Cobertura/coverage équivalents, diff exact et contexte de test. Aucun label ML nécessaire pour constater une lacune. Couverture réelle collectée ; diff des lignes exécutables du commit et attestation image/commit manquants.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Exactitude du mapping, couverture des lignes/branches modifiées, artefacts manquants, faux écarts. Métier : défauts interceptés et effort de test ; tests de mutation possibles en complément.
- **decision projet :** poursuivre
- **justification :** Couverture de lignes uniquement ; ne mesure pas la qualité des assertions.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/3.06-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 3.12 — Rollback Readiness Score

- **bo :** BO3
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Vérifie des preuves fraîches pour l’artefact, la procédure, le schéma, les dépendances, les droits et la santé.
- **utilisateur :** Opérateur DevOps
- **decision attendue :** `not_ready`, `unknown` ou `ready_for_human_review`, avec chaque contrôle. Une moyenne de cases cochées ne doit pas masquer une précondition critique absente.
- **entrees :** decision_at, target_context, rollback_checks
- **instant :** Avant déploiement ou retour arrière
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** three_state_readiness
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Connecter registry, migrations, RBAC et résultats de répétition ; signer/référencer les preuves et leurs expirations. Aucun apprentissage initial.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Couverture des contrôles, faux « prêts », preuves périmées détectées et délai de préparation. Métier : releases sans retour préparé et restaurations effectivement vérifiées.
- **decision projet :** poursuivre
- **justification :** Readiness à trois états ; ne prédit pas la réussite de la restauration.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/3.12-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 4.01 — Delivery Timeline Forecasting

- **bo :** BO4
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Estime des quantiles de durée restante en rééchantillonnant les durées historiques comparables sur le graphe.
- **utilisateur :** Responsable de livraison
- **decision attendue :** Distribution de date de disponibilité selon une définition de « livré », quantiles et hypothèses de planning. Une durée totale finale ne doit pas être une feature de sa propre prédiction.
- **entrees :** decision_at, pipeline_graph, duration_history
- **instant :** Avant ou pendant le pipeline
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** empirical_dag_forecast
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Événements de chaque étape et versions successives du plan, y compris runs interrompus et calendriers réels ; séparer attente, exécution et validation humaine.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Pinball loss, couverture/largeur des intervalles, erreur absolue par checkpoint, stabilité et score adapté aux cas censurés. Métier : qualité des engagements et retards non anticipés.
- **decision projet :** différer
- **justification :** Hypothèses d’indépendance et de ressources parallèles illimitées ; aucun calendrier ni SLA validé.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/4.01-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 4.02 — Cross-Pipeline Dependency Risk Propagation

- **bo :** BO4
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Propage le blocage sur les dépendances fortes en tenant compte des entrées en cache, et sépare les impacts possibles.
- **utilisateur :** Responsable de livraison
- **decision attendue :** D’abord avals potentiels et chemins justificatifs ; ensuite états bloqués et scénarios de retard selon sémantique des liens. Risque probabiliste seulement avec modèle conjoint validé.
- **entrees :** decision_at, pipeline_graph
- **instant :** Quand une dépendance échoue ou est bloquée
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** typed_dependency_graph
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Workflows et dépendances d’artefacts, événements synchronisés, validation des arêtes par propriétaires. Collecter états impactés réellement observés pour une éventuelle estimation.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Exactitude des chemins/états bloqués, précision/rappel des avals réellement affectés, erreur de retard et calibration si probabilités. Métier : coordination et escalades anticipées.
- **decision projet :** poursuivre
- **justification :** Le graphe, les états et les caches sont fournis ; pas de probabilité causale calculée.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/4.02-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 4.03 — Early-Warning Anomaly Detection

- **bo :** BO4
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Compare une valeur à la médiane et à la dispersion robuste d’un historique antérieur de même contexte.
- **utilisateur :** Responsable de livraison
- **decision attendue :** Signal de déviation avec contexte, persistance et contribution des métriques. Une anomalie n’est ni une panne certaine ni une cause.
- **entrees :** decision_at, history, observed_value, context
- **instant :** À l’arrivée d’une nouvelle observation
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** robust_temporal_threshold
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Metrics et événements en lecture seule, maintenance/déploiements annotés, épisodes d’incidents revus. Labels non obligatoires pour calculer une déviation, nécessaires pour valider son utilité d’alerte.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Faux épisodes par jour, précision/rappel par épisode, délai avant impact, durée de bruit et latence ; ne pas gonfler les scores en comptant chaque point d’un épisode comme incident indépendant.
- **decision projet :** différer
- **justification :** Signal statistique ; saisonnalité, persistance et déduplication des alertes restent à valider.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/4.03-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 4.04 — Large-Scale CI/CD Behavior Analysis

- **bo :** BO4
- **selection :** sélectionnée
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Agrège les runs par type, sépare les annulations, exclut les doublons et décrit les durées et échecs.
- **utilisateur :** Responsable de livraison
- **decision attendue :** Tableaux et distributions par population comparable, tendances et cohortes ; clusters uniquement s’ils apportent une question métier claire.
- **entrees :** decision_at, runs, period_start, period_end
- **instant :** Lors d’une revue de période
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** cohort_analytics
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Événements CI dédupliqués et dictionnaire commun des états ; identifier les données manquantes. Pour clustering, fit sur période passée et suivi de stabilité.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Réconciliation avec source, complétude, latence, débit/capacité et précision des agrégats. Clustering : stabilité et utilité des cohortes, silhouette seulement auxiliaire. Métier : décisions concrètes d’optimisation.
- **decision projet :** poursuivre
- **justification :** Analyse descriptive ; les petites fixtures ne démontrent pas une capacité à grande échelle.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/4.04-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 4.05 — SLA Breach Prediction

- **bo :** BO4
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Compare les durées restantes simulées à l’échéance et calcule la fraction estimée de dépassement.
- **utilisateur :** Responsable de livraison
- **decision attendue :** `P(fin > deadline | informations à t)` et marge temporelle ; SLA pipeline, livraison et rétablissement doivent avoir des contrats séparés.
- **entrees :** decision_at, pipeline_graph, duration_history, deadline
- **instant :** Lors du suivi d’une échéance de livraison
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** forecast_tail
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** données ou validations insuffisantes
- **donnees integrations manquantes :** Versions du SLA applicables au checkpoint, événements de fin, suspensions et cas ouverts. Un run non terminé avant observation n’est pas automatiquement dans le SLA.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** PR-AUC, Brier/calibration à checkpoints, rappel avec avance minimale et alertes par livraison. Métier : engagements manqués sans avertissement et escalades inutiles.
- **decision projet :** différer
- **justification :** Fréquence empirique issue de la prévision ; pas une probabilité calibrée.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/4.05-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 4.09 — Critical Path Detection

- **bo :** BO4
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Calcule le chemin le plus long sur tout le DAG, la durée et les marges ; rejette les cycles.
- **utilisateur :** Responsable de livraison
- **decision attendue :** Plus long chemin global, durée et idéalement marges des tâches ; plusieurs chemins critiques peuvent exister.
- **entrees :** decision_at, pipeline_graph
- **instant :** Lors de l’analyse du graphe de pipeline
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** dag_longest_path
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Parser les workflows et étapes dynamiques, confirmer arêtes et durées ; pas d’entraînement pour calculer le chemin à durées connues.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Exactitude chemin/durée/marges sur graphes oracle, détection des cycles et complétude du DAG. Métier : réduction réellement obtenue après optimisation d’une étape contraignante.
- **decision projet :** poursuivre
- **justification :** Calcul sans contraintes de ressources partagées ni calendrier.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/4.09-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.

## 4.10 — Incident Impact Mapping

- **bo :** BO4
- **selection :** secours
- **provenance :** Catalogue métier et images BO fournies ; audit docs/ideas31
- **objectif :** Cartographie les composants accessibles depuis la source, leurs propriétaires et les états malsains observés.
- **utilisateur :** Responsable de livraison
- **decision attendue :** Ressources et équipes potentiellement affectées avec chemins, puis état observé confirmé/indemne/inconnu. Portée ne signifie pas causalité ni indisponibilité réelle.
- **entrees :** decision_at, pipeline_graph
- **instant :** Après l’observation d’un incident amont
- **artefacts :** source_context : run/attempt/commit/artifact ; artifact_refs : id/version/available_at/sha256 facultatif ; identité fournie, non attestée
- **methode :** graph_impact_ownership
- **role llm :** A : explication facultative du calcul, sans entraînement Llama. B : diagnostic multi-consultations distinct, évalué sur quatre cas et trois familles ; pas 31 agents adaptatifs validés.
- **etat :** partiellement évalué
- **maturite :** candidate au pilote en lecture seule, sous conditions
- **donnees integrations manquantes :** Catalogue de services, manifests, traces et inventaire des releases ; propriétaires valident les arêtes. Historique des impacts réels pour évaluation, pas besoin d’entraînement initial.
- **scenarios :** nominal, défavorable, champ absent, timestamp invalide, artefact futur ; familles apparentées conservées
- **metriques mesurees :** 5/5 assertions fonctionnelles sur fixtures ; aucun gain métier mesuré
- **metriques a valider :** Précision/rappel des services réellement impactés, complétude ownership, liens obsolètes, délai de cartographie. Métier : temps de coordination et notifications inutiles.
- **decision projet :** poursuivre
- **justification :** Portée potentielle distincte d’un impact réel ; dépend des métadonnées fournies.
- **Preuve nominale :** [trace JSON](../../lab/results/hardened-20261003/final-31/cases/4.10-nominal.json) ; les quatre autres cas sont dans le même dossier avec suffixes adverse/missing/invalid/future.
