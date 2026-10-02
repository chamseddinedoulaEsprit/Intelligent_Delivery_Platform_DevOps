# Troisième évaluation — Intelligent Delivery Platform v2.1

Évaluation du 2 octobre 2026. Ce rapport remplace les verdicts techniques précédents pour l’état actuel du dépôt. Il couvre les 27 idées du document joint et les neuf critères demandés. Le code applicatif n’a pas été modifié pendant cet audit.

**Verdict :** la v2.1 constitue un socle de prototypes mieux cadré. Elle corrige les cinq défauts reproduits au second audit et renforce la traçabilité temporelle. Elle ne démontre toujours aucune performance sur données réelles, aucun bénéfice utilisateur et aucune aptitude à autoriser des actions de remédiation. Quelques violations de contrat restent reproductibles. La priorité est la fiabilité des sources et des labels, puis une évaluation hors ligne sur un périmètre limité ; ajouter des modèles n’est pas la prochaine étape justifiée.

**Distinction utilisée :** les faits sont explicitement marqués F. Les utilisateurs proposés, cibles détaillées, prototypes, validations, métriques et priorités sont des recommandations R, à contractualiser. H désigne une hypothèse non démontrée. « Entraînable » décrit un chemin logiciel ; cela ne signifie pas que des données pertinentes ou un modèle validé existent.

## 1. Faits actuels et limites des preuves

- **F :** 27 idées : 15 sélectionnées et 12 de secours.
- **F :** 5 entraîneurs spécifiques : 1.01, 1.02, 3.01, 3.02 et 2.06. Ils utilisent des unités, features et cibles distinctes.
- **F :** 15 prototypes locaux fondés sur des sources propres ; plusieurs restent des sous-fonctions de leur intitulé.
- **F :** 7 objectifs explicitement non implémentés : 1.03, 1.09, 2.01, 2.03, 2.07, 4.01 et 4.05.
- **F :** séparation demo/real, versions conservées, entraînement CLI explicite, pas d’entraînement automatique ni de route web d’entraînement.
- **F :** `dataset_as_of` obligatoire, fuseaux explicites, exclusions des labels non disponibles à cette date ; manifeste avec dates, empreintes et versions de bibliothèques ; refus d’inférence avant disponibilité du modèle.
- **F :** `data/SCHEMA.md` est maintenant explicitement réservé à la démonstration. La contradiction documentaire précédemment relevée est corrigée.
- **F :** les sources d’entrée sont annoncées comme fixtures ou `user_supplied_unverified`. Les empreintes garantissent une identification du contenu, pas sa vérité métier.
- **F :** les éléments examinés ne fournissent pas de dataset opérationnel labellisé ni de connecteur CI, scanner réel, télémétrie de production ou sandbox de remédiation.

**Vérification exécutée :** `python -m unittest test_regressions -v` : **11 tests passent**. Les entraînements de vérification utilisent des fixtures et des registres temporaires. Aucun pipeline réel n’a été appelé ; aucun modèle opérationnel n’a été produit ou remplacé. Les scores des fixtures ne sont pas des performances du projet.

| Défaut du second audit | État actuel constaté |
|---|---|
| `passed: "false"` accepté comme prêt | Corrigé : seul le type booléen est retenu ; les autres valeurs deviennent inconnues. |
| Résolution disponible après le diagnostic renvoyée | Corrigé pour le champ de résolution : `resolution_available_at` doit être éligible. |
| Modèle futur appliqué à une décision passée | Corrigé : refus avant `eligible_from` ; sélection/reconstruction automatique d’un modèle de replay encore absente. |
| Run extérieur à la période compté | Corrigé : sélection sur `finished_at` dans une période semi-ouverte, exclusions explicites. |
| Version de référence de configuration facultative | Corrigé : champ obligatoire. |

## 2. Constats nouveaux reproduits

Ces cas sont construits pour vérifier le logiciel. Ils ne décrivent pas des incidents réels de votre plateforme.

