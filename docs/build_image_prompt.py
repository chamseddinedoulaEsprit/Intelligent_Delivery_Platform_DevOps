"""Export a self-contained image brief grounded in the current local agents.

Run from the repository root: python -m docs.build_image_prompt
No model call, fitting, agent execution or modification of historical reports.
"""
from pathlib import Path
from delivery_agents.catalog import SPECS
from delivery_agents.operations import FEATURES
from delivery_agents.presentation import presentation

# Additional technical facts checked against operations.py and capabilities.py.
# Fields: steps, possible decisions, output data, exact Llama interpretation role.
TECH = {
 '1.01': (
  'Écarter les logs non disponibles à decision_at ; chercher des signatures régulières par mécanisme ; conserver les IDs correspondants. Une seule famille concordante donne la catégorie ; zéro famille ou plusieurs familles donnent unknown. La phase du job est distincte de sa cause.',
  'configuration | dependency | infrastructure | tests | code | unknown',
  'matches : catégories et IDs de logs ; excluded : éléments écartés ; phase : phase observée ou unknown.',
  'Expliquer les signatures et les ambiguïtés. Ne pas reclasser une simple erreur de connexion en bug de code sans preuve.'),
 '1.02': (
  'Cible métier : échec du run. Vérifier les labels binaires et les dates ; trier l’historique ; réserver le quart chronologiquement le plus récent ; purger du train les groupes du holdout et les labels connus trop tard. Ajuster StandardScaler puis LogisticRegression sur le train uniquement ; évaluer le holdout ; calculer le score du run courant.',
  'scored | needs_data',
  'class_score ; score_type=uncalibrated_logistic_output ; training_rows ; holdout_rows ; training_groups ; holdout_groups ; holdout_balanced_accuracy ; holdout_brier ; training_digest.',
  'Expliquer les données utilisées, le score non calibré et les limites du holdout. Le modèle de langage ne prédit pas lui-même l’échec et ne calcule pas le score.'),
 '1.03': (
  'Utiliser started_at et restored_at des incidents disponibles ; les incidents non rétablis sont censurés à la date de décision. Construire une courbe Kaplan–Meier à partir des événements et des populations à risque ; conditionner sur incident_age_min ; rechercher la médiane du temps restant. Si la courbe ne permet pas cette médiane, laisser null.',
  'estimated | unresolved_tail | needs_data',
  'remaining_median_min, éventuellement null ; at_risk_at_age ; censored ; events ; survival_curve ; excluded.',
  'Expliquer une estimation conditionnelle et la censure ; signaler une queue non résolue. Ne pas présenter cette médiane comme une garantie ni comme le MTTR moyen de l’équipe.'),
 '1.04': (
  'Filtrer les tentatives disponibles ; regrouper par test_id, commit_id, environment_id, artifact_id, seed et order_id. Rechercher pass et fail dans un même groupe. Les groupes incomplets sont comptés séparément ; des conditions différentes ne prouvent pas le caractère flaky.',
  'suspected_flaky | insufficient_controls | no_mixed_outcomes',
  'suspects : groupes à résultats mixtes ; incomplete_attempts ; excluded.',
  'Expliquer pourquoi un test est suspect ou pourquoi les contrôles manquent ; proposer une reproduction. Ne pas annoncer un flaky confirmé.'),
 '1.07': (
  'Retenir les documents historiques disponibles avant decision_at et exclure l’incident courant ; construire TF-IDF avec unigrammes et bigrammes ; calculer la similarité cosinus de query_text ; retourner au maximum cinq correspondances de score positif.',
  'retrieved | needs_data',
  'matches avec id, text, similarity ; historical_resolution reste null pour cet agent.',
  'Présenter les incidents réellement retournés et leur pertinence textuelle. Ne pas inventer un incident ni interpréter la similarité comme une probabilité de cause.'),
 '1.08': (
  'Même recherche TF-IDF temporelle que 1.07 ; ne proposer que les correspondances dont une résolution existe et dont resolution_available_at est antérieure ou égale à la décision. Restituer la procédure historique, puis faire vérifier son applicabilité.',
  'recommendations | needs_data',
  'matches avec id, text, similarity, historical_resolution disponible.',
  'Expliquer une procédure sourcée et les vérifications à effectuer avant de l’utiliser. Pas de patch généré et validé, pas d’application automatique.'),
 '1.09': (
  'Retenir les commits disponibles ; intersecter leurs fichiers modifiés avec symptom_files ; trier par nombre de fichiers communs ; choisir le premier candidat avec recouvrement comme next_reproduction. Sans recouvrement, next_reproduction reste null.',
  'candidates ; liste éventuellement vide ou sans recouvrement',
  'ranked : commit et overlap ; next_reproduction ; excluded.',
  'Expliquer l’ordre d’investigation et proposer une vérification contrôlée. Aucun git bisect ni checkout n’est exécuté par cet outil.'),
 '2.01': (
  'Vérifier les booléens destructive et reversible de l’action ; examiner preconditions, backup, restoration_test et scope_verified. Une action destructive, non réversible ou un contrôle false donne high ; des preuves inconnues donnent unknown ; tous les contrôles satisfaits donnent bounded. Calculer séparément la proportion de contrôles renseignés.',
  'high | unknown | bounded | needs_data',
  'risk_tier ; checks à trois états ; evidence_completeness ; success_probability=null.',
  'Expliquer les facteurs de risque et les contrôles manquants. Ne pas transformer la complétude en probabilité de succès ni bounded en autorisation.'),
 '2.02': (
  'Retenir les observations disponibles ; rejeter une chronologie impossible ; restituer les faits, les éléments écartés et les hypothèses fournies. confirmed_cause reste null. Ce dossier est préparé pour une explication et une validation causale ultérieure.',
  'evidence_dossier ; dossier éventuellement vide si aucune observation éligible',
  'facts ; excluded ; confirmed_cause=null ; hypotheses.',
  'Relier les faits et les hypothèses dans une explication courte, avec incertitude. Le code ne confirme aucune cause par corrélation.'),
 '2.03': (
  'Filtrer les logs ; rechercher les signatures fournies pour chaque composant ; compter les signatures correspondantes ; trier les emplacements ; joindre les IDs des logs où les signatures apparaissent. Aucun parcours autonome de tout le code n’est exécuté.',
  'localized | unknown',
  'ranked_locations avec location, matched_signatures et evidence_ids ; excluded.',
  'Expliquer les emplacements proposés et le prochain contrôle. Exemple fictif : Redis refuse db=99 ; le chemin à inspecter est /services/vote/redis/db, pas automatiquement le code du worker.'),
 '2.08': (
  'Évaluer chaque candidate avec la politique de 2.09/2.04 ; exclure les candidates non admissibles ; trier les restantes par réversibilité, nombre de références distinctes, coût estimé puis ID. Le nombre de références ne vérifie pas leur pertinence.',
  'ranked | no_admissible_action',
  'ranked : id, reversible, support_count, estimated_cost ; rejected avec raisons de politique.',
  'Expliquer le classement et les refus. Ne pas inventer une probabilité de réparation ; vérifier avec l’opérateur la pertinence des preuves et des coûts.'),
 '2.07': (
  'Copier profondément state ; appliquer uniquement des remplacements de chemins dictionnaire JSON Pointer existants ; conserver des empreintes avant/après ; évaluer chaque assertion equals sur la copie. Refuser chemins non valides et assertions absentes. L’original reste inchangé.',
  'simulation_passed | simulation_failed | needs_data',
  'before_digest ; after_digest ; simulated_state ; checks ; scope=configuration_copy.',
  'Expliquer les assertions qui passent ou échouent. Même simulation_passed ne démontre pas que l’application redémarre ni que des effets runtime sont sûrs.'),
 '2.06': (
  'Cible métier : service rétabli après un rollback dans un contexte précis. Utiliser la même baseline StandardScaler + LogisticRegression et le même holdout chronologique purgé que 1.02, avec des caractéristiques de rollback. Ne pas confondre prédiction de restauration et checklist de disponibilité.',
  'scored | needs_data',
  'class_score non calibré ; provenance ; effectifs et groupes train/holdout ; métriques du holdout fourni ; empreinte train.',
  'Expliquer le score et les limites des labels ; rappeler que les agents 3.12 et 2.04 traitent respectivement la readiness et l’approbation. Aucun rollback exécuté.'),
 '2.11': (
  'Filtrer les retours disponibles ; regrouper par context et action_kind ; calculer la fréquence d’acceptation ; compter séparément les résultats restored vérifiés et disponibles via outcome_available_at. Une action acceptée mais inefficace reste distincte d’une restauration.',
  'preferences_learned ; agrégats éventuellement vides',
  'contextual_preferences : observations, acceptance_fraction, verified_outcomes, verified_restorations ; excluded.',
  'Expliquer les préférences observées et leur biais de sélection. Le mot learning ne signifie ni fine-tuning Llama ni modification automatique des règles.'),
 '2.04': (
  'Valider kind, environment, parameters, destructive, reversible ; appliquer la liste d’actions/environnements/valeurs autorisés ; exiger une approbation pour les actions destructives, non réversibles ou les environnements concernés. Vérifier action_digest, reviewer, issued_at, expires_at ; la signature de l’identité n’est pas authentifiée.',
  'needs_data | denied | approval_required | approved_for_review | eligible_for_review',
  'reasons ; décision de revue, jamais une autorisation effective.',
  'Expliquer pourquoi une approbation est exigée ou pourquoi les données d’approbation sont insuffisantes. Ne pas remplacer la politique par un seuil de confiance du LLM.'),
 '2.09': (
  'Même moteur de politique que 2.04 ; priorité au refus des types, environnements et paramètres hors liste. Une politique sans autorisations explicites refuse par défaut les actions renseignées. Si l’action est admissible, appliquer aussi les conditions d’approbation.',
  'needs_data | denied | approval_required | approved_for_review | eligible_for_review',
  'reasons, par exemple kind_not_allowed, environment_not_allowed ou parameter_not_allowed:<champ>.',
  'Expliquer la règle et le refus. Aucun avis de Llama ne peut rendre une action interdite admissible.'),
 '2.14': (
  'Prendre un chemin de journal choisi par le runtime, pas par le modèle ; masquer les clés sensibles et retirer certains corps de texte bruts ; verrouiller le journal ; vérifier la chaîne existante ; détecter les doublons d’ID ; ajouter sequence, previous_hash, event, recorded_at et hash ; synchroniser sur disque.',
  'audited ; duplicate=true pour un même événement déjà enregistré ; erreur si conflit d’ID, chaîne invalide ou verrou indisponible',
  'entry ; duplicate ; integrity_verified. Le journal est local et sa chaîne n’a pas d’ancrage externe.',
  'Résumer l’événement et le contrôle d’intégrité. L’ajout est effectué avant l’explication Llama ; éviter de représenter le modèle comme auteur du stockage ou garant d’inviolabilité.'),
 '3.01': (
  'Cible métier : incident après déploiement. Employer la baseline StandardScaler + LogisticRegression sur les caractéristiques préflight, avec historique antérieur, groupes purgés et holdout ultérieur. Les résultats des tests peuvent être connus au préflight, contrairement au moment avant-run de 1.02.',
  'scored | needs_data',
  'class_score non calibré ; features ; effectifs et groupes train/holdout ; métriques du holdout fourni ; training_digest.',
  'Expliquer le score de risque pré-déploiement et son horizon. Ne pas réutiliser le score d’échec de pipeline comme si la cible était identique.'),
 '3.02': (
  'Cible métier : défaut confirmé lié à un changement de module. Employer la baseline StandardScaler + LogisticRegression avec churn, défauts historiques, complexité et couverture. Même purge temporelle et de groupes que les autres baselines ; les labels doivent être revus humainement.',
  'scored | needs_data',
  'class_score non calibré ; effectifs et groupes train/holdout ; métriques sur les labels fournis ; training_digest.',
  'Expliquer un indicateur pour prioriser les revues de module. Le score n’est pas un défaut découvert dans le code.'),
 '3.03': (
  'Exiger complete=true, scanner, version, artifact, available_at et database_as_of ; vérifier la chronologie et la fraîcheur de la base ; comparer les findings aux sévérités bloquées. Une sévérité UNKNOWN reste inconnue ; un rapport incomplet ou trop ancien donne needs_data.',
  'blocked | unknown | no_policy_violation | needs_data',
  'blocked ; unknown ; artifact ; scanner.',
  'Expliquer les findings importés et la politique. Le scanner externe reste un producteur de données à brancher, pas un outil exécuté ici par Llama. no_policy_violation ne signifie pas absence de toute vulnérabilité.'),
 '3.04': (
  'Aplatir les objets par chemins JSON Pointer en préservant les objets vides ; comparer les types/valeurs et la présence ; comparer les tableaux atomiquement ; appliquer les chemins ignorés et marquer les chemins approuvés exactement fournis.',
  'differences ; data.diff vide signifie aucune différence détectée dans le périmètre comparé',
  'diff : path, expected, observed, expected_present, observed_present, approved ; reference_version.',
  'Expliquer les écarts précis et les points à arbitrer. Une dérive approuvée est marquée, pas automatiquement une erreur de production.'),
 '3.05': (
  'Lire les ressources normalisées de types security_group ou storage. Détecter SSH accessible depuis 0.0.0.0/0 ou ::/0 avec la plage de ports couvrant 22 ; vérifier les booléens public et encrypted du stockage ; marquer les types non reconnus et champs absents comme inconnus.',
  'misconfiguration | unknown | no_scoped_violation',
  'findings avec resource et rule ; unsupported_or_missing.',
  'Expliquer les règles effectivement couvertes et les ressources non analysées. Ne pas représenter Checkov, tfsec ou un parseur Terraform complet comme installé.'),
 '3.12': (
  'Vérifier six contrôles : artifact, procedure_test, schema_compatibility, dependencies, permissions, health_criteria. Chaque preuve exige passed booléen, evidence_id, même target_context et observed_at ≤ available_at ≤ decision_at < valid_until. Un contrôle false donne not_ready ; un contrôle inconnu donne unknown ; tous true donnent ready_for_human_review.',
  'not_ready | unknown | ready_for_human_review | needs_data',
  'checks : passed à trois états et evidence_id pour chaque contrôle.',
  'Expliquer exactement quelles preuves manquent ou sont périmées. ready_for_human_review n’est pas une garantie de rollback réussi.'),
 '3.06': (
  'Exiger commit_id=coverage_commit_id ; contrôler les listes de lignes exécutables positives ; pour chaque fichier connu de la couverture, calculer changed_lines moins covered_lines ; déclarer inconnus les fichiers sans données. Une couverture d’un autre commit est inutilisable.',
  'unknown | coverage_gaps | covered | needs_data',
  'uncovered_changed_lines ; missing_coverage_files.',
  'Expliquer les lignes à tester et les fichiers inconnus. covered ne prouve pas la pertinence des assertions ni l’absence de défaut.'),
 '4.01': (
  'Valider un DAG ; utiliser les durées historiques disponibles et terminées pour le même context. Les nœuds completed ont durée restante zéro ; pour running, garder les durées dépassant elapsed_min et retrancher cet âge. Exiger au moins trois échantillons utilisables par nœud non terminé ; réaliser 256 tirages avec graine 42 ; calculer la durée du DAG pour chaque tirage puis P50/P90.',
  'forecast | needs_data ; erreur pour un graphe invalide ou cyclique',
  'remaining_p50_min ; remaining_p90_min ; samples=256 ; excluded.',
  'Expliquer les quantiles restants et les hypothèses. Les nœuds failed ou blocked nécessitent des données/états adaptés avant cette prévision.'),
 '4.02': (
  'Valider le DAG ; calculer les descendants potentiels depuis source ; partir des nœuds failed/blocked ; propager le blocage sur les arêtes hard sauf si le dépendant a cached_input_valid=true ; conserver les arêtes de type inconnu. Une arête soft ne transmet pas automatiquement le blocage.',
  'propagated ; les listes de dépendants peuvent être vides',
  'potentially_affected ; blocked_by_hard_dependencies ; unknown_edges ; owners ; observed_unhealthy.',
  'Expliquer la différence entre portée potentielle et blocage soutenu par les états. Pas de multiplication de probabilités ni de propagation causale démontrée.'),
 '4.03': (
  'Retenir au moins cinq mesures antérieures du même context ; calculer médiane m et MAD ; seuil=max(minimum_delta, 3×1,4826×MAD) ; comparer |observed_value−m| au seuil. Une valeur strictement au-dessus donne un signal.',
  'anomaly_signal | within_baseline | needs_data',
  'median ; MAD ; threshold ; value ; eligible_count ; excluded.',
  'Expliquer l’écart au contexte historique et les limites du signal. Ne pas annoncer un futur incident certain ni un taux de détection non mesuré.'),
 '4.04': (
  'Valider period_start < period_end ≤ decision_at ; filtrer les runs disponibles ; dédupliquer les IDs ; compter les runs ouverts et hors période ; garder success, failed, cancelled ; agréger par pipeline_type ; calculer la fréquence d’échec avec dénominateur success+failed, annulations séparées, et la médiane des durées retenues.',
  'descriptive ; cohortes éventuellement vides, taux null si dénominateur nul',
  'cohorts : count, statuses, failure_rate_excluding_cancelled, median_duration_min ; excluded ; other_counts.',
  'Expliquer les populations et dénominateurs. Ne pas extrapoler une tendance causale ou un passage à grande échelle à partir de ces agrégats.'),
 '4.05': (
  'Réutiliser la même distribution empirique des durées restantes que 4.01 ; calculer le temps disponible jusqu’à deadline ; compter les tirages dont la durée restante dépasse ce temps ; diviser par 256. Une échéance dépassée est traitée dans cette comparaison mais aucun rétablissement n’est supposé.',
  'sla_estimate | needs_data',
  'remaining_p50_min ; remaining_p90_min ; estimated_breach_fraction ; samples ; excluded.',
  'Expliquer une fraction empirique de dépassement et sa dépendance aux hypothèses de prévision. Ce n’est pas une probabilité SLA calibrée.'),
 '4.09': (
  'Valider les durées finies et non négatives ; trier topologiquement tous les composants du graphe ; calculer les fins au plus tôt et le chemin le plus long ; remonter les débuts au plus tard ; produire les marges. Un cycle, même déconnecté du nœud source, est rejeté.',
  'critical_path ; erreur pour cycle, durée invalide ou nœud référencé absent',
  'duration_min ; path ; slack_min. Un graphe vide produit une durée zéro et un chemin vide.',
  'Expliquer les étapes critiques et les marges calculées. Aucun modèle de langage n’est nécessaire au calcul du plus long chemin.'),
 '4.10': (
  'Utiliser le même parcours de descendants et les mêmes états que 4.02 ; exclure source de la liste d’impact ; joindre les propriétaires fournis, éventuellement null, et les nœuds descendants explicitement failed. Séparer toute atteinte potentielle d’un état malsain observé.',
  'impact_mapped ; listes éventuellement vides, propriétaires éventuellement inconnus',
  'potentially_affected ; owners ; observed_unhealthy ; blocked_by_hard_dependencies ; unknown_edges.',
  'Expliquer les responsables connus et inconnus ainsi que le périmètre à vérifier. L’outil n’infère pas automatiquement les propriétaires et ne leur envoie aucun message.'),
}

