# Validation technique de bout en bout — 31/10/2026

**Résultat (tour complet du 01/11/2026) : 284 contrôles de routes sur 284, 513 tests unitaires réussis (1 ignoré) et 108 contrôles dans Chrome, tous réussis.**

Portail de démonstration isolé (`artifacts/adsp-prototype-validation-final/demo/devops_portal`, port 8010).
Le portail réel (port 8006) et le backend d'autorisation (port 8005) n'ont pas été modifiés.

## Méthode

Le robot `run_validation.py` teste l'application uniquement par ses routes HTTP et WebSocket, comme le ferait un utilisateur :

- il crée deux sessions (propriétaire et autre utilisateur) et récupère les jetons CSRF depuis les formulaires ;
- il connecte le backend avec le jeton opérateur, lu par le programme et jamais affiché ;
- il importe des preuves synthétiques avec leur enveloppe de provenance complète (incidents, composants, tests, IaC, dépendances, états de pipeline, configuration, propositions d'action et politique) ;
- il lance les analyses, attend les résultats et vérifie leur **contenu**, pas seulement le code HTTP.

Relancer : `python -B run_validation.py` (portail, workers, backend 8005 et Ollama démarrés). Les sorties sont `report.json` et `progress.log`.

## Résultats par domaine

| Domaine | Réussis | Ce qui est vérifié |
|---|---|---|
| Accès | 1/1 | La connexion au backend est liée à la session. |
| Simulation | 6/6 | Pipeline en échec puis corrigé, avec événements et preuves créés. |
| Analyses | 27/27 | Les 16 capacités sur les deux runs : statut attendu et contenu. |
| Preuves | 22/22 | Imports, empreinte SHA-256, provenance et contrôles temporels. |
| Fiabilité | 72/72 | Valeurs attendues : test `app.py:add` (2.02), INC-101 (1.07), chemin critique (4.09), politique (2.01, 2.08, 4.02) et autres. |
| Sécurité | 10/10 | Accès anonyme refusé, accès par un autre utilisateur refusé, POST sans CSRF refusé. |
| Temps réel | 4/4 | WebSocket pipeline et investigation, origine vérifiée, lecture seule. |
| Pages | 11/11 | Tableau de bord, pipeline, Agent, laboratoire et console. |
| Agent | 31/31 | Question d'échec, hors périmètre (refus), injection de prompt (contenue), question sur le chemin critique, garde-fous. |
| Laboratoire | 96/96 | 16 idées × 4 scénarios, plus l'explication. |
| Console | 4/4 | Parcours `/plan`. |

## Défauts trouvés au 1er passage (266/270) et corrigés

| Défaut | Correction |
|---|---|
| 2.03 et 3.05 refusées par le backend : champ `available_at` en trop. | `BACKEND_ROW_FIELDS` ne transmet que les champs du contrat backend (`dispatch.py`). |
| 1.07 et 2.03 : la date de décision venait du rapport importé. | La date de décision est l'heure de l'événement. |
| 4.09 : chemin critique non lu dans le format « profil ». | `critical_path()` dans `console/presentation.py`. |
| 2.01, 2.08, 3.03, 4.02 affichées « Informations insuffisantes » alors qu'un résultat existait. | `policy_facts()` affiche le niveau de risque, les actions admises ou refusées et les déploiements bloqués, avec le libellé « Résultat partiel ». |
| Résumé de l'Agent utilisant un identifiant comme valeur (« similarité de 1,07 »). | Le garde-fou `check_text(..., identifiers=…)` refuse ce cas. Tests de régression dans `delivery/test_validation_fixes.py`. |

## Statuts des analyses et leur sens

- **Run en échec :**
  - 1.01, 1.02, 1.04, 1.07, 2.02, 2.03, 3.04, 3.05, 4.03, 4.04 : **réussies** ;
  - 2.01, 2.08, 3.03, 4.02 : **résultat partiel**. Le moteur produit les faits, mais il manque la validation statistique ; c'est son comportement prévu ;
  - 4.09 : en attente, car un run en échec n'a pas de chemin complet ;
  - 3.06 : en attente, car le connecteur est désactivé volontairement.
- **Run corrigé :** 4.09 **réussie**, chemin `checks → build → tests → prepare → delivery → observe`.

## Front réactif (ajout du 31/10/2026)

Les pages se mettent à jour seules, comme une application React, sans framework ni nouvelle dépendance :

- **Canal `ws/live/` par utilisateur.** Il envoie seulement une empreinte de ses données. Quand elle change, la page est relue en GET puis fusionnée.
- **Fusion du DOM.** Seuls les éléments modifiés changent. Les sections ouvertes, le texte en cours de saisie, le focus et le défilement sont conservés. Les valeurs modifiées s'allument brièvement.
- **Navigation et formulaires.** Ils passent par fetch, sans rechargement complet de la page. Les boutons Précédent et Suivant fonctionnent, et une barre de chargement s'affiche.
- **Sécurité inchangée.** Le canal est en lecture seule : un POST vient toujours d'un formulaire envoyé, et la seule soumission automatique reste l'orchestration, quand la case est cochée.

Vérification dans un vrai Chrome sans interface (`browser/live_browser_test.py` : 16/16 ; `browser/live_pipeline_test.py` : 21/21), plus 504 tests unitaires. Le robot de routes repasse à 284/284 (16,8 min).

## Noms des analyses au lieu des numéros (ajout du 31/10/2026)

Les analyses s'affichent par leur nom (« Chemin critique », et non « 4.09 ») dans toutes les pages, les notifications et les textes de l'Agent. Les identifiants restent dans les données, les URL, le JSON technique et les preuves, dont l'empreinte reste vérifiable.

Contrôle dans Chrome : `browser/names_test.py`, 39 pages sur 39 sans numéro visible.

Un passage intermédiaire du robot a donné 281/284 et a révélé deux points :
- **Explication de « Analyse des comportements CI/CD » refusée.** Le LLM du backend a cité une preuve inventée, et le garde-fou a refusé son texte. Le portail rejetait alors tout le résultat, y compris le calcul du moteur. Désormais, le calcul est conservé et affiché sans le texte du modèle, avec une note (`explanation_refused`, tests dans `delivery/test_validation_fixes.py`).
- **Deux scénarios du laboratoire arrêtés après 10 s de délai.** La machine était chargée. Ce plafond appartient au runner protégé : il n'a pas été modifié.

Passage final : **284/284**, et 509 tests unitaires réussis.

## Exemples de pannes réelles et corrections associées (ajout du 31/10/2026)

Le dépôt public `idp-demo-calculator` contient maintenant une paire de commits par type de panne : un commit qui casse la CI GitHub Actions, puis celui qui la répare. Les runs ont été importés dans le portail en lecture seule.

| Scénario | Job en échec | Erreur dans le log |
|---|---|---|
| broken / fixed | test | `AssertionError` (add soustrait) |
| deps-broken / deps-fixed | test (installation) | `No matching distribution found for requests==99.0.0` |
| syntax-broken / syntax-fixed | lint | `SyntaxError: expected ':'` |
| module-missing / module-fixed | test | `ModuleNotFoundError: No module named 'numpy'` |
| exception-broken / exception-fixed | test | `ZeroDivisionError` dans `divide` |
| package-broken / package-fixed | package | `tar: LICENSE: Cannot stat` |

Défauts trouvés en préparant la démonstration, puis corrigés :

- **L'Agent s'arrêtait après son premier tour.** Le formulaire gardait sa marque « envoi en cours » pendant la fusion de la page, donc la continuation automatique suivante était ignorée et le budget de 180 s expirait. La marque est maintenant retirée dès la réponse du serveur (`ui.js`). Vérifié dans Chrome : 3 continuations automatiques, réponse finale en 165 s. Un test de régression est dans `delivery/test_ui.py`.
- **L'Agent n'était pas relancé quand les résultats arrivaient après « Autoriser ».** L'empreinte du canal temps réel de l'Agent ignorait l'arrivée des résultats, donc aucun message n'était envoyé, et la vérification de secours était coupée tant que le canal restait connecté. L'empreinte inclut maintenant ce signal, et le suivi reste actif pendant l'exécution (`delivery/ui.py`, test dans `delivery/test_realtime.py`). Vérifié dans Chrome : un clic sur « Autoriser », 2 relances automatiques, réponse finale en 116 s.
- **Libellé trompeur sur la page de l'Agent.** Elle affichait « Autorisation requise » pendant l'exécution ; elle affiche désormais « En cours ».
- **Import GitHub refusé pour un job ignoré.** GitHub peut lui donner une heure de début postérieure à sa fin. Un job ignoré est maintenant importé sans heure de début, et un job exécuté avec des heures incohérentes reste refusé (2 tests dans `ci_integration/tests.py`).
- **Import GitHub en échec (`ci_unavailable`).** La nouvelle chaîne de certificats de GitHub manquait dans le magasin Windows. `launch.py` utilise maintenant la liste d'autorités Mozilla (certifi, déjà installé), avec une vérification TLS complète.

## Tour de vérification complet (01/11/2026)

| Vérification | Résultat |
|---|---|
| Robot des routes HTTP et WebSocket (`run_validation.py`) | 284/284 en 10,9 min |
| Tests unitaires | 513 réussis sur 514 (1 ignoré) |
| Chrome : connexion (`login_test.py`) | 6/6 |
| Chrome : mise à jour en direct (`live_browser_test.py`) | 16/16 |
| Chrome : page pipeline (`live_pipeline_test.py`) | 21/21 |
| Chrome : noms au lieu des numéros (`names_test.py`) | 39/39 |
| Chrome : Agent, un seul clic « Autoriser » (`agent_live_test.py`, nouveau) | 13/13, deux passages |
| Journal des erreurs serveur (`runtime/portal-errors.log`) | aucune erreur pendant le robot ni les tests Chrome |

Défauts trouvés pendant ce tour, puis corrigés :

- **Erreur 500 juste après « Autoriser » (`database is locked`).** Le portail, les deux workers et les canaux temps réel partagent un même fichier SQLite. Une transaction qui lit puis écrit échouait immédiatement si un autre processus écrivait au même moment. Les transactions du portail de démo démarrent maintenant en mode `IMMEDIATE` et attendent leur tour, jusqu'à 20 s (`portal/demo_settings.py`). Un journal des erreurs serveur a été ajouté.
- **Budget d'appels de l'Agent épuisé.** Chaque tour relisait toutes les analyses en attente, y compris celles encore en calcul, et une analyse suggérée finissait non lue (`investigation_call_limit`). Une analyse en calcul n'est plus relue, et une seule règle définit désormais « résultat arrivé » (`supervisor/services.py`, test dans `supervisor/tests.py`).
- **Script du front invalide après une modification.** Un commentaire `//` avait mis en commentaire la fin d'une ligne de `ui.js`. Un test vérifie maintenant la syntaxe du script avec Node (`delivery/test_ui.py`).
- **Test CSRF lié au nom de cookie par défaut.** Le test lit maintenant le nom configuré (`workflow/tests/test_portal.py`).
- **Job GitHub ignoré avec des heures inversées.** Il est importé avec une durée nulle, comme GitHub l'indique pour les autres jobs ignorés. Le « Chemin critique » se comporte alors de la même façon pour tous les imports.

Démarrage : `start_demo.ps1` relance le portail et ses deux workers avec les clés de l'utilisateur, sans les afficher. Il vérifie aussi que le backend 8005 et Ollama répondent.

## Interface interactive (ajout du 01/11/2026)

Nouvelle couche visuelle, sans framework ni dépendance (`ui.css`, `ui.js`). Elle lit seulement ce que le serveur affiche et n'envoie aucune requête POST.

| Élément | Ce qu'il apporte |
|---|---|
| Palette de commandes (Ctrl+K, `/`, bouton « Rechercher ») | Recherche avec surlignage parmi les pages, les pipelines, les sections de la page, les pages récentes et les actions. Clavier : ↑ ↓, Entrée, Échap. |
| Raccourcis clavier | `g` puis `d`, `p` ou `c` : espace DevOps, projets ou CI. `t` : thème. Inactifs pendant la saisie. |
| Indicateur « En direct » | État du canal temps réel, compteur d'événements et journal d'activité (changements reçus, notifications). |
| Tableau de bord : santé des pipelines | Taux de réussite (anneau), répartition par état, et une pastille par pipeline, du plus ancien au plus récent. La légende sert de filtre. L'état est toujours donné par une icône et un libellé, pas seulement par la couleur. |
| Pipeline : graphe des dépendances | Une flèche par dépendance déclarée (`needs`), et une animation de flux pendant l'exécution. Le survol met en évidence les liens d'une étape. Le chemin critique est signalé. Une barre de progression indique les étapes terminées, en cours et en échec. |
| Agent : étapes du raisonnement | Plan → Délégation → … → Réponse, allumées d'après la trace enregistrée. Le temps restant est décompté à la seconde entre deux relevés du serveur, à titre d'affichage seulement. |
| Animations | Transition entre pages, changement de thème en cercle, notifications empilées, effet de lumière sous le pointeur, ondulation des boutons, apparition des sections et animation de réussite. Elles sont toutes désactivées si le système demande moins d'animations. |

Corrections de la page Agent après une démonstration (exception à l'exécution) :
- **Réponse finale trop vague.** Elle disait « Aucune cause n'est confirmée » alors que les analyses avaient trouvé `ZeroDivisionError` dans `test_divide_by_zero_is_refused`. La consigne de synthèse demande maintenant de citer en première phrase le signal concret présent dans les explications validées. Sur la même investigation (essai sans enregistrement), la réponse devient « Une erreur de division par zéro dans un test de calcul… », acceptée par les garde-fous. La réponse finale affiche aussi l'explication validée de chaque analyse, au lieu de son seul statut.
- **Nom répété dans le plan.** Le motif n'est plus affiché quand le modèle n'a écrit que le nom de l'analyse.
- **Libellé d'audit ambigu.** « Corrigée » à côté de « non fidèle » devient « première explication non fidèle, remplacée par la correction ci-dessus (revérifiée par les garde-fous) ».

Vérification dans Chrome : `browser/ui_interactive_test.py` (18/18 ; avec un dossier en argument, il enregistre des captures). Il contrôle aussi qu'aucune erreur JavaScript ne survient et qu'il n'y a pas de défilement horizontal sur téléphone (390 px).

## Évaluation des réponses de l'Agent sur les 13 pipelines réels (01/11/2026)

Chaque réponse a été comparée à l'erreur réellement introduite dans le commit (dépôt `idp-demo-calculator`). Les moteurs déterministes trouvaient déjà la bonne ligne de log dans les 6 pannes. Les erreurs venaient de la chaîne d'explication. Les causes ont été corrigées dans le code, puis l'Agent a été relancé depuis sa page, pipeline par pipeline. Aucun texte n'a été modifié à la main : les anciennes investigations restent dans l'historique.

| Défaut constaté | Cause | Correction |
|---|---|---|
| 613cd98 : « La CI se comporte de manière non autorisée » | Le modèle a reformulé le drapeau technique `authorizes_execution=false`. | Règle déterministe : une explication ou une synthèse qui qualifie la CI, une exécution ou une action d'« autorisée » ou « non autorisée » est refusée. |
| Explications génériques ou inventées pour « Analyse des comportements CI/CD » et « Chemin critique » (« grande échelle », « 4.09 unités ») | Le résultat du backend est rangé dans `results[].specialist.computed`, alors que le générateur lisait `facts` : le modèle ne recevait **aucun fait**. | Le spécialiste, l'évaluateur et Gemini reçoivent les valeurs calculées, copiées telles quelles. |
| Gemini jugeait « non fidèle » une explication exacte | Gemini comparait l'explication à l'enveloppe brute du backend. | Gemini audite les mêmes faits que le spécialiste. |
| Réponses vides : délai de 180 s dépassé (22e434b, 5aa491f, 22dca39) | Sur un GPU de 4 Go, llama3.1 met environ 37 s par réponse. L'évaluateur LLM, limité à 30 s, échouait à chaque étape. | L'évaluateur LLM n'est consulté qu'après la dernière étape du plan, quand il reste plus de 100 s. Le contrôle déterministe s'applique toujours. |
| 5e40aa2 : « 0.2167 secondes » au lieu de 0,2167 minute | Aucune vérification d'unité. Gemini ne l'a pas détecté. | Règle déterministe : une valeur calculée en minutes (`*_min`) ne peut pas être écrite en secondes, et inversement. |
| Synthèse refusée : « …est confirmée par les logs » | La question (« quelles analyses le confirment ? ») pousse le modèle vers ce mot, que le garde-fou refuse. | La consigne demande « signalé par les logs ». Elle interdit aussi de présenter une limite du modèle comme un fait observé (716e9cb : « il n'y a pas de contention de ressources »). |
| 833f70b bloqué « en attente de résultats » | Un redémarrage du worker pendant une analyse laissait le lot « running » pour toujours. | Au démarrage, le worker reprend les tâches déjà soumises, par simple lecture et sans nouvel envoi. Si l'autorisation a expiré, il les clôt en échec. |

Résultat après relance :

| Commit | Erreur introduite | Réponse de l'Agent (extrait) |
|---|---|---|
| 21b34be | `add` renvoie `a - b` | « erreur d'assertion (-1 != 5) et un échec de test » |
| 22e434b | `requests==99.0.0` | « la version requests==99.0.0 est ignorée ou introuvable… dépendance non installable » (3 analyses, toutes fidèles) |
| 436888a | `:` manquant | « manque de ':' dans la définition d'une fonction dans le fichier calculator.py » |
| 033c802 | `numpy` non déclaré | « erreur de module 'numpy'… dépendance non installable » |
| e008b95 | division par zéro | « erreur de division par zéro a été signalée dans un test de calcul » |
| 5aa491f | `LICENSE` absent | « absence de fichier LICENSE » |
| 7 pipelines réussis | — | taux d'échec nul, durée médiane et chemin critique avec la bonne unité ; aucune affirmation fausse |

Les 6 pannes sont nommées correctement. Pour 4 pipelines réussis et 033c802, llama3.1 a dépassé 60 s pour la synthèse (mémoire vive saturée). La page affiche alors la liste des explications validées au lieu d'un résumé : le contenu est exact, la forme est moins concise. Pour 833f70b, l'analyse « Chemin critique » est restée « bloquée », car sa tâche a été perdue lors d'un redémarrage et une analyse n'est jamais relancée deux fois sur le même événement.

Tests : 381 tests unitaires (console, delivery, supervisor, workflow), avec 6 nouveaux tests pour ces cas.

## Limites connues

- Machine de démonstration : GPU de 4 Go et 16 Go de RAM. Fermer Chrome et les autres applications lourdes avant la démonstration. Avec moins de 1 Go de RAM libre, les modèles locaux dépassent leurs délais.

- Les résumés courts de l'Agent sont corrects mais parfois génériques, par exemple « décision inconnue ».
- L'audit externe (Gemini) n'a pas été exercé par le robot, car le portail lancé pour le test n'avait pas de `GEMINI_API_KEY`. Il est couvert par les tests unitaires (`supervisor/test_external_review.py`) et a été vérifié manuellement auparavant.
- Toutes les preuves sont synthétiques (`SYNTHETIC_TEST`). Ce rapport ne mesure pas la précision sur des données réelles.
- Les LLM restent consultatifs : aucun n'autorise, n'exécute ou ne déploie.
