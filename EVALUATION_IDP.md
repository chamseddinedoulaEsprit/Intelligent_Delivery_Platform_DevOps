# Évaluation critique des 27 idées — Intelligent Delivery Platform

> Évaluation historique de la première implémentation. Le dépôt a été modifié depuis. Pour l’état actuel, consulter [la troisième évaluation](EVALUATION_IDP_V3.md). Les constats de code ci-dessous ne doivent pas être appliqués tels quels à la version actuelle.

Évaluation du 2 octobre 2026, à partir du texte joint, du code et du CSV présents dans le dépôt. Aucun pipeline réel n’a été appelé, aucun modèle réentraîné et aucune performance métier mesurée. Les outils proposés ci-dessous ne sont pas présentés comme installés ou connectés.

**Verdict.** Les quatre objectifs métier sont compréhensibles, mais les utilisateurs, décisions opérationnelles, périmètres et critères de succès restent à contractualiser. Le dépôt est un laboratoire de démonstration, pas une validation des 27 solutions. Il faut distinguer des contrôles, des algorithmes de graphe, de la recherche documentaire, de la statistique descriptive et quelques prédictions supervisées. Un agent peut orchestrer ces capacités ; il n’est ni nécessaire pour toutes, ni une preuve de leur qualité.

**Convention de lecture.** « Fait » désigne ce qui figure dans les documents ou le code, ou ce qui a été vérifié localement. « Manque » désigne une information absente des éléments examinés, sans affirmer qu’elle n’existe pas ailleurs. Les utilisateurs, architectures, cibles reformulées, outils et métriques proposés sont des **recommandations à valider**. Aucun bénéfice chiffré n’est supposé acquis.

## 1. Ce que les éléments fournis établissent

| Élément | Faits vérifiables | Conséquence pour l’évaluation |
|---|---|---|
| Texte joint | 27 idées : 15 sélectionnées et 12 de secours, réparties entre BO1 à BO4. Il distingue déjà diagnostic, prédiction, règles et graphes. | Les descriptions sont généralement plus justes que certaines implémentations. |
| `README.md` | Déclare explicitement des données synthétiques et l’absence de connexion aux dépôts/runners. | Les modèles peuvent illustrer une interface, sans démontrer une utilité sur le projet. |
| `data/demo_pipeline_runs.csv` | Vérification directe : 2 000 lignes, 41 colonnes, dont 23 caractéristiques et 18 cibles. Aucun champ vide ni doublon exact de ligne. Aucun identifiant métier ou horodatage. | Pas de split temporel, de regroupement des relances ou de reconstruction des informations disponibles au moment de décision. L’absence de doublons exacts ne garantit pas l’absence de cas apparentés dans de futures données réelles. |
| `generate_demo_csv.py:5`, `model_lab.py:53` | Les cibles sont générées par des formules, seuils et bruit aléatoire à partir des entrées. | Évaluer un modèle ici mesure surtout sa capacité à retrouver le générateur. Ce n’est pas une validation des causes, actions ou événements réels. |
| `data/SCHEMA.md:3` | « Une ligne représente un run de pipeline ou un incident. » | Une unité commune est insuffisante pour un test, un module, une action de remédiation et une livraison multi-pipelines. |
| `model_lab.py:16` | Même liste de 23 caractéristiques pour tous les modèles appris. Aucun texte de log, identifiant de commit, document historique, résultat individuel de test, trace ou action candidate. | Les formulations spécifiques ne sont pas correctement représentées. |
| `model_lab.py:82` et `:106` | Split aléatoire : 22 % de test en démonstration, 20 % depuis CSV. Pas de validation chronologique séparée. | Les scores d’un futur CSV réel seraient susceptibles d’être optimistes. |
| `model_lab.py:106` | Le CSV réel doit avoir toutes les caractéristiques ; les lignes incomplètes sont éliminées ; au moins 40 lignes labellisées sont exigées. | Seuil logiciel arbitraire, pas preuve de suffisance statistique. Éliminer les cas incomplets peut sélectionner les incidents les mieux documentés. |
| `model_lab.py:182`, `index.html` | `confidence` vaut le maximum de `predict_proba`, une fonction de distance ou un score d’anomalie suivant l’objectif. L’interface indique « non calibré ». Les importances sont globales. | Ces scores ne partagent pas la même signification. Une importance globale ne justifie pas la cause d’un incident individuel. |
| `model_lab.py:169` | Contrôles de dépendance, dérive, IaC et rollback fondés sur indicateurs/seuils fournis. | Les scanners, comparateurs et vérificateurs qui produisent les preuves ne sont pas implémentés. |
| `model_lab.py:141` | Graphe JSON, parcours aval et plus long chemin depuis une source. | Base pertinente, mais contrat de graphe et sémantique métier incomplets. |
| `server.py:21` | `/api/train` appelle toujours l’entraînement synthétique ; celui-ci efface les anciens `.joblib`. | Un entraînement de démonstration peut remplacer des modèles réels. Séparer les environnements et rendre les versions immuables avant tout pilote. |

L’inventaire examiné ne contient pas de configuration de pipeline CI/CD réel, de connecteur d’observabilité, de runbook métier ou d’export d’incidents. Les fichiers `.joblib` sont présents ; leur provenance n’a pas été certifiée par inspection de leur contenu. L’avertissement de `predict()` est toujours celui de données synthétiques, même après entraînement CSV : l’interface doit utiliser la provenance effective du modèle.

Deux vérifications ciblées de `graph_result`, sans entraînement ni modification, ont été réalisées :

- Avec deux branches `a→b` de 5 minutes et `c→d` de 70 minutes, la source `a` renvoie 5 minutes. C’est cohérent pour le chemin depuis `a`, mais pas pour le chemin critique de l’ensemble du graphe.
- Avec un cycle `a→b→a`, la cartographie aval inclut `a` dans ses propres nœuds aval. Il faut traiter explicitement le composant source et les cycles. Le calcul du plus long chemin détecte les cycles accessibles depuis sa source, pas ceux de composantes non parcourues.

## 2. Objectifs métier et utilisateurs

