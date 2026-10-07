# Rapport de synthèse — Intelligent Delivery Platform

**État documenté au 5 octobre 2026 · Prototype local de laboratoire · Version du rapport 1.0**

Ce rapport explique le projet à un professeur et donne les commandes nécessaires pour le démontrer sur la machine existante. Il résume les composants, les 31 idées, les architectures, les images Docker, les modèles, les preuves et les limites. Il repose sur le dépôt et les traces conservées, sans nouvelle campagne d’inférence ni nouvelle mesure de performance.

## 1. Résumé du projet et périmètre

L’Intelligent Delivery Platform est un prototype d’aide à la livraison logicielle : diagnostiquer les échecs, examiner les remédiations, contrôler les risques avant déploiement et rendre les délais plus visibles. Il combine une application distribuée de démonstration, des outils de calcul spécialisés, des profils de modèle de langage et une interface locale de présentation.

L’utilisateur choisit une idée, reçoit sa fiche et un JSON modifiable, lance un calcul et une proposition du modèle, puis compare les deux. Les résultats restent consultatifs : aucune proposition ne commande une remédiation de production.

| Objectif métier | Fonction dans le prototype | Utilisateur visé, à confirmer pour un pilote |
|---|---|---|
| BO1 — Réduire le blocage des développeurs | Classification, prévision, temps de rétablissement et recherche de connaissances | Développeur et opérateur DevOps |
| BO2 — Automatiser avec contrôle et explication | Risque d’action, diagnostic, politiques, simulation et audit | Opérateur DevOps et responsable de remédiation |
| BO3 — Réduire les échecs évitables au déploiement | Risque préflight, vulnérabilités, configuration, couverture et rollback | Développeur et responsable de release |
| BO4 — Améliorer visibilité et prévisibilité | Délais, graphes, anomalies et analyse des runs | Responsable de livraison et opérateur |

Les bénéfices sont attendus, non mesurés : moins de recherche manuelle, meilleure traçabilité et vérifications plus ciblées. Aucun gain de MTTR ni baisse d’incidents en production n’a été démontré.

Le catalogue contient **31 idées : 16 sélectionnées et 15 de secours**. Les quatre ajouts par rapport au catalogue à 27 sont 2.04, 2.08, 2.09 et 2.14 ; leur statut provient des colonnes sélectionnées/secours des documents fournis. Les idées rejetées sont hors du catalogue présenté ici. Un rôle personnalisé n’est pas la preuve d’un modèle expert entraîné.

## 2. Ce qui est implémenté, exécuté et encore simulé

| Niveau | État vérifiable |
|---|---|
| Application Docker | Vote, Redis, worker, PostgreSQL et Results ; parcours complet exécuté |
| Outils spécialisés | 31 capacités locales ; règles, graphes, recherche, statistiques et baselines supervisées séparées |
| Modèles Llama personnalisés | 31 profils V1 et 31 profils V2 versionnés partageant les poids Llama ; aucun fine-tuning |
| Interface | Service local authentifié sur 8005, JSON préchargés, tâches suivies, annulation coopérative, comparaison et export |
| Simulation CI/CD | Positions avant-run, tests, préflight, incident et revue rejouées ; pas de connecteur CI externe installé |
| Historique prédictif | Données fictives identifiées ; pas d’historique opérationnel suffisant démontré |
| Sources réelles incomplètes | Trivy absent ; diff réel des lignes modifiées manquant pour 3.06 |
| Décision opérationnelle | Revue humaine ; authorizes_execution reste false |

La présence d’un champ, d’un ID ou d’une empreinte ne valide pas la vérité de sa source. Les anciens tests source_only correspondent à une restauration de fichiers ; ils ne sont pas comptés comme validation Docker.

## 3. Architecture globale

[Ouvrir le schéma graphique d’architecture](reports/architecture_projet_idp.svg).

Le projet possède deux parcours complémentaires : le parcours applicatif qui traite un vote, et le parcours d’analyse qui examine des observations et des JSON.

```text
PARCOURS APPLICATIF RÉEL — Docker dans Ubuntu WSL
Navigateur Vote → Flask/Gunicorn → Redis → Worker .NET → PostgreSQL
                                                     → Node.js/Socket.IO → Navigateur Results

PARCOURS D’ANALYSE — service Python local
Navigateur : idée + version + JSON
    → API authentifiée 127.0.0.1:8005 → tâche asynchrone
    → contrat strict → outil spécialisé → résultat calculé
    → contexte borné → profil Ollama V1 ou V2 → proposition originale
    → vérification du format, des références, de la décision et des claims
    → affichage des erreurs et limites → revue humaine
    → SQLite / fichiers JSON / journal local
```

Llama est servi par Ollama sur 127.0.0.1:11434 dans WSL ; dans ce parcours il s’agit d’un service local, pas d’une sixième image de Voting App. L’API de présentation et SQLite sont également hors des cinq conteneurs de l’application. Les traces sont enregistrées sous lab/results/ dans des dossiers distincts.

Le catalogue, les règles et les prompts sont dans le code. Le runtime garde une réponse du modèle même lorsqu’elle contredit le calcul. Une empreinte de contexte donne une référence reproductible, pas une preuve indépendante de vérité.

### 3.1 Composants et fichiers

| Composant | Emplacement | Responsabilité |
|---|---|---|
| Catalogue métier et fiches | delivery_agents/catalog.py, delivery_agents/presentation.py | IDs, statuts, objectifs, méthodes et fiches |
| Calculs spécialisés | delivery_agents/operations.py, platform_lab/tools.py | Algorithmes et adaptateurs durcis |
| Contrats | platform_lab/contracts.py | Types, états autorisés, dates, identités et cohérence |
| Registre supervisé | platform_lab/models.py | Entraînement hors ligne et inférence de version enregistrée |
| Stockage et API de base | platform_lab/store.py, platform_lab/api.py | SQLite, accès local, tâches, événements et métriques |
| Profils V1/V2 | model_workflow/profiles.py, model_workflow/review_v2.py | Rôle et consignes propres à chaque idée |
| Contrôles sémantiques | model_workflow/semantic.py | Claims exacts et quelques conditions vérifiables |
| Workflow actuel | model_workflow/workflow_v2.py | Collecte, sources, 31 appels et liens de suggestions |
| Interface actuelle | model_workflow/server.py, model_workflow/dashboard.html | Service 8005 et parcours du professeur |
| Laboratoire applicatif | lab/controller.py, lab/application_checks.py, platform_lab/laboratory.py | Docker, collecte et essais contrôlés |
| Application démonstrative | lab/worktree/vote, worker, result | Code utilisé pour les builds du laboratoire |

## 4. Docker : images, services et données

Le projet Compose est **idp-voting-lab**. Sa configuration actuelle est lab/compose.json. Les services sont reliés par le réseau Compose et leurs noms DNS : redis et db. Redis et PostgreSQL ne sont pas publiés sur l’hôte.

Les trois images applicatives sont construites localement depuis lab/worktree/. Redis et PostgreSQL utilisent des images de distribution. Le mot healthy est un tag local de scénario de référence, pas une certification de sécurité ou de production.

| Service | Image utilisée | Base ou build | Rôle | Port hôte → conteneur |
|---|---|---|---|---|
| vote | `idp-voting-vote:healthy` | python:3.11-slim | Flask/Gunicorn : saisie du vote | 18080 → 80 |
| redis | `redis:7.2-alpine` | Image de distribution | File de votes | Non publié |
| worker | `idp-voting-worker:healthy` | SDK 7.0 → runtime 7.0 .NET | Consommation et écriture en base | Non publié |
| db | `postgres:15-alpine` | Image de distribution | Stockage PostgreSQL | Non publié |
| result | `idp-voting-result:healthy` | node:18-slim | Lecture et affichage des scores | 18081 → 80 |

Vote enregistre un choix dans la file Redis. Le worker lit les votes et les écrit dans PostgreSQL. Results lit les scores et les publie vers l’interface par Socket.IO. Le volume db-data conserve les données PostgreSQL ; son nom effectif est préfixé par le projet Compose. Redis ne possède pas de volume persistant déclaré dans ce fichier.

Les healthchecks utilisent curl pour Vote et Results, redis-cli ping pour Redis et pg_isready pour PostgreSQL. Le worker n’a pas de healthcheck explicite dans ce Compose : son traitement est contrôlé par les logs et le parcours applicatif, pas par un badge de santé inventé.

### 4.1 Identités des images observées

Les IDs suivants viennent de la collecte du 5 octobre, pas d’une interrogation Docker pendant la rédaction. Ce sont des **IDs d’images locales**, distincts d’un digest de manifeste de registre. Les tags et bases des Dockerfiles peuvent évoluer lors d’une reconstruction. Le fichier platform_lab/compose.images.lock.json contient les IDs locaux figés ; il fonctionne sur une machine où ces images existent déjà, pas comme une recette universelle de téléchargement.

| Image observée | ID local | Plateforme |
|---|---|---|
| redis:7.2-alpine | `sha256:dba89ec3fc9542f476086f4468763aeb23a45ef61ffcf6108ec5d2be5a82f182` | linux/amd64 |
| postgres:15-alpine | `sha256:319d040b5d68e3e5b98a238f0b5d375b4b4d9c5b3a6a9afb0308a8bcf0de72a5` | linux/amd64 |
| idp-voting-vote:healthy | `sha256:d5c81e48a6592dbb2b00d4593442720fb0c3921eddf14c4bf3c66dee6901aa25` | linux/amd64 |
| idp-voting-worker:healthy | `sha256:3e973214cab308802cfdd930dce4854fb5a86316eb97e672e092a4c3f963572f` | linux/amd64 |
| idp-voting-result:healthy | `sha256:e1def4c5f0bbfabb90dbeec8e728dfa15aad5d0a460d3e56302e97d1a2b0d099` | linux/amd64 |

Les images de base constatées sont Python 3.11-slim pour Vote, .NET SDK/runtime 7.0 pour Worker et Node 18-slim pour Results. Le rapport décrit ces bases existantes ; il ne démontre pas leur adéquation à une future production. Le mot final dans le Dockerfile Vote désigne un stage de build, pas le niveau de maturité de la plateforme.

## 5. Fonctionnement des modèles et décision

### 5.1 Personnalisation Llama