| Capacité et entrée de vérification | Résultat observé F | Risque / correction R |
|---|---|---|
| 1.02 : fixture de 40 runs avec cible `run_failed` égale à 2 ou 3 | Le modèle est entraîné avec classes `"2"`, `"3"` ; 28 lignes de train dans ce cas | Contrat binaire non validé. Imposer l’ensemble de valeurs et leur sens ; rejeter classes inconnues. Les effectifs ne prouvent aucune suffisance statistique. |
| 3.03 : `affected_versions: "11.0"` au lieu d’une liste, paquet version `"1.0"` | Match trouvé : Python teste l’appartenance comme sous-chaîne | Rejeter les types invalides et utiliser une représentation de versions/plages maîtrisée. Un faux match ne doit pas être présenté comme une correspondance exacte. |
| Même cas 3.03 : `database_as_of: "invalid_date"` | La date invalide est acceptée et restituée | Valider la date, l’éligibilité en replay et la fraîcheur réelle. Actuellement, le champ est déclaratif. |
| 2.02 : observation A à `10:00+02:00` (=08:00 UTC), B à `09:00Z` | Ordre retourné B puis A | Validation des instants correcte, tri sur chaînes incorrect. Trier sur timestamps normalisés UTC, conserver les originaux pour affichage. Une mauvaise chronologie peut fausser les hypothèses. |
| 3.04 : attendu `{}`, observé `{"settings": {}}`, référence renseignée | `diff: []` | L’aplatissement perd les objets vides. Définir l’équivalence métier puis préserver les différences structurelles pertinentes ; tester aussi les clés contenant un point. |
| 3.12 : six booléens vrais, `available_at` des preuves en 2098, expirations en 2099, décision déclarée en 2026 | `ready_for_human_review` | Disponibilité des preuves et instant de décision non contrôlés. Ajouter émission/disponibilité, identité du contexte et instant d’évaluation. Il ne s’agit pas d’une action exécutée automatiquement. |

La dernière sonde ajoute un champ de disponibilité absent du contrat actuel : elle démontre que cette limite n’est pas traitée, pas que le code viole déjà une règle explicitement implémentée. Il en va de même pour l’équivalence des objets vides : la pertinence métier de la différence doit être décidée. En revanche, types d’advisories, domaine binaire et ordre UTC sont des problèmes directs de conformité/présentation.

## 3. Objectifs et utilisateurs

Les quatre objectifs métier sont lisibles dans le texte. Le dépôt ne suffit pas à prouver l’utilisateur réel, le processus de décision, le coût d’erreur, la baseline et l’environnement visé.

| Objectif documentaire F | Utilisateur proposé R | Décision proposée R | Mesure métier R |
|---|---|---|---|
| BO1 : réduire le blocage | Développeur, QA, plateforme | Quelle piste vérifier et qui solliciter ? | Temps de blocage jusqu’à reprise, temps actif de diagnostic, erreurs d’orientation. |
| BO2 : automatiser de façon sûre et explicable | SRE et propriétaire du service | Quelles preuves et préconditions soutiennent une action précise ? | Dommages, restauration vérifiée, charge de revue, erreurs factuelles. |
| BO3 : éviter des échecs de déploiement | Reviewer, responsable de livraison, sécurité | Corriger, examiner ou autoriser le changement ? | Incidents imputés au déploiement, faux blocages, délai ajouté. |
| BO4 : améliorer la prévisibilité | Responsable de livraison, plateforme | Quelle échéance annoncer et quelle dépendance traiter ? | Erreur d’ETA, fiabilité des intervalles, dépassements anticipés, charge d’alertes. |

**H :** ces utilisateurs consommeront les sorties, pourront agir et toléreront leurs faux signaux. **R :** préciser équipe, environnement, type de pipeline, instant, action attendue et critère de réussite avant collecte/entraînement. Temps CI, MTTR et blocage humain ne sont pas des mesures interchangeables.

## 4. Les 27 idées : méthode, instant, données, cible et prototype

Les entrées décrites sont nécessaires ; leur disponibilité dans vos systèmes n’est pas présumée. Les objectifs supervisés ont besoin d’un résultat futur comme label, mais ce résultat n’est jamais autorisé comme feature au moment de la décision. Les règles, graphes et recherches n’exigent pas de cible d’entraînement ; leur résultat doit tout de même être validé sur références et cas humains.

### BO1

