# Évaluation et validation des 31 idées de l’Intelligent Delivery Platform

Date : 2 octobre 2026. Périmètre : la liste fournie dans la dernière demande, **16 idées sélectionnées et 15 de secours**. Le catalogue logiciel actuel expose 27 idées : les ajouts sont 2.08, 2.04, 2.09 et 2.14. Chaque idée est conservée individuellement dans les fiches ; un service commun ne signifie pas fusion des objectifs.

**Conclusion : une plateforme hybride est cohérente, mais 31 modèles entraînés ne sont ni nécessaires ni validés.** Le premier MVP doit collecter des preuves, appliquer des contrôles exacts, aider au diagnostic et mesurer les résultats. Les prévisions et les estimations de succès d’actions doivent attendre des données adaptées. Le statut « secours » d’une idée dans l’idéation ne détermine pas sa priorité architecturale : les autorisations et l’audit sont des fondations.

## Livrables et conventions

- [BO1 : 7 fiches, 17 critères chacune](BO1.md).
- [BO2 : 10 fiches, 17 critères chacune](BO2.md).
- [BO3 : 7 fiches, 17 critères chacune](BO3.md).
- [BO4 : 7 fiches, 17 critères chacune](BO4.md).
- [Inventaire exécuté des interfaces](../../lab/results/ideas-audit-20261002/idea-inventory.json), [tests et Compose](../../lab/results/ideas-audit-20261002/software-validation.json), [script reproductible](../../lab/idea_inventory.py).
- [Matrice exportable des 31 fiches](MATRICE.csv).

Les paragraphes « état », « observé » et les liens aux artefacts sont des **faits vérifiés**. Les algorithmes, architectures, MVP et protocoles sont des **recommandations**. Les exemples « proposés » sont **illustratifs**, sans score ou performance prétendument mesuré. Toute hypothèse de données ou d’intégration est signalée comme nécessaire, pas comme déjà disponible.

Échelles : difficulté faible/moyenne/élevée pour le périmètre indiqué ; disponibilité faible = sources essentielles ou labels manquants, moyenne = preuves limitées/contrôlées ou sources partielles, élevée = données réelles suffisantes pour le contrat considéré. Aucune fiche ne revendique un dataset de production suffisant. Une source accessible techniquement n’est pas nécessairement une donnée valide pour l’apprentissage.

## Ce qui a réellement été testé

L’audit a réexécuté **53 tests logiciels**, tous passants, et la validation de configuration Compose sous Ubuntu avec `.venv-wsl/bin/python`. Ces tests couvrent notamment données futures, groupes/chronologie de l’entraînement, graphes, types, provenance, outils interdits, budgets, références et abstention. Certains entraînent des modèles sur fixtures dans des répertoires temporaires ; cela ne constitue pas un entraînement de production.

L’inventaire a interrogé les 31 IDs en mode réel du service local et conservé les entrées/sorties. Les prototypes sur sources ont reçu des fixtures explicitement fictives. Les contrats d’entraînement ont été interrogés sans données pour vérifier leur état ; aucun benchmark ML n’en est déduit.

| État de l’interface actuelle | Nombre | IDs |
|---|---:|---|
| Prototype partiel sur sources, exécuté sur fixture | 15 | 1.04, 1.07, 1.08, 2.02, 2.11, 3.03, 3.04, 3.05, 3.06, 3.12, 4.02, 4.03, 4.04, 4.09, 4.10 |
| Entraîneur spécifique, `needs_training_data` | 5 | 1.01, 1.02, 2.06, 3.01, 3.02 |
| `not_implemented` | 7 | 1.03, 1.09, 2.01, 2.03, 2.07, 4.01, 4.05 |
| Absent du catalogue, appel rejeté | 4 | 2.04, 2.08, 2.09, 2.14 |

`models/real/latest.json` est vide à l’inspection. Cela concerne le registre des modèles supervisés du kit ; **Llama et Qwen sont installés dans Ollama** et ont déjà été appelés réellement. Les fichiers `.joblib` historiques et le CSV numérique synthétique ne valident pas les objectifs métier. Les métadonnées du catalogue restent partiellement héritées de la démo : par exemple 4.04 y porte le nom « clustering », alors que son prototype réel réalise des agrégats descriptifs.

Les preuves d’intégration précédentes sont conservées et réutilisées comme observations, sans nouvelle exécution Docker ou Llama pendant cet audit :

