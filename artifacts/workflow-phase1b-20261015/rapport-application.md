# Phase 1B appliquée — vérifications du 15 octobre 2026

[FAIT] Le diff approuvé a été appliqué à l'application réelle : six fichiers
existants et cinq nouveaux fichiers. Les 11 empreintes correspondent exactement
à la proposition validée. Les 31 fichiers protégés recensés dans le reçu
d'application sont inchangés, notamment les migrations, le serveur 8005 et
delivery_agents/operations.py. Aucune phase 1C n'est commencée.

[FAIT] Aucun paquet installé, aucune migration créée ni exécutée sur la base
applicative durant cette phase. Les migrations utilisées par les tests concernent
uniquement SQLite en mémoire. Aucun compte réel n'a été provisionné et aucun
ancien WorkflowRun n'a été réattribué.

## Vérifications après application

| Vérification | Résultat observé | Portée |
|---|---|---|
| Suite réelle `workflow console` | 60 exécutés, 59 réussis, 1 ignoré ; 19,494 s | Code appliqué, réseau simulé dans les tests unitaires |
| `makemigrations --check --dry-run` | Exit 0 ; `No changes detected` | Paramètres réels du portail, sans migration appliquée |
| Contrôles complémentaires `verify_applied_live.py` | 6 tests réussis ; 4,694 s | Vues/services/worker appliqués, utilisateurs et sessions en mémoire, vrais HTTP vers 8005 |
| Contrôle du périmètre | 11 fichiers appliqués et 31 protégés conformes | Empreintes SHA256 et inventaire des migrations |

[FAIT] Le test ignoré est la création effective d'un lien symbolique refusée
par Windows. Il ne s'agit pas d'un échec d'identité ou d'autorisation.

## Scénarios demandés

| Scénario | Résultat et preuve |
|---|---|
| A crée/consulte ses projets, B ne peut accéder à ceux de A | Services de propriété appliqués testés ; B reçoit Http404. Les listes filtrent `owner_user`, sans utiliser `owner_key`. Pas d'écran projet de phase 1C créé. |
| Déconnexion/reconnexion de A | Connexion Django réelle via TestClient ; le même projet est retrouvé. Aucun backend nécessaire pour cette consultation. |
| Viewer | Connexion Django et association du jeton possibles ; le vrai POST `/analysis/flaky-test` reçoit **403** de 8005. Le run finit `completed_with_errors`, sans job créé pour lui. |
| Operator | Le vrai POST reçoit **202**, puis le vrai GET du job confirme son état terminé. Aucun rôle n'est attribué localement pour autoriser le POST. |
| Deux sessions de A avec deux jetons | Viewer et operator conduisent respectivement à 403 et 202. Le worker utilise le contexte propre à chaque run. |
| Contexte de plus de 15 minutes | Horloge de test avancée de 901 secondes ; le vrai worker refuse avec `run_authorization_expired_or_revoked`, sans nouvel appel HTTP ni recherche d'une autre session. |
| Ancienne génération de jeton | Génération changée dans la session de test ; refus `backend_authorization_replaced` par le worker. Le jeton du serveur n'a pas été modifié. |
| Identités du run et de la session discordantes | Session de test altérée ; refus `run_owner_mismatch`. |
| Déconnexion de l'autorisation backend | Le contexte de cette session est refusé sans HTTP. L'autre session conserve son propre contexte ; les projets restent accessibles. |
| Jeton inconnu de 8005 | Vrai GET refusé avec **401** ; pas de nouveau run créé, connexion Django et consultation du projet conservées. Ce jeton n'est pas présenté comme un jeton réellement révoqué. |
| Backend indisponible ou refusant une autorisation auparavant valide | Couvert par les tests unitaires avec erreurs contrôlées ; aucun démarrage de nouvelle analyse. Pas d'arrêt volontaire de 8005 pour ce contrôle. |
| Secrets | Contrôle des enregistrements métier et audits temporaires : aucun jeton des deux comptes ni mot de passe de test détecté. La suite unitaire vérifie aussi la rédaction d'un jeton renvoyé par le faux backend. |