| ID et verdict R | Méthode juste et état F | Instant / entrées R | Cible ou résultat vérifiable R ; données manquantes | Prototype, outils, sortie et humain R |
|---|---|---|---|---|
| **1.01 — Conserver** | Classification après échec ; TF-IDF/logistique disponibles | Développeur à l’échec du job ; logs arrêtés au diagnostic, étape et environnement connus | Catégorie annotée avec inconnu ; distinguer symptôme test et cause code. Manquent taxonomie, logs et accord d’annotation | Signatures comme baseline puis modèle ; catégorie, passages et abstention ; ingénieur arbitre. Aucun diagnostic ajouté plus tard dans `log_text`. |
| **1.02 — Conditionner aux données** | Supervisé pré-run ; contrat dédié, labels binaires non contrôlés | Avant lancement ; diff, workflow, versions, charge runner et agrégats strictement passés | Statut terminal du run ; définir annulation/skip/timeout et tentative. Manquent population complète et snapshots | Taux historiques puis logistique consultative ; score d’échec et support ; développeur décide de l’investigation. Pas de suppression automatique de tests. |
| **1.03 — Reformuler** | Durée de résolution individuelle/survie ; non implémenté | SRE à détection puis checkpoints ; contexte, gravité connue, âge et charge | Restauration vérifiée, cas ouverts censurés ; MTTR = moyenne agrégée. Manquent événements, cas ouverts et groupes liés | Courbes de survie par type ; probabilités par horizon/quantiles estimables ; SRE valide définition et horloges. |
| **1.04 — Conserver comme suspicion** | Statistique de répétitions ; pass/fail par test/commit/environnement | Après tentatives comparables ; artefact, seed, ordre, image, runner et dépendances | Instabilité confirmée/reproduite ; variations observées seulement comme signal. Manquent détails et protocole de répétition | Agréger rapports de tests, relances plafonnées ; suspects et historique ; propriétaire confirme et décide d’une quarantaine. |
| **1.07 — Priorité si corpus** | Recherche lexicale datée TF-IDF, pas prédiction | Diagnostic ; requête et versions de documents accessibles à cet instant | Pertinence jugée top-k. Manquent corpus versionné, ACL et jugements | Index textuel, résultats datés et sourcés ; ingénieur vérifie compatibilité. Exclusion des copies de l’incident courant, pas seulement même ID. |
| **1.09 — Réduire l’ambition** | Commits candidats/reproduction ; non implémenté | Après régression ; intervalle sain→échec, Git et environnement comparable | Commit causal confirmé ou aucun ; manque reproduction contrôlée | Filtrer candidats et proposer bisect isolé ; liste et preuves ; développeur autorise essais et confirme. Corrélation temporelle insuffisante. |
| **1.08 — Conseil documentaire** | Recherche de résolutions datées ; préconditions non vérifiées | Diagnostic ; cas/runbooks disponibles et versions actuelles | Procédure applicable et résultat si tentée ; manquent procédures, contraintes et observations finales | Recherche + gabarit avec sources, préconditions et vérifications ; ingénieur approuve ; aucune application automatique. |

### BO2

| ID et verdict R | Méthode juste et état F | Instant / entrées R | Cible ou résultat vérifiable R ; données manquantes | Prototype, outils, sortie et humain R |
|---|---|---|---|---|
| **2.01 — Différer le modèle** | Risque d’une action précise, pas confiance générale ; non implémenté | Avant action ; type, paramètres, cible, portée et état courant | Restauration et dommages séparés, horizons définis. Manquent actions tentées/comparables, résultats et politique de sélection | Préconditions déterministes et dossier ; probabilités plus tard ; propriétaire approuve action et risque. Résultats des actions non tentées non observables. |
| **2.02 — Renommer le prototype** | Dossier de preuves, aucune cause confirmée ; ordre des fuseaux à corriger | Pendant diagnostic ; logs/métriques/traces disponibles et changements | Assertions étayées et cause confirmée séparément ; manque sources réellement consultables et postmortems | Chronologie UTC, observations, hypothèses concurrentes, prochaine vérification ; outils de consultation et gabarit ; SRE valide. |
| **2.03 — Construire le classement** | Localisation par télémétrie/graphe ; non implémenté | Après alerte ; fenêtres arrêtées au diagnostic et topologie versionnée | Composant initiateur confirmé, multiple/inconnu possible. Manquent télémétrie synchronisée et labels | Classer quelques composants avec preuves/contradictions ; métriques, traces, logs et graphe ; SRE confirme. Ne pas confondre initiateur et victime aval. |
| **2.07 — Outils de simulation** | Plan/essai isolé ; non implémenté, aucun besoin ML établi | Avant action précise ; plan, artefact et environnement représentatif | Changements prévus/effets testés et écarts réel-essai ; manque environnement et mesure de fidélité | Une famille d’action, plan puis essai isolé ; effets couverts/non couverts ; opérateur valide limites et action réelle séparément. |
| **2.06 — Commencer par 3.12** | Baseline rollback entraînable ; données d’actions non fournies | Avant rollback vers version précise ; migrations, état et essais antérieurs | Service restauré selon critères/fenêtre, dommages séparés. Manquent identités, versions, échecs et cas comparables | Checklist puis score consultatif conditionnel ; outils artefacts/migrations ; SRE approuve indépendamment du score. |
| **2.11 — Journal avant apprentissage** | Résumé descriptif de feedback ; aucune politique apprise | Proposition affichée, décision, puis résultat différé | Utilité/applicabilité et résultat distincts de l’acceptation ; manque exposition, ignorés, motifs et résultats | Journal des événements liés/versionnés ; sortie d’audit ; reviewer motive, propriétaire confirme résultat. Apprentissage de classement ultérieur seulement. |

