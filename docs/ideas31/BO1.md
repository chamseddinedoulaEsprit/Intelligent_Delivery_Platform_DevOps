# BO1 — Réduire le temps de blocage des développeurs

[Cadre, preuves et protocole commun](README.md). Les recommandations et exemples proposés ne sont pas des performances mesurées. « Faible/Moyenne/Élevée » décrit les données réellement disponibles dans ce projet, pour le périmètre indiqué. Les critères de réussite ci-dessous restent à mesurer sauf mention explicite d’un test exécuté.

## 1.01 — Automatic Failure Classification — sélectionnée

1. **Problème / utilisateur.** Le développeur et le support CI doivent orienter un échec vers le bon diagnostic sans lire tous les logs.
2. **Entrées / instant.** À la première erreur exploitable ou à la fin du job : logs tronqués à cet instant, codes de sortie, rapports de tests déjà disponibles, diff et état du runner. Conserver deux contrats si les instants diffèrent.
3. **Cible / sortie.** Une catégorie de mécanisme par épisode, éventuellement plusieurs causes, avec preuves et abstention. Séparer `phase=build/test/deploy` de `cause=dependency/configuration/infrastructure/code/test/unknown` : un build peut échouer à cause d’une dépendance. Le statut terminal est un troisième champ.
4. **Tâche.** Classification NLP supervisée ; règles pour signatures connues ; LLM optionnel pour contexte et explication.
5. **Algorithmes.** Baseline signatures, puis TF-IDF + régression logistique déjà entraînable. Comparer un LLM à collecte fixe et un agent à outils ; ne pas présupposer leur supériorité.
6. **Features.** Tokens d’erreur, exception, étape, code de sortie, types de changements ; supprimer IDs de scénario et texte contenant le diagnostic final.
7. **Collecte / apprentissage.** Exporter les jobs échoués et faire annoter cause et phase par deux ingénieurs, avec arbitrage. Les injections donnent des labels contrôlés, mais ne remplacent pas les incidents réels.
8. **Exemple observé.** `pg-port`, collecte fixe Llama : port 5432 remplacé par 5434 → `configuration`, correct. `redis-index`, adaptatif : base 0 → 99 → `code`, incorrect malgré les preuves disponibles.
9. **Métriques.** Macro-F1, rappel par cause, matrice de confusion, exactitude parmi réponses acceptées, couverture/risque d’abstention, références et assertions vérifiées. Métier : délai de premier diagnostic utile et taux de routage correct.
10. **Intégration.** Webhook d’échec → vue figée → diagnostic consultatif avec lien aux preuves. Un ingénieur valide la cause ; le diagnostic n’autorise aucune action.
11. **Difficulté.** Moyenne pour un domaine limité ; élevée pour plusieurs langages, équipes et causes combinées.
12. **Données.** Moyenne pour tester le laboratoire ; faible pour entraîner et valider un classificateur de production.
13. **Risques.** Confusion phase/cause, logs contenant la solution, duplications de relances, signatures de l’injecteur, vocabulaire projet, sélection des seuls échecs simples. Grouper par épisode, commit et dérivés ; test temporel ultérieur.
14. **Dépendances / recouvrement.** Partage preuves avec 2.02 et 2.03 ; 1.01 nomme le mécanisme, 2.03 localise un objet, 2.02 justifie une hypothèse. 1.07 fournit des analogies.
15. **MVP / composant.** Oui, modèle indépendant possible derrière un contrat commun ; démarrer avec règles et abstention, LLM comme composant optionnel. Taxonomie à approuver avant entraînement.
16. **Test minimal / état.** Les quatre politiques ont été exécutées sur 16 instances contrôlées. L’inventaire du service générique constate `needs_training_data` ; aucun classificateur supervisé réel enregistré. Prochain test : annoter un lot ultérieur hors familles dérivées, figer le prompt et comparer à la baseline.
17. **Preuve de réussite.** Sur ce lot indépendant : amélioration du diagnostic utile à charge humaine constante, erreurs critiques et abstentions documentées, puis gain de temps mesuré lors d’un pilote. Un JSON valide ou un score sur données synthétiques ne suffit pas.

## 1.02 — Pipeline Failure Prediction — sélectionnée

