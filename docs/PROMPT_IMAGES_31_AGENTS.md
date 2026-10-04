# PROMPT COMPLET À COPIER DANS CHATGPT — ARCHITECTURE DES 31 AGENTS

**Note de version :** ce prompt décrit le prototype inspecté le 3 octobre. La version durcie du 4 octobre est décrite dans [ARCHITECTURE.md](hardened/ARCHITECTURE.md) et [MATRICE_31.md](hardened/MATRICE_31.md) : API authentifiée 8003, registre hors ligne, explication A directe avec schéma contraint et diagnostic B distinct. Les preuves Docker et le rollback ont leurs propres traces. Ne pas présenter le protocole historique ci-dessous comme celui de la nouvelle API.

Tu es un architecte logiciel, un expert Data Science/MLOps/DevOps et un designer de schémas pédagogiques. Prépare une série d’images cohérentes pour présenter mon Intelligent Delivery Platform à un professeur. Le document ci-dessous est la base factuelle complète du prototype ; tu n’as pas à accéder à mon dépôt pour l’expliquer.

## 1. Mission et contraintes de vérité

Pour chacune des 31 idées sélectionnées ou de secours, montre : objectif métier, utilisateur, moment d’intervention, entrées, architecture interne, calcul réel, sorties possibles, rôle précis de Llama, présence ou absence d’entraînement, validation humaine, bénéfices attendus et limites. Écris en français, sauf les noms de champs/états du code.

Ne transforme pas une intention de workflow en intégration déjà déployée. Ne représente pas 31 modèles Llama entraînés : il existe 31 configurations d’agent et un modèle Llama partagé. Ne transforme pas un résultat fictif en métrique de performance. Ne représente pas un scanner, un connecteur CI, un actuateur ou un déploiement automatique comme installé si le texte le situe à intégrer. N’invente aucun taux de réussite, MTTR gagné, précision, probabilité calibrée ou résultat métier.

Les avantages sont attendus, non mesurés. Les exemples JSON dans l’interface sont fictifs, marqués `_fixture: true` et `provenance: fictional_presentation_fixture`. Les idées rejetées ne font pas partie de cette série. Distingue explicitement « calcul de l’outil », « explication Llama » et « validation humaine ».

## 2. Architecture commune effectivement implémentée

L’utilisateur est un développeur, un opérateur DevOps ou un responsable de livraison, selon l’idée. Il ouvre une interface locale de présentation, choisit l’un des 31 agents et reçoit immédiatement sa fiche et son JSON fictif modifiable.

Composants actuels : navigateur → serveur HTTP Python sur boucle locale → catalogue de 31 contrats → orchestrateur de tâches → outil spécialisé Python → enveloppe de résultat. En mode outils, ce parcours suffit. En mode Llama, l’orchestrateur ajoute une revue par `llama3.1:8b` déjà installé et servi par Ollama local sur le port 11434. Les résultats et traces sont enregistrés dans un dossier séparé par lancement ; l’interface affiche la progression et exporte le rapport JSON.

Points d’accès : `GET /api/agents` charge les fiches et exemples ; `POST /api/agent-run` lance un test ou les 31 exemples ; `GET /api/jobs/<id>` permet le suivi. Le modèle est partagé, les appels sont séquentiels. Le nombre de rôles d’agent est distinct du nombre de modèles.

Chaque agent a un identifiant `agent-<id>` et un outil nommé `analyze_<BO>_<numéro>`, par exemple `agent-2.03` et `analyze_2_03`. Le rôle système contient son nom, son objectif et son unique outil permis. Aucun outil shell ni actuateur de remédiation n’est accessible.

### Ordre réel d’exécution à dessiner

1. Recevoir le JSON et vérifier les champs requis, dont `decision_at` avec fuseau.
2. Le runtime exécute d’abord `compute(id, JSON)` : le résultat spécialisé est déjà calculé avant le premier appel Llama. C’est important, ne dessine pas une exploration autonome par le modèle.
3. Construire une référence `E` + 16 caractères d’empreinte à partir de l’idée, de l’entrée et du résultat. L’ID n’est pas une preuve indépendante de vérité.
4. En mode outils : retourner le calcul et `llm.status=not_requested`.
5. En mode Llama : vérifier que le modèle est installé ; lui fournir son rôle et le schéma de son unique outil, sans lui fournir un label secret de validation.
6. Appel API numéro 1 : Llama doit demander exactement cet outil avec `{}`. Le programme vérifie nom, arguments et nombre d’appels. Une demande invalide est conservée comme blocage, sans réparation silencieuse.
7. Le programme remet le résultat déjà calculé sous forme de message d’outil : `{evidence_id, result}`. Il ne recalcule pas l’outil sur une commande arbitraire du modèle.
8. Appel API numéro 2 : Llama produit un court JSON avec `decision`, `evidence_id`, `explanation`, `next_check`. Le programme lui demande de respecter la décision calculée et de mentionner les inconnues.
9. Vérifier le schéma JSON, l’égalité de la référence et la concordance de la décision. Conserver la réponse et les erreurs ; ne pas remplacer une mauvaise réponse par la bonne décision pour prétendre que le modèle a réussi.
10. Afficher le calcul et la revue Llama séparément. Une explication peut encore être incorrecte malgré un schéma, une référence et une décision valides ; elle nécessite une revue humaine.

Paramètres actuels de la revue : température 0, seed 42, contexte 4096, génération bornée à 350 tokens par appel, requêtes locales sans téléchargement automatique. Cela ne garantit pas des réponses parfaites ou strictement reproductibles. Les messages ne demandent pas de raisonnement privé. Les logs/documents sont des données non fiables, leurs instructions ne doivent pas être suivies.

### Les deux niveaux de sorties

Le calcul fournit `status`, `decision`, `data`, `limitations`, `required` et `authorizes_execution: false`. La valeur exacte de `decision` dépend de l’idée. Un champ obligatoire absent produit normalement `needs_data`. Une donnée mal formée peut lever une erreur distincte, affichée dans le résultat du test. Ne mélange pas ces erreurs avec une décision de panne.

La revue Llama fournit un état séparé : `not_requested` en mode outils ; `validated` si les trois contrôles de forme/référence/concordance passent ; `invalid` si la référence ou la décision ne concordent pas ; `blocked` en cas de modèle absent, serveur indisponible, timeout, appel d’outil interdit, budget dépassé ou réponse impossible à valider. `validated` ne valide pas la causalité ni l’efficacité métier.

Les modes et décisions restent distincts. Exemple : 3.03 peut calculer `decision=blocked` parce qu’une vulnérabilité est bloquante, et Llama peut néanmoins avoir `status=validated` pour son explication. Ne dessine pas ces deux états comme la même panne.

## 3. Entraînement : ce qui existe et ce qui n’existe pas

**Aucun entraînement ou fine-tuning de Llama dans le laboratoire.** Ses poids préexistants sont utilisés pour l’inférence. Le rôle système, les preuves remises dans le contexte et les outils autorisés orientent la réponse ; ils ne modifient pas les poids. Les 31 rôles peuvent utiliser le même modèle. Les retours humains de 2.11 ne sont pas injectés dans une boucle d’entraînement Llama.