Les profils V1 sont nommés idp-idea-<BO>-<numéro>:<empreinte>. Les profils V2 sont nommés idp-review-<BO>-<numéro>:<empreinte>. Chaque profil contient un rôle, l’objectif, le moment d’intervention, la méthode, les décisions autorisées et des consignes propres à l’idée. Tous utilisent les poids de llama3.1:8b déjà installés.

**Aucun entraînement ni fine-tuning de Llama n’a été effectué.** Un prompt personnalisé modifie le contexte d’inférence, pas les poids. Les 31 profils de chaque version ne sont donc pas 31 réseaux indépendamment entraînés. Qwen 2.5 3B apparaît dans les campagnes historiques de diagnostic ; il n’est pas le modèle principal de la dernière comparaison des profils.

Dans le service 8005, l’outil spécialisé est exécuté avant la proposition. Le contexte envoyé au modèle omet la décision finale du calcul et le label attendu d’évaluation. V2 ajoute des faits scalaires et leur chemin. Llama produit sa propre proposition ; le programme la compare ensuite aux données et au calcul. Il ne remplace pas une mauvaise réponse par la bonne décision.

Ce parcours actuel utilise **un appel d’inférence structuré par profil**, sans outils shell ni exploration autonome. Le protocole historique « demande d’outil puis explication en deux appels » appartient à une interface antérieure ; il ne doit pas être confondu avec le workflow personnalisé actuel. Les profils reçoivent leurs consignes système depuis la configuration Ollama.

Les appels de comparaison utilisent température 0, seed 42, contexte 4096, au plus 320 tokens et un délai de 120 secondes par appel. Ces paramètres ne garantissent ni exactitude ni reproductibilité parfaite. Les appels sont séquentiels ; il faut éviter de lancer simultanément une campagne CLI et des inférences via l’interface.

### 5.2 Exemple symbolique de réponse V2

```json
{
  "decision": "<état autorisé pour cette idée>",
  "evidence_id": "<référence réellement fournie>",
  "reason": "<justification courte>",
  "next_check": "<contrôle humain proposé>",
  "claims": [{"path": "<chemin dans les faits>", "value": "<valeur exacte sous forme de chaîne>"}]
}
```

Ce gabarit n’est pas une exécution. Le résultat calculé reste sous specialist.computed ; la proposition reste sous proposal. Le statut d’exécution, la décision métier et l’état des contrôles sont trois informations distinctes.

| Information | Sens |
|---|---|
| computed.decision | Décision du calcul spécialisé |
| proposal.decision | Proposition originale de Llama |
| protocol_valid, V1 | Réponse conforme au protocole et concordante avec le calcul ; ne valide pas le texte |
| disagrees, V1 | Décision différente ; désaccord conservé |
| review_required, V2 | Aucun problème détecté par les contrôles ciblés disponibles ; revue humaine nécessaire |
| semantic_issue, V2 | Claim ou condition ciblée contradictoire détecté |
| blocked, exécution | Modèle, serveur, délai, troncature, format ou autre erreur empêchant la réponse conforme |
| needs_data, décision | Données indispensables absentes ou calcul non admissible |
| authorizes_execution=false | Aucune autorisation d’action réelle |

Par exemple, 3.03 peut avoir une décision blocked pour une vulnérabilité, tandis que l’inférence du modèle s’est correctement exécutée. À l’inverse, un modèle indisponible est un blocage technique, pas une conclusion sur l’application.

Les claims ne vérifient qu’une à deux affirmations explicites, pas toute la justification. Les contrôles ciblent notamment booléens, données manquantes, readiness, couverture, anomalie numérique et lecture de survie. L’utilité, la causalité et la qualité des sources restent à examiner humainement.

### 5.3 Les quatre modèles supervisés séparés

1.02, 2.06, 3.01 et 3.02 utilisent StandardScaler et LogisticRegression scikit-learn. Le registre actuel les entraîne hors ligne, conserve une version et refuse un modèle absent ou non admissible au moment de la décision. L’inférence ne réentraîne pas à chaque requête.

Le découpage nominal est chronologique 60 % entraînement, 20 % validation, 20 % test, puis purge des groupes partagés et des labels connus trop tard. Chaque partition doit conserver au moins quatre lignes et deux classes. Le scaler est ajusté sur le train seulement ; les hyperparamètres sont fixes. Les scores restent uncalibrated_logistic_output, sans probabilité opérationnelle calibrée.

Les historiques de la démonstration sont fictifs. La réussite sur leurs labels ne démontre pas la généralisation. L’ancienne démonstration qui ajustait une baseline à chaque calcul appartient à une version historique, distincte du registre hors ligne actuel.

Les autres idées utilisent règles, TF-IDF, survie Kaplan–Meier, rééchantillonnage de durées, médiane/MAD, graphes ou agrégations. Ces traitements peuvent ajuster une représentation ou une estimation statistique, sans entraîner Llama.

## 6. Workflow de démonstration et liens entre idées

La préparation collecte les services, logs, configurations, tests, couverture et preuves de parcours Docker. Une probe Redis avec db=42 est exécutée dans un conteneur jetable ; elle fournit une erreur réelle « DB index is out of range ». Le Vote principal reste disponible. Un essai isolé de redémarrage Redis est également enregistré et nettoyé.

Les phases suivantes sont ensuite rejouées par le programme, avec des entrées réelles, dérivées, fictives ou mixtes. Elles ne constituent pas un pipeline CI externe automatiquement déclenché par un vrai commit.

| Phase rejouée | Idées dans l’ordre actuel |
|---|---|
| Avant pipeline | 1.02, 3.02 |
| Tests et préflight | 1.04, 3.06, 3.03, 3.04, 3.05, 3.12, 3.01 |
| Prévisions | 4.01, 4.05, 4.09 |
| Diagnostic | 1.01, 1.03, 1.07, 1.09, 2.03, 2.02 |
| Revue de remédiations | 1.08, 2.01, 2.09, 2.04, 2.08, 2.06, 2.07 |
| Retours et visibilité | 2.11, 2.14, 4.02, 4.10, 4.03, 4.04 |

Des propositions antérieures peuvent être transmises comme **suggestions non vérifiées** : 1.01 vers 2.03 ; 1.01/2.03 vers 2.02 ; 1.07 vers 1.08 ; 2.01/2.09/2.04 vers 2.08 ; 2.08 vers 2.07 ; 2.08/2.07 vers 2.11 ; 2.11 vers 2.14 ; 4.01 vers 4.05 ; 4.02 vers 4.10. Une suggestion ne devient pas un fait et ne déclenche aucune action.

Le bouton « workflow complet » utilise V2 expérimentale. Le test individuel utilise par défaut V1 avec les nouveaux contrôles ; le sélecteur permet V2. Ce choix évite de présenter la dernière version comme automatiquement meilleure.

## 7. Les 31 idées : fonction, architecture et résultats

Les fiches ci-dessous décrivent le code local et le placement CI/CD prévu. Elles ne prouvent pas que chaque idée possède un connecteur installé. Pour toutes les idées : decision_at doit inclure un fuseau et est normalisé en UTC ; les observations doivent être disponibles à cet instant ; champ indispensable absent ou inconnu conduit à needs_data selon le contrat ; une entrée mal formée produit une erreur distincte. Les sorties restent consultatives.

Les états listés sont ceux du calcul spécialisé. Les tests fonctionnels couvrent davantage de variantes que les appels Llama appariés. « Décision attendue » désigne le label fixé d’un cas fictif, pas une vérité métier validée en production.

### BO1 — Réduire le blocage des développeurs

#### 1.01 — Classification automatique des échecs

**Sélectionnée · Agent agent-1.01 · Outil analyze_1_01 · Méthode evidence_rules**

**Profils Ollama exportés :** V1 `idp-idea-1-01:739e840d445e` ; V2 `idp-review-1-01:aaee0126c99c`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / opérateur DevOps. **Moment :** Après l’échec d’un job.

**Fonction :** Distingue les mécanismes soutenus par les logs : configuration, dépendance, infrastructure, tests ou code. Retourne unknown si les preuves se contredisent.

**Entrées :** decision_at, logs. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Logs datés → signatures → familles concordantes → catégorie ou abstention
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Le calcul retient les logs disponibles à decision_at et recherche des signatures de configuration, dépendance, infrastructure, tests ou code. Une seule famille concordante donne une catégorie ; plusieurs mécanismes contradictoires ou aucune signature donnent unknown. La phase observée reste distincte de la cause.

**Résultats possibles :** configuration · dependency · infrastructure · tests · code · unknown · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** matches, excluded, phase.

**Rôle de Llama et revue :** Expliquer les signatures et les ambiguïtés ; vérifier la catégorie avec le développeur avant de poursuivre le diagnostic. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Orienter plus vite le développeur vers le type de problème à examiner.

**Limite :** Règles de signatures locales ; une catégorie ne prouve pas la cause racine. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Observation exécutée au laboratoire. Champs observés : logs. Champs simulés : aucun déclaré. Portée : POST réel avec Redis db=42 dans une probe jetable ; application principale disponible.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 8/8 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 1.02 — Prédiction d’échec du pipeline

**Sélectionnée · Agent agent-1.02 · Outil analyze_1_02 · Méthode supervised_logistic**

**Profils Ollama exportés :** V1 `idp-idea-1-02:3b095208e2b6` ; V2 `idp-review-1-02:d682fc83434b`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / opérateur DevOps. **Moment :** Avant le démarrage du pipeline.

**Fonction :** Calcule un score de classe à partir des changements et de l’historique étiqueté disponible avant la décision.

**Entrées :** decision_at, history, features. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Historique étiqueté → entraînement hors ligne → registre ; caractéristiques pré-run → score
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** La cible est l’échec du run. Un modèle logistique enregistré reçoit uniquement les caractéristiques disponibles avant le démarrage. Il n’est pas ajusté pendant la requête. Sans version admissible existant avant la décision, le calcul retourne needs_data. Le score exposé est non calibré.

**Résultats possibles :** scored · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** class_score, score_type, model_version, model_scope, training_as_of, production_approved.

**Rôle de Llama et revue :** Interpréter les données du modèle numérique et ses limites ; l’opérateur décide des vérifications supplémentaires avant le pipeline. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Prioriser les vérifications avant de consommer du temps de pipeline.

**Limite :** Baseline ajustée sur les données fournies ; score non calibré, aucune performance métier démontrée. Historique réel étiqueté pertinent, évaluation temporelle externe et calibration manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : history, features. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 0/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Features du modèle supervisé distinct :** changed_files, prior_module_failure_rate, runner_load, workflow_changed, dependency_changes. Entraînement hors ligne uniquement, registre versionné, score non calibré.

