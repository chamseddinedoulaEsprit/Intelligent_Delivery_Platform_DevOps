# Validation technique de bout en bout — 31/10/2026

**Résultat : 284 contrôles sur 284 réussis (13,3 min). 502 tests unitaires réussis (1 ignoré).**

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

## Limites connues

- Les résumés courts de l'Agent sont corrects mais parfois génériques, par exemple « décision inconnue ».
- L'audit externe (Gemini) n'a pas été exercé par le robot, car le portail lancé pour le test n'avait pas de `GEMINI_API_KEY`. Il est couvert par les tests unitaires (`supervisor/test_external_review.py`) et a été vérifié manuellement auparavant.
- Toutes les preuves sont synthétiques (`SYNTHETIC_TEST`). Ce rapport ne mesure pas la précision sur des données réelles.
- Les LLM restent consultatifs : aucun n'autorise, n'exécute ou ne déploie.
