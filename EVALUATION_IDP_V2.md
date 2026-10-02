# Réévaluation critique — Intelligent Delivery Platform v2

> Rapport historique sur la v2. Les corrections ultérieures de la v2.1 sont examinées dans [la troisième évaluation](EVALUATION_IDP_V3.md). Plusieurs défauts décrits ci-dessous sont désormais corrigés.

État du dépôt examiné le 2 octobre 2026. Cette réévaluation remplace les conclusions techniques de `EVALUATION_IDP.md`, qui décrivait la première implémentation. Elle porte sur les 27 idées du texte joint et sur le code actuel, notamment `model_lab.py`, `capabilities.py`, `CONTRACTS.md`, `README.md`, les exemples, templates et tests.

**Verdict général :** la v2 corrige plusieurs erreurs de conception importantes. Les capacités sont mieux séparées, certaines limites sont explicitement affichées et les méthodes correspondent davantage aux objectifs. Le projet reste cependant un ensemble de prototypes locaux, sans preuve de performance, de causalité, de sûreté opérationnelle ou de bénéfice sur des pipelines réels. La prochaine étape justifiée est un replay hors ligne sur des données auditées, puis une observation en lecture seule ; les gates bloquants ou remédiations automatiques ne sont pas justifiés par les éléments disponibles.

**Notation :** F = fait constaté dans les fichiers ou vérifié par exécution ; H = hypothèse à confirmer ; R = recommandation. Les utilisateurs, cibles détaillées, horizons, choix de prototype et métriques proposés ci-dessous sont des recommandations. Un label défini n’est pas un label réellement collecté. Les statuts de verdict portent sur l’approche, pas sur une autorisation de production.

## 1. État actuel et preuves

| Point | Fait dans la v2 | Évaluation |
|---|---|---|
| Catalogue | 27 idées, 15 sélectionnées, 12 de secours | Catalogue de capacités ; pas 27 modèles opérationnels. |
| Entraîneurs | 5 contrats spécifiques : 1.01, 1.02, 3.01, 3.02, 2.06 | Unité, features et cible séparées ; correction acquise. |
| Prototypes sur sources | 15 identifiants acceptent documents, tests, états, rapports ou graphes | Plusieurs produisent une étape partielle du besoin, pas sa résolution complète. |
| Objectifs spécialisés | 7 annoncent `not_implemented` : 1.03, 1.09, 2.01, 2.03, 2.07, 4.01, 4.05 | Limite honnête ; ne pas les compter comme fonctions réalisées. |
| Entraînement | Ordre chronologique, trois blocs, vérification de disponibilité des features et maturité des labels train/validation, purge de groupes | Progrès réel ; provenance temporelle et test final restent à compléter. |
| Registre | Répertoires demo/real séparés, versions conservées, entraînement CLI explicite | Le risque de remplacement automatique du réel par la démo a été corrigé dans le chemin examiné. |
| Serveur | Pas d’entraînement automatique ; `/api/train` absent | Correction confirmée par test. |
| Graphes | Plus long chemin sur toutes les composantes, rejet des cycles pour ce calcul ; source exclue de ses propres avals | Les deux erreurs de graphe précédemment signalées sont corrigées. |
| Scores | Scores de classes non calibrés explicitement déclarés ; similarité et déviation distinguées | Présentation plus juste, pas de validation probabiliste acquise. |
| Données | Exemples fictifs et templates d’entraînement avec en-têtes ; ancien CSV synthétique | Aucun jeu de labels opérationnels vérifiés n’a été fourni dans les fichiers examinés. |
| Documentation | `CONTRACTS.md` décrit la v2 ; `data/SCHEMA.md` décrit toujours la table numérique historique | Contradiction documentaire à résoudre : marquer le schéma ancien « démo uniquement ». |

**Vérifications exécutées :** `python -m unittest test_regressions -v` : 7 tests passent. Le test d’entraînement utilise une fixture et un registre temporaire ; aucun modèle opérationnel n’a été entraîné ni pipeline réel appelé. Ces tests établissent des propriétés logicielles limitées, pas la qualité métier.

Des sondes supplémentaires ont reproduit cinq limites :

| Cas construit pour l’audit | Résultat observé | Conséquence |
|---|---|---|
| 3.12 : six checks avec `passed: "false"`, preuve déclarée et expiration future | `ready_for_human_review` | Le type booléen n’est pas contrôlé. Les valeurs différentes de `False` et `None` passent cette logique. Ce statut ne déclenche pas d’action, mais peut induire le reviewer en erreur. |
| 1.08 : document disponible avant diagnostic, résolution avec `resolution_available_at` postérieur | La résolution future est renvoyée | Ce champ n’est pas contrôlé. La fuite est possible si `available_at` date le dossier initial, au lieu de sa version complète avec résolution. |
| Modèle 1.01 appris sur fixture de 2026, demande d’inférence datée de 2025 | `predicted` | L’inférence vérifie l’âge des features, pas l’éligibilité historique du modèle. Un replay via `latest` peut consulter un modèle futur. |
| 4.04 : période de janvier 2026, run fourni avec fin en janvier 2027 | Le run est compté | Les bornes de période ne filtrent pas les observations. |
| 3.04 : deux états fournis, sans version de référence | `differences` | La version demandée par le contrat n’est pas réellement obligatoire. Le calcul peut être utile, sa provenance reste insuffisante. |