1. **Problème / utilisateur.** Prévenir l’auteur du commit ou l’opérateur CI d’un risque d’échec assez tôt pour agir.
2. **Entrées / instant.** Avant lancement : diff, workflow, dépendances, état du runner et agrégats strictement antérieurs. Pendant exécution : un second contrat ajoute uniquement les événements reçus au checkpoint.
3. **Cible / sortie.** `P(run_failed avant état terminal | informations à t)`, avec définition des relances et annulations. Un échec déjà constaté n’est plus une prédiction de ce même échec.
4. **Tâche.** Classification binaire ; éventuellement modèle de risque dynamique par checkpoint.
5. **Algorithmes.** Fréquence historique par type de pipeline, régression logistique, puis arbres boostés si volume justifié ; calibration sur période indépendante.
6. **Features.** Nombre de fichiers modifiés, taux d’échec antérieur par module, charge runner, changement de workflow/lockfile, progression observée pour le modèle en cours.
7. **Collecte / apprentissage.** Webhooks début/fin et snapshots horodatés. Inclure succès, échecs et annulations ; définir ces dernières séparément plutôt que les transformer en succès.
8. **Exemple proposé.** Un push modifie workflow et lockfile ; le système renvoie un score et « revue préventive recommandée » ou `needs_data`. Aucune probabilité numérique fiable n’est disponible aujourd’hui.
9. **Métriques.** PR-AUC, rappel à budget fixe d’alertes, Brier/log-loss et courbe de calibration, délai d’anticipation. Métier : échecs évités ou temps économisé, coût des alertes inutiles et délai ajouté.
10. **Intégration.** Check consultatif sur PR ou au démarrage ; opérateur conserve la décision de relance/inspection. En mode shadow, enregistrer ce qui aurait été conseillé.
11. **Difficulté.** Moyenne ; élevée pour généraliser à de nouveaux dépôts ou checkpoints.
12. **Données.** Faible : contrat CSV présent, sans historique de production vérifié ni modèle réel enregistré.
13. **Risques.** Durée finale, total final de retries ou taux d’échec calculé sur toute la table comme features ; doublons de checkpoints ; changements de politique CI. Tous les checkpoints d’un run restent dans le même groupe temporel.
14. **Dépendances / recouvrement.** Réutilise événements de 4.04 et signaux antérieurs de 4.03. 3.01 prédit les incidents après déploiement, avec un autre instant et une autre cible.
15. **MVP / composant.** Oui, baseline indépendante en shadow si événements historiques exploitables ; l’alerte fiable reste conditionnée aux données.
16. **Test minimal / état.** Entraîneur logistique et contrôles temporels testés sur fixtures ; appel réel au service : `needs_training_data`. Protocole proposé : fréquence par workflow contre logistique, fenêtres temporelles et dépôts réservés.
17. **Preuve de réussite.** Le signal dépasse la fréquence de base sur un test ultérieur, reste calibré dans les groupes utilisés et arrive avant une action possible ; le pilote mesure son utilité réelle.

## 1.03 — MTTR Prediction — sélectionnée