HEADER = '''# PROMPT COMPLET À COPIER DANS CHATGPT — ARCHITECTURE DES 31 AGENTS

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

'''

FOOTER = '''## 8. Modèle exact de sortie à expliquer graphiquement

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
'''


def main():
    assert set(TECH)==set(SPECS)
    sections=[]
    for aid in sorted(SPECS):
        s=SPECS[aid]; p=presentation(aid); steps,decisions,data,llama=TECH[aid]
        training=('Oui, ajustement d’une régression logistique séparée de Llama, avec StandardScaler et holdout chronologique purgé. Aucun entraînement Llama.' if aid in FEATURES else
                  'Estimation statistique de survie Kaplan–Meier sur l’historique ; aucun entraînement Llama.' if aid=='1.03' else
                  'Ajustement TF-IDF au corpus pour la recherche ; aucun modèle supervisé de réparation et aucun entraînement Llama.' if aid in ('1.07','1.08') else
                  'Rééchantillonnage empirique des durées disponibles ; aucun entraînement d’un réseau ni de Llama.' if aid in ('4.01','4.05') else
                  'Agrégation de préférences observées ; aucun fine-tuning Llama ni apprentissage automatique d’une politique.' if aid=='2.11' else
                  'Baseline médiane/MAD estimée à partir du contexte historique ; aucun entraînement Llama.' if aid=='4.03' else
                  'Non : règles, calculs déterministes, analyse de graphe ou agrégation selon la méthode ; aucun entraînement Llama.')
        fields=', '.join(('decision_at',*s.required))
        extras='\n- **Caractéristiques exactes de la baseline :** '+', '.join(FEATURES[aid])+'.' if aid in FEATURES else ''
        sections.append(f'''### BO{aid[0]} — {aid} — {p['title']}

- **Nom d’origine :** {s.name}.
- **Statut dans la sélection :** {'sélectionnée' if s.selection=='selected' else 'secours'}.
- **Agent et outil :** `agent-{aid}` / `{s.tool_name}` ; méthode `{s.method}`.
- **Utilisateur et fonction :** développeur/opérateur/responsable selon le workflow. {p['functionality']}
- **Moment de décision :** {p['trigger']}.
- **Entrées JSON requises :** {fields}.{extras}
- **Architecture métier :** {' → '.join(p['workflow'])}. Ce placement est prévu dans le CI/CD ; l’exécution actuelle se fait via le JSON local.
- **Fonctionnement de l’outil :** {steps}
- **Résultats possibles :** {decisions}.
- **Données rendues avec la décision :** {data}
- **Entraînement ou estimation :** {training}
- **Comment Llama donne sa réponse pour cette idée :** après le calcul, appel natif de `{s.tool_name}({{}})` ; remise de l’enveloppe calculée ; JSON decision/evidence_id/explanation/next_check ; validation de schéma, référence et concordance. {llama}
- **Avantage attendu :** {p['benefits']}
- **Limite et revue humaine :** {p['limits']} L’opérateur vérifie les entrées, la portée et l’explication. `authorizes_execution` reste false.
- **Consigne visuelle spécifique :** représenter le calcul décrit ci-dessus comme le cœur du diagramme, les sorties possibles en branches, et Llama dans une carte d’explication optionnelle après le résultat. Afficher « Llama : inférence sans entraînement ». {'Ajouter une branche séparée historique → scaler + régression → holdout → score, avec « baseline supervisée distincte ».' if aid in FEATURES else 'Ne pas dessiner de pipeline de fine-tuning.'}

''')
    text=HEADER+''.join(sections)+FOOTER
    directory=Path(__file__).resolve().parent
    (directory/'PROMPT_IMAGES_31_AGENTS.md').write_text(text,encoding='utf-8')
    (directory/'PROMPT_IMAGES_31_AGENTS.txt').write_text(text,encoding='utf-8')
    print(f'Exported {len(sections)} idea briefs; {len(text)} characters; {len(text.split())} words. No agent or model execution.')

if __name__=='__main__':main()