### BO3

| ID et verdict R | Méthode juste et état F | Instant / entrées R | Cible ou résultat vérifiable R ; données manquantes | Prototype, outils, sortie et humain R |
|---|---|---|---|---|
| **3.01 — Score consultatif** | Supervisé après tests, distinct de 1.02 ; entraîneur présent | Avant déploiement ; diff, tests/couverture déjà connus, config et historique passé | Incident imputé au déploiement dans H ; échec technique/rollback séparés. Manquent H et adjudication | Checklist puis logistique ; score/provenance/abstention ; responsable de livraison tranche. Pas de gate ML bloquant initial. |
| **3.02 — Attribution préalable** | Risque de défaut par module ; entraîneur présent | Avant déploiement du module modifié ; churn, complexité, couverture et historique passé | Défaut attribué dans un horizon complet ; manque module/version/exposition et labels confirmés | Carte changements→modules→tests et priorisation de revue ; modèle si gain mesuré ; reviewer confirme attribution. |
| **3.03 — Scanner déterministe** | Matcher exact local incomplet ; types et dates insuffisamment validés | Après résolution dépendances, avant publication ; SBOM/lockfile et advisories disponibles | Correspondance paquet-version-plage puis politique ; manque scanner, transitives, fraîcheur, sévérité et exceptions | Scanner adapté aux formats, preuves par advisory, décision explicite ; sécurité arbitre exceptions. Absence de match connu ne certifie pas sécurité. |
| **3.04 — Comparaison d’états** | Diff avec référence obligatoire ; objets vides perdus | Après snapshot ; référence versionnée, état daté et approvals | Écart structurel puis dérive non autorisée selon schéma ; manque normalisation et preuves d’autorisation | Diff préservant structure pertinente, preuve de référence/autorisation ; propriétaire arbitre danger et exclusions. |
| **3.05 — Intégrer le scanner** | Restitue findings importés ; ne scanne pas IaC | Avant application ; fichiers/plan, variables/règles et findings du même commit | Violations de politiques vérifiables ; manque vrai scan, version/date/digest et exceptions | Scanner IaC adapté puis ingestion ; ressource/règle/preuve ; plateforme/sécurité approuve exceptions. Un drapeau `scan_complete` ne prouve pas le bon artefact. |
| **3.12 — Checklist attestée** | Booléens stricts et expirations ; disponibilité/contextes non vérifiés | Avant déploiement puis avant rollback ; six préconditions avec preuves accessibles | Prêt pour revue/non prêt/inconnu ; pas probabilité. Manquent émission, disponibilité, vérification et identité d’artefact | Contrôle des preuves à un instant explicite, signature/contexte si applicables ; propriétaire et responsable données valident. |
| **3.06 — Couverture des changements** | Diff lignes-couverture ; identité run/artefact et exécutabilité déclaratives | Après tests, avant merge/déploiement ; diff et report même version | Lacune observable revue, pas défaut prédit ; manque mapping instrumentation, branches/exclusions | Jointure versionnée, lignes exécutables, lacunes et tests concernés ; outils coverage + Git ; QA/reviewer valide pertinence. |

### BO4

