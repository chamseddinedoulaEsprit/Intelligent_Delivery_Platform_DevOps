# BO4 — Visibilité et prévisibilité des livraisons

[Cadre et protocole commun](README.md). Il faut distinguer la fin d’un job, la fin d’une pipeline, la disponibilité d’une release et sa date métier. Les durées et graphes n’ont de sens qu’avec une unité et une sémantique de dépendance explicites.

## 4.01 — Delivery Timeline Forecasting — sélectionnée

1. **Problème / utilisateur.** Donner au release manager une estimation exploitable de la date de fin et des facteurs de retard.
2. **Entrées / instant.** Au lancement puis aux checkpoints : périmètre de livraison connu, DAG, tâches terminées/en cours, files d’attente, ressources, calendriers et approbations attendues. Aucun événement futur.
3. **Cible / sortie.** Distribution de date de disponibilité selon une définition de « livré », quantiles et hypothèses de planning. Une durée totale finale ne doit pas être une feature de sa propre prédiction.
4. **Tâche.** Prévision de durée restante et simulation de planning ; survie si livraisons censurées. Time-series forecasting seulement si la cible est réellement une série agrégée régulière.
5. **Algorithmes.** Médianes par type d’étape, régression quantile/survie sur durée résiduelle, puis simulation Monte-Carlo du DAG et des ressources. Dépendances entre durées à préserver.
6. **Features.** Type de tâche, ancienneté/progression, taille artefact, charge et queue connues, reprises déjà observées, calendrier et approbations restantes.
7. **Collecte / apprentissage.** Événements de chaque étape et versions successives du plan, y compris runs interrompus et calendriers réels ; séparer attente, exécution et validation humaine.
8. **Exemple proposé.** Build achevé, deux tests parallèles en cours et release en attente → intervalle de date de fin ; indiquer qu’une approbation inconnue empêche une date fiable. Aucun intervalle numérique appris n’est disponible.
9. **Métriques.** Pinball loss, couverture/largeur des intervalles, erreur absolue par checkpoint, stabilité et score adapté aux cas censurés. Métier : qualité des engagements et retards non anticipés.
10. **Intégration.** Vue de livraison actualisée sur événements et hypothèses affichées ; responsable valide changements de périmètre/calendrier.
11. **Difficulté.** Élevée ; moyenne pour prédire seulement une pipeline homogène.
12. **Données.** Faible : durées de quelques étapes de labo présentes, sans historique de projets, ressources et livraisons métier.
13. **Risques.** Somme de tâches parallèles, approbations ignorées, périmètre futur, survivorship des seules livraisons terminées. Grouper tous les checkpoints de la livraison ; backtests à origine glissante.
14. **Dépendances / recouvrement.** 4.09 fournit le calcul structural ; 4.05 dérive le risque SLA de cette distribution ; 1.03 porte sur la restauration d’incidents.
15. **MVP / composant.** Oui en estimation descriptive bornée d’une pipeline ; modèle temporel indépendant plus tard, partagé avec 4.05.
16. **Test minimal / état.** `not_implemented`. Proposer DAG avec branches parallèles, queue, approbation et interruption ; comparer médiane historique et modèle temporel sur périodes ultérieures.
17. **Preuve de réussite.** Intervalles calibrés à plusieurs checkpoints, amélioration contre baseline et utilité pour les engagements ; un plus long chemin exact avec durées connues n’est pas une prévision validée.

## 4.02 — Cross-Pipeline Dependency Risk Propagation — sélectionnée

