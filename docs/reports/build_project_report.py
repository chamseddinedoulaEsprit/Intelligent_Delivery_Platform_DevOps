"""Build a French project report from existing code and archived evidence.

No network, inference, credentials, Docker mutations or installations.
"""
import csv
import html
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from delivery_agents.catalog import SPECS
from delivery_agents.presentation import presentation
from delivery_agents.operations import FEATURES
from platform_lab.contracts import DECISIONS, DATA_FIELDS

DETAILS = {
 '1.01': ('Logs datés → signatures → familles concordantes → catégorie ou abstention',
   'Le calcul retient les logs disponibles à decision_at et recherche des signatures de configuration, dépendance, infrastructure, tests ou code. Une seule famille concordante donne une catégorie ; plusieurs mécanismes contradictoires ou aucune signature donnent unknown. La phase observée reste distincte de la cause.',
   'Expliquer les signatures et les ambiguïtés ; vérifier la catégorie avec le développeur avant de poursuivre le diagnostic.'),
 '1.02': ('Historique étiqueté → entraînement hors ligne → registre ; caractéristiques pré-run → score',
   'La cible est l’échec du run. Un modèle logistique enregistré reçoit uniquement les caractéristiques disponibles avant le démarrage. Il n’est pas ajusté pendant la requête. Sans version admissible existant avant la décision, le calcul retourne needs_data. Le score exposé est non calibré.',
   'Interpréter les données du modèle numérique et ses limites ; l’opérateur décide des vérifications supplémentaires avant le pipeline.'),
 '1.03': ('Incidents rétablis et ouverts → censure → Kaplan–Meier → médiane restante',
   'Les incidents encore ouverts sont censurés à la date de décision. La courbe de survie est conditionnée par incident_age_min pour estimer une médiane de temps restant. Si cette médiane ne peut pas être identifiée, remaining_median_min reste null et la décision est unresolved_tail. Ce résultat individuel n’est pas le MTTR moyen de l’équipe.',
   'Expliquer la censure, l’âge et une éventuelle médiane indéterminée ; le responsable vérifie la comparabilité des incidents.'),
 '1.04': ('Tentatives → groupes à conditions identiques → résultats mixtes → suspicion',
   'Les groupes utilisent test_id, commit_id, environment_id, artifact_id, seed et order_id. Pass et fail dans le même groupe constituent une suspicion d’instabilité. Des conditions différentes ne prouvent pas un test flaky ; les tentatives incomplètes sont signalées séparément.',
   'Expliquer les contrôles manquants et proposer une reproduction du test dans les mêmes conditions ; aucune confirmation automatique.'),
 '1.07': ('Symptômes → corpus antérieur → TF-IDF → similarité cosinus → incidents',
   'Le corpus contient les documents disponibles avant decision_at et exclut l’incident courant lorsqu’il est identifié. Une représentation TF-IDF avec unigrammes et bigrammes permet une recherche lexicale ; jusqu’à cinq correspondances positives sont restituées. Les ressemblances lexicales ne sont pas des probabilités de cause.',
   'Présenter les incidents réellement retournés et leurs IDs ; l’utilisateur évalue leur pertinence.'),
 '1.08': ('Symptômes → recherche historique → résolution déjà disponible → procédure sourcée',
   'La recherche reprend la logique TF-IDF de 1.07 et ne recommande que des résolutions dont resolution_available_at est antérieur ou égal à decision_at. La procédure historique est restituée avec sa source. Le nom d’origine « génération » ne signifie pas qu’un patch nouveau est produit, testé ou appliqué.',
   'Expliquer la procédure et ses préconditions ; le développeur confirme son applicabilité avant toute utilisation.'),
 '1.09': ('Régression → commits candidats → recouvrement de fichiers → prochaine reproduction',
   'Le classement utilise l’intersection entre fichiers modifiés et symptom_files. Le premier candidat avec recouvrement devient next_reproduction. La liste et la prochaine reproduction peuvent être vides. Ce classement est une aide à l’investigation ; ni checkout arbitraire ni git bisect n’est exécuté par le modèle.',
   'Décrire les candidats et le contrôle à effectuer ; une reproduction contrôlée reste nécessaire pour attribuer une responsabilité.'),
 '2.01': ('Action et contrôles → règles de risque → risque / complétude / succès inconnu',
   'Une action destructive, non réversible ou un contrôle explicitement false conduit à high. Des preuves inconnues conduisent à unknown ; des contrôles satisfaits à bounded. evidence_completeness mesure les contrôles renseignés. success_probability reste null. Bounded ne vaut pas autorisation.',
   'Expliquer les booléens exacts et les contrôles manquants ; le responsable juge la portée et la réversibilité.'),
 '2.02': ('Observations datées → chronologie et contradictions → faits / hypothèses → dossier',
   'L’entrée durcie trie les observations éligibles, restitue les faits, les hypothèses fournies et les contradictions déclarées entre IDs présents. Les informations futures sont écartées. confirmed_cause reste null : une succession temporelle ou une corrélation ne confirme pas une causalité.',
   'Construire une explication courte à partir du dossier ; le responsable vérifie les affirmations et mène la validation causale.'),
 '2.03': ('Logs et composants → signatures / contradictions → score net → emplacements',
   'Les signatures de chaque composant sont fournies dans le JSON. Les correspondances donnent un classement avec IDs de logs ; l’entrée durcie conserve aussi les signatures contradictoires et calcule un net_signature_count. Si tous les candidats retenus ont un score net non positif, le résultat reste unknown. Il n’existe pas d’exploration autonome de tout le dépôt.',
   'Expliquer les emplacements et leurs contradictions ; vérifier le fichier ou chemin de configuration proposé.'),
 '2.04': ('Action et politique → admissibilité → exigence / validité d’approbation → revue',
   'Le moteur vérifie le type d’action, l’environnement et les paramètres autorisés. Une approbation requise doit être liée à action_digest et comporter reviewer, issued_at et expires_at cohérents. Le nom du reviewer ne prouve pas son identité authentifiée. Une décision de revue ne délivre pas d’autorisation d’exécution.',
   'Expliquer la règle d’approbation ; le responsable authentifié doit approuver dans un système externe avant une action réelle.'),
 '2.06': ('Historique de rollback → modèle hors ligne ; contexte courant → score de restauration',
   'La cible est une restauration observée après rollback, distincte d’une checklist de disponibilité. La baseline logistique enregistrée utilise le contexte de retour arrière. Son score n’est pas calibré et ne dispense ni de 3.12 pour la readiness ni de 2.04 pour l’approbation.',
   'Interpréter le score et les limites des labels ; ne pas commander un rollback.'),
 '2.07': ('État JSON → copie profonde → remplacements → assertions ; essai Redis séparé',
   'Les changements portent uniquement sur des chemins dictionnaire JSON Pointer existants d’une copie de state. Les assertions equals et les empreintes avant/après sont restituées. Une runtime_trial_id peut relier un essai possédé et déjà disponible de redémarrage Redis jetable. Cet essai ne teste pas l’application des modifications JSON ni une restauration globale de Voting App.',
   'Décrire assertions et essai séparément ; l’opérateur distingue cohérence de configuration et effets runtime réellement observés.'),
 '2.08': ('Candidates → filtre de politique → réversibilité / références / coût → classement',
   'Les actions inadmissibles sont rejetées avec leurs raisons. Les autres sont ordonnées par réversibilité, nombre de références distinctes, coût estimé puis ID. Le nombre de références ne prouve pas leur pertinence. Les estimations de coût sont des entrées, pas une mesure réalisée par le modèle.',
   'Justifier le classement et les refus ; le responsable vérifie les preuves et choisit l’action à étudier.'),
 '2.09': ('Action → liste autorisée → refus prioritaire → conditions d’approbation',
   'Le même moteur de politique que 2.04 refuse les types, environnements et paramètres hors liste. Une politique sans autorisations explicites refuse par défaut les actions renseignées. La proposition du LLM ne peut pas rendre admissible une action interdite.',
   'Expliquer la règle bloquante ; vérifier la version de politique et sa source authentifiée.'),
 '2.11': ('Retours datés → groupes de contexte → acceptation et efficacité séparées',
   'Les retours sont agrégés par context et action_kind. La fréquence d’acceptation est distincte des résultats restored vérifiés et disponibles via outcome_available_at. Une action acceptée mais inefficace n’est pas une restauration. Cette agrégation ne modifie automatiquement ni les poids Llama ni la politique.',
   'Expliquer les préférences et les biais de sélection ; un humain décide des changements de recommandations.'),
 '2.14': ('Événement nettoyé → verrou → contrôle de chaîne / doublon → ajout au journal',
   'Le runtime choisit le chemin, masque les données sensibles et vérifie la chaîne existante. Chaque entrée contient séquence, empreinte précédente et empreinte courante. Un même ID avec événement identique est un doublon ; un conflit ou une chaîne invalide produit une erreur. Le journal est local, sans ancrage externe garantissant son inviolabilité.',
   'Résumer l’événement et les contrôles d’intégrité ; ne pas confondre intégrité des bytes et vérité de l’événement.'),
 '3.01': ('Artefact préflight → caractéristiques déjà connues → modèle enregistré → score',
   'La cible est un incident après déploiement, distinct d’un échec de pipeline. Au préflight, les résultats de tests et la couverture peuvent être disponibles ; ils ne sont pas autorisés comme features d’un modèle avant-run s’ils n’existaient pas encore. Le score numérique ne déclenche pas de release.',
   'Interpréter le risque pré-déploiement et son horizon ; le responsable arbitre les vérifications et la livraison.'),
 '3.02': ('Module modifié → churn / défauts / complexité / couverture → score de classe',
   'La baseline logistique séparée estime la classe de défaut confirmé liée à un changement de module. Le score sert à prioriser une revue. Il ne localise pas un bug découvert dans le code et dépend de labels dont la sémantique doit être vérifiée.',
   'Expliquer le contexte du score ; le développeur choisit des tests et une revue de code ciblés.'),
 '3.03': ('Rapport scanner → complétude et fraîcheur → sévérités de politique → contrôle',
   'Le rapport doit identifier scanner, version, artefact, disponibilité et date de base. Les findings sont comparés aux sévérités bloquantes. UNKNOWN reste inconnu ; rapport incomplet, ancien ou manquant conduit à needs_data. Trivy est absent de la collecte documentée : aucun scan réel sain ne peut être annoncé.',
   'Expliquer les findings importés ou le blocage de collecte ; une source scanner réelle et fraîche reste nécessaire.'),
 '3.04': ('Référence versionnée et snapshot → différence typée JSON Pointer → écarts',
   'La comparaison porte sur valeurs, types et présence des champs. Les objets vides sont conservés, les tableaux comparés atomiquement et les chemins ignorés/approuvés traités explicitement. diff vide signifie absence d’écart dans ce périmètre, pas santé de l’application. Le parcours de probe illustre db=0 versus db=42, sans dérive du Compose principal.',
   'Expliquer les chemins exacts et les approbations fournies ; vérifier la référence attendue et le snapshot observé.'),
 '3.05': ('Ressources IaC normalisées → règles statiques limitées → findings / inconnus',
   'Les règles locales couvrent SSH public sur le port 22 et le stockage public ou non chiffré. Les types non pris en charge et les propriétés absentes restent inconnus. Une collecte Compose distincte fournit des contrôles de laboratoire à portée limitée ; elle n’équivaut pas à un parseur Terraform complet ou à un scanner IaC généralisé.',
   'Expliquer uniquement les règles réellement couvertes ; faire examiner les ressources non analysées.'),
 '3.06': ('Diff exécutable et couverture → même commit → différence de lignes → lacunes',
   'commit_id doit égaler coverage_commit_id. Le calcul soustrait les lignes couvertes des lignes exécutables modifiées ; un fichier absent de la couverture reste inconnu. Un champ indispensable absent conduit à needs_data. Le handler a été couvert avec un double Redis, mais le diff réel manque : cette collecte ne valide pas la capacité sur un vrai changement.',
   'Présenter les lacunes ou le manque de données ; le développeur vérifie la correspondance de révision et la qualité des assertions.'),
 '3.12': ('Contexte cible → six preuves fraîches à trois états → readiness pour revue',
   'Les contrôles portent sur artifact, procedure_test, schema_compatibility, dependencies, permissions et health_criteria. Chaque preuve exige le même target_context et observed_at ≤ available_at ≤ decision_at < valid_until. False donne not_ready ; une preuve inconnue donne unknown ; tous les contrôles satisfaits donnent ready_for_human_review.',
   'Nommer les preuves absentes ou périmées ; un humain décide du retour arrière, sans garantie de succès.'),
 '4.01': ('DAG et état courant → durées comparables → 256 tirages → P50 / P90 restants',
   'Les durées historiques doivent être disponibles, terminées et du même context. Un nœud completed a une durée restante nulle. Pour running, les durées historiques dépassant elapsed_min sont conditionnées et cet âge est retranché. Il faut au moins trois échantillons utilisables par nœud non terminé. Le DAG est recalculé sur 256 tirages de graine 42.',
   'Expliquer les quantiles et les hypothèses d’indépendance et de ressources parallèles illimitées ; aucune date promise.'),
 '4.02': ('Graphe typé et états → dépendances hard / cache → blocages et portée potentielle',
   'Les états failed et blocked propagent un blocage sur les arêtes hard, sauf entrée en cache validée chez le dépendant. Les arêtes soft ne transmettent pas automatiquement le blocage ; les arêtes inconnues sont signalées. Les descendants potentiels restent distincts des nœuds bloqués par les conditions connues.',
   'Expliquer les liens et l’exception de cache ; l’opérateur confirme le graphe et les états réels.'),
 '4.03': ('Historique comparable → médiane et MAD → seuil → persistance → déduplication',
   'Au moins cinq mesures antérieures du même contexte servent à calculer médiane et MAD. Le seuil vaut max(minimum_delta, 3 × 1,4826 × MAD). Le dépassement est strict. L’entrée durcie vérifie aussi persistence_count et les observations récentes ; un épisode persistant peut être dédupliqué par episode_id dans le stockage. Un signal n’est pas une panne future certaine.',
   'Expliquer le calcul numérique, le seuil et la persistance ; l’opérateur examine le signal et les faux positifs.'),
 '4.04': ('Runs datés → période / déduplication → cohortes → indicateurs descriptifs',
   'La période respecte period_start < period_end ≤ decision_at. Les IDs sont dédupliqués ; les runs ouverts et hors période sont comptés séparément. Le taux d’échec utilise success + failed comme dénominateur et sépare les annulations. Les médianes décrivent la population retenue ; elles ne démontrent pas une capacité à grande échelle.',
   'Expliquer les populations, dénominateurs et limites ; le responsable confirme les comparaisons pertinentes.'),
 '4.05': ('Distribution restante de 4.01 → temps jusqu’à deadline → fraction de dépassement',
   'La même distribution empirique que 4.01 est comparée au temps disponible jusqu’à deadline. estimated_breach_fraction est le nombre de tirages dépassant l’échéance divisé par 256. Cette fréquence empirique hérite des hypothèses du DAG et n’est pas une probabilité SLA calibrée.',
   'Expliquer le risque de dépassement et ses hypothèses ; le responsable vérifie l’échéance et organise la livraison.'),
 '4.09': ('DAG et durées → tri topologique → chemin le plus long → marges',
   'Les durées doivent être finies et non négatives. Le calcul couvre tous les composants du DAG, détermine les fins au plus tôt, les débuts au plus tard et les marges. Un cycle, même déconnecté du nœud source, est rejeté. Sans ressources partagées ni calendrier, ce chemin critique est celui du graphe fourni.',
   'Expliquer les étapes critiques et les marges ; l’utilisateur vérifie les durées et les hypothèses de planification.'),
 '4.10': ('Incident source → descendants accessibles → propriétaires fournis → carte d’impact',
   'Le parcours partage la logique de graphe de 4.02, exclut source de la liste d’impact et ajoute les propriétaires connus ou null. La portée potentielle reste distincte des descendants explicitement malsains. Les propriétaires ne sont ni inférés automatiquement ni contactés par le modèle.',
   'Présenter les équipes connues et inconnues ; le responsable confirme l’impact observé et coordonne les équipes.'),
}

