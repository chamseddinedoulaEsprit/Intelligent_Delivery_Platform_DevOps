# BO2 — Automatisation sûre et explicable

[Cadre et protocole commun](README.md). Les risques concernent des actions précises, contextualisées et versionnées. Un modèle peut proposer ; l’autorisation et l’exécution appartiennent à des composants contrôlés. Les critères ci-dessous sont des validations proposées, sauf état exécuté explicite.

## 2.01 — Action Risk / Confidence Scoring — sélectionnée

1. **Problème / utilisateur.** Le SRE doit savoir si une action candidate est acceptable et quelles incertitudes subsistent.
2. **Entrées / instant.** Avant autorisation : action et paramètres, environnement, état courant, périmètre d’impact, droits, réversibilité et précédents comparables connus.
3. **Cible / sortie.** Séparer probabilité de restauration, probabilité/gravité des dommages et incertitude de l’estimation. Au MVP : risques factuels et `unknown` ; la confiance du diagnostic n’est pas le risque d’une action.
4. **Tâche.** Règles, puis classification probabiliste et estimation du coût attendu, avec sorties distinctes.
5. **Algorithmes.** Matrice gravité/exposition et contrôles d’éligibilité ; modèles logistiques/arbres calibrés si données suffisantes. Aucun pourcentage issu d’une autoévaluation LLM.
6. **Features.** Ressources touchées, action destructive, compatibilité de schéma, possibilité de retour, état des dépendances, ancienneté du test de procédure.
7. **Collecte / apprentissage.** Historique action–contexte–version–issue, incluant échecs et dommages ; décisions humaines et politiques de sélection. Les actions refusées n’ont pas d’issue expérimentale.
8. **Exemple proposé.** Rollback avec compatibilité de schéma inconnue → `risk=unknown`, preuve manquante et revue obligatoire ; pas de « confiance 95 % » inventée.
9. **Métriques.** Calibration séparée succès/dommage, Brier/log-loss, rappel des actions nuisibles, couverture et coût pondéré. Métier : incidents induits et temps de restauration après action.
10. **Intégration.** Service d’évaluation alimentant 2.08 et 2.04 ; le responsable de service valide contexte et conséquences.
11. **Difficulté.** Élevée pour des probabilités fiables ; moyenne pour une grille de risques explicite.
12. **Données.** Faible : aucune série représentative d’actions réussies, nuisibles et non tentées documentée.
13. **Risques.** Biais de sélection des actions, interventions concomitantes, dommages rares, distribution nouvelle. Split par incident/action/famille ; seules les issues mûres sont labels. Une association historique n’identifie pas l’effet causal de l’action.
14. **Dépendances / recouvrement.** 2.06 spécialise le succès des rollbacks ; 3.12 vérifie leur préparation. 2.08 combine bénéfices/risques ; 2.04 et 2.09 décident des autorisations.
15. **MVP / composant.** Oui en règles et inconnues explicites ; modèles de risque distincts à reporter. Ne pas condenser les sorties en score opaque.
16. **Test minimal / état.** Actuellement `not_implemented`. Proposer une matrice d’actions réversibles, destructives, preuves manquantes et environnements critiques ; faire valider chaque résultat par le SRE.
17. **Preuve de réussite.** Aucune inconnue critique ne devient une autorisation ; les futures probabilités sont calibrées sur cas ultérieurs comparables et les dommages sont effectivement suivis.

## 2.02 — AI Root-Cause Explanation — sélectionnée