| ID et verdict R | Méthode juste et état F | Instant / entrées R | Cible ou résultat vérifiable R ; données manquantes | Prototype, outils, sortie et humain R |
|---|---|---|---|---|
| **4.01 — Prévision probabiliste** | Durée restante/ETA ; non implémenté | Début puis checkpoints ; tâches finies, temps écoulé, queues, ressources et graphe | Fin définie, cas ouverts/annulations traités ; manque événements tâches/livraisons et calendrier | Quantiles historiques, DAG et simulation des durées/queues ; intervalle et hypothèses ; responsable valide périmètre. |
| **4.02 — Prototype à renommer** | Même atteignabilité que 4.10 ; pas propagation temporelle | Retard/échec amont observé ; arcs typés, statuts, caches et artefacts | Blocage ou retard supplémentaire en minutes ; manque sémantique/effets observés | Scénario déterministe de retard puis estimation si justifiée ; avals et hypothèses ; owner valide dépendances actives. |
| **4.03 — Signal anormal** | Médiane/MAD, pas prédiction d’incident | Chaque fenêtre ; baseline strictement passée comparable et observation datée | Signal actionnable ; précocité exige incident futur apparié. Manquent séries, saisonnalité et incidents | Baselines type/heure/jour, plancher métier, persistance/déduplication ; alerte contextualisée ; SRE juge actionnabilité. |
| **4.04 — Analytique descriptive** | Agrégats sur runs terminés et période filtrée | Revue d’une période clôturée ; population/statuts/durées identifiés | Tendances comparables, pas panne individuelle ; manque données réelles et décision utilisateur | Tableau par type, distribution et exclusions, population explicite ; pandas/SQL ; plateforme valide composition. Prévoir vue distincte des runs encore ouverts. |
| **4.05 — Dériver de 4.01** | Risque SLA ; non implémenté | Avant échéance ; règle SLA, pauses/checkpoint et distribution de fin | Dépassement selon contrat, non encore connu avant échéance ; manque SLA et horloges | Calculer P(fin>deadline), sinon baseline ; probabilité/marge ; responsable décide escalade. Après deadline, constater. |
| **4.09 — Algorithme pertinent** | Plus long chemin global DAG, cycles rejetés ; ni ressources ni marges complètes | Planification/suivi ; précédences versionnées et durées prévues/restantes | Chemin critique sous hypothèses, pas ETA garantie ; manque graphe métier validé | Garder code, ajouter dates au plus tôt/tard et marges si besoin ; responsable valide dépendances/calendrier. |
| **4.10 — Impact potentiel** | Parcours aval, source exclue ; aucun impact confirmé/ownership | Diagnostic ; source, topologie à jour, liens actifs et télémétrie | Potentiellement affecté versus confirmé ; manque owners et observations | Chemins et owners, confirmation/infirmation ; graphe + outils de consultation ; équipes concernées valident. |

## 5. Métriques techniques et métier par idée

Toutes les métriques suivantes sont proposées ; aucune valeur n’a été mesurée sur vos pipelines. Fixer les seuils avec les utilisateurs et rapporter supports/intervalles d’incertitude. Les références évaluées ne sont pas nécessairement des labels d’entraînement.