INTRO = r'''# Rapport de synthèse — Intelligent Delivery Platform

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

<!-- IMAGE_TABLE -->

Vote enregistre un choix dans la file Redis. Le worker lit les votes et les écrit dans PostgreSQL. Results lit les scores et les publie vers l’interface par Socket.IO. Le volume db-data conserve les données PostgreSQL ; son nom effectif est préfixé par le projet Compose. Redis ne possède pas de volume persistant déclaré dans ce fichier.

Les healthchecks utilisent curl pour Vote et Results, redis-cli ping pour Redis et pg_isready pour PostgreSQL. Le worker n’a pas de healthcheck explicite dans ce Compose : son traitement est contrôlé par les logs et le parcours applicatif, pas par un badge de santé inventé.

### 4.1 Identités des images observées

Les IDs suivants viennent de la collecte du 5 octobre, pas d’une interrogation Docker pendant la rédaction. Ce sont des **IDs d’images locales**, distincts d’un digest de manifeste de registre. Les tags et bases des Dockerfiles peuvent évoluer lors d’une reconstruction. Le fichier platform_lab/compose.images.lock.json contient les IDs locaux figés ; il fonctionne sur une machine où ces images existent déjà, pas comme une recette universelle de téléchargement.

<!-- IMAGE_IDS -->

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
'''