[FAIT] Le job autorisé est uniquement un contrôle d'autorisation consultatif
1.04, avec une liste d'observations vide et `synthetic=true`. Son résultat
`needs_data` est attendu : il ne constitue ni une erreur technique ni une mesure
de qualité d'un analyseur. Aucun LLM ou code de dépôt n'est exécuté. Le plan de
ce contrôle est fixé à un analyseur dans la base de test pour isoler l'autorisation ;
la planification LLM n'est pas évaluée par ce scénario.

[FAIT] Le premier lancement du script complémentaire a échoué uniquement dans
l'enregistrement du rapport : le GET du job ne fournit pas la clé `job_id`
supposée par ce script. Les assertions HTTP 403/202 et d'état avaient réussi.
Cette supposition a été retirée du nouveau script d'audit, sans modifier
l'application. Le premier résultat est conservé dans
`applied-live-first-attempt.json` ; le second lancement passe les six tests.

## Limites restant explicites

- [INCONNU] Révocation ou expiration d'un **vrai jeton côté 8005** : non
  testée en conditions réelles. Les comptes du serveur sont chargés au démarrage ;
  aucune API de révocation/expiration n'a été identifiée. Modifier ces comptes ou
  ce serveur sort du périmètre autorisé. Le vrai 401 d'un jeton inconnu,
  l'expiration du contexte local, le remplacement de génération et le refus
  backend simulé sont des contrôles distincts, pas une preuve de cette révocation.
- [FAIT] Aucun parcours navigateur, rendu visuel, HTTPS ou recette CSRF réelle
  n'est effectué ici. TestClient exerce les vues Django ; ces contrôles ne sont
  pas une recette de production ou des écrans de gestion de projets.
- [FAIT] Le backend 8005 a été démarré avec son lanceur existant et ses comptes
  existants. Les vrais tests soumettent des jobs consultatifs et créent les
  sorties/audits habituels du backend ; aucune configuration ni code serveur
  n'a été changé. Le portail testé ne lit jamais auth.json pour injecter un compte ;
  seul le script d'audit lit en mémoire les jetons viewer/operator pour ces essais.
- [FAIT] Les sessions serveur restent signées mais non chiffrées au repos.
  Les jetons ne sont stockés que dans les sessions serveur autorisées, jamais
  dans Project, WorkflowRun ou leurs références publiques d'autorisation.
  Aucun jeton admin n'est utilisé par le script.
- [INTERPRÉTATION] Les contrôles réalisés soutiennent la séparation identité /
  autorisation et l'isolation des sessions dans le périmètre de phase 1B. Ils ne
  justifient pas une qualification de production ; la révocation réelle côté
  backend reste une réserve de recette à lever explicitement.
- [FAIT] L'ancien `devops_portal/verify_live.py` n'est pas adapté ni exécuté.
  Les documents de proposition sont conservés comme état historique antérieur
  à l'application ; ce rapport et `application-receipt.json` décrivent l'état appliqué.

## Reproduction depuis la racine (PowerShell)

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py test workflow console --settings=workflow.test_settings -v 2
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py makemigrations --check --dry-run
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\workflow-phase1b-20261015\verify_applied_scope.py
```

Pour reproduire le contrôle réseau : 8005 doit être démarré et accessible à
l'URL `IDP_API` du portail, avec ses comptes viewer et operator existants.
Ce contrôle effectue un vrai POST autorisé, un POST refusé et des GET ; ne pas
le confondre avec la suite unitaire hors réseau. Respecter le quota de 8005
avant de le répéter.

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\workflow-phase1b-20261015\verify_applied_live.py
```

Ne pas relancer `build_proposal.py` sur les sources désormais appliquées : ce
script préparait la proposition depuis l'état antérieur.

Arrêt au périmètre demandé : phase 1B appliquée et vérifiée avec les réserves
ci-dessus ; phase 1C non commencée, validation finale laissée à l'utilisateur.