#### 1.03 — Estimation du temps de rétablissement

**Sélectionnée · Agent agent-1.03 · Outil analyze_1_03 · Méthode kaplan_meier**

**Profils Ollama exportés :** V1 `idp-idea-1-03:c89f726a2153` ; V2 `idp-review-1-03:4c0a17d45863`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / opérateur DevOps. **Moment :** À l’ouverture ou à la mise à jour d’un incident.

**Fonction :** Estime la médiane du temps restant à partir des incidents rétablis et encore ouverts, en tenant compte de la censure.

**Entrées :** decision_at, incidents. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Incidents rétablis et ouverts → censure → Kaplan–Meier → médiane restante
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Les incidents encore ouverts sont censurés à la date de décision. La courbe de survie est conditionnée par incident_age_min pour estimer une médiane de temps restant. Si cette médiane ne peut pas être identifiée, remaining_median_min reste null et la décision est unresolved_tail. Ce résultat individuel n’est pas le MTTR moyen de l’équipe.

**Résultats possibles :** estimated · unresolved_tail · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** remaining_median_min, at_risk_at_age, censored, events, survival_curve, excluded.

**Rôle de Llama et revue :** Expliquer la censure, l’âge et une éventuelle médiane indéterminée ; le responsable vérifie la comparabilité des incidents. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Donner un ordre de grandeur pour organiser la prise en charge.

**Limite :** Estimation de survie sur incidents comparables ; la médiane peut rester indéterminée. Historique réel comparable, validation de prévision/signal et seuils humains manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : incidents. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/2 décisions attendues ; V2 1/2 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Estimation :** historique éligible utilisé par la méthode statistique ci-dessus ; aucune modification des poids Llama.

#### 1.04 — Détection des tests instables

**Sélectionnée · Agent agent-1.04 · Outil analyze_1_04 · Méthode matched_attempts**

**Profils Ollama exportés :** V1 `idp-idea-1-04:c51c99f65e40` ; V2 `idp-review-1-04:850d0f3de936`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / opérateur DevOps. **Moment :** Après plusieurs tentatives du même test.

**Fonction :** Recherche des résultats pass/fail différents avec le même commit, artefact, environnement, seed et ordre.

**Entrées :** decision_at, test_attempts. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Tentatives → groupes à conditions identiques → résultats mixtes → suspicion
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Les groupes utilisent test_id, commit_id, environment_id, artifact_id, seed et order_id. Pass et fail dans le même groupe constituent une suspicion d’instabilité. Des conditions différentes ne prouvent pas un test flaky ; les tentatives incomplètes sont signalées séparément.

**Résultats possibles :** suspected_flaky · insufficient_controls · no_mixed_outcomes · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** suspects, incomplete_attempts, excluded.

**Rôle de Llama et revue :** Expliquer les contrôles manquants et proposer une reproduction du test dans les mêmes conditions ; aucune confirmation automatique. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Repérer les tests qui provoquent des relances et des blocages difficiles à comprendre.

**Limite :** Signale une instabilité suspectée ; une reproduction est nécessaire pour confirmer. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : test_attempts. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 1.07 — Recherche d’incidents similaires

**Secours · Agent agent-1.07 · Outil analyze_1_07 · Méthode temporal_tfidf**

**Profils Ollama exportés :** V1 `idp-idea-1-07:07c609a607ea` ; V2 `idp-review-1-07:9939a17c42f5`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / opérateur DevOps. **Moment :** Pendant le diagnostic.

**Fonction :** Recherche les incidents historiques disponibles à la date de décision par similarité lexicale.

**Entrées :** decision_at, documents, query_text. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Symptômes → corpus antérieur → TF-IDF → similarité cosinus → incidents
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Le corpus contient les documents disponibles avant decision_at et exclut l’incident courant lorsqu’il est identifié. Une représentation TF-IDF avec unigrammes et bigrammes permet une recherche lexicale ; jusqu’à cinq correspondances positives sont restituées. Les ressemblances lexicales ne sont pas des probabilités de cause.

**Résultats possibles :** retrieved · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** matches.

**Rôle de Llama et revue :** Présenter les incidents réellement retournés et leurs IDs ; l’utilisateur évalue leur pertinence. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Réutiliser les connaissances déjà acquises et réduire la recherche manuelle.

**Limite :** La similarité ne prouve ni la même cause ni la pertinence de la réparation. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : documents, query_text. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 0/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Ajustement statistique :** représentation TF-IDF du corpus éligible ; aucune supervision de réparation ni entraînement Llama.

#### 1.08 — Recommandation de correction

**Secours · Agent agent-1.08 · Outil analyze_1_08 · Méthode runbook_retrieval**

**Profils Ollama exportés :** V1 `idp-idea-1-08:1ea5e7c2fbec` ; V2 `idp-review-1-08:5e7aff4ea609`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / opérateur DevOps. **Moment :** Après l’identification des symptômes.

**Fonction :** Propose des procédures issues de résolutions historiques déjà disponibles, avec leur source.

**Entrées :** decision_at, documents, query_text. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Symptômes → recherche historique → résolution déjà disponible → procédure sourcée
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** La recherche reprend la logique TF-IDF de 1.07 et ne recommande que des résolutions dont resolution_available_at est antérieur ou égal à decision_at. La procédure historique est restituée avec sa source. Le nom d’origine « génération » ne signifie pas qu’un patch nouveau est produit, testé ou appliqué.

**Résultats possibles :** recommendations · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** matches.

**Rôle de Llama et revue :** Expliquer la procédure et ses préconditions ; le développeur confirme son applicabilité avant toute utilisation. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Accélérer l’accès à une procédure connue et explicable.

**Limite :** Applicabilité à vérifier ; aucune génération de patch validé ni exécution de réparation. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : documents, query_text. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Ajustement statistique :** représentation TF-IDF du corpus éligible ; aucune supervision de réparation ni entraînement Llama.

#### 1.09 — Recherche du commit suspect

**Secours · Agent agent-1.09 · Outil analyze_1_09 · Méthode candidate_ranking**

**Profils Ollama exportés :** V1 `idp-idea-1-09:4da2cb907caf` ; V2 `idp-review-1-09:a901c6af79fc`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / opérateur DevOps. **Moment :** Après une régression observée.

**Fonction :** Classe les commits candidats selon leur recouvrement avec les fichiers associés aux symptômes.

**Entrées :** decision_at, commits, symptom_files. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Régression → commits candidats → recouvrement de fichiers → prochaine reproduction
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Le classement utilise l’intersection entre fichiers modifiés et symptom_files. Le premier candidat avec recouvrement devient next_reproduction. La liste et la prochaine reproduction peuvent être vides. Ce classement est une aide à l’investigation ; ni checkout arbitraire ni git bisect n’est exécuté par le modèle.

**Résultats possibles :** candidates · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** ranked, next_reproduction, excluded.

**Rôle de Llama et revue :** Décrire les candidats et le contrôle à effectuer ; une reproduction contrôlée reste nécessaire pour attribuer une responsabilité. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Réduire le nombre de changements à examiner en premier.

**Limite :** Le classement ne confirme pas la responsabilité d’un commit ; aucun bisect n’est exécuté. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Mélange d’observations et d’éléments fournis. Champs observés : aucun déclaré. Champs simulés : commits, symptom_files. Portée : Adaptation de probe réelle ; identifiant de candidat de laboratoire, sans bisect d’un vrai commit.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

### BO2 — Automatisation contrôlée et explicable

#### 2.01 — Évaluation du risque d’une action

**Sélectionnée · Agent agent-2.01 · Outil analyze_2_01 · Méthode action_risk_rules**

**Profils Ollama exportés :** V1 `idp-idea-2-01:ba18f1873f12` ; V2 `idp-review-2-01:0419463b7687`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Opérateur DevOps / responsable de remédiation. **Moment :** Avant une action de remédiation.

**Fonction :** Sépare le niveau de risque, la complétude des preuves et la probabilité de succès, laissée inconnue.

**Entrées :** decision_at, action, checks. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Action et contrôles → règles de risque → risque / complétude / succès inconnu
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Une action destructive, non réversible ou un contrôle explicitement false conduit à high. Des preuves inconnues conduisent à unknown ; des contrôles satisfaits à bounded. evidence_completeness mesure les contrôles renseignés. success_probability reste null. Bounded ne vaut pas autorisation.

**Résultats possibles :** high · unknown · bounded · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** risk_tier, checks, evidence_completeness, success_probability.

**Rôle de Llama et revue :** Expliquer les booléens exacts et les contrôles manquants ; le responsable juge la portée et la réversibilité. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Rendre visibles les vérifications manquantes avant de choisir une action.

**Limite :** Heuristique de politique ; la complétude des preuves n’est pas une confiance dans le succès. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : action, checks. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 11/11 cas outils ; V1 0/2 décisions attendues ; V2 0/2 ; 2 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 2.02 — Explication de la cause racine

**Sélectionnée · Agent agent-2.02 · Outil analyze_2_02 · Méthode evidence_dossier**

**Profils Ollama exportés :** V1 `idp-idea-2-02:d32504f572b1` ; V2 `idp-review-2-02:8b7fddda154a`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Opérateur DevOps / responsable de remédiation. **Moment :** Pendant l’investigation de l’incident.

**Fonction :** Prépare un dossier de faits datés et d’hypothèses ; Llama peut expliquer les éléments fournis.

**Entrées :** decision_at, observations. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Observations datées → chronologie et contradictions → faits / hypothèses → dossier
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** L’entrée durcie trie les observations éligibles, restitue les faits, les hypothèses fournies et les contradictions déclarées entre IDs présents. Les informations futures sont écartées. confirmed_cause reste null : une succession temporelle ou une corrélation ne confirme pas une causalité.

**Résultats possibles :** evidence_dossier · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** facts, excluded, hypotheses, contradictions, confirmed_cause.

**Rôle de Llama et revue :** Construire une explication courte à partir du dossier ; le responsable vérifie les affirmations et mène la validation causale. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Permettre au responsable de comprendre et discuter le diagnostic.

**Limite :** La cause reste non confirmée tant qu’une vérification causale n’a pas été menée. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Mélange d’observations et d’éléments fournis. Champs observés : observations. Champs simulés : hypotheses. Portée : Exception observée, hypothèse fournie non confirmée.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 0/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 2.03 — Localisation automatique de la panne