ENDING = r'''
## 8. Résultats et niveau atteint

<!-- METRICS -->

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
'''

def inline(s):
    s=html.escape(s)
    s=re.sub(r'`([^`]+)`', r'<code>\1</code>', s)
    s=re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    return re.sub(r'\[([^]]+)\]\(([^)]+)\)',r'<a href="\2">\1</a>',s)

def render_html(text):
    blocks=[];contents=[];lines=text.splitlines();i=0
    while i<len(lines):
        line=lines[i]
        if not line.strip():i+=1;continue
        if line.startswith('```'):
            lang=line[3:];code=[];i+=1
            while i<len(lines) and not lines[i].startswith('```'):code.append(lines[i]);i+=1
            blocks.append('<pre class="'+('architecture' if lang=='text' else 'code')+'"><code>'+html.escape('\n'.join(code))+'</code></pre>');i+=1;continue
        if line.startswith('|'):
            table=[]
            while i<len(lines) and lines[i].startswith('|'):table.append(lines[i]);i+=1
            header=[x.strip() for x in table[0].strip('|').split('|')]
            blocks.append('<div class="table"><table><thead><tr>'+''.join('<th>'+inline(x)+'</th>' for x in header)+'</tr></thead><tbody>')
            for row in table[2:]:blocks.append('<tr>'+''.join('<td>'+inline(x.strip())+'</td>' for x in row.strip('|').split('|'))+'</tr>')
            blocks.append('</tbody></table></div>');continue
        heading=re.match(r'^(#{1,6}) (.+)',line)
        if heading:
            level=len(heading[1]);slug='titre-'+str(len(blocks));blocks.append(f'<h{level} id="{slug}">'+inline(heading[2])+f'</h{level}>')
            if level in (2,4):contents.append(f'<li><a href="#{slug}">'+inline(heading[2])+'</a></li>')
            i+=1;continue
        if re.match(r'^\d+\. ',line):
            blocks.append('<ol>')
            while i<len(lines) and re.match(r'^\d+\. ',lines[i]):blocks.append('<li>'+inline(re.sub(r'^\d+\. ','',lines[i]))+'</li>');i+=1
            blocks.append('</ol>');continue
        para=[line];i+=1
        while i<len(lines) and lines[i].strip() and not lines[i].startswith(('#','|','```')):para.append(lines[i]);i+=1
        blocks.append('<p>'+inline(' '.join(para))+'</p>')
    css='''body{max-width:1120px;margin:auto;padding:42px;font:16px/1.6 system-ui,sans-serif;color:#202438;background:#fff}h1{font-size:36px;color:#4c2582}h2{color:#4c2582;border-bottom:2px solid #e3daf2;padding-top:30px}h3{color:#214d75;padding-top:18px}h4{margin-bottom:5px}a{color:#4c2582}pre{white-space:pre-wrap;overflow-wrap:anywhere;padding:18px;background:#f3f1f8;border-radius:8px;font:13px/1.6 monospace}.architecture{border-left:5px solid #7251a0;background:#f4f6fa}table{border-collapse:collapse;width:100%;font-size:13px}th,td{border:1px solid #d7d7df;padding:9px;vertical-align:top}th{background:#eee8f6;text-align:left}.table{overflow-x:auto}code{overflow-wrap:anywhere}.print{background:#4c2582;color:white;padding:10px 16px;border:0;border-radius:5px;cursor:pointer}@media print{body{padding:0;font-size:10pt;max-width:none}h1{font-size:24pt}h2{break-before:page}h3,h4{break-after:avoid}pre,tr{break-inside:avoid}table{font-size:8pt}.print{display:none}a{color:inherit;text-decoration:none}}'''
    diagram='<figure><img src="reports/architecture_projet_idp.svg" style="width:100%;height:auto" alt="Architecture du prototype : application Docker, analyse Python, profils Llama et revue humaine"><figcaption>Architecture locale — aucune remédiation de production.</figcaption></figure>'
    return '<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Rapport Intelligent Delivery Platform</title><style>'+css+'</style></head><body><button class="print" onclick="window.print()">Imprimer / enregistrer en PDF</button>'+diagram+'<nav><h2>Sommaire</h2><ul>'+''.join(contents)+'</ul></nav>'+''.join(blocks)+'</body></html>'