| ID | Validation technique R | Validation métier R |
|---|---|---|
| 1.01 | Accord d’annotation, précision/rappel par classe, macro-F1 et qualité selon abstention | Temps de triage, mauvaise orientation |
| 1.02 | PR-AUC, rappel à budget d’alertes, Brier et diagramme de fiabilité | Investigations utiles, temps perdu en avertissements |
| 1.03 | Brier temporel adapté à censure, concordance et calibration par horizon | Fiabilité des durées annoncées |
| 1.04 | Précision/rappel des suspects confirmés, coût de répétition | Faux échecs évités et durée CI ajoutée |
| 1.07 | Recall@k, nDCG@k, obsolescence/permissions des résultats | Temps d’accès à une piste utile |
| 1.09 | Recall@k, rang confirmé et nombre de reproductions | Délai de localisation de régression |
| 1.08 | Applicabilité revue, preuves et recommandations dangereuses | Temps de recherche et restaurations adjudicées |
| 2.01 | Calibration succès/dommage séparée et détection des effets nuisibles | Restaurations et actions aggravantes |
| 2.02 | Exactitude chronologique, affirmations étayées/incorrectes, incertitude | Temps de constitution du dossier |
| 2.03 | Recall@k/rang de composants initiateurs confirmés | Temps de localisation, équipes sollicitées à tort |
| 2.07 | Couverture des effets, écart simulation/réalité | Problèmes découverts, coût d’essai |
| 2.06 | Fiabilité, précision des pronostics favorables et dommages | Temps de restauration, tentatives aggravantes |
| 2.11 | Complétude du feedback/exposition, accord sur utilité | Charge de validation, pertinence future |
| 3.01 | PR-AUC/calibration, rappel à effort de revue fixé | Incidents adjudicés, faux blocages, délai ajouté |
| 3.02 | Rappel à effort de revue fixé, précision par taille, calibration | Défauts trouvés et effort de revue |
| 3.03 | Types/ranges, précision/rappel de références, couverture/fraîcheur du scan | Exposition connue, faux blocages |
| 3.04 | Diff structurel sur références, précision/rappel de dérive, bruit | Durée de dérive non autorisée, charge de revue |
| 3.05 | Couverture/exactitude des règles sur configurations fautives/saines | Problèmes corrigés, délai de revue |
| 3.12 | Faux « prêts », inconnus/expirés et couverture des preuves | Impossibilités découvertes avant urgence |
| 3.06 | Exactitude des lacunes pertinentes et jointure d’artefacts | Effort de revue utile, coût CI |
| 4.01 | MAE, perte quantile, couverture/largeur des intervalles par checkpoint | Fiabilité des engagements |
| 4.02 | Précision/rappel des blocages, erreur du retard | Anticipations utiles avant blocage |
| 4.03 | Précision par épisode, rappel d’incidents, avance et alertes/jour | Charge d’astreinte, incidents détectés utilement |
| 4.04 | Exactitude/complétude des agrégats, fraîcheur et composition | Problèmes systémiques investigués, décisions suivies |
| 4.05 | Calibration/Brier, rappel à budget d’alertes et avance | Dépassements anticipés, escalades inutiles |
| 4.09 | Exactitude sur DAG, cycles/branches/nœuds manquants | Dépendances retardantes identifiées |
| 4.10 | Exactitude du parcours, fraîcheur/ownership, impacts revus | Temps de cartographie, sollicitations inutiles |

## 6. Fuites, biais, causalité et chevauchements

**F/R — Temps :** la v2.1 protège plusieurs comparaisons de dates, mais un timestamp déclaré ne certifie pas le contenu. Le seul `features_available_at` doit être le maximum de disponibilités auditées, ou être remplacé par des dates par feature. Les historiques `prior_*` doivent être recalculés depuis les événements réellement connus avant décision. Les baselines d’anomalies, tests, graphes, reports et snapshots n’ont pas tous de contrôle temporel d’entrée.

La résolution est maintenant masquée lorsqu’elle est future ; le texte du document lui-même peut encore être une version enrichie ultérieurement si `available_at` ne date que la création initiale. Exiger versions/dates de contenu, pas seulement dossiers datés. Même principe pour logs enrichis de diagnostics.

**F/R — Sélection :** exclure des labels non matures est correct pour ne pas utiliser le futur, mais peut sélectionner les incidents rapides et les défauts vite détectés. Le cutoff est actuellement appliqué avant le choix des frontières : un retard de labellisation peut changer la population et les dates du split. Préférer frontières décidées à l’avance, journal d’exclusions, horizons entièrement observés et survie pour durées censurées. Les annulations et runs ouverts doivent être affichés explicitement ; la statistique des runs terminés n’est pas la vue complète de la file d’attente.

**R — Causalité :** churn/complexité ne causent pas automatiquement des bugs ; proximité d’un commit ne prouve pas régression ; service anormal ne prouve pas origine ; procédure acceptée/restauration ultérieure ne prouve pas efficacité. Séparer faits, hypothèses et confirmation par reproduction/adjudication. Documenter actions simultanées et dépendances externes. Le traitement des seules actions tentées souffre de sélection, pas de résultats contrefactuels observables.