**Sélectionnée · Agent agent-2.03 · Outil analyze_2_03 · Méthode evidence_localization**

**Profils Ollama exportés :** V1 `idp-idea-2-03:c97deeb55b56` ; V2 `idp-review-2-03:d27667ca9fbb`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Opérateur DevOps / responsable de remédiation. **Moment :** Après la collecte des logs.

**Fonction :** Classe les chemins de configuration, fichiers ou composants dont les signatures correspondent aux preuves.

**Entrées :** decision_at, logs, components. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Logs et composants → signatures / contradictions → score net → emplacements
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Les signatures de chaque composant sont fournies dans le JSON. Les correspondances donnent un classement avec IDs de logs ; l’entrée durcie conserve aussi les signatures contradictoires et calcule un net_signature_count. Si tous les candidats retenus ont un score net non positif, le résultat reste unknown. Il n’existe pas d’exploration autonome de tout le dépôt.

**Résultats possibles :** localized · unknown · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** ranked_locations, excluded.

**Rôle de Llama et revue :** Expliquer les emplacements et leurs contradictions ; vérifier le fichier ou chemin de configuration proposé. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Passer d’une erreur générale à un emplacement concret à inspecter.

**Limite :** Les signatures sont fournies dans le JSON ; la correspondance ne démontre pas la causalité. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Mélange d’observations et d’éléments fournis. Champs observés : logs. Champs simulés : components. Portée : Signatures de composants configurées manuellement, sans découverte autonome.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 2.04 — Seuil d’approbation humaine

**Secours · Agent agent-2.04 · Outil analyze_2_04 · Méthode approval_policy**

**Profils Ollama exportés :** V1 `idp-idea-2-04:36126efb5a2e` ; V2 `idp-review-2-04:7a7879e8ed8a`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Opérateur DevOps / responsable de remédiation. **Moment :** Avant l’exécution envisagée d’une action.

**Fonction :** Détermine si la politique exige une approbation et contrôle sa liaison à l’action et sa validité temporelle.

**Entrées :** decision_at, action, policy. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Action et politique → admissibilité → exigence / validité d’approbation → revue
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Le moteur vérifie le type d’action, l’environnement et les paramètres autorisés. Une approbation requise doit être liée à action_digest et comporter reviewer, issued_at et expires_at cohérents. Le nom du reviewer ne prouve pas son identité authentifiée. Une décision de revue ne délivre pas d’autorisation d’exécution.

**Résultats possibles :** denied · approval_required · approved_for_review · eligible_for_review · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** reasons.

**Rôle de Llama et revue :** Expliquer la règle d’approbation ; le responsable authentifié doit approuver dans un système externe avant une action réelle. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Rendre explicite quand un opérateur doit intervenir.

**Limite :** L’identité du signataire n’est pas authentifiée par ce prototype ; aucune autorisation d’exécution délivrée. Source de politique/approbation authentifiée manquante ; actuateurs hors périmètre

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : action, policy. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 2.06 — Estimation du succès d’un rollback

**Secours · Agent agent-2.06 · Outil analyze_2_06 · Méthode supervised_logistic**

**Profils Ollama exportés :** V1 `idp-idea-2-06:31d4ed64b006` ; V2 `idp-review-2-06:039d419d6afa`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Opérateur DevOps / responsable de remédiation. **Moment :** Avant d’envisager un retour arrière.

**Fonction :** Calcule un score de restauration à partir d’exemples historiques étiquetés et du contexte de rollback.

**Entrées :** decision_at, history, features. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Historique de rollback → modèle hors ligne ; contexte courant → score de restauration
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** La cible est une restauration observée après rollback, distincte d’une checklist de disponibilité. La baseline logistique enregistrée utilise le contexte de retour arrière. Son score n’est pas calibré et ne dispense ni de 3.12 pour la readiness ni de 2.04 pour l’approbation.

**Résultats possibles :** scored · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** class_score, score_type, model_version, model_scope, training_as_of, production_approved.

**Rôle de Llama et revue :** Interpréter le score et les limites des labels ; ne pas commander un rollback. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Apporter un indicateur supplémentaire à la comparaison des options de restauration.

**Limite :** Score non calibré ; ne remplace ni les preuves de disponibilité ni une approbation. Historique réel étiqueté pertinent, évaluation temporelle externe et calibration manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : history, features. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 0/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Features du modèle supervisé distinct :** rollback_test_age_hours, schema_change_count, prior_rollback_restoration_rate, incident_age_min. Entraînement hors ligne uniquement, registre versionné, score non calibré.

#### 2.07 — Simulation d’action à blanc

**Secours · Agent agent-2.07 · Outil analyze_2_07 · Méthode isolated_state_simulation**

**Profils Ollama exportés :** V1 `idp-idea-2-07:25796ae0e422` ; V2 `idp-review-2-07:251b74d6cba7`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Opérateur DevOps / responsable de remédiation. **Moment :** Avant une modification de configuration.

**Fonction :** Applique les remplacements JSON à une copie isolée de l’état et évalue les assertions attendues.

**Entrées :** decision_at, state, changes, assertions. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
État JSON → copie profonde → remplacements → assertions ; essai Redis séparé
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Les changements portent uniquement sur des chemins dictionnaire JSON Pointer existants d’une copie de state. Les assertions equals et les empreintes avant/après sont restituées. Une runtime_trial_id peut relier un essai possédé et déjà disponible de redémarrage Redis jetable. Cet essai ne teste pas l’application des modifications JSON ni une restauration globale de Voting App.

**Résultats possibles :** simulation_passed · simulation_failed · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** before_digest, after_digest, simulated_state, checks, scope, runtime_trial.

**Rôle de Llama et revue :** Décrire assertions et essai séparément ; l’opérateur distingue cohérence de configuration et effets runtime réellement observés. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Détecter une modification incohérente sans toucher à l’état fourni.

**Limite :** Simulation de configuration uniquement ; aucun service Docker ni rétablissement applicatif testé. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Mélange d’observations et d’éléments fournis. Champs observés : runtime_trial_id. Champs simulés : state, changes, assertions. Portée : Correction JSON simulée ; redémarrage Redis jetable indépendant effectivement exécuté.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 2.08 — Classement des remédiations

**Sélectionnée · Agent agent-2.08 · Outil analyze_2_08 · Méthode admissible_ranking**

**Profils Ollama exportés :** V1 `idp-idea-2-08:b53c9e86db18` ; V2 `idp-review-2-08:58d39d4f4637`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Opérateur DevOps / responsable de remédiation. **Moment :** Avant le choix d’une réparation.

**Fonction :** Filtre les actions interdites, puis classe les candidates admissibles selon réversibilité, preuves et coût.

**Entrées :** decision_at, candidates, policy. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Candidates → filtre de politique → réversibilité / références / coût → classement
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Les actions inadmissibles sont rejetées avec leurs raisons. Les autres sont ordonnées par réversibilité, nombre de références distinctes, coût estimé puis ID. Le nombre de références ne prouve pas leur pertinence. Les estimations de coût sont des entrées, pas une mesure réalisée par le modèle.

**Résultats possibles :** ranked · no_admissible_action · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** ranked, rejected.

**Rôle de Llama et revue :** Justifier le classement et les refus ; le responsable vérifie les preuves et choisit l’action à étudier. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Comparer les alternatives en conservant les raisons des refus.

**Limite :** Classement heuristique ; coûts et références fournis doivent être vérifiés. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : candidates, policy. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 2.09 — Garde-fous d’automatisation

**Secours · Agent agent-2.09 · Outil analyze_2_09 · Méthode policy_guard**

**Profils Ollama exportés :** V1 `idp-idea-2-09:7f8bf81966f9` ; V2 `idp-review-2-09:4e490fa27ae3`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Opérateur DevOps / responsable de remédiation. **Moment :** Avant toute remédiation envisagée.

**Fonction :** Contrôle le type d’action, l’environnement et les paramètres selon une liste autorisée.

**Entrées :** decision_at, action, policy. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Action → liste autorisée → refus prioritaire → conditions d’approbation
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Le même moteur de politique que 2.04 refuse les types, environnements et paramètres hors liste. Une politique sans autorisations explicites refuse par défaut les actions renseignées. La proposition du LLM ne peut pas rendre admissible une action interdite.

**Résultats possibles :** denied · approval_required · approved_for_review · eligible_for_review · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** reasons.

**Rôle de Llama et revue :** Expliquer la règle bloquante ; vérifier la version de politique et sa source authentifiée. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Empêcher qu’une suggestion du modèle contourne les règles de portée.

**Limite :** Politique fournie dans le JSON ; branchement à un actuateur authentifié encore nécessaire. Source de politique/approbation authentifiée manquante ; actuateurs hors périmètre

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : action, policy. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 2.11 — Apprentissage des choix humains

**Secours · Agent agent-2.11 · Outil analyze_2_11 · Méthode feedback_learning**

**Profils Ollama exportés :** V1 `idp-idea-2-11:e7c5ab512c46` ; V2 `idp-review-2-11:2ac3cebb061a`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Opérateur DevOps / responsable de remédiation. **Moment :** Après les retours sur une recommandation.

**Fonction :** Agrège les préférences par contexte et distingue acceptation de l’action et restauration vérifiée.

**Entrées :** decision_at, feedback. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Retours datés → groupes de contexte → acceptation et efficacité séparées
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Les retours sont agrégés par context et action_kind. La fréquence d’acceptation est distincte des résultats restored vérifiés et disponibles via outcome_available_at. Une action acceptée mais inefficace n’est pas une restauration. Cette agrégation ne modifie automatiquement ni les poids Llama ni la politique.

**Résultats possibles :** preferences_learned · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** contextual_preferences, excluded.

**Rôle de Llama et revue :** Expliquer les préférences et les biais de sélection ; un humain décide des changements de recommandations. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Comprendre les choix des opérateurs pour améliorer les futures recommandations.

**Limite :** Agrégation empirique sujette au biais de sélection ; aucune politique modifiée automatiquement. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : feedback. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 2.14 — Journal d’audit des actions

**Secours · Agent agent-2.14 · Outil analyze_2_14 · Méthode append_only_audit**

**Profils Ollama exportés :** V1 `idp-idea-2-14:df95e88ce10a` ; V2 `idp-review-2-14:2c44185792c9`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Opérateur DevOps / responsable de remédiation. **Moment :** Lors de l’enregistrement d’une décision.