Quatre outils ajustent une baseline supervisée distincte à chaque calcul disposant de données suffisantes : 1.02, 2.06, 3.01, 3.02. Ce sont `StandardScaler` et `LogisticRegression` scikit-learn, pas Llama. Hyperparamètres fixes ; séparation chronologique nominale 75 % train / 25 % holdout, avant purge. Groupes du holdout retirés du train ; labels du train connus avant la première décision du holdout ; features historiques connues au moment de chaque décision. Il faut au moins 12 lignes train et 4 lignes holdout éligibles avec les deux classes, et assez de lignes après purge. Le scaler est ajusté sur le train uniquement. Le holdout sert à décrire la baseline fournie, pas à sélectionner des hyperparamètres. Aucun bloc de validation distinct ni déploiement de modèle persistant n’est créé par cet outil de démonstration.

Le score est nommé `uncalibrated_logistic_output`. Même si l’algorithme expose predict_proba, ne l’affiche pas comme une probabilité opérationnelle calibrée. Le sens des labels doit être vérifié humainement ; le code ne démontre pas leur vérité sémantique. Les scores de fixtures synthétiques ne démontrent aucune généralisation.

1.03 estime une courbe de survie ; 4.01/4.05 rééchantillonnent des durées ; 4.03 construit une baseline robuste ; 1.07/1.08 ajustent une représentation TF-IDF ; 2.11 agrège les préférences. Ces traitements utilisent des données historiques mais ne constituent pas un fine-tuning Llama. Les autres outils appliquent règles, politiques, différences, graphes ou journalisation.

## 4. Intégration dans le workflow et limites actuelles

Les positions CI/CD suivantes sont des placements prévus : avant pipeline, après tests, avant déploiement, pendant incident et revue périodique. Le prototype reçoit des JSON locaux et ne collecte pas automatiquement les métriques d’un CI externe. Représente les connecteurs et actuateurs futurs en pointillés avec « à intégrer ». Les validations humaines restent visibles.

Il existe aussi un laboratoire Docker distinct dans Ubuntu WSL : interface Vote → Redis → worker → PostgreSQL → interface Results. Il démontre le trajet applicatif. Ce trajet ne prouve pas le fonctionnement de chacun des 31 agents. La simulation 2.07 agit sur une copie JSON, pas sur ces conteneurs. Les anciennes restaurations `source_only` ne sont pas des preuves Docker.

La vérification documentée de l’interface couvre les 31 décisions attendues sur fixtures et un diagnostic Llama réel pour 2.03. Ne transforme pas cela en « 31 modèles IA validés en production ». Les campagnes antérieures de diagnostic appartiennent à d’autres rapports et ne mesurent pas automatiquement ce nouveau catalogue.

## 5. Série d’images à produire

Prépare un plan de **39 images**, avec noms de fichiers suggérés, titres et légendes :

- 01 : architecture globale du laboratoire et de l’interface.
- 02 : séquence exacte des deux appels Llama et du calcul préalable de l’outil.
- 03 : inférence Llama sans entraînement versus ajustement des quatre baselines séparées.
- 04 : trajet applicatif Docker Vote/Redis/worker/PostgreSQL/Results, séparé des agents.
- 05 à 08 : une vue par BO, avec ses idées sélectionnées et de secours, leurs moments d’intervention et leurs liens fonctionnels proposés.
- 09 à 39 : une image autonome par idée, selon les fiches détaillées ci-dessous. Aucune idée ne doit être omise ou remplacée par une idée rejetée.

Pour les liens BO, montrer comme réutilisations envisagées, pas comme orchestrations déjà installées : 1.01 classification → 2.03 localisation → 2.02 explication ; 1.07 recherche → 1.08 procédure ; 2.09/2.04 contrôles → 2.08 classement → 2.07 simulation → revue ; 3.12 readiness complète 2.06 score de rollback ; 4.01 et 4.05 utilisent la même logique de prévision ; 4.02 et 4.10 partagent la logique de graphe. Aucune flèche ne doit déclencher un rollback automatique.

## 6. Direction artistique et lisibilité

Format paysage 16:9, cible 1920×1080 si disponible ; sinon conserver le ratio et une haute résolution. Fond blanc ou ivoire clair, violet pour agents/Llama, bleu pour données et outils, vert pour données/contrôles satisfaits, ambre pour incertitude et revue, rouge pour refus. Cartes arrondies, typographie sans serif, icônes simples, beaucoup d’espace blanc. Aucun robot décoratif prenant la place d’une explication.

Conserver partout une légende : trait plein = implémenté localement ; pointillés = intégration prévue ; cylindre = données/stockage ; engrenage = calcul ; bulle = explication Llama ; personne = revue humaine. Vert et ambre ne doivent pas faire croire que les labels de sortie autorisent des actions.

Sur chaque image d’idée : titre avec BO et ID ; badge « sélectionnée » ou « secours » ; une ligne « moment d’intervention » ; diagramme Entrées → Contrôles → Outil → Résultat → Explication Llama optionnelle → Revue ; mini-arbre des sorties ; encart « entraînement » ; encart « avantage attendu » ; une limite essentielle. Le résultat chiffré éventuel provient de l’outil, pas d’une flèche directe Llama → probabilité.

Limiter les labels graphiques à quelques mots et environ 120–180 mots au total par image. Mettre l’explication longue dans la légende associée, pas en caractères minuscules. Les noms de champs et états doivent être orthographiés exactement. Quand trop d’états existent, les regrouper visuellement sans supprimer leur liste de la légende. Ne pas insérer des métriques inventées dans des graphiques décoratifs. Tout cas illustré est marqué « exemple fictif » ; préférer des champs symboliques plutôt que de faux pourcentages.

Commence par une brève explication du rôle réel de Llama, puis donne le sommaire des 39 images et leurs prompts autonomes. Si la génération d’images est disponible, génère d’abord 01–04, puis poursuis par lots cohérents sur demande. Ne prétends pas avoir généré les autres images si tu as seulement écrit leurs prompts. Si un outil de génération n’est pas disponible, fournis les prompts prêts à coller, sans inventer de fichiers créés.

## 7. Fiches factuelles des 31 idées

Les états listés ci-dessous sont les valeurs de `computed.decision`, pas les états de la revue Llama. Ajouter à chaque fiche la branche commune « needs_data pour un champ requis absent » et « erreur pour une entrée invalide », même quand elle n’est pas répétée dans la liste.

### BO1 — 1.01 — Classification automatique des échecs