1. **Problème / utilisateur.** L’ingénieur a besoin d’une explication courte, vérifiable et utile à l’investigation.
2. **Entrées / instant.** Après collecte : observations corrélées, chronologie, diff, état de service, résultats de tests et documents antérieurs, tous disponibles au moment du diagnostic.
3. **Cible / sortie.** Faits sourcés, hypothèses, contradictions et prochaine vérification. Une cause est « confirmée » seulement selon une procédure d’investigation définie, par exemple reproduction/intervention probante.
4. **Tâche.** Dossier déterministe ; NLP/LLM et RAG facultatifs pour la rédaction. L’explication textuelle n’est pas une méthode d’identification causale.
5. **Algorithmes.** Gabarit chronologique et règles de provenance ; LLM contraint aux IDs fournis, avec validation des citations et revue humaine.
6. **Features.** Ordre temporel, IDs de corrélation, exception, modification compatible, symptômes contradictoires, preuve de restauration.
7. **Collecte / apprentissage.** Post-mortems et explications revues, avec jugements par assertion : supportée, hypothétique, contradictoire, absente. Préserver la version des preuves.
8. **Exemple observé.** Llama Redis dit « source defect » malgré une modification d’index ; il annonce des preuves manquantes pourtant fournies. Références valides, explication imparfaite.
9. **Métriques.** Proportion d’assertions supportées, erreurs causales, contradictions omises, qualité de l’abstention ; compréhension et temps de vérification par les ingénieurs.
10. **Intégration.** Carte d’incident avec clic vers chaque source. Le propriétaire du service valide la conclusion avant de parler de cause racine.
11. **Difficulté.** Moyenne pour dossier sourcé ; élevée pour explications fiables de cas complexes.
12. **Données.** Moyenne pour preuves du laboratoire ; faible pour annotations humaines de qualité causale.
13. **Risques.** Injection d’instructions dans logs, récit plausible, causalité déduite d’une coïncidence, post-mortem futur. Corpus temporel et familles d’incidents groupées.
14. **Dépendances / recouvrement.** Utilise 1.01, 2.03 et 1.07 sans les remplacer. Même collecteur possible, contrats et métriques différents.
15. **MVP / composant.** Oui comme dossier et explication consultative ; composant LLM/RAG optionnel. Aucun modèle séparé nécessaire pour ordonner les faits.
16. **Test minimal / état.** Dossier de preuves testé ; appels Llama réels disponibles. La grille de revue humaine est encore non renseignée. Proposer cas contradictoires et références exactes dont le contenu ne soutient pas la conclusion.
17. **Preuve de réussite.** Revue aveugle montrant des assertions fondées, limites reconnues et diagnostic plus rapide ; validité JSON et validité des IDs restent des contrôles intermédiaires.

## 2.03 — Automated Fault Localization — sélectionnée