**Fonction :** Ajoute un événement structuré avec masquage des secrets, identifiant unique et chaîne de hachage vérifiée.

**Entrées :** decision_at, event. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Événement nettoyé → verrou → contrôle de chaîne / doublon → ajout au journal
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Le runtime choisit le chemin, masque les données sensibles et vérifie la chaîne existante. Chaque entrée contient séquence, empreinte précédente et empreinte courante. Un même ID avec événement identique est un doublon ; un conflit ou une chaîne invalide produit une erreur. Le journal est local, sans ancrage externe garantissant son inviolabilité.

**Résultats possibles :** audited · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** entry, duplicate, integrity_verified.

**Rôle de Llama et revue :** Résumer l’événement et les contrôles d’intégrité ; ne pas confondre intégrité des bytes et vérité de l’événement. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Conserver une trace des décisions et détecter des modifications du journal courant.

**Limite :** Stockage local ; ne constitue pas un registre externe inviolable. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Métadonnées enregistrées du laboratoire. Champs observés : event. Champs simulés : aucun déclaré. Portée : Audit des métadonnées du workflow réel ; aucune authentification de la vérité du modèle.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

### BO3 — Réduire les échecs de déploiement

#### 3.01 — Risque avant déploiement

**Sélectionnée · Agent agent-3.01 · Outil analyze_3_01 · Méthode supervised_logistic**

**Profils Ollama exportés :** V1 `idp-idea-3-01:249f6dd6913c` ; V2 `idp-review-3-01:d5226ac7d16b`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / responsable de release. **Moment :** À la revue précédant le déploiement.

**Fonction :** Calcule un score d’incident après déploiement à partir des changements, tests, couverture et historique.

**Entrées :** decision_at, history, features. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Artefact préflight → caractéristiques déjà connues → modèle enregistré → score
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** La cible est un incident après déploiement, distinct d’un échec de pipeline. Au préflight, les résultats de tests et la couverture peuvent être disponibles ; ils ne sont pas autorisés comme features d’un modèle avant-run s’ils n’existaient pas encore. Le score numérique ne déclenche pas de release.

**Résultats possibles :** scored · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** class_score, score_type, model_version, model_scope, training_as_of, production_approved.

**Rôle de Llama et revue :** Interpréter le risque pré-déploiement et son horizon ; le responsable arbitre les vérifications et la livraison. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Aider à concentrer la revue sur les versions potentiellement risquées.

**Limite :** Cible distincte d’un échec de pipeline ; labels réels requis et score non calibré. Historique réel étiqueté pertinent, évaluation temporelle externe et calibration manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : history, features. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 0/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Features du modèle supervisé distinct :** changed_files, test_failure_count, changed_line_coverage_pct, prior_deployment_failure_rate, config_diff_count. Entraînement hors ligne uniquement, registre versionné, score non calibré.

#### 3.02 — Risque de défaut par module

**Sélectionnée · Agent agent-3.02 · Outil analyze_3_02 · Méthode supervised_logistic**

**Profils Ollama exportés :** V1 `idp-idea-3-02:88b474c58d89` ; V2 `idp-review-3-02:c1996e9756f0`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / responsable de release. **Moment :** Lors de la revue d’un changement de module.

**Fonction :** Calcule un score de défaut confirmé pour un module à partir du churn, de la complexité et de la couverture.

**Entrées :** decision_at, history, features. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Module modifié → churn / défauts / complexité / couverture → score de classe
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** La baseline logistique séparée estime la classe de défaut confirmé liée à un changement de module. Le score sert à prioriser une revue. Il ne localise pas un bug découvert dans le code et dépend de labels dont la sémantique doit être vérifiée.

**Résultats possibles :** scored · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** class_score, score_type, model_version, model_scope, training_as_of, production_approved.

**Rôle de Llama et revue :** Expliquer le contexte du score ; le développeur choisit des tests et une revue de code ciblés. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Prioriser la vérification des modules à examiner.

**Limite :** Baseline sur historique fourni ; un score ne prouve pas l’existence d’un défaut. Historique réel étiqueté pertinent, évaluation temporelle externe et calibration manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : history, features. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 0/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Features du modèle supervisé distinct :** module_churn, prior_confirmed_defect_rate, complexity_delta, changed_line_coverage_pct. Entraînement hors ligne uniquement, registre versionné, score non calibré.

#### 3.03 — Contrôle des vulnérabilités

**Sélectionnée · Agent agent-3.03 · Outil analyze_3_03 · Méthode scanner_policy**

**Profils Ollama exportés :** V1 `idp-idea-3-03:26be5e3d18f4` ; V2 `idp-review-3-03:bd086f91fa7c`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / responsable de release. **Moment :** Après un scan et avant une release.

**Fonction :** Évalue un rapport complet de scanner, la fraîcheur de sa base et les sévérités bloquées par la politique.

**Entrées :** decision_at, scan, policy. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Rapport scanner → complétude et fraîcheur → sévérités de politique → contrôle
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Le rapport doit identifier scanner, version, artefact, disponibilité et date de base. Les findings sont comparés aux sévérités bloquantes. UNKNOWN reste inconnu ; rapport incomplet, ancien ou manquant conduit à needs_data. Trivy est absent de la collecte documentée : aucun scan réel sain ne peut être annoncé.

**Résultats possibles :** blocked · unknown · no_policy_violation · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** blocked, unknown, artifact, scanner.

**Rôle de Llama et revue :** Expliquer les findings importés ou le blocage de collecte ; une source scanner réelle et fraîche reste nécessaire. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Rendre une décision de sécurité traçable et éviter de traiter un scan incomplet comme sain.

**Limite :** Le laboratoire lit le rapport fourni ; l’exemple fictif n’est pas un scan réel. Scanner installé, base fraîche et rapport réel lié à l’artefact manquants

**Provenance du parcours historique chargé dans l’interface :** Source réelle manquante. Champs observés : aucun déclaré. Champs simulés : aucun déclaré. Portée : Trivy/base absents ; aucun scan réel disponible, abstention requise.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 0/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 3.04 — Détection de dérive de configuration

**Sélectionnée · Agent agent-3.04 · Outil analyze_3_04 · Méthode structural_diff**

**Profils Ollama exportés :** V1 `idp-idea-3-04:52359dc0876d` ; V2 `idp-review-3-04:3d6e334a0452`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / responsable de release. **Moment :** Avant déploiement ou lors d’une comparaison d’état.

**Fonction :** Compare structurellement une configuration observée à une référence versionnée et expose les différences.

**Entrées :** decision_at, expected_config, observed_config, reference_version. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Référence versionnée et snapshot → différence typée JSON Pointer → écarts
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** La comparaison porte sur valeurs, types et présence des champs. Les objets vides sont conservés, les tableaux comparés atomiquement et les chemins ignorés/approuvés traités explicitement. diff vide signifie absence d’écart dans ce périmètre, pas santé de l’application. Le parcours de probe illustre db=0 versus db=42, sans dérive du Compose principal.

**Résultats possibles :** differences · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** diff, reference_version, path_convention.

**Rôle de Llama et revue :** Expliquer les chemins exacts et les approbations fournies ; vérifier la référence attendue et le snapshot observé. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Repérer précisément les écarts, y compris les valeurs absentes et les changements de type.

**Limite :** Les snapshots et les chemins approuvés sont fournis ; aucune collecte automatique du runtime. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Observation exécutée au laboratoire. Champs observés : expected_config, observed_config. Champs simulés : aucun déclaré. Portée : Paramètres de probe exécutée ; aucune dérive des services Compose principaux constatée.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 3.05 — Détection de mauvaise configuration IaC

**Secours · Agent agent-3.05 · Outil analyze_3_05 · Méthode iac_static_rules**

**Profils Ollama exportés :** V1 `idp-idea-3-05:4b697c0cb339` ; V2 `idp-review-3-05:3bc944bc3c77`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / responsable de release. **Moment :** Avant l’application de l’infrastructure.

**Fonction :** Inspecte des ressources normalisées avec des règles sur SSH public et stockage public ou non chiffré.

**Entrées :** decision_at, iac_resources. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Ressources IaC normalisées → règles statiques limitées → findings / inconnus
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Les règles locales couvrent SSH public sur le port 22 et le stockage public ou non chiffré. Les types non pris en charge et les propriétés absentes restent inconnus. Une collecte Compose distincte fournit des contrôles de laboratoire à portée limitée ; elle n’équivaut pas à un parseur Terraform complet ou à un scanner IaC généralisé.

**Résultats possibles :** misconfiguration · unknown · no_scoped_violation · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** findings, unsupported_or_missing.

**Rôle de Llama et revue :** Expliquer uniquement les règles réellement couvertes ; faire examiner les ressources non analysées. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Détecter tôt certains paramètres d’infrastructure exposés.

**Limite :** Règles limitées ; les ressources non prises en charge restent inconnues, pas déclarées sûres. Format/parseur IaC réel et preuves de scanner manquants ; règles locales limitées

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : iac_resources. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 3.06 — Détection des lacunes de couverture

**Secours · Agent agent-3.06 · Outil analyze_3_06 · Méthode versioned_coverage_diff**

**Profils Ollama exportés :** V1 `idp-idea-3-06:d5bd73a7d65f` ; V2 `idp-review-3-06:030f09a11351`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / responsable de release. **Moment :** Après les tests du commit modifié.

**Fonction :** Compare les lignes exécutables modifiées et couvertes dans la même révision, avec état inconnu si un fichier manque.

**Entrées :** decision_at, commit_id, coverage_commit_id, changed_lines, covered_lines. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Diff exécutable et couverture → même commit → différence de lignes → lacunes
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** commit_id doit égaler coverage_commit_id. Le calcul soustrait les lignes couvertes des lignes exécutables modifiées ; un fichier absent de la couverture reste inconnu. Un champ indispensable absent conduit à needs_data. Le handler a été couvert avec un double Redis, mais le diff réel manque : cette collecte ne valide pas la capacité sur un vrai changement.

**Résultats possibles :** unknown · coverage_gaps · covered · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** uncovered_changed_lines, missing_coverage_files.

**Rôle de Llama et revue :** Présenter les lacunes ou le manque de données ; le développeur vérifie la correspondance de révision et la qualité des assertions. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Montrer où des tests supplémentaires peuvent être nécessaires.

**Limite :** Couverture de lignes uniquement ; ne mesure pas la qualité des assertions. Diff réel des lignes exécutables modifiées et couverture liée à la même révision manquants