1. **Problème / utilisateur.** Informer le coordinateur de livraison des dépendances susceptibles de bloquer ou retarder ses pipelines.
2. **Entrées / instant.** À chaque changement d’état : graphe versionné inter-pipelines/services, type de lien, artefacts, règles de blocage, retries, états et durées restantes disponibles.
3. **Cible / sortie.** D’abord avals potentiels et chemins justificatifs ; ensuite états bloqués et scénarios de retard selon sémantique des liens. Risque probabiliste seulement avec modèle conjoint validé.
4. **Tâche.** Analyse de graphe et simulation ; Graph ML non nécessaire au MVP.
5. **Algorithmes.** Parcours de graphe pour portée, propagation de contraintes sur DAG, simulation de scénarios avec dépendances communes et ressources ; traiter les cycles explicitement.
6. **Features / critères.** Liens hard/soft, artifact/version, fan-out, redondance, cache valide, échéance, progression et conditions de retry.
7. **Collecte / apprentissage.** Workflows et dépendances d’artefacts, événements synchronisés, validation des arêtes par propriétaires. Collecter états impactés réellement observés pour une éventuelle estimation.
8. **Exemple proposé.** Build A bloquant B, B requis par C → B/C potentiellement affectés. Si B possède un artefact encore valide ou un lien optionnel, le blocage ne se déduit pas de la seule portée.
9. **Métriques.** Exactitude des chemins/états bloqués, précision/rappel des avals réellement affectés, erreur de retard et calibration si probabilités. Métier : coordination et escalades anticipées.
10. **Intégration.** Événement d’état → calcul d’impact → vue de livraison et notification dédupliquée, revue du coordinateur pour lien incertain.
11. **Difficulté.** Moyenne pour portée ; élevée pour retards/probabilités réalistes.
12. **Données.** Faible pour inter-pipelines réel ; graphe statique de fixture/laboratoire uniquement.
13. **Risques.** Arête obsolète, impact potentiel annoncé comme avéré, multiplication de probabilités marginales supposées indépendantes, cycles et caches ignorés. Split par incident réseau de dépendances et version de topologie.
14. **Dépendances / recouvrement.** Partage graphe avec 4.09 et 4.10 ; propagation de blocage/retard distincte de simple cartographie d’impact.
15. **MVP / composant.** Oui pour portée expliquée et état déterministe si liens typés ; composant graphes. Probabilités à reporter.
16. **Test minimal / état.** Prototype calcule seulement les avals potentiels ; pas de propagation de probabilité ni de retard. Proposer graphe avec branche bloquante, optionnelle, cache et cycle.
17. **Preuve de réussite.** Chemins et règles de blocage correctement appliqués, impacts réels confirmés dans une intégration contrôlée ; retards évalués séparément lorsque la simulation existe.

## 4.03 — Early-Warning Anomaly Detection — sélectionnée

1. **Problème / utilisateur.** Détecter une dégradation assez tôt pour que l’opérateur CI puisse intervenir.
2. **Entrées / instant.** Sur fenêtres successives : durée écoulée/progression, queue, débit, ressources et erreurs reçues ; baseline calculée uniquement sur fenêtres antérieures comparables.
3. **Cible / sortie.** Signal de déviation avec contexte, persistance et contribution des métriques. Une anomalie n’est ni une panne certaine ni une cause.
4. **Tâche.** Détection d’anomalies et contrôle statistique ; forecasting de référence possible pour séries saisonnières.
5. **Algorithmes.** Médiane/MAD déjà présente ; EWMA/CUSUM pour dérives, résidus saisonniers ; Isolation Forest multivarié à comparer si données suffisantes.
6. **Features.** Queue, taux d’erreur courant, temps écoulé rapporté au type de job, débit et saturation ; ne pas utiliser la durée finale pour prétendre alerter avant fin.
7. **Collecte / apprentissage.** Metrics et événements en lecture seule, maintenance/déploiements annotés, épisodes d’incidents revus. Labels non obligatoires pour calculer une déviation, nécessaires pour valider son utilité d’alerte.
8. **Exemple de fixture.** Baseline [9,10,11,9,10,11,10], observation 22 → anomalie selon le seuil fourni. Ce n’est pas une alerte validée sur une vraie série CI.
9. **Métriques.** Faux épisodes par jour, précision/rappel par épisode, délai avant impact, durée de bruit et latence ; ne pas gonfler les scores en comptant chaque point d’un épisode comme incident indépendant.
10. **Intégration.** Collecteur → agrégats par contexte → détection → persistance/déduplication → alerte avec preuve ; triage par opérateur.
11. **Difficulté.** Moyenne ; élevée avec saisonnalité, dérive et plusieurs populations.
12. **Données.** Faible : séquence de fixture et quelques durées, pas de série longue représentative.
13. **Risques.** MAD nul, nouveaux jobs, changements de charge normaux, contamination du baseline par incident, seuil calibré sur test. Fenêtres temporelles avec gap et épisodes groupés.
14. **Dépendances / recouvrement.** 4.04 fournit agrégats ; 1.02 prédit un échec défini ; 4.03 signale une déviation, même sans futur échec.
15. **MVP / composant.** Oui, détecteur statistique à règles ; modèle multivarié indépendant optionnel.
16. **Test minimal / état.** Prototype exécuté sur fixture ; proposer baseline constante, dérive lente, pic isolé et régime nouveau, puis replay d’événements horodatés avec labels d’épisodes.
17. **Preuve de réussite.** Alertes utiles avec avance mesurée et budget de bruit accepté par l’opérateur sur une période ultérieure ; le signal MAD seul ne prouve pas l’anticipation.