Ces sondes sont fictives et prouvent des comportements du code, pas des incidents survenus chez vous. L’absence de tests existants sur ces cas explique pourquoi la suite passe malgré ces limites.

## 2. Objectifs métier, utilisateurs et formulation

Les quatre BO sont clairement nommés dans le texte. Le dépôt ne précise pas suffisamment qui décide, sur quel périmètre, avec quelle baseline et à quel coût d’erreur. Les catégories « sélectionnée » et « secours » ne démontrent pas une priorité fondée sur les données.

| BO — fait documentaire | Utilisateur recommandé, à confirmer | Décision à préciser | Mesure métier adaptée |
|---|---|---|---|
| BO1 : réduire le blocage | Développeur et ingénieur de plateforme | Que vérifier, qui solliciter, quelle reproduction entreprendre ? | Durée de blocage jusqu’à reprise effective, temps actif de diagnostic, erreurs d’orientation. |
| BO2 : automatisation sûre et explicable | SRE/DevOps et propriétaire du service | Une action précise est-elle éligible ? Quelles preuves justifient son examen ? | Actions aggravantes, restauration vérifiée, temps de revue et erreurs factuelles. |
| BO3 : réduire les échecs évitables | Reviewer, responsable de livraison, référent sécurité | Corriger, examiner ou autoriser ce déploiement ? | Incidents post-déploiement adjudicés, faux blocages et délai ajouté. |
| BO4 : visibilité/prévisibilité | Responsable de livraison et plateforme | Quelle date annoncer, quelle dépendance traiter ? | Erreur d’ETA, fiabilité des intervalles, dépassements anticipés et charge d’alertes. |

**H :** ces personnes utilisent effectivement ces sorties et disposent des droits nécessaires. À confirmer par observation du processus actuel. La latence d’un job ne mesure pas à elle seule le temps de blocage humain ; le MTTR ne mesure pas à lui seul la qualité d’une explication ; un contrôle trouvé avant déploiement ne prouve pas qu’un incident a été évité.

## 3. Verdicts détaillés sur les 27 idées

### BO1

**1.01 — Classification des défaillances. Verdict : approche cohérente, validation des classes nécessaire.**

- **F :** TF-IDF et régression logistique sur `log_text`, avec cible `failure_category`. Le code utilise enfin du texte ; il ne démontre ni qualité des catégories ni abstention.
- **Instant/entrées R :** développeur au constat d’échec d’un job ; logs jusqu’à cet instant, étape et contexte disponibles. Interdire diagnostics et résolutions ajoutés ultérieurement au texte.
- **Cible R :** catégorie humaine arbitrée, avec « inconnu » ; distinguer symptôme de test et cause de code. Multi-label si les causes se recouvrent. **Manque :** logs réels annotés, taxonomie et accord inter-annotateurs.
- **Prototype R :** signatures simples comme baseline, puis le classificateur existant ; catégorie proposée, extraits explicatifs et abstention. Reviewer valide les cas ambigus.
- **Mesures R :** précision/rappel par classe, macro-F1, qualité selon taux d’abstention ; temps de triage et mauvaise orientation. Importances ou mots corrélés ne prouvent pas la cause.

**1.02 — Échec avant exécution. Verdict : supervisé plausible, utilité à démontrer.**

- **F :** features pré-run spécifiques ; durée finale et gravité future supprimées de ce contrat. Baseline logistique entraînable.
- **Instant/entrées R :** développeur avant lancement ; diff, workflow, dépendances, runner et taux historiques reconstruits à cette date.
- **Cible R :** statut terminal du run ; expliciter annulations, skips, timeouts et relances. **Manque :** population complète des runs et snapshots pré-run.
- **Prototype R :** taux historique puis logistique consultative ; score d’échec, preuves d’entrée et possibilité de ne pas conclure. Le développeur juge l’action utile ; ne pas supprimer des tests sur la seule base du score.
- **Mesures R :** PR-AUC, rappel à budget d’avertissements fixé, Brier/courbe de calibration ; investigations utiles et temps perdu. Un commit ne possède pas un résultat universel indépendant de son workflow/environnement.

**1.03 — MTTR. Verdict : reformuler en durée de résolution ; non implémenté.**

- **F :** le chemin réel annonce la fonction non implémentée ; pas de modèle de survie ni événements d’incident.
- **Instant/entrées R :** SRE à la détection, puis checkpoints ; contexte, âge et état connus à cet instant.
- **Cible R :** délai individuel jusqu’à restauration vérifiée, distinct de clôture ; cas ouverts censurés. Le MTTR est une moyenne agrégée. **Manque :** détection, restauration, incidents ouverts et groupes d’incidents liés.
- **Prototype R :** courbes de survie par type, puis survie contextualisée ; probabilité de restauration par horizon, quantiles estimables et incertitude. SRE valide les horloges et critères.
- **Mesures R :** calibration par horizon, Brier temporel adapté à la censure, concordance ; fiabilité des délais annoncés. Une MAE sur résolus uniquement sélectionnerait les incidents dont on connaît déjà la fin.

**1.04 — Tests instables. Verdict : bon détecteur de suspects, confirmation séparée.**