| Objectif du texte — fait | Utilisateur proposé — à confirmer | Décision concrète recommandée | Critère métier à définir avant expérimentation |
|---|---|---|---|
| BO1 : réduire le blocage des développeurs | Développeur et ingénieur de plateforme | À qui transmettre l’incident, quelles preuves examiner, quel test relancer ? | Temps entre blocage et reprise effective, temps actif de diagnostic, erreurs d’orientation. Le MTTR seul ne mesure pas nécessairement le blocage du développeur. |
| BO2 : automatisation sûre et explicable | SRE/DevOps d’astreinte, responsable de service | Une action précise respecte-t-elle ses préconditions ? Quelles preuves soutiennent la proposition ? | Actions nuisibles, restaurations confirmées, temps de validation, qualité des justifications. |
| BO3 : réduire les échecs évitables | Responsable de livraison, développeur, référent sécurité | Autoriser, corriger ou examiner un déploiement ? | Incidents post-déploiement, faux blocages, délai ajouté, coût d’examen. « Évitable » nécessite une règle d’adjudication. |
| BO4 : visibilité et prévisibilité | Responsable de livraison, équipe de plateforme | Quelle échéance annoncer et quelle dépendance investiguer ? | Erreur d’estimation, fiabilité des intervalles, dépassements SLA et temps de détection. |

**Manque transversal :** définition du pipeline/livraison, environnement ciblé, équipe propriétaire, volume d’événements, fréquence d’échec, coût d’un faux positif/faux négatif, baseline actuelle et budget d’alertes. L’idée n’est pas pleinement définie tant que personne n’a précisé quelle décision change grâce à sa sortie.

## 3. Évaluation de chaque idée

Les instants ci-dessous sont recommandés et doivent être enregistrés comme `decision_at`. Une cible future est autorisée comme résultat à apprendre, jamais comme entrée disponible à cet instant. « Vérifiable » signifie ici que sa définition peut être proposée ; aucune cible métier réelle n’est vérifiée dans le CSV synthétique.

### BO1 — Diagnostic et blocage des développeurs

**1.01 — Classification des défaillances : conserver, commencer par règles et recherche.**

- **Fait / écart :** le texte vise les logs d’un échec survenu ; le code classe des variables numériques. Les classes mélangent symptôme (`test`) et cause (`code`), qui peuvent coexister.
- **Utilisateur et instant :** développeur/plateforme, dès la fin du job en échec. Entrées disponibles : extrait de log jusqu’à cet instant, étape, commande, environnement et signature d’erreur ; pas le diagnostic final.
- **Cible :** taxonomie annotée par ingénieurs, avec règles de distinction, classe « indéterminé » et éventuellement plusieurs labels ; distinguer étape en échec et cause confirmée.
- **Prototype / outils / sortie :** extraction et masquage des logs, signatures déterministes, index textuel ; catégorie proposée, passages cités et abstention. Un classificateur TF-IDF linéaire ne se justifie qu’après collecte d’annotations. Un ingénieur valide la catégorie.
- **Validation :** accord entre annotateurs, précision/rappel par classe, macro-F1, qualité à taux d’abstention donné ; métier : temps de triage et mauvaises orientations. **Manque :** logs, annotations, taxonomie arbitrée. Ne pas utiliser des notes de résolution comme entrée.

**1.02 — Échec avant exécution : apprentissage supervisé envisageable, pas démontré.**

- **Fait / écart :** la cible synthétique est un seuil de risque ; le code reçoit notamment durée et gravité d’incident.
- **Utilisateur et instant :** développeur, juste avant lancement d’un run identifié. Entrées : diff/commit, définition CI, versions résolues déjà disponibles, état du runner et historique arrêté avant lancement. Ni logs, ni durée finale, ni relances de ce run.
- **Cible :** état terminal du run selon contrat : échec technique ou fonctionnel ; annulation, timeout et skip traités explicitement. Un commit peut réussir dans un environnement et échouer dans un autre.
- **Prototype / sortie :** taux historique conditionnel et régression logistique, puis modèle plus complexe uniquement s’il apporte un gain ; probabilité d’échec et contexte de décision. Conseiller, sans supprimer automatiquement les exécutions jugées risquées.
- **Validation :** aire sous la courbe précision-rappel, rappel à budget d’avertissements fixé, Brier et courbe de calibration ; métier : investigations utiles, temps perdu en faux avertissements. **Manque :** résultats réels, snapshots pré-run et population complète des runs, réussites comprises.

**1.03 — MTTR : reformuler en durée de résolution avec censure.**

- **Fait / écart :** le code régresse une durée issue d’une formule ; aucun incident ouvert ni timestamp de résolution n’est représenté. MTTR est une moyenne agrégée, tandis que l’idée estime une durée individuelle.
- **Utilisateur et instant :** SRE à la détection ; éventuellement nouvelle estimation à des instants de suivi définis. Entrées : contexte et gravité connus à cet instant, équipe disponible, charge et âge de l’incident.
- **Cible :** temps entre détection et restauration vérifiée ; incidents ouverts censurés à la date d’extraction. Distinguer restauration, clôture administrative et correction définitive. Les incidents liés doivent partager un identifiant de groupe.
- **Prototype / sortie :** courbes de survie par catégorie, puis modèle de survie si nécessaire ; probabilités de résolution par horizon et quantiles lorsqu’ils sont estimables. SRE valide les horloges et l’usage dans les communications.
- **Validation :** Brier dépendant du temps avec traitement de la censure, concordance et calibration par horizon ; erreur de durée sur résolus seulement en complément ; métier : précision des engagements et temps de blocage. **Manque :** incidents ouverts, événements, dates, motifs de clôture.

**1.04 — Tests instables : analyse de répétitions avant classificateur.**

- **Fait / écart :** `retries >= 2` produit la cible synthétique. Cela ne prouve aucune instabilité ; une panne persistante peut entraîner des relances.
- **Utilisateur et instant :** développeur/QA, après plusieurs exécutions d’un même test et artefact dans des conditions comparables.
- **Entrées / cible :** identifiant du test, commit, image, dépendances, seed, ordre, runner et résultat par tentative. Un passage échec→succès sans changement pertinent constitue un signal ; une revue/reproduction contrôlée confirme l’instabilité. Séparer test instable et infrastructure instable.
- **Prototype / outils / sortie :** rapports de tests, agrégation par test/commit/environnement, taux et intervalles ; liste de suspects et historique. Relances plafonnées ; quarantaine décidée par le propriétaire du test.
- **Validation :** précision des suspects confirmés, rappel sur un jeu revu, coût des relances ; métier : faux échecs évités et durée CI ajoutée. **Manque :** résultats individuels répétés et contexte. Corriger le biais de sélection : seuls les tests déjà suspects sont souvent relancés.

**1.07 — Incidents similaires : recherche d’information, pas prédiction.**