## 4.04 — Large-Scale CI/CD Behavior Analysis — sélectionnée

1. **Problème / utilisateur.** Permettre à l’équipe plateforme de comprendre les tendances, populations lentes et changements de fiabilité.
2. **Entrées / instant.** Pour une période de reporting : runs terminés, type de pipeline, dépôt, versions, états, étapes, durées et exposition ; les runs ouverts doivent être comptés séparément.
3. **Cible / sortie.** Tableaux et distributions par population comparable, tendances et cohortes ; clusters uniquement s’ils apportent une question métier claire.
4. **Tâche.** Analyse descriptive/BI ; clustering exploratoire facultatif. Aucun besoin intrinsèque de prédiction ou LLM.
5. **Algorithmes.** SQL/group-by, médianes et quantiles, cohortes ; K-means ou clustering par densité après normalisation et justification des distances, sans imposer arbitrairement quatre groupes.
6. **Features.** Fréquence de runs, quantiles par étape, proportion échec/annulation, taille et type, retries ; dénominateurs et unités explicités.
7. **Collecte / apprentissage.** Événements CI dédupliqués et dictionnaire commun des états ; identifier les données manquantes. Pour clustering, fit sur période passée et suivi de stabilité.
8. **Exemple de fixture.** Deux builds terminés dans une période, un échec → compte 2, échecs 1 et médiane calculée ; ni grand volume réel ni cluster démontré.
9. **Métriques.** Réconciliation avec source, complétude, latence, débit/capacité et précision des agrégats. Clustering : stabilité et utilité des cohortes, silhouette seulement auxiliaire. Métier : décisions concrètes d’optimisation.
10. **Intégration.** Entrepôt analytique et dashboard filtrable ; responsable plateforme valide comparabilité des équipes/périodes.
11. **Difficulté.** Faible pour agrégats locaux ; élevée pour ingestion, coûts et requêtes à grande échelle.
12. **Données.** Moyenne pour runs du laboratoire ; faible pour capacité « large-scale » et diversité équipes/dépôts.
13. **Risques.** Mélange workloads, biais de runs terminés, annulations comptées comme échecs, agrégats masquant disparités. Rejouer périodes avec même population et réserver période ultérieure pour clusters.
14. **Dépendances / recouvrement.** Fournit données à 1.02, 3.01, 4.01 et 4.03 ; ne remplace pas leurs cibles. 2.14 trace une décision individuelle.
15. **MVP / composant.** Oui, fonctionnalité de plateforme analytique. Le nom historique du catalogue « clustering » est plus étroit que l’objectif demandé et ne décrit pas le prototype actuel.
16. **Test minimal / état.** Agrégats et filtrage de période testés ; pas de test de montée en charge. Proposer annulations, runs ouverts, duplications et retard d’ingestion, puis benchmark de volume séparé.
17. **Preuve de réussite.** Chiffres réconciliés, populations explicites et consultation utile ; un test de charge avec objectifs définis est nécessaire avant de revendiquer la grande échelle.

## 4.05 — SLA Breach Prediction — secours