- **F :** cherche pass/fail dans un groupe test/commit/environnement ; ne confond plus nombre de retries et instabilité.
- **Instant/entrées R :** QA après répétitions comparables ; artefact, image, dépendances, seed, ordre, runner et tentatives datées.
- **Cible R :** instabilité confirmée par revue/reproduction sans changement pertinent, distincte d’une panne d’infrastructure. **Manque :** ces conditions détaillées et protocole de relance.
- **Prototype R :** rapports de tests → suspects et historique, avec budget de relance ; propriétaire du test confirme, décide d’une quarantaine et conserve son motif.
- **Mesures R :** précision/rappel des suspects confirmés, coût de répétition ; faux échecs évités et durée CI ajoutée. Les tests relancés constituent une population sélectionnée.

**1.07 — Incidents similaires. Verdict : recherche d’information pertinente.**

- **F :** recherche TF-IDF/cosinus sur documents filtrés par `available_at`, avec exclusion de l’ID incident courant. Pas de recherche sémantique ni preuve causale.
- **Instant/entrées R :** ingénieur au diagnostic ; requête actuelle et versions historiques accessibles à cet instant.
- **Cible R :** pertinence jugée de documents, pas classe de panne. **Manque :** corpus réel versionné, permissions, jugements et détection des copies de l’incident courant.
- **Prototype R :** index lexical local, top-k avec dates, source, version et passages ; validation humaine de compatibilité. Dater la version complète du document, pas seulement sa création.
- **Mesures R :** Recall@k, nDCG@k, résultats obsolètes ; délai jusqu’à une piste utile. Similarité lexicale et résolution identique ne sont pas équivalentes.

**1.09 — Commit fautif. Verdict : candidats et reproduction ; non implémenté.**

- **F :** aucune attribution réelle dans la v2.
- **Instant/entrées R :** développeur après régression, commits entre dernier état sain et premier état défaillant, diff et environnement reproductible.
- **Cible R :** changement confirmé par bisect/revert/reproduction contrôlée, avec cas « aucun commit ». **Manque :** historique Git et expériences ; proximité temporelle insuffisante.
- **Prototype R :** filtrer candidats par portée, proposer un `git bisect` isolé et documenter observations ; ingénieur autorise les essais et confirme la conclusion.
- **Mesures R :** Recall@k/rang du commit confirmé, nombre d’essais ; délai de diagnostic. Plusieurs changements ou une dépendance externe peuvent empêcher une attribution unique.

**1.08 — Correctif. Verdict : recherche de procédures, capacité encore partielle.**

- **F :** renvoie les résolutions des documents proches ; pas de vérification des préconditions, ni génération/application d’un patch. Une résolution postérieure peut être exposée si seule la création du dossier est datée.
- **Instant/entrées R :** ingénieur au diagnostic, versions actuelles et runbooks/incidents disponibles avec historique des révisions.
- **Cible R :** recommandation applicable et étayée, résultat observé si tentée ; plusieurs actions peuvent être valables. **Manque :** procédures validées, dates des résolutions et résultats d’actions.
- **Prototype R :** procédure sourcée avec préconditions, risques et vérification ; décision humaine avant exécution. Index textuel et gabarit suffisent.
- **Mesures R :** applicabilité, couverture des preuves, propositions dangereuses ; temps de recherche et restaurations revues. Une résolution historique n’est pas automatiquement un correctif actuel.

### BO2

**2.01 — Risque d’action. Verdict : différer la prédiction ; non implémenté.**

- **F :** fonction spécialisée explicitement absente.
- **Instant/entrées R :** opérateur avant une action identifiée, ses paramètres/cibles, état courant, portée et préconditions.
- **Cibles R :** restauration dans un horizon et effets nuisibles dans un autre ; deux résultats distincts. **Manque :** actions tentées, résultats, alternatives non tentées et critères de santé.
- **Prototype R :** contrôles d’éligibilité, dossier de preuves, puis statistiques par famille d’action ; probabilités uniquement avec support représentatif/calibration. Propriétaire approuve chaque action.
- **Mesures R :** Brier, log-loss, fiabilité et détection des dommages ; restaurations et actions aggravantes. Les actions choisies historiquement ne permettent pas d’observer les résultats contrefactuels des actions écartées.

**2.02 — Cause racine. Verdict : renommer provisoirement « dossier de diagnostic ».**

- **F :** assemble des observations datées, affiche `confirmed_cause: None`. Il ne produit pas une explication causale complète.
- **Instant/entrées R :** SRE pendant diagnostic ; logs, métriques, traces, changements et hypothèses disponibles jusqu’à cet instant.
- **Cible R :** assertions soutenues par preuves ; conclusion causale confirmée séparément par investigation. **Manque :** télémétrie, liens vers preuves réelles et postmortems arbitrés.
- **Prototype R :** chronologie, observations, hypothèses concurrentes et prochaines vérifications ; gabarit déterministe, génération optionnelle. SRE valide chaque assertion. Vérifier aussi cohérence `observed_at ≤ available_at ≤ decision_at`.
- **Mesures R :** affirmations vérifiables/incorrectes, qualité de l’incertitude ; temps de constitution du dossier. Les déclarations d’entrée ne deviennent pas des faits certifiés parce qu’elles possèdent un ID.

**2.03 — Localisation. Verdict : classement de composants à construire ; non implémenté.**