**Provenance du parcours historique chargé dans l’interface :** Mélange d’observations et d’éléments fournis. Champs observés : covered_lines. Champs simulés : commit identity. Portée : Couverture du handler exécuté avec double de file ; diff réel des lignes exécutables modifiées absent, identité de commit illustrative.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 9/9 cas outils ; V1 1/2 décisions attendues ; V2 1/2 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 3.12 — Préparation au rollback

**Secours · Agent agent-3.12 · Outil analyze_3_12 · Méthode three_state_readiness**

**Profils Ollama exportés :** V1 `idp-idea-3-12:6155de9e1c7b` ; V2 `idp-review-3-12:9255afab0643`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Développeur / responsable de release. **Moment :** Avant déploiement ou retour arrière.

**Fonction :** Vérifie des preuves fraîches pour l’artefact, la procédure, le schéma, les dépendances, les droits et la santé.

**Entrées :** decision_at, target_context, rollback_checks. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Contexte cible → six preuves fraîches à trois états → readiness pour revue
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Les contrôles portent sur artifact, procedure_test, schema_compatibility, dependencies, permissions et health_criteria. Chaque preuve exige le même target_context et observed_at ≤ available_at ≤ decision_at < valid_until. False donne not_ready ; une preuve inconnue donne unknown ; tous les contrôles satisfaits donnent ready_for_human_review.

**Résultats possibles :** not_ready · unknown · ready_for_human_review · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** checks.

**Rôle de Llama et revue :** Nommer les preuves absentes ou périmées ; un humain décide du retour arrière, sans garantie de succès. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Identifier les éléments manquants avant de compter sur un retour arrière.

**Limite :** Readiness à trois états ; ne prédit pas la réussite de la restauration. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : target_context, rollback_checks. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 11/11 cas outils ; V1 0/2 décisions attendues ; V2 0/2 ; 2 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

### BO4 — Visibilité et prévisibilité

#### 4.01 — Prévision du délai de livraison

**Sélectionnée · Agent agent-4.01 · Outil analyze_4_01 · Méthode empirical_dag_forecast**

**Profils Ollama exportés :** V1 `idp-idea-4-01:08a6a8f0b709` ; V2 `idp-review-4-01:46db7d1b0b51`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Responsable de livraison / opérateur. **Moment :** Avant ou pendant le pipeline.

**Fonction :** Estime des quantiles de durée restante en rééchantillonnant les durées historiques comparables sur le graphe.

**Entrées :** decision_at, pipeline_graph, duration_history. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
DAG et état courant → durées comparables → 256 tirages → P50 / P90 restants
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Les durées historiques doivent être disponibles, terminées et du même context. Un nœud completed a une durée restante nulle. Pour running, les durées historiques dépassant elapsed_min sont conditionnées et cet âge est retranché. Il faut au moins trois échantillons utilisables par nœud non terminé. Le DAG est recalculé sur 256 tirages de graine 42.

**Résultats possibles :** forecast · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** remaining_p50_min, remaining_p90_min, samples, excluded.

**Rôle de Llama et revue :** Expliquer les quantiles et les hypothèses d’indépendance et de ressources parallèles illimitées ; aucune date promise. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Présenter une fourchette de délai plutôt qu’une promesse de date unique.

**Limite :** Hypothèses d’indépendance et de ressources parallèles illimitées ; aucun calendrier ni SLA validé. Historique réel comparable, validation de prévision/signal et seuils humains manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : pipeline_graph, duration_history. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Estimation :** historique éligible utilisé par la méthode statistique ci-dessus ; aucune modification des poids Llama.

#### 4.02 — Propagation du risque entre pipelines

**Sélectionnée · Agent agent-4.02 · Outil analyze_4_02 · Méthode typed_dependency_graph**

**Profils Ollama exportés :** V1 `idp-idea-4-02:3eda83978edc` ; V2 `idp-review-4-02:c38ed2d2e0d7`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Responsable de livraison / opérateur. **Moment :** Quand une dépendance échoue ou est bloquée.

**Fonction :** Propage le blocage sur les dépendances fortes en tenant compte des entrées en cache, et sépare les impacts possibles.

**Entrées :** decision_at, pipeline_graph. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Graphe typé et états → dépendances hard / cache → blocages et portée potentielle
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Les états failed et blocked propagent un blocage sur les arêtes hard, sauf entrée en cache validée chez le dépendant. Les arêtes soft ne transmettent pas automatiquement le blocage ; les arêtes inconnues sont signalées. Les descendants potentiels restent distincts des nœuds bloqués par les conditions connues.

**Résultats possibles :** propagated · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** potentially_affected, blocked_by_hard_dependencies, unknown_edges, owners, observed_unhealthy.

**Rôle de Llama et revue :** Expliquer les liens et l’exception de cache ; l’opérateur confirme le graphe et les états réels. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Voir quels pipelines peuvent être bloqués par un incident amont.

**Limite :** Le graphe, les états et les caches sont fournis ; pas de probabilité causale calculée. Graphe réel versionné, propriétaires et hypothèses de ressources/calendrier à fournir

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : pipeline_graph. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 1/1 ; 0 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : poursuivre avec revue humaine. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 4.03 — Détection précoce d’anomalies

**Sélectionnée · Agent agent-4.03 · Outil analyze_4_03 · Méthode robust_temporal_threshold**

**Profils Ollama exportés :** V1 `idp-idea-4-03:7c435ac1a1ac` ; V2 `idp-review-4-03:7beb52af6e70`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Responsable de livraison / opérateur. **Moment :** À l’arrivée d’une nouvelle observation.

**Fonction :** Compare une valeur à la médiane et à la dispersion robuste d’un historique antérieur de même contexte.

**Entrées :** decision_at, history, observed_value, context. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Historique comparable → médiane et MAD → seuil → persistance → déduplication
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Au moins cinq mesures antérieures du même contexte servent à calculer médiane et MAD. Le seuil vaut max(minimum_delta, 3 × 1,4826 × MAD). Le dépassement est strict. L’entrée durcie vérifie aussi persistence_count et les observations récentes ; un épisode persistant peut être dédupliqué par episode_id dans le stockage. Un signal n’est pas une panne future certaine.

**Résultats possibles :** anomaly_signal · within_baseline · transient_deviation · duplicate_episode · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** median, MAD, threshold, value, eligible_count, excluded, persistence_count, persistence_satisfied, recent_excluded, deduplicated.

**Rôle de Llama et revue :** Expliquer le calcul numérique, le seuil et la persistance ; l’opérateur examine le signal et les faux positifs. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Repérer des déviations avant qu’elles ne passent inaperçues.

**Limite :** Signal statistique ; saisonnalité, persistance et déduplication des alertes restent à valider. Historique réel comparable, validation de prévision/signal et seuils humains manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : history, observed_value, context. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 10/10 cas outils ; V1 1/2 décisions attendues ; V2 1/2 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Estimation :** historique éligible utilisé par la méthode statistique ci-dessus ; aucune modification des poids Llama.

#### 4.04 — Analyse du comportement CI/CD

**Sélectionnée · Agent agent-4.04 · Outil analyze_4_04 · Méthode cohort_analytics**

**Profils Ollama exportés :** V1 `idp-idea-4-04:a682287f497f` ; V2 `idp-review-4-04:18c3c083508a`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Responsable de livraison / opérateur. **Moment :** Lors d’une revue de période.

**Fonction :** Agrège les runs par type, sépare les annulations, exclut les doublons et décrit les durées et échecs.

**Entrées :** decision_at, runs, period_start, period_end. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Runs datés → période / déduplication → cohortes → indicateurs descriptifs
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** La période respecte period_start < period_end ≤ decision_at. Les IDs sont dédupliqués ; les runs ouverts et hors période sont comptés séparément. Le taux d’échec utilise success + failed comme dénominateur et sépare les annulations. Les médianes décrivent la population retenue ; elles ne démontrent pas une capacité à grande échelle.

**Résultats possibles :** descriptive · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** cohorts, excluded, other_counts.

**Rôle de Llama et revue :** Expliquer les populations, dénominateurs et limites ; le responsable confirme les comparaisons pertinentes. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Comprendre la population analysée et comparer les comportements avec des dénominateurs explicites.

**Limite :** Analyse descriptive ; les petites fixtures ne démontrent pas une capacité à grande échelle. Sources réelles pertinentes, revue humaine et connecteur CI manquants

**Provenance du parcours historique chargé dans l’interface :** Observation exécutée au laboratoire. Champs observés : runs. Champs simulés : aucun déclaré. Portée : Une probe conteneurisée limitée ; aucune statistique de livraison à grande échelle.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 0/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 4.05 — Estimation de dépassement SLA

**Secours · Agent agent-4.05 · Outil analyze_4_05 · Méthode forecast_tail**

**Profils Ollama exportés :** V1 `idp-idea-4-05:13a353029815` ; V2 `idp-review-4-05:f97e436ad5a9`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Responsable de livraison / opérateur. **Moment :** Lors du suivi d’une échéance de livraison.

**Fonction :** Compare les durées restantes simulées à l’échéance et calcule la fraction estimée de dépassement.

**Entrées :** decision_at, pipeline_graph, duration_history, deadline. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Distribution restante de 4.01 → temps jusqu’à deadline → fraction de dépassement
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** La même distribution empirique que 4.01 est comparée au temps disponible jusqu’à deadline. estimated_breach_fraction est le nombre de tirages dépassant l’échéance divisé par 256. Cette fréquence empirique hérite des hypothèses du DAG et n’est pas une probabilité SLA calibrée.

**Résultats possibles :** sla_estimate · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** remaining_p50_min, remaining_p90_min, samples, excluded, estimated_breach_fraction.

**Rôle de Llama et revue :** Expliquer le risque de dépassement et ses hypothèses ; le responsable vérifie l’échéance et organise la livraison. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Mettre en évidence une échéance potentiellement difficile à tenir.

**Limite :** Fréquence empirique issue de la prévision ; pas une probabilité calibrée. Historique réel comparable, validation de prévision/signal et seuils humains manquants

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : pipeline_graph, duration_history, deadline. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 0/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Estimation :** historique éligible utilisé par la méthode statistique ci-dessus ; aucune modification des poids Llama.

#### 4.09 — Détection du chemin critique

**Secours · Agent agent-4.09 · Outil analyze_4_09 · Méthode dag_longest_path**