1. **Problème / utilisateur.** Alerter le responsable avant le dépassement d’un engagement précisément défini.
2. **Entrées / instant.** Au checkpoint : date limite, calendrier et pauses contractuelles, progression et distribution de fin estimée par 4.01.
3. **Cible / sortie.** `P(fin > deadline | informations à t)` et marge temporelle ; SLA pipeline, livraison et rétablissement doivent avoir des contrats séparés.
4. **Tâche.** Classification dérivée d’une prévision temporelle/survie ; modèle binaire autonome possible si seul cet objectif est disponible.
5. **Algorithmes.** Dériver le dépassement de la distribution conditionnelle de fin ; baseline « temps écoulé + médiane restante ». Conserver cohérence des calendriers.
6. **Features.** Temps restant avant échéance, avancement, étapes restantes, attente d’approbation, charge actuelle et type de contrat.
7. **Collecte / apprentissage.** Versions du SLA applicables au checkpoint, événements de fin, suspensions et cas ouverts. Un run non terminé avant observation n’est pas automatiquement dans le SLA.
8. **Exemple proposé.** Livraison encore en cours, échéance proche → risque issu de la distribution restante ; sans modèle/contrat, afficher `unknown`, pas une probabilité.
9. **Métriques.** PR-AUC, Brier/calibration à checkpoints, rappel avec avance minimale et alertes par livraison. Métier : engagements manqués sans avertissement et escalades inutiles.
10. **Intégration.** Notification dédupliquée et carte de livraison ; responsable décide d’escalader ou renégocier selon procédures.
11. **Difficulté.** Moyenne si 4.01 et les contrats existent ; élevée sinon.
12. **Données.** Faible : aucun historique de SLA versionnés et de dépassements vérifiés fourni.
13. **Risques.** Deadline renégociée après incident utilisée rétroactivement, statut final comme feature, checkpoints du même run dispersés, censure ignorée. Split par livraison et version de contrat, chronologique.
14. **Dépendances / recouvrement.** Partage idéalement le modèle temporel de 4.01 ; sortie et métriques métier propres. Peut utiliser 4.02 pour les blocages.
15. **MVP / composant.** Oui pour compteur/règles d’échéance ; probabilité à reporter. Partie d’un modèle temporel partagé plutôt que doublon obligatoire.
16. **Test minimal / état.** `not_implemented`. Proposer échéance fixe, pause contractuelle, renégociation et livraison encore ouverte ; vérifier le calcul à partir du contrat connu à chaque instant.
17. **Preuve de réussite.** Alertes calibrées, suffisamment précoces pour agir, et cohérentes avec la date de fin prévue sur périodes réservées.

## 4.09 — Critical Path Detection — secours

1. **Problème / utilisateur.** Identifier les tâches qui déterminent la durée minimale d’une livraison sous des hypothèses explicites.
2. **Entrées / instant.** DAG complet, sémantique de précédence et durées connues ou estimées. Distinguer analyse après exécution et projection avant fin.
3. **Cible / sortie.** Plus long chemin global, durée et idéalement marges des tâches ; plusieurs chemins critiques peuvent exister.
4. **Tâche.** Analyse de graphe déterministe ; pas de Graph ML nécessaire.
5. **Algorithmes.** Tri topologique/dynamique de plus long chemin, dates au plus tôt/au plus tard ; extension de scheduling si ressources/calendriers contraignent l’exécution.
6. **Features / critères.** Durée, dépendance bloquante, début/fin observés et ressource ; ne pas sommer des branches parallèles.
7. **Collecte / apprentissage.** Parser les workflows et étapes dynamiques, confirmer arêtes et durées ; pas d’entraînement pour calculer le chemin à durées connues.
8. **Exemple de test.** Deux composantes A→B de 2+3 et C→D de 30+40 → chemin critique global C→D, durée 70 unités ; fixture logicielle, pas résultat de production.
9. **Métriques.** Exactitude chemin/durée/marges sur graphes oracle, détection des cycles et complétude du DAG. Métier : réduction réellement obtenue après optimisation d’une étape contraignante.
10. **Intégration.** Vue de pipeline et scénarios « si durée réduite » ; responsable valide contraintes et éventuels changements d’ordonnancement.
11. **Difficulté.** Faible pour DAG statique ; élevée avec ressources partagées et étapes dynamiques.
12. **Données.** Moyenne : graphes statiques disponibles ; précédence et ressources réelles multi-pipelines à collecter.
13. **Risques.** Graphe partiel, cycle, confusion appel runtime/précédence, somme de tâches parallèles, durées futures dans prévision. Réserver graphes structurellement différents pour tests ; aucune séparation d’entraînement nécessaire au calcul exact.
14. **Dépendances / recouvrement.** Composant de 4.01, partage moteur graphes avec 4.02/4.10 mais algorithmes et sorties distincts.
15. **MVP / composant.** Oui, composant à règles/graphes prioritaire pour visibilité.
16. **Test minimal / état.** Plus long chemin global et cycles testés, y compris composantes déconnectées. Prototype sans marges, contention ni calendriers. Tester égalité de chemins, branches parallèles et durée inconnue.
17. **Preuve de réussite.** Résultat exact sous hypothèses annoncées, et concordance avec la pipeline instrumentée ; une étape hors chemin peut devenir critique après optimisation, donc recalcul nécessaire.