- **Fait / écart :** voisins les plus proches sur 23 nombres ; sortie d’indices de lignes sans dossier incident, log ou résolution.
- **Utilisateur et instant :** développeur/SRE au diagnostic, avec logs et contexte disponibles. Corpus limité aux documents accessibles à cet instant ; les résolutions ultérieures de cas historiques ne doivent pas être rétroactivement visibles.
- **Prototype / outils / sortie :** index lexical sur erreurs, runbooks et incidents résolus ; top-k avec identifiant, date, extraits, environnement et liens. Embeddings seulement si la recherche lexicale est insuffisante. Ingénieur juge la pertinence et la compatibilité du cas retrouvé.
- **Validation :** Recall@k, nDCG@k sur jugements humains et taux de résultats obsolètes ; métier : délai d’accès à une piste utile. **Manque :** corpus daté/versionné, permissions et jugements. Aucun score de similarité ne prouve une cause commune.

**1.09 — Commit fautif : classement de candidats et reproduction.**

- **Fait / écart :** classification binaire d’une ligne, sans commits candidats ni diff ; ne peut pas produire le classement annoncé.
- **Utilisateur et instant :** développeur après échec, entre dernier état sain et premier état défaillant, avec historique Git et runs connus.
- **Cible :** commit introduisant une régression reproduite dans un environnement maîtrisé ; labels issus d’un bisect confirmé, d’un revert contrôlé et d’une revue. Le simple lien bugfix→commit n’est pas une preuve suffisante.
- **Prototype / outils / sortie :** filtrer les candidats par fichiers/étapes concernés, afficher les preuves et proposer un `git bisect` dans un environnement isolé. L’ingénieur autorise les exécutions et confirme le résultat ; pas d’accusation automatique d’un auteur.
- **Validation :** rang du commit confirmé, Recall@k et nombre de reproductions nécessaires ; métier : délai de diagnostic. **Manque :** historique sain/échec, diffs, reproductions. Les pannes externes peuvent n’avoir aucun commit fautif.

**1.08 — Correctif : recherche guidée et conseil sourcé.**

- **Fait / écart :** le code choisit l’une de quelques actions synthétiques selon des indicateurs ; il ne consulte ni runbooks ni incidents.
- **Utilisateur et instant :** ingénieur pendant diagnostic. Entrées : incident actuel, preuves, versions, contraintes et documentation disponible à cet instant.
- **Cible / prototype :** pas de label unique obligatoire pour démarrer. Retrouver des procédures applicables et proposer une action avec source, préconditions, effets attendus, risques et vérification. Index documentaire et gabarits suffisent ; génération de texte optionnelle.
- **Humain :** validation de l’applicabilité, puis décision d’exécution distincte. Conserver les recommandations rejetées et leur motif, sans les considérer automatiquement fausses.
- **Validation :** recommandations étayées, applicables et dangereuses sur revue experte ; métier : temps de recherche et résolution vérifiée. **Manque :** runbooks versionnés, correctifs validés et résultats. Une action ayant précédé la restauration n’est pas nécessairement sa cause.

### BO2 — Actions et diagnostic explicable

**2.01 — Risque/confiance d’action : définir une action et deux résultats distincts.**

- **Fait / écart :** classes `low/medium/high` issues du risque synthétique, sans identifiant/type d’action. La confiance dans une classe n’est pas la probabilité qu’une action restaure le service sans dommage.
- **Utilisateur et instant :** opérateur avant une action candidate précise. Entrées : action, cible, paramètres, blast radius, état courant, préconditions et historique antérieur d’actions comparables.
- **Cibles :** restauration dans un horizon défini et dommage/effet indésirable dans un autre horizon défini. Une action efficace peut être dangereuse ; ne pas fusionner les deux.
- **Prototype / sortie :** contrôles explicites d’éligibilité, puis statistiques par famille d’action ; si historique adéquat, deux probabilités calibrées avec support et abstention. Validation par responsable du service, aucune exécution automatique dans le premier pilote.
- **Validation :** Brier, log-loss, fiabilité par tranche et rappel des dommages ; métier : dommages, restaurations, coût d’examen. **Manque :** actions tentées, paramètres, résultats et politique de sélection. Les actions non tentées n’ont pas de résultat contrefactuel observable.

**2.02 — Explication de cause racine : dossier de preuves, pas classificateur de cause.**

- **Fait / écart :** sortie catégorielle, sans récit ni lien vers une preuve. Les importances globales ne sont pas une explication causale.
- **Utilisateur et instant :** SRE lors du diagnostic ; distinguer rapport provisoire et postmortem après investigation.
- **Entrées / cible :** chronologie de logs/métriques/traces, changements et résultats d’investigation disponibles. Au moment initial, produire des hypothèses ; une cause confirmée nécessite des éléments supplémentaires, idéalement reproduction ou intervention contrôlée.
- **Prototype / outils / sortie :** assembler une chronologie citée, observations, hypothèses concurrentes, éléments manquants et prochaine vérification. Gabarit déterministe, requêtes d’observabilité et recherche documentaire ; génération optionnelle. SRE valide chaque affirmation et la conclusion.
- **Validation :** couverture des affirmations par preuves, erreurs factuelles, qualité de l’incertitude et accord expert ; métier : temps de constitution du dossier. **Manque :** télémétrie corrélée et postmortems. Éviter le mot « cause confirmée » pour une simple anomalie.

**2.03 — Localisation : classement de composants, graphe et télémétrie.**

- **Fait / écart :** noms de composants imposés par formules, sans traces ni graphe réel.
- **Utilisateur et instant :** SRE après alerte, avec fenêtres de télémétrie arrêtées au diagnostic et topologie versionnée.
- **Cible :** composant initiateur confirmé par revue, éventuellement multiple ou inconnu ; distinguer initiateur et composants affectés.
- **Prototype / outils / sortie :** dépendances, changements récents, anomalies locales et traces pour classer quelques composants, avec observations contradictoires. Requêtes métriques/logs/traces et parcours de graphe ; supervisé seulement avec labels fiables. Ingénieur confirme par investigation.
- **Validation :** Recall@k, rang et précision des composants confirmés ; métier : temps de localisation et équipes sollicitées inutilement. **Manque :** horloges synchronisées, traces, ownership, labels. Un service aval bruyant peut être victime d’une panne amont.

**2.07 — Simulation à blanc : environnement et outils, supprimer la prétention de simulation du classificateur.**

- **Fait / écart :** un modèle prédit un booléen synthétique ; aucune action n’est réellement simulée.
- **Utilisateur et instant :** opérateur avant exécution, avec action exacte, version d’environnement, plan et snapshots de données autorisés.
- **Prototype / outils / sortie :** commencer par un plan de changements, validation de configuration, puis essais sur environnement éphémère si nécessaire. Renvoyer changements prévus, contrôles exécutés, effets non testés et divergences connues. Un plan Terraform décrit des changements ; il ne reproduit pas le comportement complet d’une application.
- **Cible / humain :** pas de cible ML nécessaire ; observation des résultats de l’essai, puis comparaison aux actions réelles autorisées. L’opérateur valide le périmètre et les limites de fidélité.
- **Validation :** écart simulation/réalité par effet, couverture des effets et préconditions, effets inattendus ; métier : problèmes découverts avant action et coût de simulation. **Manque :** environnement isolé, scénarios, règles de fidélité. Un essai réussi ne garantit pas la sûreté en production.