| Preuve | Résultat établi | Limite |
|---|---|---|
| [Suite manuelle de 9 scénarios](../../lab/results/manual-suite-20261002T215057/REPORT.md) | 6 restaurations applicatives vérifiées, 3 restaurations de fichiers, pannes contrôlées observées | `source_only` ne valide pas Docker ; restauration contrôleur ≠ MTTR humain |
| [Parcours applicatif](../../lab/results/demo-check-20261002/verify.json) | Vote corrélé dans Redis, log worker, PostgreSQL et flux Socket.IO | Un parcours contrôlé, pas une disponibilité durable sous charge |
| [Campagne de 16 instances](../../lab/results/evidence-20261002/sealed/REPORT.md) | 64 diagnostics : baseline 10/16, agent déterministe 10/16, Llama adaptatif 9/16, fixe 10/16 acceptés et corrects | Instances apparentées ; 8 composantes de provenance, pas 16 incidents indépendants ; revue humaine non mesurée |
| [Deux relectures manuelles Llama](../../lab/results/demo-20261002T210509Z/REPORT.md) | PostgreSQL/fixe correct ; Redis/adaptatif incorrect malgré réponse acceptée | Deux modes sur deux cas différents, aucune comparaison causale de modes |

Les 19 cas de l’ancienne comparaison restent du développement/régression. Toute nouvelle optimisation après lecture des 16 cas ou des relectures manuelles doit considérer ces cas comme connus et réserver de nouveaux cas pour une nouvelle mesure finale.

## Objectifs métier et frontières à corriger

Les BO sont compréhensibles, mais leurs utilisateurs, décisions et indicateurs opérationnels ne sont pas tous formalisés dans les sources. Les fiches proposent développeur/support CI pour BO1, SRE/équipe plateforme pour BO2, release manager/sécurité pour BO3 et coordinateur de livraison pour BO4. **Ces rôles sont des recommandations à confirmer avec l’équipe.**

Mesurer le temps de blocage du développeur nécessite de définir début et fin de blocage, temps actif, attente et résolution utile. Une durée d’inférence ne mesure pas ce temps. Les gains de MTTR, taux d’incidents évités, délai de livraison et réduction de charge humaine ne sont pas mesurés actuellement.

| Distinction | Conséquence de conception |
|---|---|
| Phase d’échec / mécanisme / statut terminal | Taxonomie à plusieurs champs pour 1.01 ; build et dependency peuvent être vrais simultanément |
| Échec pipeline / incident après déploiement | 1.02 et 3.01 ont instants, populations et cibles différents |
| MTTR agrégé / durée restante d’un incident | 1.03 doit gérer incidents ouverts, censure et définition de restauration |
| Cause / emplacement / impacts | 1.01, 2.02, 2.03 et 4.10 partagent des preuves, mais répondent à des questions distinctes |
| Similarité / applicabilité / succès d’action | 1.07, 1.08, 2.08 et 2.01 demandent des métriques et labels différents |
| Readiness / simulation / succès prédit | 3.12 vérifie préconditions ; 2.07 répète une action ; 2.06 estime une issue |
| Déviation / probabilité d’incident | 4.03 produit un signal ; sa valeur d’alerte doit être mesurée séparément |
| Portée de graphe / propagation de retard | 4.10 et le prototype 4.02 donnent une portée ; liens typés et états sont nécessaires pour calculer blocage/retard |
| Validation de sortie / exactitude / vérité causale | Schéma et références valides n’établissent ni bonne catégorie ni justification vraie |

## Données communes et contrats à créer

Un stockage commun est utile, avec des vues spécifiques à chaque décision. Il ne faut pas une seule table de features et une seule cible artificielle pour les 31 idées.

| Table / source proposée | Grain et éléments minimaux | Idées consommatrices |
|---|---|---|
| Événements CI et checkpoints | provider, repo, workflow/version, run/attempt/job/stage, commit, état, event_time, available_at, artefact, raison d’annulation | 1.01, 1.02, 1.04, 3.01, 4.01, 4.03, 4.04, 4.05 |
| Changements et couverture | PR/release, commit, fichier/module, diff, lignes exécutables, rapport de tests/couverture du même artefact | 1.09, 2.03, 3.02, 3.06 |
| Incidents et preuves | incident, épisode/groupe, début, symptômes corrélés, service, restauration vérifiée, clôture, censure, label annoté et date disponible | 1.01, 1.03, 1.07, 1.08, 2.02, 2.03 |
| Candidats, décisions, actions et issues | recommendation/action ID, liste présentée, rang, contexte, version, préconditions, politique, approbation, exécution, santé, dommages, outcome_available_at | 1.08, 2.01, 2.04, 2.06, 2.07, 2.08, 2.09, 2.11, 2.14 |
| Déploiements, configuration et sécurité | release, image digest, exposition, environnement, attendu/observé, SBOM, findings, base scanner, exceptions et expirations | 3.01, 3.03, 3.04, 3.05, 3.12 |
| Graphes et contrats de livraison | nœuds et liens typés/versionnés, source/available_at, équipes, ressources, calendriers, deadline/SLA versionné | 2.03, 4.01, 4.02, 4.05, 4.09, 4.10 |