- **Instant/entrées R :** SRE après alerte ; télémétrie arrêtée au diagnostic, traces synchronisées, topologie et changements connus.
- **Cible R :** initiateur confirmé, éventuellement plusieurs/inconnu ; distinct des composants affectés. **Manque :** télémétrie par composant, graphe versionné et labels fiables.
- **Prototype R :** classer quelques composants selon chronologie, liens et anomalies, avec preuves et contradictions ; outils de logs/métriques/traces et graphe. SRE confirme par investigation.
- **Mesures R :** rang/Recall@k, faux suspects ; délai de localisation et équipes sollicitées à tort. Un composant bruyant peut être une victime aval.

**2.07 — Simulation. Verdict : approche par outils/environnement ; non implémenté.**

- **Instant/entrées R :** opérateur avant action précise ; plan, artefact et état isolé représentatif.
- **Résultat R :** changements prévus et effets réellement testés, sans cible ML nécessaire. **Manque :** environnement de test, scénarios, données compatibles et mesure de fidélité.
- **Prototype R :** validation statique/plan pour une seule famille d’action, essais isolés si nécessaires ; liste des effets couverts et non couverts. L’opérateur approuve le périmètre et toute action réelle séparément.
- **Mesures R :** divergence essai/réalité, couverture des effets et problèmes découverts ; coût d’essai et effets inattendus. Un plan n’est pas une simulation complète du service ni une garantie de sûreté.

**2.06 — Rollback. Verdict : baseline justifiable seulement après audit des actions.**

- **F :** entraîneur propre au rollback, cible `service_restored` ; version cible, migrations et dommages ne figurent pas explicitement dans le template.
- **Instant/entrées R :** SRE avant retour vers une version précise, état courant et preuves de tests antérieurs.
- **Cible R :** restauration selon critères de santé sur une fenêtre définie ; dommages séparés. **Manque :** réussites/échecs, identité des actions/versions et compatibilité des données.
- **Prototype R :** d’abord 3.12 ; score consultatif si les données le justifient. SRE valide la précondition puis la décision, quel que soit le score.
- **Mesures R :** calibration et précision des avis favorables, dommages ; temps de restauration et tentatives aggravantes. Le test logistique ne prouve pas la causalité du rollback dans un incident avec plusieurs interventions.

**2.11 — Validation humaine. Verdict : journal utile, apprentissage non réalisé.**

- **F :** compte les décisions d’un feedback fourni ; ne journalise pas automatiquement toute exposition et n’apprend aucune politique.
- **Instant/entrées R :** suggestion présentée, décision humaine, puis résultat différé ; motif, version et contexte nécessaires.
- **Cible R :** pertinence/applicabilité et résultat, séparés de l’acceptation. **Manque :** suggestions ignorées/non relues, motifs complets et résultats.
- **Prototype R :** stockage des événements liés puis audit ; apprentissage de classement seulement après qualité du feedback établie. Reviewer précise le motif, propriétaire valide le résultat.
- **Mesures R :** couverture des feedbacks, taux de revue, utilité experte ; charge de validation. Apprendre à maximiser l’acceptation pourrait privilégier des propositions agréables mais inefficaces.

### BO3

**3.01 — Risque pré-déploiement. Verdict : distinction avec 1.02 améliorée, gate ML prématuré.**

- **F :** cible `post_deploy_incident`, features incluant tests/couverture déjà disponibles ; horizon et imputabilité non imposés dans le CSV.
- **Instant/entrées R :** responsable de livraison après tests, avant déploiement ; changements, résultats connus et état de l’environnement.
- **Cible R :** incident imputé au déploiement dans H, et échec technique/rollback suivis séparément. **Manque :** H, lien déploiement-incident et population sans incident entièrement observée.
- **Prototype R :** checklist déterministe, puis logistique consultative ; score et état des preuves. Responsable tranche, pas de blocage par modèle au premier pilote.
- **Mesures R :** PR-AUC/calibration, rappel à effort d’examen fixé ; faux blocages, délai ajouté et incidents adjudicés. Un faible score ne garantit pas l’absence de risque non représenté.

**3.02 — Défaut par module. Verdict : contrat plausible, attribution non démontrée.**

- **F :** features de churn/complexité/couverture et cible de défaut confirmé ; l’unité est déclarée, mais module/version/exposition ne sont pas des colonnes métier explicites du template.
- **Instant/entrées R :** reviewer avant déploiement, pour chaque module touché ; historiques connus et diff courant.
- **Cible R :** défaut attribué au module dans un horizon d’observation complet. **Manque :** référentiel module, tickets confirmés, attribution et exposition.
- **Prototype R :** carte modules→changements→tests et priorisation de revue ; modèle si gain au-delà d’une baseline de churn. Reviewer confirme les attributions.
- **Mesures R :** rappel à effort de revue fixé, précision par taille et calibration ; défauts trouvés/effort. Complexité, fréquence de changement et visibilité des bugs peuvent être corrélées sans causalité directe.

**3.03 — Dépendance vulnérable. Verdict : contrôle déterministe, matcher incomplet.**

- **F :** égalité paquet/écosystème/version dans une liste ; pas de résolution de plages affectées, de scan SBOM ni politique de blocage complète. `database_as_of` est restitué, pas audité.
- **Instant/entrées R :** référent sécurité après résolution des dépendances, avant publication ; lockfile/SBOM de l’artefact et advisories datés.
- **Résultat R :** correspondance vérifiable, preuve et décision de politique distincte. **Manque :** scanner réel, ranges, transitives, fraîcheur/sevérité et exceptions.
- **Prototype R :** intégrer un scanner compatible avec les formats réels, puis consommer ses résultats ; sécurité valide exceptions datées. Absence de source doit rester inconnue.
- **Mesures R :** couverture de correspondance, faux positifs/négatifs sur références, fraîcheur ; exposition connue et faux blocages. « Aucun match connu » ne signifie pas « dépendance sûre ».