**2.06 — Succès du rollback : différer le modèle, commencer par 3.12.**

- **Fait / écart :** label synthétique calculé à partir de disponibilité, test et compatibilité du schéma ; aucun résultat de rollback observé.
- **Utilisateur et instant :** SRE avant retour vers une version précise. Entrées : artefact cible, changements de schéma/données, dépendances externes, état de l’incident et essais connus auparavant.
- **Cible :** service restauré selon critères de santé pendant une fenêtre définie, avec effets secondaires évalués séparément. Une réussite procédurale n’est pas une restauration métier.
- **Prototype / sortie :** checklist 3.12 et dossier d’essai ; n’ajouter une probabilité que si rollbacks comparables réussis et échoués sont enregistrés. Approbation SRE obligatoire.
- **Validation :** calibration, précision des pronostics favorables, dommages ; métier : temps de restauration et tentatives aggravantes. **Manque :** historique d’actions et cas échoués. Biais : les situations jugées les plus risquées ne font souvent jamais l’objet d’un rollback.

**2.11 — Validations humaines : journal de feedback avant apprentissage.**

- **Fait / écart :** acceptation synthétique déterminée par le risque. Rien ne représente motif, recommandation affichée, identité de version ou résultat final.
- **Utilisateur et instant :** ingénieur lorsqu’une suggestion est présentée, puis retour différé après observation du résultat.
- **Cible :** pertinence/applicabilité et résultat vérifié, distincts de l’acceptation. Rejet par manque d’autorisation, urgence ou indisponibilité ne signifie pas mauvaise proposition.
- **Prototype / outils / sortie :** journal des propositions affichées, acceptées, rejetées ou ignorées, contexte, motifs et résultats ; tableau d’audit. Apprentissage de classement plus tard ; pas de renforcement en production sur une récompense d’acceptation seule.
- **Validation :** complétude des feedbacks, taux de revue, utilité experte et résultats ; métier : charge de validation et pertinence future. **Manque :** exposition, motifs, résultats. Les exemples relus sont sélectionnés ; ne pas généraliser leur qualité à toutes les suggestions.

### BO3 — Contrôles avant déploiement

**3.01 — Risque pré-déploiement : distinguer explicitement de 1.02.**

- **Fait / écart :** classes de risque issues du même score synthétique que 1.02. Pas de résultat opérationnel ni horizon dans les classes.
- **Utilisateur et instant :** responsable de livraison juste avant déploiement, après les tests déjà exécutés. Ces résultats peuvent être autorisés ici, même s’ils seraient interdits pour 1.02 avant ces tests.
- **Cible :** incident imputé au déploiement dans un horizon contractuel, ou échec technique du déploiement ; garder rollback comme événement distinct, car il peut être préventif. Préférer un résultat observé à un label vague « high ».
- **Prototype / sortie :** gate déterministe sur préconditions, puis score consultatif sur observations réelles ; probabilité, facteurs observés et abstention. Responsable de livraison valide ; pas de blocage ML initial.
- **Validation :** PR-AUC, calibration, incidents détectés à budget d’examens fixé ; métier : faux blocages, délai ajouté et incidents revus comme évitables. **Manque :** déploiements, versions, incidents associés, horizons. Si la cible est simplement le statut du pipeline, fusionner avec 1.02.

**3.02 — Défaut par module : cible d’attribution à construire.**

- **Fait / écart :** aucune ligne n’identifie un module ; la cible combine taux d’échec, volume de changements et taux de tests en échec.
- **Utilisateur et instant :** développeur/reviewer avant déploiement, pour chaque module touché ; caractéristiques historiques calculées uniquement sur le passé.
- **Cible :** défaut confirmé attribué au module dans une fenêtre définie, avec preuve et délai d’observation. « Pas de bug connu » avant fin de fenêtre ne vaut pas « aucun défaut ».
- **Prototype / sortie :** carte des modules modifiés, tests associés et antécédents ; priorisation de revue, puis classement supervisé si attribution fiable. Reviewer valide ; ne pas cibler les auteurs.
- **Validation :** rappel des modules défectueux à effort de revue fixé, calibration et performance par taille ; métier : défauts trouvés et effort de revue. **Manque :** module_id, tickets, attribution et exposition. Complexité et fréquence de changements peuvent refléter l’importance du module, pas sa mauvaise qualité.

**3.03 — Dépendance vulnérable : contrôle déterministe à conserver.**

- **Fait / écart :** `dependency_alert` déclenche une règle ; aucun paquet, version, advisory ou SBOM n’est inspecté.
- **Utilisateur et instant :** développeur/référent sécurité après résolution des dépendances, avant publication ou déploiement.
- **Entrées / résultat vérifiable :** lockfile/SBOM de l’artefact, écosystème, versions et base d’advisories datée. Vérifier la correspondance paquet-version-plage affectée ; distinguer vulnérabilité connue, exploitabilité effective et règle de blocage.
- **Prototype / outils / sortie :** scanner compatible SBOM/manifestes et OSV, règles de sévérité/politique ; advisory cité, dépendance transitive, version et décision `bloquer/revoir/autoriser` avec état du scan. Référent sécurité valide exceptions, durée et justification.
- **Validation :** correspondances sur cas de référence, faux positifs, couverture et fraîcheur du scan ; métier : exposition connue et faux blocages. **Manque :** inventaire et politique. Base indisponible ou scan absent doit produire « inconnu », pas « sain ».

**3.04 — Dérive : comparaison déterministe de deux états.**

- **Fait / écart :** seuil `env_delta > 0.2` ou booléen, sans configuration attendue/réelle.
- **Utilisateur et instant :** plateforme, périodiquement ou avant déploiement, après collecte de l’état observé.
- **Entrées / cible :** référence Git/IaC versionnée, état réel daté, liste des changements approuvés et propriétés ignorées. Pas de cible ML : des différences vérifiables, puis adjudication de leur danger.
- **Prototype / outils / sortie :** normalisation et diff champ par champ ; drift non autorisé, propriétaire et référence. Comparateur d’état IaC/configuration ; validation humaine des écarts et de la nouvelle référence.
- **Validation :** précision/rappel sur dérives injectées, bruit et latence ; métier : durée de dérive non autorisée et charge d’alertes. **Manque :** snapshots et règles d’approbation. Une nouvelle référence erronée peut masquer une dérive ; une différence autorisée ne justifie pas une remédiation.