- **Nom d’origine :** Automatic Failure Classification.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-1.01` / `analyze_1_01` ; méthode `evidence_rules`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Distingue les mécanismes soutenus par les logs : configuration, dépendance, infrastructure, tests ou code. Retourne unknown si les preuves se contredisent.
- **Moment de décision :** Après l’échec d’un job.
- **Entrées JSON requises :** decision_at, logs.
- **Architecture métier :** Job échoué → logs datés → classification → orientation du diagnostic. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Écarter les logs non disponibles à decision_at ; chercher des signatures régulières par mécanisme ; conserver les IDs correspondants. Une seule famille concordante donne la catégorie ; zéro famille ou plusieurs familles donnent unknown. La phase du job est distincte de sa cause.
- **Résultats possibles :** configuration | dependency | infrastructure | tests | code | unknown.
- **Données rendues avec la décision :** matches : catégories et IDs de logs ; excluded : éléments écartés ; phase : phase observée ou unknown.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_1_01({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les signatures et les ambiguïtés. Ne pas reclasser une simple erreur de connexion en bug de code sans preuve.
- **Avantage attendu :** Orienter plus vite le développeur vers le type de problème à examiner.
- **Limite et revue humaine :** Règles de signatures locales ; une catégorie ne prouve pas la cause racine. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO1 — 1.02 — Prédiction d’échec du pipeline

- **Nom d’origine :** Pipeline Failure Prediction.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-1.02` / `analyze_1_02` ; méthode `supervised_logistic`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Calcule un score de classe à partir des changements et de l’historique étiqueté disponible avant la décision.
- **Moment de décision :** Avant le démarrage du pipeline.
- **Entrées JSON requises :** decision_at, history, features.
- **Caractéristiques exactes de la baseline :** changed_files, prior_module_failure_rate, runner_load, workflow_changed, dependency_changes.
- **Architecture métier :** Commit → caractéristiques pré-exécution → score → revue des changements risqués. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Cible métier : échec du run. Vérifier les labels binaires et les dates ; trier l’historique ; réserver le quart chronologiquement le plus récent ; purger du train les groupes du holdout et les labels connus trop tard. Ajuster StandardScaler puis LogisticRegression sur le train uniquement ; évaluer le holdout ; calculer le score du run courant.
- **Résultats possibles :** scored | needs_data.
- **Données rendues avec la décision :** class_score ; score_type=uncalibrated_logistic_output ; training_rows ; holdout_rows ; training_groups ; holdout_groups ; holdout_balanced_accuracy ; holdout_brier ; training_digest.
- **Entraînement ou estimation :** Oui, ajustement d’une régression logistique séparée de Llama, avec StandardScaler et holdout chronologique purgé. Aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_1_02({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les données utilisées, le score non calibré et les limites du holdout. Le modèle de langage ne prédit pas lui-même l’échec et ne calcule pas le score.
- **Avantage attendu :** Prioriser les vérifications avant de consommer du temps de pipeline.
- **Limite et revue humaine :** Baseline ajustée sur les données fournies ; score non calibré, aucune performance métier démontrée. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ajouter une branche séparée historique → scaler + régression → holdout → score, avec « baseline supervisée distincte ».

### BO1 — 1.03 — Estimation du temps de rétablissement

- **Nom d’origine :** MTTR Prediction.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-1.03` / `analyze_1_03` ; méthode `kaplan_meier`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Estime la médiane du temps restant à partir des incidents rétablis et encore ouverts, en tenant compte de la censure.
- **Moment de décision :** À l’ouverture ou à la mise à jour d’un incident.
- **Entrées JSON requises :** decision_at, incidents.
- **Architecture métier :** Incident → historique disponible + âge actuel → estimation → information au responsable. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Utiliser started_at et restored_at des incidents disponibles ; les incidents non rétablis sont censurés à la date de décision. Construire une courbe Kaplan–Meier à partir des événements et des populations à risque ; conditionner sur incident_age_min ; rechercher la médiane du temps restant. Si la courbe ne permet pas cette médiane, laisser null.
- **Résultats possibles :** estimated | unresolved_tail | needs_data.
- **Données rendues avec la décision :** remaining_median_min, éventuellement null ; at_risk_at_age ; censored ; events ; survival_curve ; excluded.
- **Entraînement ou estimation :** Estimation statistique de survie Kaplan–Meier sur l’historique ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_1_03({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer une estimation conditionnelle et la censure ; signaler une queue non résolue. Ne pas présenter cette médiane comme une garantie ni comme le MTTR moyen de l’équipe.
- **Avantage attendu :** Donner un ordre de grandeur pour organiser la prise en charge.
- **Limite et revue humaine :** Estimation de survie sur incidents comparables ; la médiane peut rester indéterminée. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO1 — 1.04 — Détection des tests instables

- **Nom d’origine :** Flaky Test Detection.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-1.04` / `analyze_1_04` ; méthode `matched_attempts`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Recherche des résultats pass/fail différents avec le même commit, artefact, environnement, seed et ordre.
- **Moment de décision :** Après plusieurs tentatives du même test.
- **Entrées JSON requises :** decision_at, test_attempts.
- **Architecture métier :** Tentatives de tests → regroupement des conditions → suspects → reproduction humaine. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Filtrer les tentatives disponibles ; regrouper par test_id, commit_id, environment_id, artifact_id, seed et order_id. Rechercher pass et fail dans un même groupe. Les groupes incomplets sont comptés séparément ; des conditions différentes ne prouvent pas le caractère flaky.
- **Résultats possibles :** suspected_flaky | insufficient_controls | no_mixed_outcomes.
- **Données rendues avec la décision :** suspects : groupes à résultats mixtes ; incomplete_attempts ; excluded.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_1_04({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer pourquoi un test est suspect ou pourquoi les contrôles manquent ; proposer une reproduction. Ne pas annoncer un flaky confirmé.
- **Avantage attendu :** Repérer les tests qui provoquent des relances et des blocages difficiles à comprendre.
- **Limite et revue humaine :** Signale une instabilité suspectée ; une reproduction est nécessaire pour confirmer. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO1 — 1.07 — Recherche d’incidents similaires

- **Nom d’origine :** Similar Incident Retrieval.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-1.07` / `analyze_1_07` ; méthode `temporal_tfidf`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Recherche les incidents historiques disponibles à la date de décision par similarité lexicale.
- **Moment de décision :** Pendant le diagnostic.
- **Entrées JSON requises :** decision_at, documents, query_text.
- **Architecture métier :** Symptômes → corpus antérieur → incidents pertinents → consultation par le développeur. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Retenir les documents historiques disponibles avant decision_at et exclure l’incident courant ; construire TF-IDF avec unigrammes et bigrammes ; calculer la similarité cosinus de query_text ; retourner au maximum cinq correspondances de score positif.
- **Résultats possibles :** retrieved | needs_data.
- **Données rendues avec la décision :** matches avec id, text, similarity ; historical_resolution reste null pour cet agent.
- **Entraînement ou estimation :** Ajustement TF-IDF au corpus pour la recherche ; aucun modèle supervisé de réparation et aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_1_07({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Présenter les incidents réellement retournés et leur pertinence textuelle. Ne pas inventer un incident ni interpréter la similarité comme une probabilité de cause.
- **Avantage attendu :** Réutiliser les connaissances déjà acquises et réduire la recherche manuelle.
- **Limite et revue humaine :** La similarité ne prouve ni la même cause ni la pertinence de la réparation. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO1 — 1.08 — Recommandation de correction

- **Nom d’origine :** Recommended Fix Generation.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-1.08` / `analyze_1_08` ; méthode `runbook_retrieval`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Propose des procédures issues de résolutions historiques déjà disponibles, avec leur source.
- **Moment de décision :** Après l’identification des symptômes.
- **Entrées JSON requises :** decision_at, documents, query_text.
- **Architecture métier :** Symptômes → recherche de runbooks → proposition sourcée → validation du développeur. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Même recherche TF-IDF temporelle que 1.07 ; ne proposer que les correspondances dont une résolution existe et dont resolution_available_at est antérieure ou égale à la décision. Restituer la procédure historique, puis faire vérifier son applicabilité.
- **Résultats possibles :** recommendations | needs_data.
- **Données rendues avec la décision :** matches avec id, text, similarity, historical_resolution disponible.
- **Entraînement ou estimation :** Ajustement TF-IDF au corpus pour la recherche ; aucun modèle supervisé de réparation et aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_1_08({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer une procédure sourcée et les vérifications à effectuer avant de l’utiliser. Pas de patch généré et validé, pas d’application automatique.
- **Avantage attendu :** Accélérer l’accès à une procédure connue et explicable.
- **Limite et revue humaine :** Applicabilité à vérifier ; aucune génération de patch validé ni exécution de réparation. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO1 — 1.09 — Recherche du commit suspect

- **Nom d’origine :** Culprit Commit Detection.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-1.09` / `analyze_1_09` ; méthode `candidate_ranking`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Classe les commits candidats selon leur recouvrement avec les fichiers associés aux symptômes.
- **Moment de décision :** Après une régression observée.
- **Entrées JSON requises :** decision_at, commits, symptom_files.
- **Architecture métier :** Régression → commits antérieurs + fichiers concernés → candidats → reproduction ou bisect. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Retenir les commits disponibles ; intersecter leurs fichiers modifiés avec symptom_files ; trier par nombre de fichiers communs ; choisir le premier candidat avec recouvrement comme next_reproduction. Sans recouvrement, next_reproduction reste null.
- **Résultats possibles :** candidates ; liste éventuellement vide ou sans recouvrement.
- **Données rendues avec la décision :** ranked : commit et overlap ; next_reproduction ; excluded.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_1_09({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer l’ordre d’investigation et proposer une vérification contrôlée. Aucun git bisect ni checkout n’est exécuté par cet outil.
- **Avantage attendu :** Réduire le nombre de changements à examiner en premier.
- **Limite et revue humaine :** Le classement ne confirme pas la responsabilité d’un commit ; aucun bisect n’est exécuté. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO2 — 2.01 — Évaluation du risque d’une action

- **Nom d’origine :** Action Risk / Confidence Scoring.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-2.01` / `analyze_2_01` ; méthode `action_risk_rules`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Sépare le niveau de risque, la complétude des preuves et la probabilité de succès, laissée inconnue.
- **Moment de décision :** Avant une action de remédiation.
- **Entrées JSON requises :** decision_at, action, checks.
- **Architecture métier :** Action candidate → contrôles de portée et réversibilité → risque → revue humaine. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Vérifier les booléens destructive et reversible de l’action ; examiner preconditions, backup, restoration_test et scope_verified. Une action destructive, non réversible ou un contrôle false donne high ; des preuves inconnues donnent unknown ; tous les contrôles satisfaits donnent bounded. Calculer séparément la proportion de contrôles renseignés.
- **Résultats possibles :** high | unknown | bounded | needs_data.
- **Données rendues avec la décision :** risk_tier ; checks à trois états ; evidence_completeness ; success_probability=null.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_2_01({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les facteurs de risque et les contrôles manquants. Ne pas transformer la complétude en probabilité de succès ni bounded en autorisation.
- **Avantage attendu :** Rendre visibles les vérifications manquantes avant de choisir une action.
- **Limite et revue humaine :** Heuristique de politique ; la complétude des preuves n’est pas une confiance dans le succès. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO2 — 2.02 — Explication de la cause racine

- **Nom d’origine :** AI Root-Cause Explanation.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-2.02` / `analyze_2_02` ; méthode `evidence_dossier`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Prépare un dossier de faits datés et d’hypothèses ; Llama peut expliquer les éléments fournis.
- **Moment de décision :** Pendant l’investigation de l’incident.
- **Entrées JSON requises :** decision_at, observations.
- **Architecture métier :** Observations → dossier de preuves → explication → vérification des hypothèses. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Retenir les observations disponibles ; rejeter une chronologie impossible ; restituer les faits, les éléments écartés et les hypothèses fournies. confirmed_cause reste null. Ce dossier est préparé pour une explication et une validation causale ultérieure.
- **Résultats possibles :** evidence_dossier ; dossier éventuellement vide si aucune observation éligible.
- **Données rendues avec la décision :** facts ; excluded ; confirmed_cause=null ; hypotheses.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_2_02({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Relier les faits et les hypothèses dans une explication courte, avec incertitude. Le code ne confirme aucune cause par corrélation.
- **Avantage attendu :** Permettre au responsable de comprendre et discuter le diagnostic.
- **Limite et revue humaine :** La cause reste non confirmée tant qu’une vérification causale n’a pas été menée. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO2 — 2.03 — Localisation automatique de la panne

- **Nom d’origine :** Automated Fault Localization.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-2.03` / `analyze_2_03` ; méthode `evidence_localization`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Classe les chemins de configuration, fichiers ou composants dont les signatures correspondent aux preuves.
- **Moment de décision :** Après la collecte des logs.
- **Entrées JSON requises :** decision_at, logs, components.
- **Architecture métier :** Logs → composants candidats → localisation avec références → contrôle ciblé. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Filtrer les logs ; rechercher les signatures fournies pour chaque composant ; compter les signatures correspondantes ; trier les emplacements ; joindre les IDs des logs où les signatures apparaissent. Aucun parcours autonome de tout le code n’est exécuté.
- **Résultats possibles :** localized | unknown.
- **Données rendues avec la décision :** ranked_locations avec location, matched_signatures et evidence_ids ; excluded.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_2_03({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les emplacements proposés et le prochain contrôle. Exemple fictif : Redis refuse db=99 ; le chemin à inspecter est /services/vote/redis/db, pas automatiquement le code du worker.
- **Avantage attendu :** Passer d’une erreur générale à un emplacement concret à inspecter.
- **Limite et revue humaine :** Les signatures sont fournies dans le JSON ; la correspondance ne démontre pas la causalité. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO2 — 2.04 — Seuil d’approbation humaine

- **Nom d’origine :** Human Approval Threshold.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-2.04` / `analyze_2_04` ; méthode `approval_policy`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Détermine si la politique exige une approbation et contrôle sa liaison à l’action et sa validité temporelle.
- **Moment de décision :** Avant l’exécution envisagée d’une action.
- **Entrées JSON requises :** decision_at, action, policy.
- **Architecture métier :** Action + politique → exigence d’approbation → examen du responsable → actuateur à intégrer. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Valider kind, environment, parameters, destructive, reversible ; appliquer la liste d’actions/environnements/valeurs autorisés ; exiger une approbation pour les actions destructives, non réversibles ou les environnements concernés. Vérifier action_digest, reviewer, issued_at, expires_at ; la signature de l’identité n’est pas authentifiée.
- **Résultats possibles :** needs_data | denied | approval_required | approved_for_review | eligible_for_review.
- **Données rendues avec la décision :** reasons ; décision de revue, jamais une autorisation effective.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_2_04({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer pourquoi une approbation est exigée ou pourquoi les données d’approbation sont insuffisantes. Ne pas remplacer la politique par un seuil de confiance du LLM.
- **Avantage attendu :** Rendre explicite quand un opérateur doit intervenir.
- **Limite et revue humaine :** L’identité du signataire n’est pas authentifiée par ce prototype ; aucune autorisation d’exécution délivrée. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO2 — 2.06 — Estimation du succès d’un rollback

- **Nom d’origine :** Rollback Success Prediction.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-2.06` / `analyze_2_06` ; méthode `supervised_logistic`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Calcule un score de restauration à partir d’exemples historiques étiquetés et du contexte de rollback.
- **Moment de décision :** Avant d’envisager un retour arrière.
- **Entrées JSON requises :** decision_at, history, features.
- **Caractéristiques exactes de la baseline :** rollback_test_age_hours, schema_change_count, prior_rollback_restoration_rate, incident_age_min.
- **Architecture métier :** Contexte rollback → historique disponible → score → décision humaine avec readiness. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Cible métier : service rétabli après un rollback dans un contexte précis. Utiliser la même baseline StandardScaler + LogisticRegression et le même holdout chronologique purgé que 1.02, avec des caractéristiques de rollback. Ne pas confondre prédiction de restauration et checklist de disponibilité.
- **Résultats possibles :** scored | needs_data.
- **Données rendues avec la décision :** class_score non calibré ; provenance ; effectifs et groupes train/holdout ; métriques du holdout fourni ; empreinte train.
- **Entraînement ou estimation :** Oui, ajustement d’une régression logistique séparée de Llama, avec StandardScaler et holdout chronologique purgé. Aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_2_06({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer le score et les limites des labels ; rappeler que les agents 3.12 et 2.04 traitent respectivement la readiness et l’approbation. Aucun rollback exécuté.
- **Avantage attendu :** Apporter un indicateur supplémentaire à la comparaison des options de restauration.
- **Limite et revue humaine :** Score non calibré ; ne remplace ni les preuves de disponibilité ni une approbation. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ajouter une branche séparée historique → scaler + régression → holdout → score, avec « baseline supervisée distincte ».

### BO2 — 2.07 — Simulation d’action à blanc

- **Nom d’origine :** Dry-Run Action Simulation.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-2.07` / `analyze_2_07` ; méthode `isolated_state_simulation`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Applique les remplacements JSON à une copie isolée de l’état et évalue les assertions attendues.
- **Moment de décision :** Avant une modification de configuration.
- **Entrées JSON requises :** decision_at, state, changes, assertions.
- **Architecture métier :** Configuration + changements → copie simulée → assertions → revue avant application. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Copier profondément state ; appliquer uniquement des remplacements de chemins dictionnaire JSON Pointer existants ; conserver des empreintes avant/après ; évaluer chaque assertion equals sur la copie. Refuser chemins non valides et assertions absentes. L’original reste inchangé.
- **Résultats possibles :** simulation_passed | simulation_failed | needs_data.
- **Données rendues avec la décision :** before_digest ; after_digest ; simulated_state ; checks ; scope=configuration_copy.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_2_07({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les assertions qui passent ou échouent. Même simulation_passed ne démontre pas que l’application redémarre ni que des effets runtime sont sûrs.
- **Avantage attendu :** Détecter une modification incohérente sans toucher à l’état fourni.
- **Limite et revue humaine :** Simulation de configuration uniquement ; aucun service Docker ni rétablissement applicatif testé. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO2 — 2.08 — Classement des remédiations

- **Nom d’origine :** AI Remediation Ranking.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-2.08` / `analyze_2_08` ; méthode `admissible_ranking`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Filtre les actions interdites, puis classe les candidates admissibles selon réversibilité, preuves et coût.
- **Moment de décision :** Avant le choix d’une réparation.
- **Entrées JSON requises :** decision_at, candidates, policy.
- **Architecture métier :** Actions candidates → filtre de politique → classement → choix et approbation humaine. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Évaluer chaque candidate avec la politique de 2.09/2.04 ; exclure les candidates non admissibles ; trier les restantes par réversibilité, nombre de références distinctes, coût estimé puis ID. Le nombre de références ne vérifie pas leur pertinence.
- **Résultats possibles :** ranked | no_admissible_action.
- **Données rendues avec la décision :** ranked : id, reversible, support_count, estimated_cost ; rejected avec raisons de politique.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_2_08({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer le classement et les refus. Ne pas inventer une probabilité de réparation ; vérifier avec l’opérateur la pertinence des preuves et des coûts.
- **Avantage attendu :** Comparer les alternatives en conservant les raisons des refus.
- **Limite et revue humaine :** Classement heuristique ; coûts et références fournis doivent être vérifiés. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO2 — 2.09 — Garde-fous d’automatisation

- **Nom d’origine :** Policy-Based Automation Guardrails.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-2.09` / `analyze_2_09` ; méthode `policy_guard`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Contrôle le type d’action, l’environnement et les paramètres selon une liste autorisée.
- **Moment de décision :** Avant toute remédiation envisagée.
- **Entrées JSON requises :** decision_at, action, policy.
- **Architecture métier :** Action proposée → règles de politique → refus ou revue → exécution externe contrôlée. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Même moteur de politique que 2.04 ; priorité au refus des types, environnements et paramètres hors liste. Une politique sans autorisations explicites refuse par défaut les actions renseignées. Si l’action est admissible, appliquer aussi les conditions d’approbation.
- **Résultats possibles :** needs_data | denied | approval_required | approved_for_review | eligible_for_review.
- **Données rendues avec la décision :** reasons, par exemple kind_not_allowed, environment_not_allowed ou parameter_not_allowed:<champ>.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_2_09({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer la règle et le refus. Aucun avis de Llama ne peut rendre une action interdite admissible.
- **Avantage attendu :** Empêcher qu’une suggestion du modèle contourne les règles de portée.
- **Limite et revue humaine :** Politique fournie dans le JSON ; branchement à un actuateur authentifié encore nécessaire. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO2 — 2.11 — Apprentissage des choix humains

- **Nom d’origine :** Human Override Learning.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-2.11` / `analyze_2_11` ; méthode `feedback_learning`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Agrège les préférences par contexte et distingue acceptation de l’action et restauration vérifiée.
- **Moment de décision :** Après les retours sur une recommandation.
- **Entrées JSON requises :** decision_at, feedback.
- **Architecture métier :** Recommandation → retour humain → agrégation datée → revue des préférences. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Filtrer les retours disponibles ; regrouper par context et action_kind ; calculer la fréquence d’acceptation ; compter séparément les résultats restored vérifiés et disponibles via outcome_available_at. Une action acceptée mais inefficace reste distincte d’une restauration.
- **Résultats possibles :** preferences_learned ; agrégats éventuellement vides.
- **Données rendues avec la décision :** contextual_preferences : observations, acceptance_fraction, verified_outcomes, verified_restorations ; excluded.
- **Entraînement ou estimation :** Agrégation de préférences observées ; aucun fine-tuning Llama ni apprentissage automatique d’une politique.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_2_11({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les préférences observées et leur biais de sélection. Le mot learning ne signifie ni fine-tuning Llama ni modification automatique des règles.
- **Avantage attendu :** Comprendre les choix des opérateurs pour améliorer les futures recommandations.
- **Limite et revue humaine :** Agrégation empirique sujette au biais de sélection ; aucune politique modifiée automatiquement. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO2 — 2.14 — Journal d’audit des actions

- **Nom d’origine :** Action Audit Trail.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-2.14` / `analyze_2_14` ; méthode `append_only_audit`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Ajoute un événement structuré avec masquage des secrets, identifiant unique et chaîne de hachage vérifiée.
- **Moment de décision :** Lors de l’enregistrement d’une décision.
- **Entrées JSON requises :** decision_at, event.
- **Architecture métier :** Décision → événement → journal local → contrôle d’intégrité et revue. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Prendre un chemin de journal choisi par le runtime, pas par le modèle ; masquer les clés sensibles et retirer certains corps de texte bruts ; verrouiller le journal ; vérifier la chaîne existante ; détecter les doublons d’ID ; ajouter sequence, previous_hash, event, recorded_at et hash ; synchroniser sur disque.
- **Résultats possibles :** audited ; duplicate=true pour un même événement déjà enregistré ; erreur si conflit d’ID, chaîne invalide ou verrou indisponible.
- **Données rendues avec la décision :** entry ; duplicate ; integrity_verified. Le journal est local et sa chaîne n’a pas d’ancrage externe.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_2_14({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Résumer l’événement et le contrôle d’intégrité. L’ajout est effectué avant l’explication Llama ; éviter de représenter le modèle comme auteur du stockage ou garant d’inviolabilité.
- **Avantage attendu :** Conserver une trace des décisions et détecter des modifications du journal courant.
- **Limite et revue humaine :** Stockage local ; ne constitue pas un registre externe inviolable. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO3 — 3.01 — Risque avant déploiement

- **Nom d’origine :** Pre-Flight Deployment Risk Scoring.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-3.01` / `analyze_3_01` ; méthode `supervised_logistic`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Calcule un score d’incident après déploiement à partir des changements, tests, couverture et historique.
- **Moment de décision :** À la revue précédant le déploiement.
- **Entrées JSON requises :** decision_at, history, features.
- **Caractéristiques exactes de la baseline :** changed_files, test_failure_count, changed_line_coverage_pct, prior_deployment_failure_rate, config_diff_count.
- **Architecture métier :** Artefact prêt → caractéristiques préflight → score → revue de déploiement. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Cible métier : incident après déploiement. Employer la baseline StandardScaler + LogisticRegression sur les caractéristiques préflight, avec historique antérieur, groupes purgés et holdout ultérieur. Les résultats des tests peuvent être connus au préflight, contrairement au moment avant-run de 1.02.
- **Résultats possibles :** scored | needs_data.
- **Données rendues avec la décision :** class_score non calibré ; features ; effectifs et groupes train/holdout ; métriques du holdout fourni ; training_digest.
- **Entraînement ou estimation :** Oui, ajustement d’une régression logistique séparée de Llama, avec StandardScaler et holdout chronologique purgé. Aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_3_01({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer le score de risque pré-déploiement et son horizon. Ne pas réutiliser le score d’échec de pipeline comme si la cible était identique.
- **Avantage attendu :** Aider à concentrer la revue sur les versions potentiellement risquées.
- **Limite et revue humaine :** Cible distincte d’un échec de pipeline ; labels réels requis et score non calibré. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ajouter une branche séparée historique → scaler + régression → holdout → score, avec « baseline supervisée distincte ».

### BO3 — 3.02 — Risque de défaut par module

- **Nom d’origine :** Module-Level Defect Prediction.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-3.02` / `analyze_3_02` ; méthode `supervised_logistic`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Calcule un score de défaut confirmé pour un module à partir du churn, de la complexité et de la couverture.
- **Moment de décision :** Lors de la revue d’un changement de module.
- **Entrées JSON requises :** decision_at, history, features.
- **Caractéristiques exactes de la baseline :** module_churn, prior_confirmed_defect_rate, complexity_delta, changed_line_coverage_pct.
- **Architecture métier :** Module modifié → métriques disponibles → score → tests et revue ciblés. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Cible métier : défaut confirmé lié à un changement de module. Employer la baseline StandardScaler + LogisticRegression avec churn, défauts historiques, complexité et couverture. Même purge temporelle et de groupes que les autres baselines ; les labels doivent être revus humainement.
- **Résultats possibles :** scored | needs_data.
- **Données rendues avec la décision :** class_score non calibré ; effectifs et groupes train/holdout ; métriques sur les labels fournis ; training_digest.
- **Entraînement ou estimation :** Oui, ajustement d’une régression logistique séparée de Llama, avec StandardScaler et holdout chronologique purgé. Aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_3_02({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer un indicateur pour prioriser les revues de module. Le score n’est pas un défaut découvert dans le code.
- **Avantage attendu :** Prioriser la vérification des modules à examiner.
- **Limite et revue humaine :** Baseline sur historique fourni ; un score ne prouve pas l’existence d’un défaut. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ajouter une branche séparée historique → scaler + régression → holdout → score, avec « baseline supervisée distincte ».

### BO3 — 3.03 — Contrôle des vulnérabilités

- **Nom d’origine :** Dependency Vulnerability Gating.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-3.03` / `analyze_3_03` ; méthode `scanner_policy`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Évalue un rapport complet de scanner, la fraîcheur de sa base et les sévérités bloquées par la politique.
- **Moment de décision :** Après un scan et avant une release.
- **Entrées JSON requises :** decision_at, scan, policy.
- **Architecture métier :** Artefact → scanner externe → rapport fourni → décision de contrôle → gate CI à intégrer. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Exiger complete=true, scanner, version, artifact, available_at et database_as_of ; vérifier la chronologie et la fraîcheur de la base ; comparer les findings aux sévérités bloquées. Une sévérité UNKNOWN reste inconnue ; un rapport incomplet ou trop ancien donne needs_data.
- **Résultats possibles :** blocked | unknown | no_policy_violation | needs_data.
- **Données rendues avec la décision :** blocked ; unknown ; artifact ; scanner.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_3_03({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les findings importés et la politique. Le scanner externe reste un producteur de données à brancher, pas un outil exécuté ici par Llama. no_policy_violation ne signifie pas absence de toute vulnérabilité.
- **Avantage attendu :** Rendre une décision de sécurité traçable et éviter de traiter un scan incomplet comme sain.
- **Limite et revue humaine :** Le laboratoire lit le rapport fourni ; l’exemple fictif n’est pas un scan réel. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO3 — 3.04 — Détection de dérive de configuration

- **Nom d’origine :** Configuration Drift Detection.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-3.04` / `analyze_3_04` ; méthode `structural_diff`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Compare structurellement une configuration observée à une référence versionnée et expose les différences.
- **Moment de décision :** Avant déploiement ou lors d’une comparaison d’état.
- **Entrées JSON requises :** decision_at, expected_config, observed_config, reference_version.
- **Architecture métier :** Référence approuvée + état observé → différences JSON Pointer → revue de dérive. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Aplatir les objets par chemins JSON Pointer en préservant les objets vides ; comparer les types/valeurs et la présence ; comparer les tableaux atomiquement ; appliquer les chemins ignorés et marquer les chemins approuvés exactement fournis.
- **Résultats possibles :** differences ; data.diff vide signifie aucune différence détectée dans le périmètre comparé.
- **Données rendues avec la décision :** diff : path, expected, observed, expected_present, observed_present, approved ; reference_version.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_3_04({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les écarts précis et les points à arbitrer. Une dérive approuvée est marquée, pas automatiquement une erreur de production.
- **Avantage attendu :** Repérer précisément les écarts, y compris les valeurs absentes et les changements de type.
- **Limite et revue humaine :** Les snapshots et les chemins approuvés sont fournis ; aucune collecte automatique du runtime. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO3 — 3.05 — Détection de mauvaise configuration IaC

- **Nom d’origine :** IaC Misconfiguration Detection.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-3.05` / `analyze_3_05` ; méthode `iac_static_rules`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Inspecte des ressources normalisées avec des règles sur SSH public et stockage public ou non chiffré.
- **Moment de décision :** Avant l’application de l’infrastructure.
- **Entrées JSON requises :** decision_at, iac_resources.
- **Architecture métier :** Ressources IaC normalisées → analyse statique → constats → correction et revue. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Lire les ressources normalisées de types security_group ou storage. Détecter SSH accessible depuis 0.0.0.0/0 ou ::/0 avec la plage de ports couvrant 22 ; vérifier les booléens public et encrypted du stockage ; marquer les types non reconnus et champs absents comme inconnus.
- **Résultats possibles :** misconfiguration | unknown | no_scoped_violation.
- **Données rendues avec la décision :** findings avec resource et rule ; unsupported_or_missing.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_3_05({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les règles effectivement couvertes et les ressources non analysées. Ne pas représenter Checkov, tfsec ou un parseur Terraform complet comme installé.
- **Avantage attendu :** Détecter tôt certains paramètres d’infrastructure exposés.
- **Limite et revue humaine :** Règles limitées ; les ressources non prises en charge restent inconnues, pas déclarées sûres. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO3 — 3.06 — Détection des lacunes de couverture

- **Nom d’origine :** Test Coverage Gap Detection.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-3.06` / `analyze_3_06` ; méthode `versioned_coverage_diff`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Compare les lignes exécutables modifiées et couvertes dans la même révision, avec état inconnu si un fichier manque.
- **Moment de décision :** Après les tests du commit modifié.
- **Entrées JSON requises :** decision_at, commit_id, coverage_commit_id, changed_lines, covered_lines.
- **Architecture métier :** Diff du commit + couverture correspondante → lignes non couvertes → tests complémentaires. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Exiger commit_id=coverage_commit_id ; contrôler les listes de lignes exécutables positives ; pour chaque fichier connu de la couverture, calculer changed_lines moins covered_lines ; déclarer inconnus les fichiers sans données. Une couverture d’un autre commit est inutilisable.
- **Résultats possibles :** unknown | coverage_gaps | covered | needs_data.
- **Données rendues avec la décision :** uncovered_changed_lines ; missing_coverage_files.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_3_06({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les lignes à tester et les fichiers inconnus. covered ne prouve pas la pertinence des assertions ni l’absence de défaut.
- **Avantage attendu :** Montrer où des tests supplémentaires peuvent être nécessaires.
- **Limite et revue humaine :** Couverture de lignes uniquement ; ne mesure pas la qualité des assertions. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO3 — 3.12 — Préparation au rollback

- **Nom d’origine :** Rollback Readiness Score.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-3.12` / `analyze_3_12` ; méthode `three_state_readiness`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Vérifie des preuves fraîches pour l’artefact, la procédure, le schéma, les dépendances, les droits et la santé.
- **Moment de décision :** Avant déploiement ou retour arrière.
- **Entrées JSON requises :** decision_at, target_context, rollback_checks.
- **Architecture métier :** Contexte cible → checklist de preuves → readiness → revue de rollback. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Vérifier six contrôles : artifact, procedure_test, schema_compatibility, dependencies, permissions, health_criteria. Chaque preuve exige passed booléen, evidence_id, même target_context et observed_at ≤ available_at ≤ decision_at < valid_until. Un contrôle false donne not_ready ; un contrôle inconnu donne unknown ; tous true donnent ready_for_human_review.
- **Résultats possibles :** not_ready | unknown | ready_for_human_review | needs_data.
- **Données rendues avec la décision :** checks : passed à trois états et evidence_id pour chaque contrôle.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_3_12({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer exactement quelles preuves manquent ou sont périmées. ready_for_human_review n’est pas une garantie de rollback réussi.
- **Avantage attendu :** Identifier les éléments manquants avant de compter sur un retour arrière.
- **Limite et revue humaine :** Readiness à trois états ; ne prédit pas la réussite de la restauration. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO4 — 4.01 — Prévision du délai de livraison

- **Nom d’origine :** Delivery Timeline Forecasting.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-4.01` / `analyze_4_01` ; méthode `empirical_dag_forecast`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Estime des quantiles de durée restante en rééchantillonnant les durées historiques comparables sur le graphe.
- **Moment de décision :** Avant ou pendant le pipeline.
- **Entrées JSON requises :** decision_at, pipeline_graph, duration_history.
- **Architecture métier :** Graphe + état actuel + durées antérieures → estimation P50/P90 → information de livraison. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Valider un DAG ; utiliser les durées historiques disponibles et terminées pour le même context. Les nœuds completed ont durée restante zéro ; pour running, garder les durées dépassant elapsed_min et retrancher cet âge. Exiger au moins trois échantillons utilisables par nœud non terminé ; réaliser 256 tirages avec graine 42 ; calculer la durée du DAG pour chaque tirage puis P50/P90.
- **Résultats possibles :** forecast | needs_data ; erreur pour un graphe invalide ou cyclique.
- **Données rendues avec la décision :** remaining_p50_min ; remaining_p90_min ; samples=256 ; excluded.
- **Entraînement ou estimation :** Rééchantillonnage empirique des durées disponibles ; aucun entraînement d’un réseau ni de Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_4_01({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les quantiles restants et les hypothèses. Les nœuds failed ou blocked nécessitent des données/états adaptés avant cette prévision.
- **Avantage attendu :** Présenter une fourchette de délai plutôt qu’une promesse de date unique.
- **Limite et revue humaine :** Hypothèses d’indépendance et de ressources parallèles illimitées ; aucun calendrier ni SLA validé. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO4 — 4.02 — Propagation du risque entre pipelines

- **Nom d’origine :** Cross-Pipeline Dependency Risk Propagation.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-4.02` / `analyze_4_02` ; méthode `typed_dependency_graph`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Propage le blocage sur les dépendances fortes en tenant compte des entrées en cache, et sépare les impacts possibles.
- **Moment de décision :** Quand une dépendance échoue ou est bloquée.
- **Entrées JSON requises :** decision_at, pipeline_graph.
- **Architecture métier :** État des pipelines + liens typés → propagation → dépendants à examiner. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Valider le DAG ; calculer les descendants potentiels depuis source ; partir des nœuds failed/blocked ; propager le blocage sur les arêtes hard sauf si le dépendant a cached_input_valid=true ; conserver les arêtes de type inconnu. Une arête soft ne transmet pas automatiquement le blocage.
- **Résultats possibles :** propagated ; les listes de dépendants peuvent être vides.
- **Données rendues avec la décision :** potentially_affected ; blocked_by_hard_dependencies ; unknown_edges ; owners ; observed_unhealthy.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_4_02({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer la différence entre portée potentielle et blocage soutenu par les états. Pas de multiplication de probabilités ni de propagation causale démontrée.
- **Avantage attendu :** Voir quels pipelines peuvent être bloqués par un incident amont.
- **Limite et revue humaine :** Le graphe, les états et les caches sont fournis ; pas de probabilité causale calculée. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO4 — 4.03 — Détection précoce d’anomalies

- **Nom d’origine :** Early-Warning Anomaly Detection.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-4.03` / `analyze_4_03` ; méthode `robust_temporal_threshold`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Compare une valeur à la médiane et à la dispersion robuste d’un historique antérieur de même contexte.
- **Moment de décision :** À l’arrivée d’une nouvelle observation.
- **Entrées JSON requises :** decision_at, history, observed_value, context.
- **Architecture métier :** Mesure actuelle + baseline comparable → signal d’écart → investigation. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Retenir au moins cinq mesures antérieures du même context ; calculer médiane m et MAD ; seuil=max(minimum_delta, 3×1,4826×MAD) ; comparer |observed_value−m| au seuil. Une valeur strictement au-dessus donne un signal.
- **Résultats possibles :** anomaly_signal | within_baseline | needs_data.
- **Données rendues avec la décision :** median ; MAD ; threshold ; value ; eligible_count ; excluded.
- **Entraînement ou estimation :** Baseline médiane/MAD estimée à partir du contexte historique ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_4_03({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer l’écart au contexte historique et les limites du signal. Ne pas annoncer un futur incident certain ni un taux de détection non mesuré.
- **Avantage attendu :** Repérer des déviations avant qu’elles ne passent inaperçues.
- **Limite et revue humaine :** Signal statistique ; saisonnalité, persistance et déduplication des alertes restent à valider. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO4 — 4.04 — Analyse du comportement CI/CD

- **Nom d’origine :** Large-Scale CI/CD Behavior Analysis.
- **Statut dans la sélection :** sélectionnée.
- **Agent et outil :** `agent-4.04` / `analyze_4_04` ; méthode `cohort_analytics`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Agrège les runs par type, sépare les annulations, exclut les doublons et décrit les durées et échecs.
- **Moment de décision :** Lors d’une revue de période.
- **Entrées JSON requises :** decision_at, runs, period_start, period_end.
- **Architecture métier :** Runs datés → période et cohortes → indicateurs descriptifs → revue de performance. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Valider period_start < period_end ≤ decision_at ; filtrer les runs disponibles ; dédupliquer les IDs ; compter les runs ouverts et hors période ; garder success, failed, cancelled ; agréger par pipeline_type ; calculer la fréquence d’échec avec dénominateur success+failed, annulations séparées, et la médiane des durées retenues.
- **Résultats possibles :** descriptive ; cohortes éventuellement vides, taux null si dénominateur nul.
- **Données rendues avec la décision :** cohorts : count, statuses, failure_rate_excluding_cancelled, median_duration_min ; excluded ; other_counts.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_4_04({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les populations et dénominateurs. Ne pas extrapoler une tendance causale ou un passage à grande échelle à partir de ces agrégats.
- **Avantage attendu :** Comprendre la population analysée et comparer les comportements avec des dénominateurs explicites.
- **Limite et revue humaine :** Analyse descriptive ; les petites fixtures ne démontrent pas une capacité à grande échelle. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO4 — 4.05 — Estimation de dépassement SLA

- **Nom d’origine :** SLA Breach Prediction.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-4.05` / `analyze_4_05` ; méthode `forecast_tail`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Compare les durées restantes simulées à l’échéance et calcule la fraction estimée de dépassement.
- **Moment de décision :** Lors du suivi d’une échéance de livraison.
- **Entrées JSON requises :** decision_at, pipeline_graph, duration_history, deadline.
- **Architecture métier :** Prévision de durée + deadline → fraction de dépassement → revue du risque de délai. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Réutiliser la même distribution empirique des durées restantes que 4.01 ; calculer le temps disponible jusqu’à deadline ; compter les tirages dont la durée restante dépasse ce temps ; diviser par 256. Une échéance dépassée est traitée dans cette comparaison mais aucun rétablissement n’est supposé.
- **Résultats possibles :** sla_estimate | needs_data.
- **Données rendues avec la décision :** remaining_p50_min ; remaining_p90_min ; estimated_breach_fraction ; samples ; excluded.
- **Entraînement ou estimation :** Rééchantillonnage empirique des durées disponibles ; aucun entraînement d’un réseau ni de Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_4_05({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer une fraction empirique de dépassement et sa dépendance aux hypothèses de prévision. Ce n’est pas une probabilité SLA calibrée.
- **Avantage attendu :** Mettre en évidence une échéance potentiellement difficile à tenir.
- **Limite et revue humaine :** Fréquence empirique issue de la prévision ; pas une probabilité calibrée. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO4 — 4.09 — Détection du chemin critique

- **Nom d’origine :** Critical Path Detection.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-4.09` / `analyze_4_09` ; méthode `dag_longest_path`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Calcule le chemin le plus long sur tout le DAG, la durée et les marges ; rejette les cycles.
- **Moment de décision :** Lors de l’analyse du graphe de pipeline.
- **Entrées JSON requises :** decision_at, pipeline_graph.
- **Architecture métier :** Graphe + durées → chemin critique et marges → choix des étapes à optimiser. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Valider les durées finies et non négatives ; trier topologiquement tous les composants du graphe ; calculer les fins au plus tôt et le chemin le plus long ; remonter les débuts au plus tard ; produire les marges. Un cycle, même déconnecté du nœud source, est rejeté.
- **Résultats possibles :** critical_path ; erreur pour cycle, durée invalide ou nœud référencé absent.
- **Données rendues avec la décision :** duration_min ; path ; slack_min. Un graphe vide produit une durée zéro et un chemin vide.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_4_09({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les étapes critiques et les marges calculées. Aucun modèle de langage n’est nécessaire au calcul du plus long chemin.
- **Avantage attendu :** Identifier les étapes dont la durée pèse sur la fin de livraison.
- **Limite et revue humaine :** Calcul sans contraintes de ressources partagées ni calendrier. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

### BO4 — 4.10 — Cartographie de l’impact d’incident

- **Nom d’origine :** Incident Impact Mapping.
- **Statut dans la sélection :** secours.
- **Agent et outil :** `agent-4.10` / `analyze_4_10` ; méthode `graph_impact_ownership`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. Cartographie les composants accessibles depuis la source, leurs propriétaires et les états malsains observés.
- **Moment de décision :** Après l’observation d’un incident amont.
- **Entrées JSON requises :** decision_at, pipeline_graph.
- **Architecture métier :** Incident source + graphe + propriétaires → carte d’impact → coordination des responsables. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** Utiliser le même parcours de descendants et les mêmes états que 4.02 ; exclure source de la liste d’impact ; joindre les propriétaires fournis, éventuellement null, et les nœuds descendants explicitement failed. Séparer toute atteinte potentielle d’un état malsain observé.
- **Résultats possibles :** impact_mapped ; listes éventuellement vides, propriétaires éventuellement inconnus.
- **Données rendues avec la décision :** potentially_affected ; owners ; observed_unhealthy ; blocked_by_hard_dependencies ; unknown_edges.
- **Entraînement ou estimation :** Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `analyze_4_10({})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. Expliquer les responsables connus et inconnus ainsi que le périmètre à vérifier. L’outil n’infère pas automatiquement les propriétaires et ne leur envoie aucun message.
- **Avantage attendu :** Aider à contacter les équipes concernées et définir le périmètre d’investigation.
- **Limite et revue humaine :** Portée potentielle distincte d’un impact réel ; dépend des métadonnées fournies. L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». Ne pas dessiner de pipeline de fine-tuning.

## 8. Modèle exact de sortie à expliquer graphiquement

En mode Llama, une revue structurée prend cette forme :

```json
{
  "decision": "<décision exacte de l’outil>",
  "evidence_id": "<référence réellement remise au modèle>",
  "explanation": "<courte explication fondée sur les données disponibles>",
  "next_check": "<prochain contrôle proposé, jamais exécuté ici>"
}
```

Ce gabarit est symbolique, pas une exécution ou un résultat mesuré. Le résultat calculé complet reste séparé dans `computed`. Sur une erreur de référence ou de décision, montrer `llm.status=invalid` et conserver les deux sorties. Sur une panne du serveur Ollama, le calcul peut exister mais la revue est `blocked`. Sur une entrée sans champ requis, le calcul peut retourner `needs_data` et Llama peut expliquer ce manque sans inventer une valeur.

## 9. Checklist finale de fidélité

Avant chaque rendu, vérifie : 31 idées uniques ; 16 sélectionnées et 15 de secours ; Llama partagé sans fine-tuning ; seulement quatre baselines logistiques ajustées ; données fournies distinctes des connecteurs envisagés ; outil calculé avant l’appel Llama ; paramètres d’outil exactement `{}` ; statut Llama distinct de la décision ; scores non calibrés ; causes non confirmées ; simulation JSON distincte de Docker ; pas de gate externe ou d’actuateur prétendu installé ; avantages non mesurés ; exemples fictifs clairement signalés ; labels lisibles et exacts.

Références factuelles de l’export : `delivery_agents/catalog.py`, `delivery_agents/presentation.py`, `delivery_agents/operations.py`, `delivery_agents/runtime.py`, `delivery_agents/audit.py`, `capabilities.py`, `server.py`, `docs/AGENTS_INTERFACE_VALIDATION.md`. Les données de ce prompt décrivent le prototype inspecté le 3 octobre 2026, pas une plateforme de production complète.

Références officielles du protocole, sans déduire leur implémentation complète dans mon prototype : [Ollama tool calling](https://docs.ollama.com/capabilities/tool-calling) et [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs).

FIN DU PROMPT — utilise ces faits pour tes explications, tes légendes et tes images.