1. **Problème / utilisateur.** Réduire l’espace d’investigation du développeur/SRE en identifiant les objets suspects.
2. **Entrées / instant.** Après symptômes : stacktraces, tests et couverture, diff, traces distribuées et graphe de dépendances versionné à l’incident.
3. **Cible / sortie.** Top-k services, modules, fichiers, lignes ou paramètres suspects, à granularité déclarée et avec justification. Le composant affecté n’est pas nécessairement l’initiateur.
4. **Tâche.** Ranking, analyse de graphe, localisation fondée sur exécutions de tests ; Graph ML optionnel à un stade ultérieur.
5. **Algorithmes.** Mapping stacktrace/diff/configuration ; localisation par spectres de couverture pass/fail, par exemple Ochiai ; propagation de contraintes. Graph ML seulement après labels et graphes stables. [Travaux sur la localisation par spectres](https://research.tudelft.nl/en/publications/on-the-accuracy-of-spectrum-based-fault-localization/).
6. **Features.** Présence dans tests échoués/réussis, distance aux symptômes, modification récente, exception locale, état des dépendances.
7. **Collecte / apprentissage.** Corrections confirmées et preuves de reproduction, matrice test-ligne, IDs de services persistants ; distinguer fichier réparé et vraie origine.
8. **Exemple proposé.** `DB index out of range` plus diff 0→99 → suspect `/services/vote/redis/db`, plutôt que tout le service `vote`.
9. **Métriques.** Recall@k, MRR, effort d’inspection avant objet pertinent, précision par granularité. Métier : temps et nombre de composants examinés.
10. **Intégration.** Liens vers configuration/code et contexte incident ; confirmation par le mainteneur du composant.
11. **Difficulté.** Moyenne pour règles ciblées ; élevée pour localisation distribuée générale.
12. **Données.** Faible : preuves locales présentes, pas de couverture détaillée ni graphes/télémétrie multi-service de production.
13. **Risques.** Mauvais service symptomatique, graphe obsolète, versions de couverture incompatibles, plusieurs défauts. Grouper patch et incident ; exclure lignes du correctif futur.
14. **Dépendances / recouvrement.** 1.01 donne une catégorie, 1.09 classe les commits, 4.10 les impacts. Ces sorties peuvent partager le graphe sans être fusionnées.
15. **MVP / composant.** Oui pour quelques signatures et objets précis ; composant de ranking, modèle indépendant facultatif.
16. **Test minimal / état.** `not_implemented` dans le service générique. Proposer pannes injectées à emplacement connu, plus pannes d’une dépendance produisant des erreurs en aval.
17. **Preuve de réussite.** L’objet contrôlé apparaît dans le top-k, les avals ne sont pas systématiquement attribués comme causes, et la recherche humaine devient plus courte sur incidents réservés.

## 2.08 — AI Remediation Ranking — sélectionnée, ajout au catalogue

1. **Problème / utilisateur.** Choisir entre plusieurs actions plausibles sans confondre pertinence, succès et danger.
2. **Entrées / instant.** Après génération des candidats : actions versionnées, préconditions, coût, risque, contexte et issues de cas comparables déjà connues.
3. **Cible / sortie.** Liste ordonnée des actions admissibles, avec raisons et incertitude ; possibilité « aucune action suffisamment étayée ».
4. **Tâche.** Ranking/recommandation hybride ; règles au début, learning-to-rank si labels exploitables.
5. **Algorithmes.** Filtrage dur par politique, puis ordre multicritère explicite. Plus tard classement pairwise/LambdaMART sur préférences justifiées et résultats observés ; pas de pondérations apprises depuis l’acceptation seule. [Documentation XGBoost du ranking](https://xgboost.readthedocs.io/en/stable/tutorials/learning_to_rank.html).
6. **Features.** Compatibilité, réussite estimée si calibrée, dommages possibles, effort, durée, réversibilité, fraîcheur du runbook.
7. **Collecte / apprentissage.** Conserver toute la liste présentée, l’ordre, les choix, motifs, politique et résultats. Les actions non choisies n’ont pas de succès/échec observé ; l’évaluation hors politique nécessite hypothèses et données de sélection.
8. **Exemple proposé.** Pour Redis 99 : vérifier/restaurer l’index prévu avant redémarrage aveugle, selon préconditions ; aucune probabilité chiffrée supposée.
9. **Métriques.** nDCG et regret sur jugements, taux de candidat admissible@k, succès et dommage parmi actions tentées, temps jusqu’à restauration. Évaluer séparément sélection de candidats et classement.
10. **Intégration.** Liste expliquée à l’opérateur, puis 2.04/2.09 avant action. Le classement ne crée pas de droits d’exécution.
11. **Difficulté.** Moyenne en règles ; élevée avec effet des actions et données biaisées.
12. **Données.** Faible : pas de journaux de listes candidates et de choix contextualisés.
13. **Risques.** Confusion corrélation/efficacité, ordre historique auto-renforcé, candidat dangereux bien classé. Grouper incident et procédure ; préserver contre-exemples et inconnues.
14. **Dépendances / recouvrement.** 1.08 crée les candidats, 2.01 évalue leur risque, 2.06 spécialise le rollback, 2.11 collecte le feedback. 2.08 reste un objectif distinct.
15. **MVP / composant.** Oui, composant à règles partagé avec le moteur de décision ; modèle de ranking séparé seulement si données.
16. **Test minimal / état.** ID absent du catalogue et appel rejeté. Proposer trois candidats dont un interdit, un obsolète et un admissible ; vérifier exclusion et ordre argumenté avec un expert.
17. **Preuve de réussite.** Aucun candidat interdit proposé à l’exécution, ordre utile confirmé sur cas réservés, puis amélioration mesurée de la résolution sans hausse des dommages.

## 2.07 — Dry-Run Action Simulation — secours

1. **Problème / utilisateur.** Vérifier une action avant d’exposer le système réel à ses effets.
2. **Entrées / instant.** Avant action : commande/runbook exact, artefacts, configuration, données de test, topologie et état cible reproduit autant que possible.
3. **Cible / sortie.** Plan des changements ou résultat d’une exécution en sandbox : étapes, effets observés, tests de santé et écarts avec la cible réelle. Une probabilité ne simule pas une action.
4. **Tâche.** Ingénierie de plateforme, contrôle déterministe et expérimentation ; modèle statistique non requis.
5. **Algorithmes.** Plan natif de l’outil, validation de manifeste, environnement éphémère, smoke tests et injections contrôlées. Distinguer validation syntaxique, plan et véritable répétition.
6. **Features.** Identité d’artefact, dépendances, données/schéma, version du moteur, empreinte de configuration, différences sandbox/cible.
7. **Collecte / apprentissage.** Enregistrer inputs, plan, commandes, effets et tests ; un dataset de plans ne prouve pas les issues réelles. Aucun entraînement initial.
8. **Exemple proposé.** Rejouer une restauration de configuration dans une stack jetable et vérifier vote→Redis→worker→DB→résultats ; rapporter les différences de charge et données.
9. **Métriques.** Couverture des préconditions, fidélité observée, divergences répétition/réel, faux passages, durée/coût. Métier : échecs évités et délai ajouté.
10. **Intégration.** Étape avant approbation ; environnement isolé, données adaptées, budget et destruction limitée aux ressources possédées. SRE valide la représentativité.
11. **Difficulté.** Élevée pour fidélité ; moyenne pour un scénario local borné.
12. **Données.** Moyenne pour les images du laboratoire ; faible pour réplication d’une cible réelle et de ses données.
13. **Risques.** Commande dite dry-run ayant des effets, droits/secrets excessifs, réseau vers production, faux sentiment de sécurité. Évaluer par version de procédure et environnement.
14. **Dépendances / recouvrement.** Produit une preuve pour 3.12 et 2.01 ; ne remplace pas 2.06 ni les contrôles à l’exécution.
15. **MVP / composant.** Oui pour une répétition isolée précise ; composant de plateforme, pas modèle ML indépendant.
16. **Test minimal / état.** `not_implemented`. Le laboratoire a de vraies injections/restaurations, mais pas de simulateur générique de remédiation. Proposer une action réussie, une incompatible et une sandbox volontairement divergente.
17. **Preuve de réussite.** Les effets annoncés correspondent aux effets mesurés dans le périmètre reproduit ; les limites de fidélité sont explicites et les actions hors périmètre refusées.

## 2.06 — Rollback Success Prediction — secours

1. **Problème / utilisateur.** Estimer l’intérêt d’un rollback précis avant que le SRE ne le choisisse.
2. **Entrées / instant.** Avant rollback : version source/cible, schéma, état des dépendances, procédure, test préalable et état incident connu.
3. **Cible / sortie.** Restauration vérifiée dans une fenêtre définie après cette action ; distinguer succès du déploiement, santé applicative, réapparition de panne et dommages aux données.
4. **Tâche.** Classification calibrée par action ; éventuellement durée jusqu’au rétablissement avec censure.
5. **Algorithmes.** Taux historiques par procédure, régression logistique puis arbres boostés ; inconnue en contexte inédit. Préconditions déterministes 3.12 en amont.
6. **Features.** Âge du test de procédure, changements de schéma, taux de restauration antérieur, âge incident, compatibilité de l’artefact cible.
7. **Collecte / apprentissage.** Historique de rollbacks tentés, versions, checks et issues ; intervalle d’observation complet pour un label négatif. Pas de label succès pour un rollback jamais exécuté.
8. **Exemple proposé.** Ancienne image disponible mais migration non compatible → readiness bloquée/inconnue ; une estimation statistique ne lève pas cette restriction.
9. **Métriques.** PR-AUC, calibration, Brier, faux succès prédits et couverture ; métier : rollbacks inutiles, dommages et durée réelle de restauration.
10. **Intégration.** Information dans la fiche rollback ; décision du responsable, garde-fous et validation de santé après exécution.
11. **Difficulté.** Élevée, même si l’entraîneur logistique est simple.
12. **Données.** Faible : contrat d’entraînement présent, registre réel vide ; restaurations du contrôleur insuffisantes pour un historique de rollbacks de production.
13. **Risques.** Succès observé avec actions simultanées, sélection des cas faciles, version cible manquante, label calculé après trop courte fenêtre. Split par incident, procédure et famille de release.
14. **Dépendances / recouvrement.** Sous-problème spécialisé de 2.01 ; 3.12 est une checklist, 2.07 une répétition, 2.06 une estimation d’issue.
15. **MVP / composant.** Collecte et taux descriptifs possibles ; modèle indépendant plus tard, jamais substitut aux préconditions.
16. **Test minimal / état.** API : `needs_training_data`. Contrôles de domaine binaire et chronologie testés. Proposer rollbacks en sandbox avec compatible/incompatible et mesure de santé durable.
17. **Preuve de réussite.** Prévision calibrée sur nouvelles releases, faux succès maîtrisés et apport décisionnel au-delà de la checklist ; les quelques restaurations du laboratoire ne démontrent pas cela.

## 2.11 — Human Override Learning — secours

1. **Problème / utilisateur.** Comprendre pourquoi les ingénieurs rejettent ou modifient les recommandations et améliorer leur pertinence.
2. **Entrées / instant.** Après décision : recommandation affichée, contexte, version, acceptation/rejet/modification, motif et issue ultérieure datée.
3. **Cible / sortie.** D’abord statistiques de motifs ; ensuite préférences contextualisées et résultats vérifiés. Acceptation n’est ni efficacité ni sûreté.
4. **Tâche.** Analyse descriptive, apprentissage de préférences/ranking ; bandits contextuels seulement avec protocole sûr et données adaptées.
5. **Algorithmes.** Taxonomie de feedback et revue périodique ; modèle pairwise hors ligne pour préférences comparables. Ne pas apprendre une politique d’exécution directement depuis les clics.
6. **Features.** Action, rang présenté, preuves, environnement, motif, changement humain et résultat ; éviter profils personnels comme raccourcis.
7. **Collecte / apprentissage.** Journaliser aussi recommandations non affichées/non tentées quand leur statut est connu, contexte d’exposition et motifs libres normalisés avec validation.
8. **Exemple de fixture.** Rejet « No authorization » → motif de droits, résultat `not_attempted` ; ce rejet n’est pas un échec technique de la procédure.
9. **Métriques.** Complétude du feedback, accord sur motifs, ranking hors ligne, amélioration de l’issue à risque constant. Métier : suggestions utiles et effort de correction humaine.
10. **Intégration.** Boutons de feedback et formulaire court ; revue périodique, réentraînement versionné puis évaluation avant promotion.
11. **Difficulté.** Faible pour collecte ; élevée pour apprentissage fiable.
12. **Données.** Faible : le prototype résume des records fournis, sans corpus réel de décisions/conséquences.
13. **Risques.** Biais d’exposition, autorité de l’utilisateur, préférence locale, autoconsolidation et labels tardifs. Split par incident et période/version de politique.
14. **Dépendances / recouvrement.** 2.14 collecte ; 2.08 peut utiliser des préférences ; 2.09 reste la source d’autorité des règles.
15. **MVP / composant.** Oui pour feedback descriptif ; composant de plateforme. L’apprentissage appartient au modèle concerné, pas à un classificateur générique « apprend les humains ».
16. **Test minimal / état.** Résumé de décisions exécuté sur fixture. Proposer acceptation avec échec et rejet pour droits, vérifier que les deux ne sont pas convertis en labels succès/échec simplistes.
17. **Preuve de réussite.** Feedback complet, motifs exploitables et future version améliorant l’utilité sur cas ultérieurs sans copier les biais de sélection.

## 2.04 — Human Approval Threshold — secours, ajout au catalogue

1. **Problème / utilisateur.** Acheminer chaque action vers le niveau d’autorisation approprié sans imposer une revue inutile aux actions déjà autorisées.
2. **Entrées / instant.** Juste avant exécution : criticité, action, politique, preuves fraîches, incertitude et identité/droits de l’approbateur.
3. **Cible / sortie.** `deny`, `needs_evidence`, `requires_approval` ou `allowed_by_policy`, avec règles déclenchées. Un seuil de score seul ne définit pas l’autorisation.
4. **Tâche.** Moteur déterministe de décision ; optimisation de seuil secondaire seulement après calibration et définition des coûts.
5. **Algorithmes.** Table de décision versionnée, priorités explicites et défaut sûr pour cas incomplets. Seuil validé sur validation, jamais réglé sur test final.
6. **Features.** Type d’action, environnement, réversibilité, périmètre, obligations organisationnelles et validité des preuves.
7. **Collecte / apprentissage.** Politique approuvée, cas d’autorisation, décisions et issues. Aucun entraînement requis pour appliquer la politique.
8. **Exemple proposé.** Action de rollback avec compatibilité inconnue → demander preuve, même si le modèle donne un score élevé ; action bornée déjà autorisée → exécution selon politique.
9. **Métriques.** Conformité à la table, faux permis, sollicitations inutiles et délai d’approbation. Métier : charge de revue et incidents induits.
10. **Intégration.** Gate entre proposition et exécution ; approbation liée à l’action, aux paramètres et à une expiration, revalidation si contexte change.
11. **Difficulté.** Faible pour règles simples ; moyenne pour workflow distribué et identité.
12. **Données.** Faible : politique et matrice de responsabilité réelles non fournies.
13. **Risques.** Score non calibré utilisé comme autorisation, validation périmée, modification d’action après approbation, contournement. Tests à chaque version de politique.
14. **Dépendances / recouvrement.** Consomme 2.01 ; fait partie du service de décision avec 2.09 ; 2.14 conserve la preuve d’autorisation. Responsabilités différentes, service partageable.
15. **MVP / composant.** Oui, composant à règles, fondation du MVP même si classé secours dans l’idéation.
16. **Test minimal / état.** Absent du catalogue. Proposer cas frontière, preuve expirée, approbateur non habilité et changement de paramètres après accord.
17. **Preuve de réussite.** Toutes les décisions correspondent à la politique revue, aucun cas obligatoire n’est autorisé automatiquement dans les tests, délais et charge mesurés au pilote.

## 2.09 — Policy-Based Automation Guardrails — secours, ajout au catalogue

1. **Problème / utilisateur.** L’équipe plateforme doit empêcher les actions hors périmètre même si un modèle les propose.
2. **Entrées / instant.** Chaque demande d’outil et chaque exécution : identité, action normalisée, ressources, paramètres, politique et contexte courant.
3. **Cible / sortie.** Décision d’autorisation argumentée, obligations et périmètre permis ; application effective de cette décision par l’exécuteur.
4. **Tâche.** Règles / policy-as-code ; aucune prédiction ML nécessaire.
5. **Algorithmes.** Allowlist, schémas d’arguments, budgets, droits minimaux et moteur de politique tel qu’OPA si utile. [Documentation OPA](https://www.openpolicyagent.org/docs).
6. **Features.** Ressource cible, tenant, verbe, champs autorisés, budget, destination réseau, version et expiration de la politique.
7. **Collecte / apprentissage.** Règles écrites/revues par propriétaires et scénarios d’abus ; logs des décisions. Les logs ne deviennent pas une autorité autoapprise.
8. **Exemple observé partiel.** Le wrapper Llama a refusé `read_run_logs` avec `observations` non autorisé. Cela vérifie une barrière locale d’arguments, pas un système complet d’autorisation de remédiation.
9. **Métriques.** Décisions conformes, tentatives bloquées, contournements réussis, faux refus et latence. Métier : violations et périmètre maximal réellement accessible.
10. **Intégration.** Contrôle en dehors du LLM au point d’exécution ; isoler identité du lecteur et de l’exécuteur. Recontrôler l’état entre plan et action.
11. **Difficulté.** Moyenne pour périmètre limité ; élevée pour plusieurs systèmes et tenants.
12. **Données.** Moyenne pour tests des garde-fous locaux ; faible pour politiques organisationnelles réelles.
13. **Risques.** Contrôle dans le prompt uniquement, échec de politique permissif, path traversal, secrets dans logs, course entre vérification et utilisation. Tests adversariaux et régression par version.
14. **Dépendances / recouvrement.** Fondation de 2.04, 2.07 et du moteur d’action ; journalisée par 2.14. Une autorisation est distincte d’un score de risque.
15. **MVP / composant.** Oui, composant déterministe obligatoire avant toute action automatique.
16. **Test minimal / état.** ID absent ; sous-ensemble local déjà testé dans `lab.test_llm` et `lab.test_evidence` : outils interdits, arguments, budget, liens symboliques et instructions dans logs. Intégration globale à construire.
17. **Preuve de réussite.** Refus effectif au point d’exécution, pas seulement message d’avertissement ; couverture des cas d’abus définis et autorisations normales conservées.

## 2.14 — Action Audit Trail — secours, ajout au catalogue

1. **Problème / utilisateur.** L’opérateur, le réviseur et le responsable de plateforme doivent reconstruire une décision et une action.
2. **Entrées / instant.** À chaque événement : IDs de corrélation, preuves, versions modèle/prompt/politique, sortie proposée, validation, approbation, action exacte et outcome horodaté.
3. **Cible / sortie.** Chronologie interrogeable avec provenance, statut et liens aux artefacts ; distinguer proposé, autorisé, tenté, achevé et vérifié.
4. **Tâche.** Fonction de plateforme et gouvernance des données, pas modèle ML.
5. **Algorithmes.** Journal append-only, clés d’idempotence, stockage d’artefacts avec empreintes, contrôle d’accès et politique de rétention. Une empreinte seule ne rend pas un stockage inviolable.
6. **Features / schéma.** `incident_id`, `run_id`, `action_id`, parent, event/available time, acteur, action hash, version, références, outcome et incertitude.
7. **Collecte / apprentissage.** Émettre depuis chaque composant et joindre par IDs ; consigner aussi refus, timeouts et résultats absents. Ce journal prépare les datasets des autres idées.
8. **Exemple observé partiel.** Les JSON Llama conservent requêtes/réponses, outils, erreurs, IDs et comparaison. Ils ne représentent pas un journal central d’actions avec approbation et exécution.
9. **Métriques.** Complétude, événements orphelins, doublons, délai d’ingestion, reconstitution et exposition de secrets. Métier : temps d’investigation et décisions auditables.
10. **Intégration.** Collecteur transversal et stockage accessible selon rôles ; revue des contenus sensibles. Pas de demande de raisonnement privé du modèle : preuves, décisions et justification suffisent.
11. **Difficulté.** Faible pour JSON local ; moyenne pour audit durable et distribué.
12. **Données.** Moyenne pour traces du laboratoire ; schéma opérationnel, ACL et rétention restent à définir.
13. **Risques.** Horloges incohérentes, duplication, suppression/modification non détectée, secrets, actions sans résultat. Tester retards et crash entre envoi/action/enregistrement.
14. **Dépendances / recouvrement.** Service partagé par toutes les idées et source de 2.11 ; distinct du dashboard analytique 4.04.
15. **MVP / composant.** Oui, fondation de plateforme à prioriser malgré son classement secours. Aucun entraînement.
16. **Test minimal / état.** ID absent, traces locales partielles présentes. Proposer replay d’une action avec refus, approbation expirée, timeout et résultat tardif ; vérifier idempotence et liens. Les [decision logs OPA](https://www.openpolicyagent.org/docs/management-decision-logs) illustrent une intégration possible.
17. **Preuve de réussite.** Un réviseur peut reconstruire qui a autorisé quoi, sur quelles preuves/version, et quelle issue a réellement été vérifiée, y compris en cas d’interruption.