**3.04 — Dérive. Verdict : comparaison pertinente, traçabilité insuffisante.**

- **F :** diff imbriqué, paths approuvés/ignorés ; référence non obligatoire et aucune preuve des autorisations.
- **Instant/entrées R :** plateforme après collecte, référence versionnée et snapshot courant daté.
- **Résultat R :** différences vérifiables, puis dérive non autorisée arbitré par owner. **Manque :** normalisation par domaine, références, dates et approbations authentifiées.
- **Prototype R :** rendre la référence/snapshot obligatoires, afficher valeur attendue/observée et preuve de changement autorisé ; propriétaire valide les écarts.
- **Mesures R :** précision/rappel de dérives injectées, fraîcheur et bruit ; durée d’écart non autorisé. Ignorer un chemin globalement peut masquer une modification dangereuse ultérieure.

**3.05 — IaC. Verdict : ingestion de findings, pas détection autonome.**

- **F :** restitue des findings fournis ; ne lit pas/scanne l’IaC. Version scanner et date ne sont pas entièrement imposées.
- **Instant/entrées R :** reviewer avant application ; fichiers/plan, variables, règles et findings reliés au commit.
- **Résultat R :** violation explicite d’une règle applicable. **Manque :** scanner connecté, preuve de complétude, règles et exceptions.
- **Prototype R :** exécuter un scanner IaC compatible, conserver sortie/version/digest de plan, puis affichage des preuves ; plateforme/sécurité arbitre exceptions.
- **Mesures R :** exactitude sur configurations fautives/saines, couverture des règles ; problèmes corrigés et délai de revue. Un rapport fourni par l’utilisateur ne certifie pas le scan du bon artefact.

**3.12 — Préparation au rollback. Verdict : bonne checklist, validation stricte requise.**

- **F :** six préconditions avec référence et expiration ; bug reproduit sur `passed: "false"`. Le code utilise l’heure actuelle, pas l’instant d’un replay.
- **Instant/entrées R :** avant déploiement, puis avant rollback ; artefact/procédure/schéma/dépendances/droits/santé, preuves accessibles à cet instant.
- **Résultat R :** prêt pour revue/non prêt/inconnu, sans probabilité. **Manque :** preuves vérifiées, identités de versions, date d’établissement et autorité d’approbation.
- **Prototype R :** accepter seulement `true/false/null`, contrôler émission/expiration et contexte de chaque preuve, utiliser un instant explicite en replay ; propriétaire et responsable données approuvent.
- **Mesures R :** faux « prêts », contrôles inconnus/expirés et couverture ; impossibilités découvertes avant urgence. Une preuve nommée n’est pas une preuve consultée.

**3.06 — Couverture. Verdict : analyse déterministe utile, limitée aux lignes.**

- **F :** soustraction lignes modifiées moins lignes couvertes ; artefact, run, lignes exécutables et branches ne sont pas vérifiés.
- **Instant/entrées R :** reviewer après tests du commit examiné, avant merge/déploiement.
- **Résultat R :** lacunes de couverture pertinentes revues, pas risque probabiliste de bug. **Manque :** mapping diff→source instrumentée, reports et exclusions exécutables.
- **Prototype R :** jointure sur même artefact/run, filtrer lignes exécutables et afficher branches si outil disponible ; QA valide pertinence et exclusions.
- **Mesures R :** exactitude des lacunes, fausses alertes et couverture des changements ; effort de revue utile. Une ligne exécutée ne garantit pas une assertion correcte.

### BO4

**4.01 — Délais. Verdict : prévision probabiliste pertinente ; non implémenté.**

- **Instant/entrées R :** responsable au démarrage puis checkpoints ; tâches terminées, temps écoulé, durées historiques, queues et graphe courant.
- **Cible R :** temps restant jusqu’à fin définie, avec annulations et cas ouverts traités. **Manque :** événements de livraison/tâches, calendrier et ressources.
- **Prototype R :** quantiles par type, DAG et simulation des durées/queues ; ETA et intervalle, hypothèses visibles. Responsable valide périmètre, pauses et étapes humaines.
- **Mesures R :** MAE, perte quantile, couverture/largeur d’intervalles par checkpoint ; fiabilité des engagements. Ne jamais utiliser la durée finale d’une tâche ouverte comme feature.

**4.02 — Propagation. Verdict : renommer le prototype « portée aval potentielle ».**

- **F :** même parcours que 4.10, aucune estimation de retard/risque. Le code l’annonce dans ses limites.
- **Instant/entrées R :** plateforme après événement amont ; liens bloquants/optionnels, états aval, caches et artefacts.
- **Cible R :** aval bloqué ou délai supplémentaire en minutes, pas score sans unité. **Manque :** sémantique des arcs, états et retards observés.
- **Prototype R :** commencer par propagation déterministe d’un scénario explicite, puis estimer effets si observations suffisantes ; owner valide dépendances actives.
- **Mesures R :** précision/rappel des blocages, erreur de retard ; alertes utiles avant blocage. Des échecs amont/aval peuvent partager une cause externe ; multiplier des probabilités ne résout pas cette dépendance.