def build():
    campaign=ROOT/'lab/results/review-v2-20261005/final01'
    metrics=json.loads((campaign/'comparison.json').read_text())
    functional=json.loads((campaign/'functional.json').read_text())
    with (campaign/'MATRICE_31.csv').open(encoding='utf-8-sig',newline='') as f:matrix={r['id']:r for r in csv.DictReader(f)}
    prior=json.loads((ROOT/'lab/results/personalized-workflow-20261004/run01/provenance.json').read_text())
    profiles_v1={p['id']:p for p in json.loads((ROOT/'model_workflow/profiles/manifest.json').read_text())['profiles']}
    profiles_v2={p['id']:p for p in json.loads((ROOT/'model_workflow/profiles-v2/manifest.json').read_text())['profiles']}
    images=json.loads(json.loads((ROOT/'lab/results/review-v2-20261005/docker01/images.json').read_text())['stdout'])
    assert set(DETAILS)==set(SPECS)==set(matrix)==set(profiles_v1)==set(profiles_v2)
    assert sum(s.selection=='selected' for s in SPECS.values())==16
    compose=json.loads((ROOT/'lab/compose.json').read_text())
    roles={'vote':('Flask/Gunicorn : saisie du vote','python:3.11-slim','18080 → 80'),
           'redis':('File de votes','Image de distribution','Non publié'),
           'worker':('Consommation et écriture en base','SDK 7.0 → runtime 7.0 .NET','Non publié'),
           'db':('Stockage PostgreSQL','Image de distribution','Non publié'),
           'result':('Lecture et affichage des scores','node:18-slim','18081 → 80')}
    table=['| Service | Image utilisée | Base ou build | Rôle | Port hôte → conteneur |','|---|---|---|---|---|']
    for key in ('vote','redis','worker','db','result'):
        role,base,port=roles[key];table.append(f"| {key} | `{compose['services'][key]['image']}` | {base} | {role} | {port} |")
    ids=['| Image observée | ID local | Plateforme |','|---|---|---|']
    for r in images:ids.append(f"| {r['Repository']}:{r['Tag']} | `{r['ID']}` | {r['Platform']} |")
    report=INTRO.replace('<!-- IMAGE_TABLE -->','\n'.join(table)).replace('<!-- IMAGE_IDS -->','\n'.join(ids))
    bo_names={'1':'Réduire le blocage des développeurs','2':'Automatisation contrôlée et explicable','3':'Réduire les échecs de déploiement','4':'Visibilité et prévisibilité'}
    users={'1':'Développeur / opérateur DevOps','2':'Opérateur DevOps / responsable de remédiation','3':'Développeur / responsable de release','4':'Responsable de livraison / opérateur'}
    for bo in '1234':
        report+=f"\n### BO{bo} — {bo_names[bo]}\n"
        for aid,spec in sorted(SPECS.items()):
            if aid[0]!=bo:continue
            card=presentation(aid);row=matrix[aid];flow,calc,llm=DETAILS[aid]
            sel='Sélectionnée' if spec.selection=='selected' else 'Secours'
            decisions=' · '.join([*DECISIONS[aid].split(),'needs_data'])
            fields=', '.join(x.split(':')[0] for x in DATA_FIELDS[aid].split())
            source=prior.get(aid,{})
            source_kind={'executed_lab_observation':'Observation exécutée au laboratoire','executed_lab_metadata':'Métadonnées enregistrées du laboratoire','mixed':'Mélange d’observations et d’éléments fournis','fictional_presentation_fixture':'Exemple fictif de présentation','missing_real_source':'Source réelle manquante'}.get(source.get('kind'),source.get('kind','Source non documentée'))
            next_step='reformuler le profil avant adoption' if row['recommendation']=='reformuler' else 'poursuivre avec revue humaine'
            report+=f'''\n#### {aid} — {card['title']}

**{sel} · Agent agent-{aid} · Outil {spec.tool_name} · Méthode {spec.method}**

**Profils Ollama exportés :** V1 `{profiles_v1[aid]['alias']}` ; V2 `{profiles_v2[aid]['alias']}`. Base partagée : llama3.1:8b.

**Utilisateur visé :** {users[bo]}. **Moment :** {card['trigger']}.

**Fonction :** {card['functionality']}

**Entrées :** decision_at, {', '.join(spec.required)}. Le contexte source_context identifie run, tentative, commit, artefact et environnement dans les contrats durcis ; les identités nécessaires doivent être cohérentes entre sources.

```text
{flow}
    → résultat spécialisé → proposition du profil Llama → contrôles → revue humaine
```

**Calcul réel :** {calc}

**Résultats possibles :** {decisions}. Une entrée invalide peut produire une erreur technique séparée.

**Champs de résultat :** {fields}.

**Rôle de Llama et revue :** {llm} Aucun fine-tuning Llama ; la proposition reste distincte du résultat spécialisé.

**Avantage attendu :** {card['benefits']}

**Limite :** {card['limits']} {row['missing']}

**Provenance du parcours historique chargé dans l’interface :** {source_kind}. Champs observés : {', '.join(source.get('real_fields',[])) or 'aucun déclaré'}. Champs simulés : {', '.join(source.get('simulated_fields',[])) or 'aucun déclaré'}. Portée : {source.get('scope','non documentée')}.

**Preuves de la nouvelle comparaison, toutes sur cas fictifs :** {row['functional_passed']}/{row['functional_executed']} cas outils ; V1 {row['v1_decision_correct']}/{row['v1_executed']} décisions attendues ; V2 {row['v2_decision_correct']}/{row['v2_executed']} ; {row['v2_responses_with_issues']} réponse(s) V2 avec décision erronée ou problème détecté. Maturité : partiellement évaluée en laboratoire. Suite : {next_step}. Les tests ne prouvent pas l’utilité en production.
'''
            if aid in FEATURES:
                report+='\n**Features du modèle supervisé distinct :** '+', '.join(FEATURES[aid])+'. Entraînement hors ligne uniquement, registre versionné, score non calibré.\n'
            elif aid in ('1.07','1.08'):
                report+='\n**Ajustement statistique :** représentation TF-IDF du corpus éligible ; aucune supervision de réparation ni entraînement Llama.\n'
            elif aid in ('1.03','4.01','4.05','4.03'):
                report+='\n**Estimation :** historique éligible utilisé par la méthode statistique ci-dessus ; aucune modification des poids Llama.\n'
            else:report+='\n**Entraînement :** aucun modèle supervisé propre à cette fonction ; règles, graphes, comparaison ou agrégation selon la méthode.\n'
    m=['| Vérification | Résultat documenté | Portée |','|---|---|---|',
       f"| Cas fonctionnels des outils | {functional['passed']}/{functional['executed']} | Fixtures, pas généralisation |",
       '| Tests logiciels ciblés | 27 réussis | Contrats de comparaison et contrôles |',
       f"| Appels appariés | {metrics['executed_calls']}/{metrics['planned_calls']} | 36 cas × 2 versions |"]
    for version in ('v1','v2'):
        r=metrics['versions'][version]
        m.append(f"| Décisions attendues {version.upper()} | {r['decision_correct']}/{r['attempted']} | Labels fixés de cas fictifs |")
        m.append(f"| Latence médiane {version.upper()} | {r['median_seconds']} s | Mesurée sur cette campagne, pas une garantie |")
    m+= [f"| Régressions / corrections V2 | {len(metrics['regressions'])} / {len(metrics['improvements'])} | Comparaison de décisions appariées |",
          '| Deux appels HTTP réels supplémentaires | Tâche terminée ; configuration en V1 et V2 | Même JSON 1.01 issu de la probe historique |',
          '| Parcours Docker et redémarrage Redis isolé | Passés ; nettoyage vérifié | Preuves distinctes |',
          '| Ancien code scellé | 38 fichiers préservés | Préservation, pas validation métier |']
    report+=ENDING.replace('<!-- METRICS -->','\n'.join(m))
    report=report.replace('Relevant real sources and human review; CI connector','Sources réelles pertinentes, revue humaine et connecteur CI manquants')
    translated={
      'Installed vulnerability scanner, fresh offline database and artifact-bound real report':'Scanner installé, base fraîche et rapport réel lié à l’artefact manquants',
      'Actual executable changed-line diff and coverage bound to the same revision':'Diff réel des lignes exécutables modifiées et couverture liée à la même révision manquants',
      'Relevant labeled real history, temporal external evaluation and calibration':'Historique réel étiqueté pertinent, évaluation temporelle externe et calibration manquants',
      'Comparable real history; forecast/signal validation and human thresholds':'Historique réel comparable, validation de prévision/signal et seuils humains manquants',
      'Real IaC format/parser and imported scanner evidence; local rules have limited scope':'Format/parseur IaC réel et preuves de scanner manquants ; règles locales limitées',
      'Authenticated policy/approval source; actuators remain outside lab scope':'Source de politique/approbation authentifiée manquante ; actuateurs hors périmètre',
      'Versioned real dependency graph, ownership and resource/calendar assumptions':'Graphe réel versionné, propriétaires et hypothèses de ressources/calendrier à fournir',
      'Actual disposable Redis db=42 POST; main app remains healthy':'POST réel avec Redis db=42 dans une probe jetable ; application principale disponible',
      'Fictional input attached to a real laboratory workflow, not an observed incident history':'Entrée fictive rattachée à un workflow de laboratoire réel ; aucun historique d’incidents opérationnel observé',
      'Observed exception with a supplied unconfirmed hypothesis':'Exception observée, hypothèse fournie non confirmée',
      'Component signatures are manually configured, not discovered autonomously':'Signatures de composants configurées manuellement, sans découverte autonome',
      'Real adapter override; lab candidate identifier, not a genuine commit bisect':'Adaptation de probe réelle ; identifiant de candidat de laboratoire, sans bisect d’un vrai commit',
      'JSON correction simulated; independent disposable Redis restart actually executed':'Correction JSON simulée ; redémarrage Redis jetable indépendant effectivement exécuté',
      'Actual workflow metadata audit, not authentication of model truth':'Audit des métadonnées du workflow réel ; aucune authentification de la vérité du modèle',
      'Trivy/database not installed; no real scan available. Model must abstain.':'Trivy/base absents ; aucun scan réel disponible, abstention requise',
      'Executed probe settings, not drift in the running main Compose services':'Paramètres de probe exécutée ; aucune dérive des services Compose principaux constatée',
      'Coverage from executed healthy handler with queue double; actual changed executable-line diff missing, commit identity illustrative':'Couverture du handler exécuté avec double de file ; diff réel des lignes exécutables modifiées absent, identité de commit illustrative',
      'One scoped container probe; no large-scale delivery statistics':'Une probe conteneurisée limitée ; aucune statistique de livraison à grande échelle'}
    for a,b in translated.items():report=report.replace(a,b)
    links=re.findall(r'\[[^\]]+\]\(([^)]+)\)',report)
    missing_links=[link for link in links if not link.startswith(('http://','https://','#')) and not (ROOT/'docs'/link).exists()]
    assert not missing_links,missing_links
    assert len(re.findall(r'^#### [1-4]\.\d{2} —',report,re.M))==31
    assert re.findall(r'^#### ([1-4]\.\d{2}) —',report,re.M)==sorted(SPECS)
    dest=ROOT/'docs/RAPPORT_PROJET_IDP_20261005.md';dest.write_text(report,encoding='utf-8')
    dest.with_suffix('.html').write_text(render_html(report),encoding='utf-8')
    # Optional export only when a document library is already installed.
    docx_created=False
    if importlib.util.find_spec('docx'):
        from docx import Document
        from docx.shared import Pt
        document=Document();document.styles['Normal'].font.name='Calibri';document.styles['Normal'].font.size=Pt(10)
        code=False
        for line in report.splitlines():
            if line.startswith('```'):code=not code;continue
            heading=re.match(r'^(#{1,4}) (.+)',line)
            if heading:document.add_heading(heading[2],level=min(len(heading[1]),3))
            elif line.strip():
                paragraph=document.add_paragraph(line)
                if code:
                    for run in paragraph.runs:run.font.name='Consolas';run.font.size=Pt(8)
        document.save(dest.with_suffix('.docx'));docx_created=True
    verification={'ideas':len(DETAILS),'selected':16,'backup':15,'docker_services':len(compose['services']),
       'documented_paired_calls':metrics['executed_calls'],'new_inference_calls':0,'credentials_read':False,
       'markdown':str(dest.relative_to(ROOT)),'html':str(dest.with_suffix('.html').relative_to(ROOT)),
       'docx_created':docx_created,'words':len(report.split()),'local_links_verified':len(links),'missing_links':missing_links}
    (ROOT/'docs/reports/project_report_validation.json').write_text(json.dumps(verification,indent=2,ensure_ascii=False),encoding='utf-8')
    return verification

if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False,indent=2))