Ces schémas sont proposés ; tous leurs champs ne sont pas disponibles dans le code actuel. Ajouter provenance, empreinte et niveau de complétude ; protéger les secrets et les droits d’accès dans logs et documents. Un `available_at` déclaré doit être audité contre le vrai collecteur : une colonne de date ne prouve pas l’absence de fuite.

## Protocole de validation sans fuite temporelle

1. Fixer pour chaque fiche le grain, l’instant de décision, la population éligible, l’horizon H, les états terminaux, le traitement des annulations et le coût des erreurs. Documenter qui valide les labels et comment les désaccords sont arbitrés.
2. Conserver deux temps : occurrence de l’événement et disponibilité effective dans la plateforme. Une feature doit être connue à la décision ; les agrégats historiques excluent le cas courant et les observations futures.
3. Choisir trois périodes dans l’ordre : entraînement avant T1, validation [T1,T2), test [T2,T3). À chaque origine, ne construire le modèle qu’avec les labels déjà disponibles. Fixer les paramètres, seuils, prompts et règles avant le test. Un éventuel refit train+validation avant T2 doit respecter cette disponibilité.
4. Utiliser un embargo adapté aux horizons et à la latence des labels. Évaluer les cohortes avec suivi suffisamment mûr ; ne pas retenir d’abord les seuls positifs précoces. Les cas encore ouverts doivent être censurés, différés ou traités selon un contrat explicite, jamais convertis arbitrairement en succès.
5. Purger les groupes liés entre blocs : retries/checkpoints d’un run, variantes d’un même incident, modules de la même release, copies de documents et transformations des mêmes preuves. Pour tester le transfert vers un dépôt ou une famille nouvelle, réserver aussi ces groupes, puis annoncer ce régime séparément.
6. Fit des normalisations, vocabulaire, embeddings ajustés, sélections de features et calibrations uniquement sur les données autorisées du bloc. Pour la recherche, reconstruire l’index des documents/résolutions connus à chaque décision. Pour graphes/scanners, utiliser leurs versions disponibles à l’époque.
7. Répéter des backtests à origine glissante avant un dernier lot gelé. Les scores 70/15/15 actuels sont un défaut de découpage logiciel, pas une preuve de volume ou de représentativité. `TimeSeriesSplit` est une brique temporelle ; les groupes d’incidents, maturités et purges métier doivent être ajoutés. [Documentation scikit-learn](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html).
8. Rapporter couverture, exclusions, dénominateurs, performances par cause/dépôt/période et incertitude par groupes d’incidents. Ne pas bootstrapper des lignes dérivées comme si elles étaient indépendantes. Aucun seuil universel de taille d’échantillon n’est justifié ici.
9. Pour scores probabilistes : calibrer sur une période séparée, examiner courbe de fiabilité et score propre ; Brier/log-loss mélangent plusieurs dimensions de qualité et ne suffisent pas seuls à prouver la calibration. [Documentation calibration](https://scikit-learn.org/stable/modules/calibration.html).
10. Pour règles/graphes : aucun entraînement nécessaire ; utiliser fixtures oracle, cas adversariaux, versions réservées et tests d’intégration. Pour LLM : geler prompt/outils/options, évaluer qualité sémantique et coût, puis revue humaine aveugle. Pour actions : conserver les mécanismes de sélection et ne pas attribuer une efficacité causale sur les seuls cas choisis historiquement.

Avant un pilote, préenregistrer des critères quantifiés avec les propriétaires : budget d’alertes, précision minimale utile, délai d’anticipation, latence maximale, tolérance de blocage et critères de santé/absence de dommages. Les fiches indiquent quoi mesurer ; ces seuils ne sont pas fournis par les données actuelles. Pour les cas d’autorisation obligatoires, exiger la conformité de tous les cas du corpus de validation ; zéro erreur observée ne prouve pas un risque nul en général.

## Scénario de bout en bout réaliste

**Scénario proposé, non exécuté intégralement dans cet audit.** Un changement touche l’accès Redis de l’application de vote. La pipeline construit l’image, exécute les tests et prépare une release. Un drift détecté avant déploiement doit déclencher la politique prévue. Pour éprouver aussi la branche incident, le laboratoire peut injecter volontairement en staging un drift *après* le snapshot préflight ; cela ne constitue pas une autorisation de contourner un gate en production.

| Étape / événement | Idées activées | Décision ou sortie attendue |
|---|---|---|
| 1. Push, capture de la version et du diff | BO2 2.14 ; BO4 4.04 | IDs, artefact et temps enregistrés ; audit central encore à construire |
| 2. Avant lancement | BO1 1.02 ; BO3 3.02 | Risque pipeline et priorité modules si modèles/données valides, sinon `needs_data` |
| 3. Planifier et estimer la fin | BO4 4.09, 4.01, 4.05 | DAG, quantiles/risque SLA seulement si prévision disponible ; hypothèses visibles |
| 4. Exécuter tests et suivre les étapes | BO1 1.04 ; BO3 3.06 ; BO4 4.03, 4.04 | Suspicions flaky, lacunes de couverture et anomalies ; retries tracés |
| 5. Contrôles avant exposition | BO3 3.03, 3.04, 3.05, 3.12, 3.01 ; BO2 2.09 | Findings, drift, readiness et risque selon contrats ; blocage/revue si politique l’exige |
| 6. Approbation de release | BO2 2.04, 2.14 | Décision liée à cette version et à ces preuves ; revalidation si contexte change |
| 7. En staging, panne contrôlée après drift | BO1 1.01 ; BO4 4.03 | Première preuve d’échec disponible ; catégorie configuration ou abstention si preuves insuffisantes |
| 8. Localiser et estimer les conséquences | BO2 2.03 ; BO4 4.10, 4.02 | Paramètre/service suspect, avals potentiels et blocages justifiés ; ne pas confondre origine et symptômes |
| 9. Rechercher le changement et les analogies | BO1 1.09, 1.07 | Candidats commits et documents antérieurs ; reproduction si besoin, pas causalité depuis similarité |
| 10. Expliquer l’état et communiquer un délai | BO2 2.02 ; BO1 1.03 ; BO4 4.01, 4.05 | Faits/hypothèses et durée restante uniquement si contrat temporel opérationnel |
| 11. Constituer et classer des actions | BO1 1.08 ; BO2 2.08, 2.01, 2.06 | Vérifier/restaurer la configuration ou envisager rollback ; bénéfices/risques séparés, inconnues conservées |
| 12. Répéter et vérifier la préparation | BO2 2.07 ; BO3 3.12 | Résultat sandbox, compatibilité et fraîcheur des preuves ; aucune simulation fictive |
| 13. Autoriser puis exécuter | BO2 2.04, 2.09, 2.14 | Au MVP, humain habilité ; exécuteur borné applique action exacte autorisée et journalise refus/timeout |
| 14. Vérifier la restauration | BO2 2.14 ; BO4 4.10, 4.02 | Nouveau vote corrélé : Redis, worker, PostgreSQL, résultats ; santé et absence de dommages selon contrat |
| 15. Recueillir feedback et résultat mûr | BO2 2.11, 2.14 ; BO4 4.04 | Décision humaine, résultat et désaccord conservés ; pas de label succès depuis une simple acceptation |
| 16. Évaluer puis améliorer une version | BO1 1.01–1.03 ; BO2 2.01, 2.06, 2.08 ; BO3 3.01–3.02 ; BO4 4.01, 4.03, 4.05 | Mise à jour hors ligne seulement pour capacités disposant des labels ; nouveau lot gelé avant promotion |

Toutes les idées apparaissent dans ce parcours, mais elles ne doivent pas être activées artificiellement à chaque incident : pas de bisect sans plage reproductible, de rollback sans candidat, de prévision sans contrat ni de scan IaC sans IaC concernée.

## Architecture MVP proposée

```mermaid
flowchart TD
    A[Git et CI/CD, tests, logs, configuration, incidents] --> B[Ingestion horodatee et deduplication]
    B --> C[Evenements, artefacts et preuves versionnes]
    C --> D[Vues disponibles a la decision et features]
    D --> E[Regles, statistiques, graphes et modeles eligibles]
    C --> F[Recherche de documents autorises]
    E --> G[Diagnostic et constitution de candidats]
    F --> H[LLM ou gabarit avec references]
    G --> H
    H --> I[Validation de sortie et moteur de decision]
    I --> J[Politiques, readiness et approbation]
    J --> K[Executeur limite et idempotent]
    K --> L[Adaptateurs CI/CD et environnement cible]
    L --> M[Verification applicative et monitoring]
    M --> N[Issues, feedback et revue humaine]
    N --> C
    N --> O[Evaluation hors ligne, registre et promotion]
    O --> E
    I --> P[Journal des decisions et actions]
    K --> P
    M --> P
```

Le chemin « sources → ingestion → features → modèles → décision → LLM/RAG → automation » demandé est fonctionnellement couvert, mais la génération doit intervenir **avant la décision finale d’autorisation**. Un LLM peut expliquer une décision ou proposer un candidat ; la politique et l’exécuteur revalident ensuite. Les règles/scanners peuvent aussi produire une décision sans passage LLM.

Implémentation raisonnable : un collecteur CI en lecture seule ; stockage JSON/SQLite/PostgreSQL pour événements et métadonnées ; artefacts dans fichiers ou stockage objet ; API de capacités séparant réponse calculée, prédiction, abstention et données manquantes ; index lexical local ; Ollama optionnel ; moteur de règles ; exécuteur staging limité ; contrôles applicatifs corrélés. Ces choix sont des recommandations, pas des connecteurs déjà installés. Le protocole d’outils natifs utilisé est documenté par [Ollama](https://docs.ollama.com/capabilities/tool-calling).

Le laboratoire fournit déjà un contrôleur Docker, des adaptateurs de preuves, des fonctions déterministes et des diagnostics Ollama. Il ne fournit pas encore le collecteur CI de production, le journal durable multi-acteurs, les permissions centralisées, les scanners externes intégrés, la sandbox générique ni les modèles temporels. Le serveur de démonstration local n’est pas automatiquement un service de production authentifié.

## Services, features et modèles partageables

| Élément partagé | Idées | Limite à conserver |
|---|---|---|
| Collecteur et registre de preuves | Toutes ; 2.14 en particulier | Sources, droits, horodatages et finalités propres |
| Features commit/run et agrégats antérieurs | 1.02, 3.01, 3.02, 4.03 | Instants, grains et cibles distincts ; pas de table enrichie avec le futur |
| Corpus et moteur de recherche | 1.07, 1.08, 2.02 | Pertinence, applicabilité d’action et fidélité d’explication évaluées séparément |
| Dossier de diagnostic / outils en lecture seule | 1.01, 2.02, 2.03 | Catégorie, texte et objet localisé ne sont pas le même label |
| Journal actions/feedback | 2.01, 2.06, 2.08, 2.11, 2.14 | Rejet/acceptation et résultat réel séparés ; biais de sélection conservés |
| Moteur d’autorisation | 2.04, 2.09, 3.03, 3.05, 3.12 | Scores conseillent, politiques autorisent ; obligations fortes ne se moyennent pas |
| Moteur graphes | 2.03, 4.02, 4.09, 4.10 | Arêtes runtime, précédence et impact typées ; cycles et ressources traités selon usage |
| Modèle de fin de livraison | 4.01, 4.05 | Dériver le risque SLA de la même distribution quand les contrats correspondent |
| Famille de modèles d’issue d’action | 2.01, 2.06, éventuellement 2.08 | Paramétrage commun possible ; labels restauration/dommage, action et contexte restent distincts |

Aucun partage de poids entre modèles n’est justifié par la seule présence de colonnes communes. Commencer par partager ingestion, features et protocole ; mesurer ensuite si un modèle multi-tâche améliore les cibles sans fuite ni transfert négatif.

## Priorisation et catégories de réalisation

| Catégorie | Idées et conditions |
|---|---|
| Testables rapidement avec historique CI correctement daté | 1.01, 1.02, 1.04, 1.07, 3.06, 4.03, 4.04, 4.09 ; les colonnes, documents, labels ou graphes spécialisés doivent réellement exister. Les logs seuls ne suffisent pas à tout ce groupe |
| Nécessitent labels d’issue pour ML supervisé | 1.01, 1.02, 1.03, 1.09 (ranking appris), 2.01, 2.03 (ranking appris), 2.06, 2.08 (ranking appris), 2.11 (préférences/outcomes), 3.01, 3.02, 4.01, 4.05 |
| Nécessitent jugements humains pour mesurer la qualité | 1.04 (confirmation), 1.07, 1.08, 2.02, 2.03, 2.08, 4.03 et pertinence des cohortes 4.04 |
| Nécessitent intégration infra au-delà des fichiers | 2.07, 2.04, 2.09, 2.14, 3.03, 3.04, 3.05, 3.12, 4.02, 4.10 ; les autres exigent au minimum connecteurs et identités fiables |
| Démarrage pertinent sans ML | 1.01 signatures, 1.04, 1.07 lexical, 1.08 runbooks, 1.09 bisect, 2.01 grille, 2.02 dossier, 2.03 règles, 2.04, 2.07, 2.08 règles, 2.09, 2.11 collecte, 2.14, 3.03–3.06, 3.12, 4.02–4.04, 4.09, 4.10 |
| LLM nécessaire ? | Aucune idée n’impose intrinsèquement un LLM. Si la spécification exige une génération libre de correctif ou d’explication, 1.08 et 2.02 sont des candidats LLM/RAG. 1.07 reste une recherche ; un gabarit peut suffire à l’explication MVP |
| Premier MVP recommandé | 2.14 audit ; 2.09/2.04 contrôles de décision ; 1.01 diagnostic limité, 1.04, 1.07 ; 2.02 dossier ; 3.04 ; 4.04 ; 4.09/4.10 avec graphe validé. 3.06, 3.03, 3.05 et 3.12 dès que leurs collecteurs/preuves sont disponibles |
| Extension proche, portée à borner | 1.08 runbooks, 1.09 bisect, 2.03 localisation ciblée, 2.07 sandbox précise, 2.08 ranking à règles, 2.11 collecte, 4.02 liens typés, 4.03 alertes sur série comparable |
| Après constitution des datasets | 1.02, 1.03, 2.01 probabiliste, 2.06, 2.08 appris, 2.11 apprentissage, 3.01, 3.02, 4.01, 4.05 ; Graph ML et clustering à grande échelle seulement si question et données le justifient |

Un MVP académique cohérent peut démontrer : ingestion d’un run, panne contrôlée, diagnostic sourcé, diff exact, recherche d’antécédents, proposition de runbook, contrôle humain, restauration vérifiée et audit. Une seconde expérience Data Science, 1.02 ou 3.01, peut être ajoutée si un historique réel éligible est fourni. Cela constitue une meilleure preuve scientifique qu’un grand nombre de modèles évalués sur les règles d’un générateur synthétique.

## Conditions avant un vrai pilote CI/CD

Il manque précisément : source CI et périmètre d’équipes, dictionnaire des états/catégories, historique de succès et d’échecs, fenêtres d’observation, incidents avec restauration vérifiée, labels de défauts par module, corpus avec dates/ACL, rapports de couverture et scans réels, graphes typés/ownership, actions et issues, politiques d’autorisation, contrats SLA et mesures de temps humain.

Démarrer par collecte en lecture seule et mode shadow. Faire valider les labels, les métriques et budgets d’erreur par les utilisateurs concernés. Vérifier version/identité des artefacts, reprise après interruption, idempotence et visibilité des erreurs. Une éventuelle action automatique doit rester dans un périmètre explicitement autorisé et réversible, avec contrôles de santé du même contexte. Les données de démo ne doivent jamais activer ce chemin.

Pour démontrer un gain métier, comparer périodes ou équipes selon un plan tenant compte des différences de charge et de difficulté ; préférer un pilote contrôlé/échelonné si possible. Une baisse de MTTR après installation ne prouve pas à elle seule que l’outil en est la cause.

## Reproduction de l’inventaire logiciel

Dans Ubuntu, depuis la racine du projet :

```bash
export IDP_LAB_BATCH="ideas-audit-$(date -u +%Y%m%dT%H%M%SZ)"
.venv-wsl/bin/python -m lab.idea_inventory
.venv-wsl/bin/python -m lab.evidence_validate
```

Ces commandes exécutent les interfaces/fixtures et les tests logiciels, puis vérifient Compose. Elles ne rejouent pas la suite Docker, n’appellent pas les LLM et ne constituent pas une nouvelle validation métier. Les protocoles de chaque fiche précisent les expériences supplémentaires nécessaires.