**3.05 — Mauvaise configuration IaC : scanner et politiques.**

- **Fait / écart :** contrôle d’indicateurs `iac_risk/sensitive_files`, sans lecture IaC ni plan.
- **Utilisateur et instant :** développeur/reviewer sur proposition de changement, avant application.
- **Entrées / résultat :** fichiers IaC, variables résolues accessibles, modules et plan ; violations identifiables de politiques explicites. Les valeurs non résolues doivent être signalées.
- **Prototype / outils / sortie :** scanner IaC tel que Checkov ou moteur de politiques choisi après vérification de compatibilité ; fichier/ressource/règle/preuve et correction proposée. Référent plateforme/sécurité arbitre exceptions. Éviter l’application automatique d’un plan issu du diagnostic.
- **Validation :** fixtures de configurations fautives/saines, couverture des règles, faux positifs ; métier : configurations dangereuses arrêtées et délai de revue. **Manque :** IaC réel, règles applicables et gestion des exceptions. Pas de besoin ML démontré.

**3.12 — Préparation au rollback : checklist attestée.**

- **Fait / écart :** trois booléens déclenchent `READY_FOR_REVIEW`. L’état de l’environnement, l’identité d’artefact et la date des preuves ne sont pas vérifiés.
- **Utilisateur et instant :** responsable de livraison avant déploiement et SRE avant rollback ; les préconditions peuvent changer entre ces moments.
- **Prototype / entrées / sortie :** vérifier artefact exact et disponible, procédure et essai datés, compatibilité des données, dépendances, droits et critères de santé ; état de chaque condition et preuves, puis `prêt/non prêt/inconnu`. Outils de registre, inventaire, inspection de migrations et essais isolés.
- **Humain :** propriétaire du service et responsable des données valident ce que le contrôle ne sait pas prouver. Une sauvegarde ou compatibilité déclarée doit être vérifiée.
- **Validation :** couverture des préconditions, faux « prêts », preuves expirées ; métier : rollbacks impossibles découverts avant déploiement et temps de préparation. **Manque :** artefacts, migrations, essais et règles de validité. Ne pas convertir cette checklist en probabilité de restauration.

**3.06 — Lacunes de tests : analyse du diff et de couverture.**

- **Fait / écart :** cible issue d’un seuil global de couverture ou de taux d’échec ; ne représente pas la couverture des changements.
- **Utilisateur et instant :** reviewer après exécution de la suite pertinente, avant merge/déploiement.
- **Entrées / résultat :** diff, couverture lignes/branches du run, carte tests→modules et exigences. Identifier changements exécutables non couverts ou exigences non testées ; pas de label ML nécessaire au départ.
- **Prototype / outils / sortie :** joindre diff et rapport de couverture, présenter fichiers/lignes/branches et tests absents ; QA/reviewer valide exclusions et pertinence. Mutation testing ciblé peut compléter plus tard si coût acceptable.
- **Validation :** détection de trous sur exemples revus, exactitude de la jointure et faux signalements ; métier : revue utile et coût CI. **Manque :** rapports détaillés et mapping. Couverture d’une ligne ne prouve pas la force des assertions ; ne pas prétendre prédire un défaut à partir du seul pourcentage.

### BO4 — Prévisibilité et dépendances

**4.01 — Délais de livraison : prévision probabiliste contextualisée.**

- **Fait / écart :** régression de durée dépendant de `duration_min`, défini comme durée du run/déploiement ; aucun intervalle ni progression de tâches.
- **Utilisateur et instant :** responsable de livraison au lancement, puis à des checkpoints définis. Entrées : DAG/version, tâches terminées avec durées observées, temps déjà écoulé et état courant ; jamais durée finale des tâches encore ouvertes.
- **Cible :** fin de livraison vérifiée ; durée restante `finished_at - decision_at`, avec statut des annulations et livraisons ouvertes. Définir si validation humaine, attente de release et monitoring appartiennent au périmètre.
- **Prototype / outils / sortie :** médianes/quantiles historiques par type de tâche, calcul du graphe et simulation des durées/queues ; ETA avec intervalle, hypothèses et fraîcheur. Responsable valide le calendrier et les contraintes.
- **Validation :** MAE, perte quantile, couverture et largeur des intervalles ; métier : fiabilité des dates annoncées. **Manque :** événements de livraison/tâches, capacités, graphe. Les contraintes de ressources peuvent ajouter des délais au simple chemin critique.

**4.02 — Propagation du risque : graphe et scénarios avant régression.**

- **Fait / écart :** le code régresse `downstream_count × risk + bruit`, sans graphe ; des valeurs négatives sont possibles. L’unité de « propagation » n’est pas définie.
- **Utilisateur et instant :** plateforme/responsable de livraison à l’observation d’un retard/échec amont.
- **Entrées / cible :** graphe daté avec sens, type de dépendance et statut aval. Définir une sortie mesurable : blocage observé, temps de retard supplémentaire ou non-respect d’échéance, plutôt qu’un risque générique. Distinguer dépendance bloquante, optionnelle, cache et artefact déjà disponible.
- **Prototype / outils / sortie :** parcours des dépendances et recalcul d’échéance sous scénario, avec hypothèses ; ingénieur valide les liens et dépendances actives. Pas de multiplication de probabilités sans modèle de dépendance justifié.
- **Validation :** précision des aval réellement bloqués, erreur des retards et calibration si probabilité ajoutée ; métier : anticipations utiles. **Manque :** événements multi-pipelines et graphe. Les incidents amont/aval peuvent partager une cause externe plutôt que se causer mutuellement.

**4.03 — Anomalies précoces : détecteur de signaux, promesse d’incident à démontrer.**

- **Fait / écart :** IsolationForest sur lignes synthétiques, `contamination=.12`, sans chronologie ou saisonnalité. 12 % n’est pas un taux d’incident observé. Son score n’est pas une probabilité de panne.
- **Utilisateur et instant :** plateforme/SRE à chaque fenêtre de monitoring ; entrées exclusivement collectées jusqu’à la fin de cette fenêtre.
- **Cible / prototype :** pas de cible nécessaire pour produire une anomalie ; pour revendiquer la précocité, relier ensuite alertes et incidents futurs selon horizon/matching définis. Démarrer par quantiles ou seuils robustes par heure/jour/type de pipeline, persistance et déduplication ; séries métriques et moteur d’alertes.
- **Sortie / humain :** signal anormal, baseline, ampleur, contexte et prochaine vérification ; SRE juge l’actionnabilité.
- **Validation :** précision des épisodes d’alerte, rappel d’incidents, délai d’avance, alertes par jour et disponibilité des mesures ; métier : charge d’astreinte et incidents détectés utilement. **Manque :** séries datées et journal d’incidents. Une dérive peut être un changement de charge attendu.