**4.03 — Anomalies. Verdict : baseline robuste utile, caractère précoce non démontré.**

- **F :** médiane/MAD et seuil ; baseline sans timestamps, ni saisonnalité, ni persistance/déduplication.
- **Instant/entrées R :** SRE à chaque fenêtre ; historique strictement antérieur et comparable, observation disponible.
- **Cible R :** anomalie actionnable ; pour parler de précocité, incident futur apparié selon un horizon défini. **Manque :** séries horodatées, cas saisonniers et incidents.
- **Prototype R :** baselines par type/heure/jour, persistance, plancher métier et déduplication ; alerte contextualisée revue par SRE.
- **Mesures R :** précision par épisode, rappel des incidents, avance et alertes/jour ; charge d’astreinte. Avec MAD nul, une faible variation peut alerter si le plancher métier vaut zéro.

**4.04 — Grande échelle. Verdict : analytique descriptive, échelle non établie.**

- **F :** comptes/échecs/médiane par type, sans clustering arbitraire ; période ignorée dans le calcul.
- **Instant/entrées R :** revue périodique sur population et période clôturées ; runs identifiés, statuts et durées interprétables.
- **Résultat R :** distributions/tendances comparables, pas prédiction individuelle. **Manque :** bornes appliquées, population, exclusions et traitement des runs ouverts.
- **Prototype R :** filtrer par dates, distinguer attentes/exécution et statuts, afficher dénominateurs et composition ; responsable valide comparabilité.
- **Mesures R :** complétude/exactitude des agrégats, fraîcheur ; problèmes systémiques investigués et décisions suivies. Variation de moyenne peut refléter un changement de composition plutôt qu’une dégradation.

**4.05 — SLA. Verdict : dériver de 4.01 ; non implémenté.**

- **Instant/entrées R :** responsable avant échéance ; règle SLA versionnée, début/pauses/checkpoint et distribution de fin.
- **Cible R :** dépassement constaté selon contrat, labels seulement après observation suffisante. **Manque :** SLA par type, horloges et distribution 4.01.
- **Prototype R :** calculer `P(fin > échéance)` depuis la prévision cohérente ; après échéance, constater plutôt que prédire. Responsable décide des escalades.
- **Mesures R :** calibration/Brier, rappel à budget d’alertes et délai d’avance ; dépassements anticipés/escalades inutiles. Une livraison encore ouverte avant deadline n’est pas un négatif confirmé.

**4.09 — Chemin critique. Verdict : algorithme central corrigé, périmètre de planification limité.**

- **F :** plus long chemin global d’un DAG, cycles rejetés et durées finies non négatives ; pas de calendrier, capacité ou calcul complet des marges.
- **Instant/entrées R :** responsable en planification/suivi ; DAG complet versionné, précédences et durées prévues/restantes.
- **Résultat R :** chemin critique sous hypothèses explicites, pas durée finale garantie. **Manque :** graphe métier validé et sémantique des nœuds/arcs.
- **Prototype R :** conserver l’algorithme, afficher périmètre/version, calculer dates au plus tôt/plus tard et marges si requis ; owner confirme précédences et branchements.
- **Mesures R :** exactitude sur DAG de référence, robustesse cycles/nœuds manquants ; dépendances retardantes identifiées. Des ressources limitées peuvent ajouter un retard absent du chemin.

**4.10 — Impact. Verdict : atteignabilité correcte, impact/ownership à compléter.**

- **F :** source exclue même avec cycle, avals nommés « potentiellement affectés » ; pas de type de lien, ownership ni confirmation télémétrique.
- **Instant/entrées R :** SRE au diagnostic, topologie actuelle, états et responsables.
- **Résultat R :** portée potentielle et impacts confirmés séparés. **Manque :** graphes/owners maintenus et observations réelles.
- **Prototype R :** ajouter chemins explicatifs, liens actifs, owners, confirmation/infirmation ; propriétaires valident le périmètre. Aucun besoin de modèle entraîné démontré.
- **Mesures R :** exactitude du parcours, fraîcheur du graphe, précision/rappel des impacts revus ; temps de cartographie/équipes sollicitées à tort. Redondance et caches peuvent protéger un aval accessible.

## 4. Fuites, causalité, doublons et hypothèses

**Fuites restantes — F et limites du contrôle :**

- `features_available_at` est un seul timestamp déclaré pour toutes les features. Le code vérifie la comparaison, sans reconstruire les agrégats ni vérifier les sources. Un taux nommé `prior_*` peut toujours contenir des résultats futurs s’il est mal calculé.
- Le test n’a pas de date d’extraction/maturité explicite. L’entraîneur peut scorer une cible déclarée disponible dans le futur ; la cohérence avec une date de dataset/model fit n’est pas établie.
- L’inférence ne vérifie pas l’âge du modèle à `decision_at`. En replay, il faut une version produite avec les informations accessibles avant la décision. Un modèle entraîné en 2026 peut légitimement traiter un nouveau run de 2026 ultérieur au fit, mais ne valide pas une décision historique de 2025.
- Le filtre documentaire doit porter sur la version comprenant la résolution. Dater seulement la création d’un incident laisse fuiter ses enrichissements ultérieurs.
- Tests, graphes, couverture, baseline d’anomalies, rapports et snapshots ne disposent pas tous d’une vérification de disponibilité/identité. Le filtrage de `decision_at` sur quelques fonctions ne rend pas tout le mode « real » temporellement fiable.
- Le timestamp naïf est interprété UTC par `_date`, malgré le contrat exigeant un fuseau. Faire rejeter les valeurs sans fuseau plutôt que deviner une convention locale.