## 4.10 — Incident Impact Mapping — secours

1. **Problème / utilisateur.** Informer les propriétaires des services et livraisons potentiellement touchés par un incident.
2. **Entrées / instant.** Incident courant, composant source, graphe de dépendances versionné, liens d’ownership, release et état/santé des avals disponibles.
3. **Cible / sortie.** Ressources et équipes potentiellement affectées avec chemins, puis état observé confirmé/indemne/inconnu. Portée ne signifie pas causalité ni indisponibilité réelle.
4. **Tâche.** Parcours de graphe et jointures ; Graph ML facultatif uniquement pour inférer des liens manquants avec validation séparée.
5. **Algorithmes.** BFS/DFS, déduplication des cycles, filtrage selon type de dépendance et état des redondances, jointure ownership.
6. **Features / critères.** Service source, type de lien, version d’artefact, redondance, propriétaire, environnement et symptômes corrélés.
7. **Collecte / apprentissage.** Catalogue de services, manifests, traces et inventaire des releases ; propriétaires valident les arêtes. Historique des impacts réels pour évaluation, pas besoin d’entraînement initial.
8. **Exemple proposé.** Redis indisponible → vote/worker à examiner ; résultat peut encore exposer des votes déjà stockés. Distinguer absence de nouveaux votes et panne totale du service de résultats.
9. **Métriques.** Précision/rappel des services réellement impactés, complétude ownership, liens obsolètes, délai de cartographie. Métier : temps de coordination et notifications inutiles.
10. **Intégration.** Vue d’incident et notifications contrôlées aux propriétaires ; ingénieur confirme l’impact observé.
11. **Difficulté.** Faible pour portée statique ; moyenne pour maintenir graphes et preuves opérationnelles.
12. **Données.** Moyenne pour topologie locale, faible pour mapping équipes/releases réel et impacts annotés.
13. **Risques.** Avalanche d’alertes, mauvaise orientation des arêtes, source réincluse par cycle, topologie future. Utiliser le graphe connu à la décision, grouper l’ensemble des avals d’un incident dans le même test.
14. **Dépendances / recouvrement.** Partage graphe avec 4.02 mais ne calcule pas les retards ; 2.03 cherche l’origine, 4.10 décrit le périmètre affecté.
15. **MVP / composant.** Oui, service de graphes et d’inventaire, aucun modèle indépendant requis.
16. **Test minimal / état.** Prototype de portée testé, source exclue même avec cycle ; ownership et confirmation runtime non implémentés. Proposer arrêt isolé d’une dépendance, checks distincts des avals et contrôle des chemins.
17. **Preuve de réussite.** Carte exacte pour la topologie, statut potentiel séparé du statut confirmé, propriétaires correctement reliés et meilleure coordination observée.