**4.04 — Comportements à grande échelle : analytique descriptive.**

- **Fait / écart :** KMeans à quatre clusters sur données synthétiques ; ni échelle observée, ni population, ni justification du nombre de groupes.
- **Utilisateur et instant :** responsable de plateforme lors d’une revue périodique, sur une période clôturée explicitement.
- **Entrées / résultat :** événements normalisés de pipelines identifiés, référentiel équipes/projets et indicateurs comparables. Pas de cible d’incident ; produire distributions, tendances et segments intelligibles.
- **Prototype / outils / sortie :** agrégations SQL/pandas et tableau de bord par type de pipeline ; clustering facultatif après démonstration d’un usage. Responsable valide comparabilité et interprétation des groupes.
- **Validation :** qualité/complétude des données, stabilité et interprétabilité des groupes ; silhouette seulement comme complément, jamais comme preuve métier. Métier : problèmes systémiques identifiés et actions suivies. **Manque :** population réelle, période et décisions. Contrôler les effets de composition : davantage de pipelines longs peut modifier une moyenne sans dégradation de chaque pipeline.

**4.05 — Dépassement SLA : dériver de 4.01 si même périmètre.**

- **Fait / écart :** cible issue de durée, relances et incidents synthétiques ; pas de contrat SLA versionné ou checkpoint.
- **Utilisateur et instant :** responsable de livraison avant échéance, à des instants de suivi définis.
- **Entrées / cible :** SLA applicable, début, pauses autorisées, progression et contexte à l’instant ; dépassement observé selon la même règle. Après échéance, signaler un dépassement constaté, pas une prédiction.
- **Prototype / sortie :** à partir d’une distribution de fin validée par 4.01, calculer `P(fin > échéance)` ; sinon baseline historique. Probabilité, marge et motifs. Responsable valide actions d’escalade et budget d’alertes.
- **Validation :** Brier, calibration, PR-AUC, rappel à budget fixé et délai d’avance ; métier : dépassements anticipés et escalades inutiles. **Manque :** règles SLA, horloges et événements. Les livraisons ouvertes avant l’échéance ne sont pas encore labellisables comme conformes.

**4.09 — Chemin critique : algorithme de graphe à conserver et corriger.**

- **Fait / écart :** plus long chemin depuis une source ; repli sans graphe sur `duration × nombre de dépendances`. Ce repli ne calcule pas un chemin critique. Les nœuds d’arcs absents reçoivent implicitement une durée par défaut.
- **Utilisateur et instant :** responsable de livraison à la planification ou lors d’une mise à jour, avec graphe complet/versionné et durées prévues ou restantes.
- **Prototype / outils / sortie :** validation de tous les nœuds, arcs, durées finies non négatives et absence de cycles ; tri topologique, dates au plus tôt/plus tard, marges et chemins critiques. Pour plusieurs débuts/fins, utiliser source/puits virtuels. Retour « données insuffisantes » sans graphe valide.
- **Humain / validation :** responsable confirme précédences, étapes optionnelles et contraintes de capacité ; exactitude sur DAG de référence, branches parallèles, cycles et nœuds manquants ; métier : dépendances retardantes identifiées. **Manque :** graphe réel et sens des liens. Le CPM classique suppose des ressources non contraignantes ; il ne suffit pas à estimer les queues de runners.

**4.10 — Impact d’incident : atteignabilité potentielle, confirmation séparée.**

- **Fait / écart :** parcours aval, sans ownership ; les nœuds sont décrits comme « impactés » alors qu’ils sont seulement atteignables. Sans graphe, le code restitue un compteur fourni.
- **Utilisateur et instant :** SRE au diagnostic ; entrées : source, topologie de dépendances versionnée, type de liens, états courants et propriétaires.
- **Prototype / outils / sortie :** parcours de graphe avec filtrage des dépendances actives ; services/pipelines potentiellement affectés, chemins de dépendance, équipes et observations confirmant ou infirmant l’impact. Ne pas inclure la source comme son propre aval ; gérer les cycles et composants fortement connexes.
- **Humain / validation :** propriétaires confirment l’impact ; exactitude des parcours, précision/rappel des impacts revus et fraîcheur de l’ownership ; métier : délai d’évaluation du périmètre et équipes sollicitées à tort. **Manque :** topologie/ownership et effets observés. Une dépendance accessible peut être protégée par cache, redondance ou circuit breaker.

## 4. Fuites de données, causalité et chevauchements

**Fuites temporelles à empêcher.** Le code ne sépare pas les caractéristiques par objectif. Dans un CSV réel, `duration_min` est une fuite pour 1.02 si c’est la durée finale du run. `severity` est une fuite si attribuée après l’incident futur. `retries`, `test_fail_rate`, `coverage_pct`, `error_rate`, `config_drift` ou `rollback_tested` sont autorisés seulement si leur valeur et leur provenance sont connues à l’instant concerné. Un état courant de service peut être connu avant un nouveau run ; son taux d’erreur futur ne l’est pas. Ces champs ne sont donc pas tous interdits partout : il faut un contrat par usage.

Les historiques (`module_failure_rate`, `deploy_failures`, taux de tests) doivent être calculés avec des événements antérieurs, dont le résultat était déjà connu. Un aggregate recalculé sur toute la période, même nommé « historique », fuit le futur. Les notes de résolution, causes confirmées et actions finales ne doivent pas apparaître dans les entrées du diagnostic initial. Les mêmes livraisons à plusieurs checkpoints, relances d’un commit et fragments d’un incident ne doivent pas être répartis au hasard entre les jeux.

Le CSV synthétique n’a pas de temporalité réelle : on ne peut pas y constater une fuite historique précise. Le risque est démontré par le contrat des champs et l’absence de mécanisme de coupure dans le code ; la présence de futurs résultats dans un jeu réel reste à auditer.

**Causalité.** Les formules synthétiques ne démontrent pas qu’un grand diff cause un échec, qu’une anomalie localise son origine ou qu’une action acceptée restaure un service. Une amélioration après action peut venir d’une autre action, d’une panne externe résolue ou du temps écoulé. Pour la remédiation, journaliser actions simultanées et chronologie, et faire adjudication humaine ; ne pas entraîner sur des succès attribués automatiquement. Un score associatif peut aider à prioriser, sans justifier une intervention automatique.