**Profils Ollama exportés :** V1 `idp-idea-4-09:13b3a9951c4b` ; V2 `idp-review-4-09:9c26ff41af12`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Responsable de livraison / opérateur. **Moment :** Lors de l’analyse du graphe de pipeline.

**Fonction :** Calcule le chemin le plus long sur tout le DAG, la durée et les marges ; rejette les cycles.

**Entrées :** decision_at, pipeline_graph. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
DAG et durées → tri topologique → chemin le plus long → marges
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Les durées doivent être finies et non négatives. Le calcul couvre tous les composants du DAG, détermine les fins au plus tôt, les débuts au plus tard et les marges. Un cycle, même déconnecté du nœud source, est rejeté. Sans ressources partagées ni calendrier, ce chemin critique est celui du graphe fourni.

**Résultats possibles :** critical_path · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** duration_min, path, slack_min.

**Rôle de Llama et revue :** Expliquer les étapes critiques et les marges ; l’utilisateur vérifie les durées et les hypothèses de planification. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Identifier les étapes dont la durée pèse sur la fin de livraison.

**Limite :** Calcul sans contraintes de ressources partagées ni calendrier. Graphe réel versionné, propriétaires et hypothèses de ressources/calendrier à fournir

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : pipeline_graph. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 0/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

#### 4.10 — Cartographie de l’impact d’incident

**Secours · Agent agent-4.10 · Outil analyze_4_10 · Méthode graph_impact_ownership**

**Profils Ollama exportés :** V1 `idp-idea-4-10:1251bba1c797` ; V2 `idp-review-4-10:7f88dd307229`. Base partagée : llama3.1:8b.

**Utilisateur visé :** Responsable de livraison / opérateur. **Moment :** Après l’observation d’un incident amont.

**Fonction :** Cartographie les composants accessibles depuis la source, leurs propriétaires et les états malsains observés.

**Entrées :** decision_at, pipeline_graph. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
Incident source → descendants accessibles → propriétaires fournis → carte d’impact
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** Le parcours partage la logique de graphe de 4.02, exclut source de la liste d’impact et ajoute les propriétaires connus ou null. La portée potentielle reste distincte des descendants explicitement malsains. Les propriétaires ne sont ni inférés automatiquement ni contactés par le modèle.

**Résultats possibles :** impact_mapped · needs_data. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** potentially_affected, blocked_by_hard_dependencies, unknown_edges, owners, observed_unhealthy.

**Rôle de Llama et revue :** Présenter les équipes connues et inconnues ; le responsable confirme l’impact observé et coordonne les équipes. Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** Aider à contacter les équipes concernées et définir le périmètre d’investigation.

**Limite :** Portée potentielle distincte d’un impact réel ; dépend des métadonnées fournies. Graphe réel versionné, propriétaires et hypothèses de ressources/calendrier à fournir

**Provenance du parcours historique chargé dans l’interface :** Exemple fictif de présentation. Champs observés : aucun déclaré. Champs simulés : pipeline_graph. Portée : Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** 7/7 cas outils ; V1 1/1 décisions attendues ; V2 0/1 ; 1 réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : reformuler le profil avant adoption. Les tests ne prouvent pas l’utilité en production.

**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.

## 8. Résultats et niveau atteint

| Vérification | Résultat documenté | Portée |
|---|---|---|
| Cas fonctionnels des outils | 231/231 | Fixtures, pas généralisation |
| Tests logiciels ciblés | 27 réussis | Contrats de comparaison et contrôles |
| Appels appariés | 72/72 | 36 cas × 2 versions |
| Décisions attendues V1 | 29/36 | Labels fixés de cas fictifs |
| Latence médiane V1 | 17.161 s | Mesurée sur cette campagne, pas une garantie |
| Décisions attendues V2 | 18/36 | Labels fixés de cas fictifs |
| Latence médiane V2 | 22.009 s | Mesurée sur cette campagne, pas une garantie |
| Régressions / corrections V2 | 13 / 2 | Comparaison de décisions appariées |
| Deux appels HTTP réels supplémentaires | Tâche terminée ; configuration en V1 et V2 | Même JSON 1.01 issu de la probe historique |
| Parcours Docker et redémarrage Redis isolé | Passés ; nettoyage vérifié | Preuves distinctes |
| Ancien code scellé | 38 fichiers préservés | Préservation, pas validation métier |

Ces cas sont dérivés de fixtures et de familles apparentées. Les variantes d’une même méthode restent dans une partition commune ; les familles d’erreurs connues restent en développement. Les paramètres, profils et cas ont été figés avant la campagne appariée. Le label attendu n’est pas transmis au modèle.

Les contrôles fonctionnels portent sur nominal, adverse, données absentes, valeur inconnue, entrée invalide, données futures et injection, avec des cas de frontière. Ils ne correspondent pas tous à un appel Llama : la comparaison réelle couvre 36 cas appariés, pas 231 cas par modèle.

Le détecteur de langue classe 35/36 réponses V2 comme probablement françaises ; aucune revue linguistique humaine n’est inventée. Les claims V2 et leur vérification n’existent pas dans V1 : leurs décomptes de contradictions ne sont pas directement comparables comme taux global de vérité. La grille HUMAN_REVIEW.csv contient 72 lignes à examiner, sans scores humains préremplis.

Les quatre modèles supervisés ont un registre et une évaluation séparés sur historiques fictifs. Les métriques Llama ne doivent pas leur être attribuées. Le succès applicatif Docker, l’essai de redémarrage isolé et les cas fictifs des 31 idées sont des preuves distinctes.

La campagne V2 démontre que la dernière personnalisation ne rend pas automatiquement le modèle meilleur. La progression livrée est surtout la traçabilité et la détection de certaines erreurs. Il faut reformuler les profils problématiques dans une nouvelle version et une nouvelle campagne, sans ajuster les résultats du test figé.

## 9. Lancer le projet sur la machine existante

### 9.1 Entrer dans Ubuntu WSL

Dans un terminal PowerShell :

```powershell
wsl -d Ubuntu
```

Puis toutes les commandes suivantes s’exécutent dans **bash Linux** :

```bash
cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps
uname -s
test -x .venv-wsl/bin/python
.venv-wsl/bin/python --version
docker version
docker compose version
docker context show
```

Utiliser .venv-wsl/bin/python, pas .venv/Scripts/python.exe. Le moteur est Docker Linux dans Ubuntu WSL ; les commandes du laboratoire n’imposent ni Hyper-V ni socket Windows npipe. Si DOCKER_HOST a été défini ailleurs, contrôler sa valeur et son effet sur le contexte choisi ; le rapport n’impose aucune modification globale.

Les commandes ci-dessous supposent que le worktree, l’environnement Linux, les images et les profils sont déjà présents comme dans la machine testée. Le Compose contient des chemins de build absolus propres à cette machine : une migration exige leur régénération ou adaptation. Ce rapport n’annonce pas une installation universelle en un clic.

### 9.2 Démarrer les cinq services Docker

```bash
docker compose -p idp-voting-lab -f lab/compose.json up -d --no-build --pull never
docker compose -p idp-voting-lab -f lab/compose.json ps
docker compose -p idp-voting-lab -f lab/compose.json images
```

La commande réutilise les images existantes sans reconstruction ni téléchargement. Ouvrir http://localhost:18080 pour Vote et http://localhost:18081 pour Results. Soumettre un vote et observer la mise à jour. Ce test manuel illustre l’application ; la vérification détaillée du contrôleur démontre les étapes intermédiaires.

Si une image manque, le démarrage doit échouer explicitement. Une reconstruction avec docker compose build nécessite les bases et dépendances ; elle n’a pas été rejouée pendant la rédaction de ce rapport et peut produire d’autres IDs. Ne pas remplacer silencieusement les images de référence.

### 9.3 Démarrer ou réutiliser Ollama

```bash
bash lab/start_ollama_local.sh
curl --max-time 5 http://127.0.0.1:11434/api/version
ollama list
```

Le script réutilise un serveur local disponible ou lance ollama serve avec le répertoire de modèles installé /home/chams/.ollama/models. Il ne télécharge aucun modèle. Le modèle de base et les profils idp-idea-... et idp-review-... doivent être présents. Ollama reste sur la boucle locale.

### 9.4 Démarrer l’interface actuelle

Dans un terminal WSL à garder ouvert :

```bash
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.server \
  --port 8005 --data lab/results/review-v2-service \
  --campaign lab/results/personalized-workflow-20261004/run01
```

Ouvrir http://localhost:8005. Si le service est déjà lancé, utiliser l’instance existante. Un autre processus sur ce port ou utilisant le même dossier de données peut empêcher le lancement. Ne pas lancer deux instances sur ce dossier.

Le service réutilise lab/results/hardened-service/auth.json lorsque ce fichier existe. Copier uniquement le jeton du compte operator dans le champ de connexion, sans le projeter devant la classe. Le rapport ne contient aucune valeur de jeton. Le jeton reste en mémoire de la page, sans stockage navigateur.

Le paramètre campaign charge par défaut le parcours historique du 4 octobre et ses JSON/provenances ; il ne rejoue pas cette campagne à chaque ouverture. « Afficher la campagne avant/après » charge les 72 traces du 5 octobre. « Lancer le workflow complet » prépare un nouveau dossier de tâche, collecte le laboratoire et effectue 31 inférences V2 : c’est une nouvelle exécution coûteuse en temps.

### 9.5 Comprendre les ports

| Port local | Usage | Nécessaire pour la dernière présentation |
|---|---|---|
| 18080 | Vote | Oui |
| 18081 | Results | Oui |
| 11434 | Ollama local, API des modèles | Oui pour les nouvelles inférences |
| 8005 | Interface personnalisée V1/V2 | Oui |
| 8003 | API/interface durcie antérieure | Non pour utiliser 8005 |
| 8002 / 8000 | Interfaces historiques distinctes | Non pour le dernier parcours |

L’absence d’Ollama ne rend pas les fichiers de résultats ou les algorithmes inexistants. En revanche une nouvelle proposition du modèle doit être marquée comme bloquée, sans attribution d’une réponse fictive à Llama.

## 10. Démonstration devant le professeur