1. **Problème / utilisateur.** Aider le responsable d’incident à communiquer une durée probable de restauration et à organiser l’escalade.
2. **Entrées / instant.** À l’ouverture de l’incident, puis aux mises à jour : service, gravité connue, symptômes, ancienneté, équipe disponible et actions déjà tentées. Pas de résolution future.
3. **Cible / sortie.** Distribution du temps jusqu’au rétablissement vérifié, ou temps restant conditionnel à l’incident encore ouvert. Le MTTR est une moyenne agrégée ; une estimation pour un incident doit être nommée durée de restauration estimée. Clôture administrative et rétablissement sont distincts.
4. **Tâche.** Analyse de survie / régression temporelle avec censure, pas simple moyenne sur les tickets clos.
5. **Algorithmes.** Kaplan–Meier par cohortes comme référence ; Cox, AFT ou forêt de survie ensuite. Régression quantile seulement si observation des issues adaptée. Voir la [documentation de survie](https://scikit-survival.readthedocs.io/en/stable/user_guide/evaluating-survival-models.html).
6. **Features.** Type de service, gravité initiale, heure/jour, contexte de permanence, preuves disponibles, âge de l’incident et nombre d’actions déjà réalisées au checkpoint.
7. **Collecte / apprentissage.** Rapprocher incidents et monitoring de santé ; conserver les incidents ouverts avec date de censure et changements de statut. Faire valider la définition du rétablissement par le SRE.
8. **Exemple proposé.** Incident toujours ouvert depuis 20 min → quantiles de durée restante et niveau de couverture, ou `unknown` sans historique. Les 20 min constituent une entrée illustrative, pas une mesure du modèle.
9. **Métriques.** Brier dépendant du temps avec censure, concordance adaptée, calibration des quantiles, couverture/largeur des intervalles. Métier : précision des communications et escalades ; MAE sur cas clos seule est biaisée.
10. **Intégration.** Carte d’incident actualisée à checkpoints définis ; estimation consultative validée par le responsable d’incident.
11. **Difficulté.** Élevée.
12. **Données.** Faible : pas d’historique d’incidents ouverts/clos avec restauration métier vérifiée. Le temps du contrôleur Docker n’est pas le MTTR humain.
13. **Risques.** Exclure les incidents longs non clos, utiliser le nombre total d’actions futures, confondre gravité finale et initiale, ignorer les changements d’organisation. Grouper tous les checkpoints d’un incident.
14. **Dépendances / recouvrement.** 2.14 fournit la chronologie ; 1.01/2.03 contextualisent. 4.01 traite la livraison, non la restauration d’un service.
15. **MVP / composant.** MVP descriptif possible après collecte ; prévision ML à reporter. Modèle de survie indépendant, avec service temporel réutilisable.
16. **Test minimal / état.** Service actuellement `not_implemented`. Proposer un dataset avec incidents clos et ouverts, puis backtest temporel reproduisant les censures connues à chaque origine.
17. **Preuve de réussite.** Intervalles correctement calibrés par gravité/service, meilleure utilité que médianes historiques, et absence de dégradation sur incidents longs. Aucun résultat de ce type n’est acquis.

## 1.04 — Flaky Test Detection — sélectionnée

1. **Problème / utilisateur.** Éviter que le développeur interprète chaque échec intermittent comme une régression ou neutralise un vrai défaut.
2. **Entrées / instant.** Après plusieurs tentatives : identifiant du test, artefact/commit, image, runner, seed, ordre, dépendances et résultats disponibles.
3. **Cible / sortie.** Suspicion d’instabilité pour un test dans un contexte comparable, avec preuves. Une confirmation exige de distinguer instabilité du test, concurrence applicative et environnement variable.
4. **Tâche.** Contrôle statistique/règles ; classification supervisée facultative après annotation.
5. **Algorithmes.** Détection pass/fail mixte à artefact constant, estimation binomiale avec incertitude, tests séquentiels bornant le coût des relances.
6. **Features.** Séquence des issues, empreintes d’environnement, seed et ordre, durée observée, signatures d’échec et historique antérieur.
7. **Collecte / apprentissage.** Rapports JUnit détaillés et relances contrôlées ; journaliser la politique qui déclenche les retries. Label confirmé après reproduction et revue du propriétaire du test.
8. **Exemple observé.** Le laboratoire exécute un scénario `flaky-test` à résultats mixtes et classe l’incident comme test. L’exemple API signale pass/fail pour le même triplet test/commit/environnement ; il ne prouve pas l’origine de l’instabilité.
9. **Métriques.** Précision des suspicions revues, rappel sur tests instables connus, intervalle du taux d’échec, coût des retries. Métier : relances et temps de blocage évités, faux tests mis en quarantaine.
10. **Intégration.** Collecteur JUnit puis liste de tests suspects. Quarantaine ou modification de tests requiert validation du propriétaire.
11. **Difficulté.** Faible pour signaler ; moyenne pour attribuer et confirmer.
12. **Données.** Moyenne en laboratoire ; historique représentatif et seeds/ordre complets manquants.
13. **Risques.** « Aucun changement de code » n’implique pas environnement constant ; retries adaptatifs biaisent le taux observé. Grouper artefact et test, réserver des périodes et contextes nouveaux.
14. **Dépendances / recouvrement.** Alimente 1.01 et 1.02. Un risque prédit de flaky n’équivaut pas à la détection de résultats mixtes observés.
15. **MVP / composant.** Oui, composant à règles indépendant ; aucun entraînement nécessaire au premier palier.
16. **Test minimal / état.** Prototype et tests exécutés ; comparer pass/pass, fail/fail, pass/fail même contexte et pass/fail contextes différents. Étendre l’identité du contexte avant une intégration CI réelle.
17. **Preuve de réussite.** Les cas stables ne sont pas signalés, les mélanges comparables le sont, et la revue réelle confirme une proportion utile des suspicions avec coût de relance acceptable.

## 1.07 — Similar Incident Retrieval — secours

1. **Problème / utilisateur.** Retrouver rapidement des incidents utiles à l’ingénieur de support.
2. **Entrées / instant.** Requête issue des symptômes actuels ; corpus dont chaque document et chaque résolution étaient disponibles à la décision ; ACL de l’utilisateur.
3. **Cible / sortie.** Top-k documents et passages sourcés avec score de pertinence. Le score de similarité n’est ni une probabilité de même cause ni de succès d’un correctif.
4. **Tâche.** Recherche d’information / ranking. RAG seulement si une génération fondée sur les documents est ajoutée.
5. **Algorithmes.** TF-IDF/cosinus déjà présent ; BM25 puis recherche hybride lexicale/embeddings si les jugements justifient le coût.
6. **Features.** Tokens d’erreur, service, version, pile technique et type de job ; normaliser IDs et secrets sans effacer les erreurs discriminantes.
7. **Collecte / apprentissage.** Incidents et runbooks datés ; ingénieurs jugent pertinence et applicabilité sur des paires requête/document. Pas d’entraînement requis pour le premier index lexical.
8. **Exemple de fixture.** Requête « package dependency conflict » → document antérieur `old-1`. Ce document est fictif ; les recherches du laboratoire utilisent aussi un petit corpus de développement archivé.
9. **Métriques.** Recall@k, MRR/nDCG sur jugements, fraîcheur et violation d’ACL, latence. Métier : temps jusqu’au document utile et proportion de recherches utiles.
10. **Intégration.** Panneau d’incident et liens directs aux passages ; validation de l’applicabilité par l’ingénieur.
11. **Difficulté.** Faible pour lexical local ; moyenne pour index multitenant maintenu.
12. **Données.** Moyenne pour prototype ; faible pour qualité de recherche, faute de corpus métier étendu et de jugements humains.
13. **Risques.** Solution du cas courant dans l’index, documents futurs, copies du même incident, droits et secrets. Corpus reconstruit à chaque instant ; grouper documents dérivés d’un incident.
14. **Dépendances / recouvrement.** Service partagé avec 1.08 et 2.02. Retrouver un document reste un objectif distinct de proposer une action.
15. **MVP / composant.** Oui, service de recherche indépendant ; composant RAG optionnel, aucun LLM requis pour retrouver et afficher les passages.
16. **Test minimal / état.** Prototype exécuté ; tests excluent document futur et incident courant. Créer ensuite des requêtes métier jugées, documents proches non pertinents et tests d’ACL.
17. **Preuve de réussite.** Documents utiles trouvés plus vite que la recherche actuelle, métriques de ranking sur requêtes réservées, et aucune fuite de documents interdits dans le jeu de sécurité.

## 1.08 — Recommended Fix Generation — secours

1. **Problème / utilisateur.** Donner à l’ingénieur une prochaine action vérifiable et réduire le temps de recherche d’une procédure.
2. **Entrées / instant.** Après diagnostic initial : symptômes, contexte précis, runbooks et résolutions antérieures déjà vérifiées/disponibles, contraintes d’action.
3. **Cible / sortie.** Candidats d’action avec préconditions, source, contexte compatible, risques et test de santé. La réussite d’une action non tentée reste inconnue.
4. **Tâche.** Recommandation / retrieval ; LLM/RAG pour reformuler ou proposer un patch, si souhaité.
5. **Algorithmes.** Recherche de procédures puis filtrage de compatibilité ; gabarits de runbook au MVP. Génération LLM contrainte et tests isolés seulement dans une extension.
6. **Features.** Cause hypothétique, version de dépendance, configuration, cible, action historique, résultat confirmé et âge de la procédure.
7. **Collecte / apprentissage.** Journaliser candidats affichés, actions choisies, préconditions et issues. Conserver les actions non tentées comme inconnues, pas comme échecs.
8. **Exemple proposé.** Contexte Redis 99 au lieu de 0 → candidat « rétablir l’index prévu, puis vérifier un vote complet », lié au diff. Ce candidat n’est pas exécuté par le diagnostic.
9. **Métriques.** Applicabilité@k jugée, exactitude des citations, erreurs dangereuses, réussite vérifiée parmi actions réellement tentées. Métier : temps jusqu’à une action utile et dommages induits.
10. **Intégration.** Brouillon affiché dans l’incident ; revue humaine obligatoire du candidat et du patch, puis passage aux contrôles BO2.
11. **Difficulté.** Moyenne pour runbooks ; élevée pour génération de correctifs fiables.
12. **Données.** Faible : quelques résolutions de fixture/historiques, pas de corpus d’actions et d’issues représentatif.
13. **Risques.** Réutiliser une correction hors contexte, instruction malveillante dans un log, patch plausible non testé, résolution future. Split par incident et famille de correctif, dates de disponibilité des résolutions strictes.
14. **Dépendances / recouvrement.** 1.07 retrouve, 1.08 constitue les candidats, 2.08 les classe, 2.01 évalue leurs risques. Les fonctions restent distinctes.
15. **MVP / composant.** Oui pour suggestions de runbooks sourcés ; LLM/RAG optionnel. Génération/applications de patch à reporter.
16. **Test minimal / état.** Le code renvoie des résolutions historiques mûres et masque celles sans date ou futures. Il ne génère aucun patch. Tester un runbook compatible, un obsolète et un sans preuve de résultat.
17. **Preuve de réussite.** Revue indépendante confirmant applicabilité et citations, puis résultats d’actions approuvées mesurés en sandbox ; un texte convaincant ne prouve pas la réparation.

## 1.09 — Culprit Commit Detection — secours

1. **Problème / utilisateur.** Réduire le nombre de commits que le développeur doit examiner pour reproduire une régression.
2. **Entrées / instant.** Après échec : plage entre dernier commit sain et premier mauvais, tests reproductibles, diff, code touché, environnement et dépendances figés.
3. **Cible / sortie.** Classement de commits candidats, puis premier commit faisant basculer un test reproductible ; plusieurs causes et commit non testable restent possibles.
4. **Tâche.** Recherche expérimentale déterministe, puis ranking supervisé facultatif.
5. **Algorithmes.** Filtre chemins/stacktrace, puis `git bisect` dans un checkout isolé. Un rang heuristique accélère la recherche sans confirmer la causalité. [Référence Git](https://git-scm.com/docs/git-bisect).
6. **Features.** Chevauchement fichiers/stacktrace, modification de dépendances/configuration, taille du diff, distance au dernier état sain ; pas d’identité du correctif futur.
7. **Collecte / apprentissage.** Traces de bisection et reproductions revues ; conserver commits ignorés et problèmes d’environnement. Éviter de traiter un simple lien ticket-commit comme vérité certaine.
8. **Exemple proposé.** Commits A sain, D mauvais → tester B/C dans la même image → C candidat confirmé seulement si le changement de résultat est reproductible. Aucun tel essai n’a été exécuté ici.
9. **Métriques.** Recall@k/MRR, exactitude des commits confirmés, nombre et durée des builds. Métier : temps d’investigation évité.
10. **Intégration.** Job séparé avec budget, checkout jetable et validation humaine de la reproduction ; aucun changement du dépôt de travail principal.
11. **Difficulté.** Moyenne pour bisect reproductible ; élevée avec tests instables et multiples branches.
12. **Données.** Faible : dépôt disponible, mais pas d’historique annoté de plages et de bisections.
13. **Risques.** Test flaky, caches, résolution de dépendances mobile, merges, régressions non monotones. Grouper plage/incident ; exclure message et diff du futur correctif des features.
14. **Dépendances / recouvrement.** 1.04 vérifie stabilité ; 2.03 propose composants ; 3.02 prédit avant incident, alors que 1.09 investigue après échec.
15. **MVP / composant.** Oui sous périmètre reproductible, composant de plateforme avec contrôle déterministe. Modèle indépendant de ranking seulement plus tard.
16. **Test minimal / état.** `not_implemented`. Proposer une petite branche jetable à régression connue, images figées, oracle de test et cas de commit non testable ; enregistrer chaque essai.
17. **Preuve de réussite.** Le commit injecté est retrouvé avec les reproductions avant/après, sans attribuer aux commits les changements d’environnement ; coût inférieur à l’inspection exhaustive.