| Chevauchement | Décision R |
|---|---|
| 1.02 / 3.01 | Garder si instant et résultat différents : run pré-lancement versus incident post-déploiement. |
| 1.07 / 1.08 | Un moteur documentaire, deux usages ; la seconde ne vérifie pas encore un correctif. |
| 4.02 / 4.10 | Même calcul actuel ; ajouter sémantique de blocage/délai pour rendre 4.02 distincte. |
| 2.01 / 2.06 | Rollback comme famille d’action avec contraintes propres, registre commun. |
| 4.09 / 4.01 / 4.05 | Graphe/durées → distribution de fin → probabilité de dépassement, sans scores indépendants incohérents. |
| 1.01 / 2.02 / 2.03 / 1.09 | Chaîne de diagnostic avec preuves communes, sorties distinctes : symptôme, hypothèses, composants et commits. |
| 3.02 / 3.06 | Défaut futur versus lacune observable ; la lacune n’est pas un label automatique de défaut. |

**H non démontrées :** représentativité, volumes par classe, labels reproductibles, topologie maintenue, comparabilité des tests, saisonnalité des baselines, fidélité de simulation, adoption et tolérance aux alertes. Les corriger par collecte et revue, pas par ajout d’un agent.

## 7. Découpage entraînement/validation/test recommandé

**F :** le code trie par date, construit des frontières à environ 70 %/85 % des dates distinctes, contrôle maturité train/validation et cutoff global, puis purge groupes communs aux blocs ultérieurs. TF-IDF/scaler sont ajustés sur train uniquement. Les proportions ne correspondent pas forcément au nombre de lignes ni à des durées de calendrier. Une seule séparation est évaluée, sans calibration ni validation glissante.

**R :**

1. Fixer unité, horizon, domaines de labels et règles de statut ; ajouter références vérifiables d’action/module/artefact/version. Rejeter cibles binaires hors 0/1 et données numériques hors domaine métier.
2. Fixer des frontières calendaires avant inspection des résultats ; choisir leurs durées selon volume, horizons et changements d’environnement, sans inventer un ratio statistiquement suffisant.
3. À chaque origine d’entraînement, utiliser seulement features/labels disponibles ; appliquer maturité selon horizon. Pour survie, censurer au cutoff connu. Journaliser toutes les exclusions et leurs motifs/classes.
4. Regrouper relances, checkpoints et incidents liés ; purger les chevauchements aux frontières sans déplacer de futur dans le train. Définir `group_id` au niveau de dépendance statistique pertinent, pas aveuglément au niveau de tout un projet.
5. Ajuster transformations et modèle sur train ; seuils/abstention/calibration sur validation réservée ou prédictions temporelles hors échantillon. Les poids de classe peuvent modifier les scores : évaluer à prévalence réelle.
6. Réaliser plusieurs validations à origine glissante puis un test final figé, consulté après décision des hyperparamètres et seuils. L’éligibilité actuelle empêche l’usage de modèles futurs, mais aucun moteur de replay à origine glissante n’est livré. Il faut distinguer validation rétrospective reconstruite et modèle effectivement disponible historiquement.
7. Rejouer index/document/advisory/graphe/règle dans leur version éligible à chaque requête. Tester séparément de nouveaux projets/modules si cette généralisation est visée.
8. Rapporter supports et intervalles d’incertitude au niveau incident/groupe plutôt que prétendre que toutes les relances sont indépendantes. Comparer aux signatures, taux historiques, recherche lexicale, quantiles et règles exactes.