1. Présenter les quatre objectifs et expliquer que les 31 profils partagent Llama, sans fine-tuning.
2. Ouvrir Vote et Results ; voter et observer les scores.
3. Ouvrir 8005 et se connecter sans afficher le jeton.
4. Choisir 1.01 ; montrer la fiche, la provenance et le JSON déjà prêt.
5. Garder V1 pour la référence, puis utiliser « Comparer ancien et nouveau sur ce JSON » : les deux réponses doivent rester visibles.
6. Montrer 2.01 pour la distinction booléens/risque, 3.06 pour les données manquantes, 3.12 pour unknown versus false et 4.03 pour le seuil numérique.
7. Charger la campagne avant/après : présenter une correction et une régression, et expliquer pourquoi un format valide ne prouve pas une décision correcte.
8. Exporter le JSON ou ouvrir le rapport conservé pour examiner les traces.

Pour une séance courte, préparer les résultats avant le cours. Les 31 inférences sont séquentielles et peuvent prendre plusieurs minutes. Les médianes par appel mesurées dans la campagne ne constituent pas une garantie de durée du workflow complet.

La panne de probe n’arrête pas le Vote principal : l’écran Vote peut donc rester disponible pendant le diagnostic. Pour illustrer une erreur, montrer les logs de la probe et les traces de modèle, sans prétendre que l’application principale est tombée.

Une formulation exacte à utiliser : « Ce prototype combine un workflow applicatif Docker réel et une simulation des étapes CI/CD. Il propose 31 rôles de modèles personnalisés, contrôle leurs résultats et garde les erreurs pour revue humaine. Les performances sur données réelles restent à évaluer. »

## 11. Commandes de vérification et nouvelle campagne

### 11.1 Contrôles logiciels et interface

```bash
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m unittest \
  model_workflow.test_review model_workflow.test_workflow model_workflow.test_campaign_split -v

# Le service 8005 doit déjà être lancé ; pas d’inférence dans ce contrôle.
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.interface_smoke \
  --out lab/results/verification-interface-NOUVEAU.json

# Deux vrais appels, dans un fichier neuf ; ne pas lancer pendant une campagne CLI.
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.interface_check \
  --mode comparison --out lab/results/comparaison-api-NOUVEAU.json
```

Le contrôle DOM est simulé, pas une inspection du rendu dans un vrai navigateur. Le test HTTP ne compte pas comme une deuxième évaluation des 31 modèles.

### 11.2 Campagne appariée

```bash
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.review_campaign prepare \
  --out lab/results/review-v2-NOUVEAU
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.review_campaign functional \
  --out lab/results/review-v2-NOUVEAU
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.review_campaign paired \
  --out lab/results/review-v2-NOUVEAU
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.review_report \
  --out lab/results/review-v2-NOUVEAU
```

Utiliser un dossier neuf. Ne pas exécuter prepare dans final01 ni modifier les cas/prompts figés pour améliorer a posteriori leurs scores. La comparaison peut être longue. Aucun résultat futur n’est annoncé par ces commandes.

### 11.3 Contrôleur du laboratoire Docker historique

Le contrôleur possède aussi les commandes start, verify et suite. Elles produisent leurs propres preuves et ne sont pas le bouton de workflow personnalisé de l’interface :

```bash
export IDP_LAB_BATCH="prof-$(date -u +%Y%m%dT%H%M%SZ)"
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m lab.controller start
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m lab.controller verify
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m lab.controller suite --split evaluation
```

Ces opérations sont réservées aux ressources possédées du laboratoire. verify suspend brièvement le worker pour observer le vote dans Redis, puis le relance et contrôle worker, PostgreSQL et scores Socket.IO. suite injecte des défauts contrôlés : un statut failed peut être le résultat attendu du scénario, à distinguer de sa restauration. Une restauration source_only ne démontre pas le trajet Docker rétabli.

## 12. Exploitation locale, arrêt et incidents

Le service réutilise l’authentification à rôles viewer/operator/admin de l’API durcie. Les opérations d’exécution nécessitent operator ou admin. Les tâches sont enregistrées dans SQLite et suivies par GET /api/jobs/<id>. Le catalogue est GET /api/agents ; le lancement POST /api/agent-run ; l’annulation POST /api/jobs/<id>/cancel.

La classe de base utilise une file bornée de 16 tâches, un worker, une limite de corps de 2 000 000 octets et un quota de 60 requêtes par minute et compte. Le constructeur du service personnalisé hérite des valeurs par défaut ; ne pas supposer que les variables du CLI de l’API antérieure sont automatiquement lues par le CLI 8005. Le verrou de données empêche deux services de posséder le même dossier.

La rétention locale de la classe de base est de 30 jours ; les traces archivées de campagnes sont à préserver séparément selon leur usage. Les logs structurés évitent l’impression des jetons et nettoient les champs sensibles reconnus. Cela ne remplace pas une revue humaine avant de partager des logs.

GET /health/live expose la vie du service ; la readiness et les métriques utilisent l’authentification de l’API. Une annulation attend la fin de l’opération en cours, avec son délai maximal ; ce n’est pas un arrêt immédiat garanti d’une génération.

| Symptôme | Vérification à faire |
|---|---|
| Aucun catalogue dans l’interface | Compte opérateur, connexion, erreurs affichées et état du service 8005 |
| Réponse bloquée | Serveur Ollama, alias installé, timeout, troncature et réponse brute conservée |
| Port occupé | Réutiliser le service existant ; ne pas lancer une seconde instance sur les mêmes données |
| Queue full / quota | Attendre la tâche active et réduire la fréquence ; ne pas multiplier les campagnes |
| needs_data sur un score | Version numérique enregistrée, dates, features et provenance |
| Vote fonctionne mais probe échoue | Comportement attendu : ressources isolées et traces distinctes |
| V2 et outil en désaccord | Conserver le désaccord ; examiner les conditions et la réponse originale |

Pour arrêter le serveur de présentation : Ctrl+C dans son terminal. Pour arrêter les conteneurs du laboratoire en conservant le volume PostgreSQL :

```bash
docker compose -p idp-voting-lab -f lab/compose.json down
```

Ne pas ajouter --volumes ni lancer de prune pour un simple arrêt. La sauvegarde du stockage nécessite aussi les fichiers SQLite et les métadonnées du registre, pas seulement le volume PostgreSQL. Les procédures détaillées du laboratoire durci sont dans docs/hardened/EXPLOITATION.md ; leurs preuves historiques ne valent pas un nouvel exercice de restauration de toutes les traces V2.

## 13. Limites, données manquantes et suite proposée

| Limite constatée | Conséquence | Suite recommandée |
|---|---|---|
| V2 régresse sur les décisions | Pas de promotion globale | Reformuler les profils dans une nouvelle version, évaluer sur un nouveau lot figé |
| Historiques fictifs | Pas de performance prédictive opérationnelle | Collecter des données réelles comparables, avec labels vérifiés et dates de disponibilité |
| Trivy/base absents | 3.03 ne possède pas de scan réel validé | Brancher un scanner et préserver version, base, artefact et rapport |
| Diff réel manquant | 3.06 ne prouve pas les lacunes d’un vrai changement | Lier commit, diff exécutable et couverture de la même révision |
| Contrôles sémantiques partiels | Des erreurs textuelles peuvent passer | Revue humaine et enrichissement de cas, sans correction silencieuse |
| Politiques et approbations injectées | Identité/autorisation non garanties | Source de politique et approbation authentifiées avant un pilote |
| Graphes et propriétaires fournis | Impact dépend de métadonnées non collectées | Graphe versionné, états et ownership réels |
| DAG sans ressources/calendrier | Prévisions simplifiées | Évaluer contention, calendrier, dépendance des durées et couverture des intervalles |
| Connecteur CI externe absent | Phases rejouées, pas intégration live complète | Pilote en lecture seule avec collecte au bon instant de décision |
| Revue humaine et métriques métier absentes | Utilité et gains non démontrés | Responsables identifiés, critères et seuils métier à confirmer |

Le niveau atteint est **prototype de laboratoire démontrable**, avec application réelle, analyses et modèles effectivement appelés. La fiabilité métier et l’aptitude à la production ne sont pas établies. Une capacité bloquée doit rester explicitement limitée, sans empêcher les autres démonstrations indépendantes.

## 14. Sources vérifiables et livrables

| Source | Utilisation dans le rapport |
|---|---|
| [Preuves générales](../lab/EVIDENCE.md) | Chronologie et séparation des campagnes |
| [Rapport V1/V2](../lab/results/review-v2-20261005/final01/REPORT.md) | 72 appels, effectifs et régressions |
| [Matrice des 31 idées](../lab/results/review-v2-20261005/final01/MATRICE_31.csv) | Méthodes, limites et maturité |
| [Comparaison machine](../lab/results/review-v2-20261005/final01/comparison.json) | Métriques et dénominateurs |
| [Cas fonctionnels](../lab/results/review-v2-20261005/final01/functional.json) | 231 cas outils |
| [Manifeste figé](../lab/results/review-v2-20261005/final01/manifest.json) | Cas, code, paramètres et profils |
| [Revue humaine](../lab/results/review-v2-20261005/final01/HUMAN_REVIEW.csv) | Grille à compléter sans scores inventés |
| [Collecte Docker](../lab/results/review-v2-20261005/docker01/summary.json) | Parcours, essai isolé et scanner bloqué |
| [Images observées](../lab/results/review-v2-20261005/docker01/images.json) | Tags, IDs locaux et architecture observée |
| [Sources et couverture](../lab/results/review-v2-20261005/source-checks.json) | Diff absent et correspondance de bytes |
| [Deux appels HTTP réels](../lab/results/review-v2-20261005/interface-comparison-real.json) | Parcours d’interface distinct de la campagne |
| [Qualification logicielle](../lab/results/review-v2-20261005/qualification-final.log) | 27 tests logiciels |
| [Interface HTTP et DOM simulé](../lab/results/review-v2-20261005/interface-final.json) | Huit contrôles d’interface, sans audit visuel réel |
| [Préservation](../lab/results/review-v2-20261005/preservation-final.json) | 38 fichiers scellés préservés |
| [Parcours historique des profils](../lab/results/personalized-workflow-20261004/run01/REPORT.md) | Ancienne campagne, conservée |
| [Guide V1/V2](REVIEW_V2_GUIDE.md) | Lancement et présentation |
| [Exploitation durcie](hardened/EXPLOITATION.md) | Procédures complémentaires |

Les faits sont les composants lus et les exécutions archivées. Les hypothèses sont la comparabilité des futurs historiques, la pertinence des labels, des graphes et des politiques. Les recommandations de pilote, collecte et nouvelle évaluation ne sont pas des intégrations déjà déployées.