**Causalité — R :** séparer association, hypothèse et confirmation. Reproduction pour commit/test ; adjudication et chronologie des interventions pour restauration ; différences de versions et traces pour diagnostic. Aucune corrélation de churn/complexité, aucune similarité textuelle et aucun score de classifier ne prouve une cause. L’acceptation humaine prouve une décision, pas son efficacité. Les actions non tentées n’offrent pas de résultat observable ; ne pas assimiler données sélectionnées et population générale.

**Doublons — F/R :**

| Idées | État et décision recommandée |
|---|---|
| 1.02 / 3.01 | Contrats désormais distincts ; conserver si run pré-exécution versus incident post-déploiement. Préciser l’horizon de 3.01. |
| 1.07 / 1.08 | Même moteur actuel ; présenter deux usages d’une recherche commune, sans prétendre que 1.08 vérifie un correctif. |
| 4.02 / 4.10 | Même calcul actuel ; 4.02 n’est pas encore une fonction supplémentaire de propagation du retard. |
| 2.01 / 2.06 | Rollback = famille d’action particulière ; partager registre des actions et critères de restauration/dommage. |
| 4.01 / 4.05 / 4.09 | Graphe et durées alimentent la distribution de fin, qui alimente le dépassement SLA ; éviter trois prévisions incohérentes. |
| 1.01 / 2.02 / 2.03 / 1.09 | Étapes de diagnostic complémentaires, mêmes preuves possibles ; garder catégories, explication, composants et commits comme sorties distinctes. |
| 3.02 / 3.06 | Risque de défaut versus lacune observable de tests ; ne pas transformer la lacune en label automatique de défaut. |

**H encore non démontrées :** données suffisantes par classe/équipe ; horizon métier pertinent ; labels reproductibles ; topologie complète ; baseline saisonnière ; comparabilité des environnements de tests ; fidélité d’une simulation ; adéquation des features aux actions ; accès documentaire légitime ; adoption et tolérance aux alertes. Chaque hypothèse exige une revue ou une collecte, pas un modèle supplémentaire.

## 5. Prototype minimal et validation humaine

**R :** choisir une équipe et un type de pipeline. Le fournisseur CI et l’environnement ne sont pas établis dans le dépôt. Commencer par lecture seule et sources authentifiées. Première chaîne recommandée si les sources existent : logs → triage 1.01 → recherche 1.07 → dossier 2.02 ; ajouter coverage 3.06 et graphes 4.09/4.10 selon disponibilité. Les contrôles 3.03/3.05 nécessitent de vrais scanners en amont. Les modèles d’actions et de risque restent différés jusqu’à audit des labels.

**Entrées :** événements CI/export réel, commit/artefact/run et tentatives, dates de disponibilité, logs nettoyés, rapports de tests/coverage ; incidents/documents versionnés, graphe/owners et rapports de scans lorsque présents. Ces sources sont requises, pas déjà disponibles par hypothèse.

**Sorties :** observations et références consultables, proposition, statut inconnu/abstention, `decision_at`, version du moteur/modèle/index, support du score, limites, décision humaine et résultat différé. Le champ `mode=real` signifie chemin de traitement propre ; `input_provenance=user_supplied_unverified` indique explicitement que les sources ne sont pas certifiées. Renommer ce mode « sources » dans l’interface serait plus clair si nécessaire.

**Outils :** connecteur CI en lecture seule choisi selon plateforme réelle, Python/pandas, stockage des événements, index lexical, parseurs de rapports et bibliothèque de graphe ou code existant. Scanners adaptés aux formats réels pour dépendances/IaC. Pas d’agent nécessaire pour une chaîne fixe ; un agent optionnel peut choisir parmi des outils de consultation et assembler un dossier, avec appels tracés et documents traités comme données non fiables. Il ne doit pas décider seul de l’application d’une remédiation.

**Humains :** développeur/QA pour catégories, tests et commits ; SRE pour diagnostic/restauration ; sécurité pour exceptions ; owner pour graphes, préconditions et sources ; responsable de livraison pour SLA et gate. Conserver motifs et résultats, y compris rejet/ignorance/absence de conclusion. Mesurer l’accord sur un échantillon difficile avant entraînement.

## 6. Protocole d’entraînement, validation et test

**F :** la v2 trie par `decision_at`, utilise des frontières à environ 70 % et 85 % des dates distinctes, purge les groupes des blocs antérieurs s’ils apparaissent dans un bloc ultérieur et réserve validation/test. Ces pourcentages portent sur les instants distincts, pas forcément sur les lignes ni une durée de calendrier. Un groupe fréquent peut supprimer beaucoup d’exemples ; la statistique globale des lignes éliminées ne décrit pas tous les biais.

**R :**