L’ordre temporel est cohérent avec la [documentation TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) ; l’outil ne gère pas seul vos groupes/horizons et convient à des comparaisons régulières sous ses hypothèses. Brier/log-loss combinent fiabilité et discrimination : compléter par diagrammes de calibration, selon la [documentation scikit-learn](https://scikit-learn.org/stable/modules/calibration.html). Aucun score synthétique ne sert de seuil métier.

## 8. Prototype minimal, outils et validations

**R :** une équipe, un type de pipeline, un périmètre explicitement choisi. Collecte CI en lecture seule, replay audité puis conseil visible. Le fournisseur CI n’est pas établi dans les fichiers examinés.

**Entrées :** événements bruts avec dates, IDs de run/tentative/commit/artefact, logs nettoyés, reports tests/coverage ; documents/incidents versionnés et graphe/owners si disponibles. Pour contrôle sécurité/IaC, vrais scanners en amont. Garder une référence consultable de chaque preuve.

**Chaîne initiale :** signatures/triage 1.01 → recherche 1.07 → dossier 2.02 ; couverture 3.06 et graphes 4.09/4.10 lorsque leurs sources existent. Commencer sans génération libre ni remédiation. 3.03/3.05 nécessitent une intégration scanner avant de devenir des contrôles réels. Les scores d’actions restent différés.

**Outils proposés :** connecteur/export CI réel, Git, parseurs de reports, Python/pandas, stockage événementiel local adapté, index TF-IDF et code de graphe existant. Ajouter scanner compatible SBOM/lockfiles et IaC selon les formats réels. Aucun compte, outil ou dataset n’est supposé disponible.

**Sorties :** instant, observation, preuves/datations, proposition, inconnu/abstention, version/provenance, type et support du score, limites, décision humaine et résultat différé. `mode=real` désigne actuellement un chemin de traitement ; il ne certifie pas les données ni un niveau de maturité.

**Humains :** QA/développeur pour tests/classes/commits ; SRE pour diagnostic/restauration ; sécurité pour exceptions ; owner pour graphes/preuves ; responsable de livraison pour échéances/gates. Deux annotateurs sur un échantillon ambigu pour mesurer accord et définir arbitrage. Enregistrer propositions ignorées/rejetées et motifs, pas seulement acceptations.

**Agent :** optionnel si le diagnostic nécessite le choix adaptatif de plusieurs outils. Une chaîne fixe suffit d’abord. Si un agent est introduit, limiter aux consultations, journaliser les appels et traiter les instructions contenues dans logs/documents comme données non fiables. Le système n’a pas besoin d’un agent pour calculer un DAG, comparer deux états ou appliquer une règle de vulnérabilité.

## 9. Conditions avant un vrai pipeline

| Condition R | Manque ou risque concret | Validation requise |
|---|---|---|
| Contrats métier | Utilisateur, horizon, décision, coût d’erreur et baseline | Accord propriétaires ; aucun seuil inventé |
| Schémas stricts | Domaines de labels, types des versions, UTC du dossier, diff structurel | Corriger comportements reproduits, puis vérifier cas significatifs |
| Sources fiables | Agrégats et indicateurs déclarés, mauvais artefact possible | Audit depuis événements bruts et sources versionnées |
| Temps des preuves | Émission/disponibilité et replay de checklist absents | `observed_at/available_at/valid_until` cohérents à l’instant évalué |
| Confidentialité | Secrets, logs/plans et droits documentaires | Nettoyage, contrôle d’accès, rétention adaptés au périmètre |
| Historique représentatif | Succès/échecs, ouverts, inconnus, actions et refus sous-documentés | Population complète, journal des exclusions et sélection |
| Protocole d’évaluation | Un split, pas de baseline réelle, pas calibration/abstention validées | Replay/validation glissante, test figé et critères utilisateur |
| Exploitation | Fraîcheur, latence, santé collecte, dérive et arrêt | Pilote surveillé, responsable et repli |
| Actions | Aucun essai/sûreté causale/permissions opérationnelles validés | Pas d’automatisation de remédiation sur la base de ce kit |

**Priorités :** valider types/labels/temps et sources ; collecter un petit historique réel complet ; mesurer triage/recherche/coverage/graphes en observation ; seulement ensuite développer les prévisions dont les cibles existent. Pour prouver un gain de blocage ou MTTR, établir baseline puis comparaison de périodes/équipes comparables ou déploiement contrôlé lorsque possible, en tenant compte de charge, gravité et changements de processus. Une amélioration apparente après introduction ne suffit pas à établir la causalité.

**Conclusion :** corrections techniques confirmées et 11 tests logiciels réussis. Le projet progresse vers une plateforme de capacités spécialisées ; il n’est pas encore validé comme système prédictif ou agent autonome sur pipeline réel. Les 27 idées sont évaluables, mais leur implémentation et leur maturité restent différentes. Aucun résultat métier ni performance opérationnelle n’a été inventé.

**Sources primaires :** texte joint ; `README.md`, `CHANGELOG.md`, `CONTRACTS.md`, `model_lab.py`, `capabilities.py`, `train.py`, `examples.py`, `test_regressions.py`, `data/SCHEMA.md` et templates. Vérifications locales décrites dans ce rapport. Pour l’intégration de dépendances recommandée, [OSV API Quickstart](https://google.github.io/osv.dev/quickstart/) documente une requête paquet/écosystème/version ; cette API n’est pas appelée par le matcher local actuel.