**Chevauchements à résoudre.**

| Idées | Recommandation |
|---|---|
| 1.01, 2.02, 2.03, 1.09 | Une chaîne de diagnostic : catégorie de symptôme, hypothèses sourcées, composants puis commits candidats. Partager les preuves, garder des sorties et validations distinctes. |
| 1.07, 1.08, 2.02 | Un corpus/index commun, avec trois usages : retrouver, proposer une procédure, expliquer les observations. |
| 1.02 et 3.01 | Distinguer instant et cible : résultat CI pré-run versus incident de déploiement après tests. Fusionner si même unité, même instant et même résultat. |
| 2.01 et 2.06 | Le rollback est une famille d’action spécifique, avec préconditions propres ; pas deux scores génériques identiques. |
| 3.12 et 2.07 | La première vérifie la préparation ; la seconde exécute un essai ou plan limité. Aucun des deux ne constitue une garantie probabiliste de restauration. |
| 3.02 et 3.06 | Priorisation d’un module versus faits de couverture de son changement. La couverture peut être une entrée datée, pas une définition automatique de défaut. |
| 4.01, 4.05, 4.09 | Graphe/durées → distribution de fin → risque de dépassement de l’échéance. Une seule source cohérente de prévisions si périmètres identiques. |
| 4.02, 4.10 et 2.03 | Un graphe commun ; effet temporel aval, périmètre potentiellement affecté et composant initiateur restent trois questions différentes. |
| 4.03 et 4.04 | Même collecte possible, mais alerte temporelle et analyse descriptive ne se valident pas avec les mêmes métriques. |

**Hypothèses non démontrées :** historique suffisant et représentatif ; labels reproductibles ; causes généralement uniques ; graphe actuel ; résolution liée à l’action ; répétitions de tests comparables ; distribution stable ; documents exploitables et autorisés ; existence de SLA opérationnels ; simulation représentative ; tolérance des utilisateurs aux alertes. Chacune exige une mesure ou une revue avant développement du modèle concerné.

## 5. Prototype minimal recommandé

Commencer par **un type de pipeline et une équipe**, périmètre à choisir avec les propriétaires, en observation sans décision automatique. Ne pas entraîner 27 modèles sur une table unique. Le premier lot recommandé est : collecte correcte, triage 1.01, recherche 1.07 si corpus disponible, analyse de couverture 3.06 si rapports disponibles, puis contrôles 3.03/3.05/3.12 selon les artefacts réellement présents. Les algorithmes 4.09/4.10 viennent ensuite si le graphe est maintenu. Les prédictions 1.02, 3.01, 2.01/2.06 attendent des labels réels.

**Entrées et collecte proposées :** exports/API CI en lecture seule, événements de job et timestamps, Git et lockfiles, logs nettoyés, rapports de tests/coverage ; ensuite documents/incidents, état de configuration et graphe lorsque accessibles. Choisir le fournisseur CI réellement utilisé ; aucun fournisseur n’est établi par le dépôt.

**Sortie commune :** identifiant de run/incident, objectif, `decision_at`, observations et leur date de disponibilité, résultat proposé, preuves citables, statut « inconnu » si informations insuffisantes, version de règle/modèle/index, limites et décision humaine. Séparer `probabilité d’événement`, `score de similarité`, `score d’anomalie` et `résultat de contrôle` au lieu d’un champ `confidence` commun ambigu.

**Outils minimaux :** Python/pandas pour import et agrégation, stockage local structuré adapté au pilote, index textuel pour les documents, parseurs de rapports CI, scanner de dépendances et de règles IaC selon formats réels. Le scikit-learn existant suffit pour les premières baselines supervisées, si justifiées. Versionner données, règles, modèles et évaluations ; un registre complexe n’est pas un préalable au premier pilote local.

**Agent optionnel :** un orchestrateur peut sélectionner les outils en lecture seule : récupérer un run, extraire ses erreurs, rechercher des cas, consulter un graphe et assembler un dossier. Un workflow déterministe suffit tant que les étapes sont fixes. Si un agent génératif est ajouté, traiter les logs/documents comme données non fiables, limiter ses outils, conserver la trace des appels et exiger des preuves pour les affirmations. Il ne peut ni autoriser lui-même une action ni contourner les gates.

**Validations humaines :** développeur pour catégorie/test/commit, SRE pour hypothèses de diagnostic et actions, référent sécurité pour exceptions, responsable de livraison pour SLA et règles de passage. Adjudication à deux personnes sur un échantillon ambigu pour mesurer l’accord ; labels « inconnu » conservés. Recommandation, acceptation et résultat sont trois événements distincts.

## 6. Évaluation temporelle et métriques

**Contrat de données préalable.** Créer des tables liées plutôt qu’une ligne « run ou incident » : runs et tentatives ; exécutions de tests ; livraisons/tâches ; incidents et événements ; actions candidates/tentées ; recommandations et décisions ; modules/versions ; documents et versions de graphe. Pour chaque usage, conserver `entity_id`, `decision_at`, `event_at`, `available_at`, `label_at`, version/provenance et identifiants de groupe. `available_at` compte aussi le retard de collecte. Ce schéma est recommandé, pas présent dans le CSV.

**Split proposé, sans dates inventées :**

1. Identifier trois périodes contiguës : passé pour entraînement, période ultérieure pour validation, période la plus récente pour test final. Leur durée dépend du volume, de la rareté des événements, des horizons de labels et des changements d’environnement ; aucun ratio universel ne garantit leur qualité.
2. À chaque date de construction du modèle, n’utiliser que des caractéristiques et labels déjà disponibles. Pour un incident futur à horizon H, exclure du train les exemples dont le résultat n’était pas observable à cette date. Pour la survie, censurer selon la date réellement connue, sans compléter les incidents par leurs résolutions futures.
3. Regrouper les checkpoints d’une livraison, fragments d’incident et relances apparentées pour éviter des copies d’un même événement dans plusieurs jeux. Les groupes traversant une frontière sont purgés ou exclus du jeu concerné suivant une règle documentée ; ne pas déplacer des observations futures dans le train pour conserver un groupe.
4. Ajouter une purge/zone d’écart si les fenêtres de cible ou événements partagés chevauchent la frontière. Sa durée se justifie par l’horizon et la dépendance entre observations. Une fenêtre de features utilisant un passé déjà connu n’est pas, à elle seule, une fuite.
5. Ajuster imputations, normalisation, vocabulaire, embeddings adaptés au corpus, clusters, seuils et hyperparamètres sur train uniquement. Choisir les seuils et calibrer sur des blocs chronologiques de validation réservés ou avec prédictions hors échantillon temporelles. Le test demeure intact.
6. Faire plusieurs validations à origine glissante/expansive, puis un test final unique. `TimeSeriesSplit` est un outil possible, mais ne gère pas automatiquement groupes, maturité des labels ou fenêtres métier ; ses comparaisons de durée supposent notamment des observations régulièrement espacées. Pour les runs irréguliers, préférer des frontières par dates explicites.
7. Pour la recherche, reconstruire l’index de documents et leurs versions disponibles à chaque requête de test. Retirer les copies de l’incident interrogé ; un ancien incident distinct est une référence légitime. Pour advisories/règles/graphes, utiliser les versions connues à la date du replay.
8. Tester séparément, si l’objectif l’exige, la généralisation à un projet/module/équipe absent de l’entraînement. Ne pas confondre ce test avec le test temporel sur des pipelines familiers.