1. Définir l’unité métier et l’horizon de chaque cible. Ajouter les références permettant de vérifier module/action/version/artefact, pas seulement des IDs opaques. Définir `dataset_as_of` et les instants de fit/éligibilité du modèle.
2. Reconstruire chaque feature depuis des sources versionnées disponibles avant `decision_at`, avec `available_at` par feature ou maximum auditable. Les agrégats n’utilisent que des résultats connus à la décision.
3. Choisir des frontières par dates métier, volume et changements d’environnement. Faire train → validation → test ultérieur. N’utiliser que les labels arrivés à la date applicable ; cas ouverts de survie censurés et cibles futures non matures exclues selon politique documentée.
4. Regrouper relances/checkpoints/incidents liés ; purger les chevauchements aux frontières, sans déplacer de futur dans le train. Journaliser raisons, effectifs, classes et horizons des exclusions. Ne pas supprimer aveuglément toutes les occurrences d’un projet ou module répété si ce n’est pas l’unité de dépendance statistique visée.
5. Ajuster vocabulaire/scaler/imputation/modèle sur train seulement. Le pipeline actuel ajuste correctement TF-IDF/scaler sur train. Choisir seuils et calibration sur validation réservée ou blocs temporels hors échantillon ; les scores actuels avec `class_weight='balanced'` exigent une évaluation sur prévalence opérationnelle.
6. Ajouter plusieurs évaluations à origine glissante/expansive. Geler le test final, les seuils et la politique d’abstention ; ne pas réutiliser le test à chaque itération comme validation. Tester séparément nouveaux projets/modules si ce transfert est demandé.
7. Pour les replays, sélectionner modèles, index, versions de documents, advisories, règles et graphes éligibles à la date de requête. Enregistrer le digest du jeu source, versions de code/dépendances et politique de label.

La [documentation TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) confirme l’intérêt de l’ordre temporel ; cet outil ne remplace pas les contraintes métier de maturité/groupes. Pour des runs irréguliers, les frontières de calendrier sont préférables à une interprétation automatique du nombre de lignes.

**Métriques :** celles de chaque idée ci-dessus, complétées par support/effectifs, intervalles d’incertitude et résultats par type de pipeline/environnement. PR-AUC doit être comparée à la prévalence/baseline ; F1 seul ne choisit pas un seuil utile ; Brier et log-loss évaluent calibration et discrimination, donc ajouter diagrammes de fiabilité. La [documentation de calibration scikit-learn](https://scikit-learn.org/stable/modules/calibration.html) distingue score de classification et probabilité calibrée ; la calibration doit utiliser des observations distinctes du fit.

Comparer d’abord aux méthodes simples : signatures/taux historiques, recherche lexicale, quantiles historiques, seuils robustes et contrôles exacts. Mesurer coûts de fausses alertes et revue, pas seulement précision du modèle. Pour démontrer une réduction de blocage/MTTR, établir une baseline puis un pilote comparable ou contrôlé au niveau équipe/projet si possible ; tenir compte de gravité, charge et modifications de process. L’observation seule mesure la qualité des propositions, pas l’effet causal de leur adoption. Aucun seuil de réussite chiffré ne peut être fixé honnêtement à partir des fichiers fournis.

## 7. Conditions avant pipeline réel et décision finale

| Condition | À obtenir ou vérifier | Passage autorisé par l’évaluation |
|---|---|---|
| Sources/droits/périmètre | Fournisseur CI, propriétaires, données nettoyées et accès par projet | Collecte en lecture seule après revue locale. |
| Contrats temporels | Timestamps avec fuseaux, versions, maturité et modèles historiquement éligibles | Replay seulement après correction/contrôle de ces points. |
| Preuves des contrôles | Booléens stricts, références consultables, dates, bon artefact et scans complets | Rapport consultatif ; pas d’autorisation automatique tirée de champs déclaratifs. |
| Labels/volume | Taxonomie, horizon, attributions, succès/échecs, cas inconnus et sélection | Baselines entraînables sans présumer suffisance statistique. |
| Évaluation | Baselines, validation glissante, test figé, calibration/abstention et budget de revue | Conseil visible si critères convenus atteints. |
| Exploitation | Fraîcheur, latence, dérive, incidents de collecteurs, audit et arrêt du système | Pilote surveillé avec responsable et repli. |
| Actions | Permissions séparées, préconditions vérifiées, essais et autorisation humaine | Aucune remédiation autonome justifiée aujourd’hui. |

**Priorisation R :** traiter d’abord les lacunes prouvées de provenance temporelle et de checklist ; harmoniser la documentation ; collecter des données réelles. Valoriser ensuite recherche, triage, couverture et graphes sur un périmètre limité. Développer les prévisions seulement quand leurs événements et cibles sont observables. Réserver les modèles de sûreté d’action/rollback aux historiques d’actions suffisamment documentés et comparables.

**Conclusion d’évaluation :** la correction architecturale est substantielle et les sept tests logiciels passent. L’adéquation métier est partiellement démontrée par les contrats, jamais par des résultats réels. Le projet est recevable comme prototype de recherche/diagnostic et de contrôles consultatifs ; sa validité sur pipeline, ses performances et son aptitude à décider ou agir restent à établir.

**Sources :** texte joint de l’utilisateur ; fichiers du dépôt listés en introduction ; suite `test_regressions.py` et sondes fictives décrites ci-dessus. Pour le contrôle de dépendances proposé, [OSV API Quickstart](https://google.github.io/osv.dev/quickstart/) documente la requête paquet/écosystème/version ; le matcher local actuel n’implémente pas ce scanner. Aucune donnée ni performance externe n’est utilisée pour attribuer des résultats au projet.