La validation temporelle et la calibration sur observations indépendantes du fit sont cohérentes avec les documentations officielles [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) et [calibration scikit-learn](https://scikit-learn.org/stable/modules/calibration.html). Brier et log-loss évaluent aussi la discrimination : compléter par des courbes de fiabilité plutôt que les appeler mesures pures de calibration.

**Baselines à battre :** classe majoritaire et signatures pour triage, taux historique pour échecs, quantiles par type pour durées, recherche lexicale pour incidents, seuils robustes pour anomalies, règles et algorithmes exacts pour contrôles/graphes. Une performance synthétique ne sert pas de seuil de passage.

**Mesure métier :** établir d’abord la situation actuelle. En observation, mesurer pertinence, coût de revue, latence et informations manquantes ; cela ne prouve pas un gain de MTTR. Pour estimer un effet, comparer des équipes/périodes comparables, idéalement par déploiement progressif ou assignation contrôlée au niveau équipe/projet lorsque possible, en tenant compte de gravité, charge, changement de process et contamination entre utilisateurs. Les contrôles de sécurité obligatoires ne doivent pas être retirés pour expérimenter.

Rapporter intervalles d’incertitude et résultats par type de pipeline, équipe et environnement ; les relances et incidents liés ne sont pas des observations indépendantes. Pour les alertes, évaluer des épisodes dédupliqués plutôt que compter chaque point anormal comme un vrai positif. Pour les temps, fournir médiane, quantiles et dispersion, pas seulement une moyenne. Fixer les seuils de réussite métier avec les utilisateurs avant le test ; aucune valeur chiffrée ne peut être justifiée à partir des documents fournis.

## 7. Risques et conditions avant un vrai pipeline

| Condition requise | Ce qui manque ou doit être vérifié | Risque si ignorée |
|---|---|---|
| Périmètre et responsable | Fournisseur CI, types de run, environnements, owners, décision attendue | Sortie sans utilisateur capable d’agir ou usage hors périmètre. |
| Chronologie reconstructible | Timestamps, disponibilité, tentatives et versions | Résultats artificiellement bons et informations futures en entrée. |
| Cibles vérifiables | Résultats complets, règles de labels, horizons, cas ouverts, labels inconnus | Apprendre une règle inventée ou un biais de documentation. |
| Représentativité | Succès, échecs, annulations, actions échouées, recommandations ignorées | Biais de sélection et probabilités non transportables. |
| Sources techniques fiables | Logs nettoyés, SBOM/lockfiles, plans, coverage, graphe et ownership | Contrôles déclaratifs prenant des indicateurs sans preuve pour des faits. |
| Confidentialité et accès | Secrets dans logs/plans, données personnelles, droits par projet, rétention | Fuite d’informations ou recherche de dossiers interdits. |
| Limitation des actions | Lecture seule initiale, permissions séparées, préconditions, approbation et audit des actions | Une suggestion ou une injection documentaire déclenche une modification non autorisée. |
| Versionnement et traçabilité | Séparer demo/réel, modèles immuables, dépendances reproductibles, journaux | `/api/train` remplace le modèle réel ; impossible de reproduire un résultat. |
| Traitement des inconnus | Ne pas transformer automatiquement absence en zéro/défaut ; statut inconnu explicite | Faux sentiment de sécurité, notamment sur scan et compatibilité. |
| Protocole d’évaluation | Baselines, test temporel figé, critères métier et budget d’alertes | Déployer sur la base de F1/MAE sans utilité ni sûreté mesurées. |
| Exploitation du pilote | Latence, fraîcheur, santé des collecteurs, dérive, désactivation et procédures de repli | Alertes obsolètes, bruit croissant, surcharge ou dépendance à un service défaillant. |

**Passage recommandé :** revue des contrats → replay hors ligne avec sources historiques → observation sur pipeline réel sans action → conseil visible avec décision humaine → éventuelles actions limitées, seulement après preuve de préconditions et protocole d’autorisation. Pour 2.01/2.06, une bonne calibration ne remplace jamais les conditions de sécurité de l’action.

**Décision proposée.** Conserver les 27 intitulés comme catalogue de capacités, sans les appeler 27 modèles entraînables indépendants. Prioriser les contrôles vérifiables, la recherche et le graphe lorsque leurs sources existent. Construire ensuite quelques modèles dont cible, instant et données sont réellement observables. Aucun bénéfice, aucune causalité et aucune performance réelle ne sont établis par les fichiers fournis.

## Références

**Sources du projet :** texte joint `Pasted text.txt` ; `README.md` ; `data/SCHEMA.md` ; `data/demo_pipeline_runs.csv` ; `generate_demo_csv.py` ; `model_lab.py` ; `train.py` ; `server.py` ; `index.html`. Les numéros de ligne ci-dessus correspondent à l’état lu lors de cette évaluation.

**Sources externes primaires consultées pour vérifier les principes et outils :**

- [scikit-learn — TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html), pour la validation ordonnée dans le temps et ses limites.
- [scikit-learn — Probability calibration](https://scikit-learn.org/stable/modules/calibration.html), pour la différence entre scores et probabilités calibrées et la séparation des données de calibration.
- [OSV — API Quickstart](https://google.github.io/osv.dev/quickstart/), pour la requête de vulnérabilités par paquet, écosystème et version proposée dans 3.03.
- [Git — git bisect](https://git-scm.com/docs/git-bisect), pour la recherche contrôlée d’un changement introduisant une régression proposée dans 1.09 ; la causalité reste à confirmer dans le contexte d’exécution.
- [HashiCorp — terraform plan](https://developer.hashicorp.com/terraform/cli/commands/plan), pour la distinction entre plan de changements et application, utilisée dans 2.07/3.05. Un plan n’est pas une simulation complète du service.
