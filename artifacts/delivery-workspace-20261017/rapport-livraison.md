# Portail DevOps intégré — dossier d’activation

Préparation commencée le 17 octobre 2026 ; clôture de revue le 18 octobre 2026
(Africa/Tunis). Statut : **prototype consultatif, activation en attente**.

## Résultat préparé

[FAIT] Une nouvelle application Django `delivery` relie les éléments existants
dans un parcours utilisateur : dépôt → commit → préparation → exécution locale
de simulation → jobs/logs → preuves → événements → analyses avec prérequis →
résultats → propositions consultatives.

Les quatre objectifs métier regroupent les 16 identifiants existants. Les
écrans ajoutés couvrent la vue d’ensemble, la préparation d’un pipeline, son
suivi et son investigation, la lecture de preuves, les vues par objectif et
l’analytique. Ils réutilisent les projets et comptes Django existants.

[FAIT] Les trois commits de démonstration healthy/regression/fixed exécutent
vraiment les tests de la fixture autorisée. Le résultat attendu, contrôlé par
la recette, est SUCCEEDED → FAILED → SUCCEEDED. Les jobs dépendants sont
SKIPPED après un prérequis en échec. DEMO_DELIVERY ne déploie rien.

## Intégration et autorisations

[FAIT] Les appels aux modèles restent derrière l’API 8005 et le worker
`portal_worker`. La demande d’analyse est liée à son contexte d’autorisation
exact : compte, session, génération et expiration. Aucun rôle n’est attribué
localement pour contourner le POST de 8005. Les tokens ne sont pas recopiés
dans les nouveaux modèles. Aucun secret existant n’a été lu pour la recette.

[FAIT] Les entrées d’une analyse soumise restent figées. Les refus, erreurs,
références invalides et contrats autorisant une exécution ne deviennent pas
des réussites dans l’affichage. Si le backend ne communique pas le modèle
effectivement utilisé, le portail affiche explicitement cette absence.

L’activation proposée modifie seulement :

- `devops_portal/portal/settings.py` : enregistrer l’app delivery ;
- `devops_portal/portal/urls.py` : ajouter `/workspace/` ;
- `devops_portal/templates/base.html` : lien « Espace DevOps ».

Les autres fichiers sont nouveaux. Le diff complet et le diff limité aux
fichiers existants sont respectivement `integration-proposee.diff` et
`existing-files.diff`. Les empreintes sont dans `integration-manifest.json`.

## Base de données

[FAIT] Le code 1D est présent mais sa migration n’est pas appliquée à la base
locale. Les deux migrations nécessaires sont donc :

1. `workflow 0002_pipeline_runs`, déjà proposée ;
2. `delivery 0001_evidence_workflow`, nouvelle migration additive.

Aucune n’a été exécutée sur la base applicative pendant cette préparation.
Les tests utilisent SQLite en mémoire. Le futur script `apply_reviewed.py`
vérifie les empreintes, réalise un backup via SQLite, contrôle son intégrité,
vérifie le plan de migrations puis lance les contrôles sur le code appliqué.
Ce script n’a pas été exécuté ; il requiert une validation explicite.

## Vérifications

[FAIT] Dernière exécution : **146 tests en 166,931 secondes, 145 réussis et
1 ignoré** (création de symlink interdite sous Windows). Les 31 nouveaux tests
delivery passent, dont le parcours HTTP des trois commits avec runner réel.
`makemigrations --check --dry-run` : **No changes detected** ; `check` : aucune
anomalie. Les empreintes des 140 fichiers surveillés, dont SQLite, sont
inchangées (`existing_files_changed: []`).

Les résultats définitifs sont conservés dans `verification.json` et
`tests-all.log`. `tests-journey.log` documente séparément le parcours des trois
commits. La première erreur du test de parcours est conservée dans
`tests-journey-first.log` : comparaison du message Git sans son retour à la
ligne, corrigée dans le test par normalisation explicite.

Les tests couvrent les comptes A/B, accès directs étrangers, CSRF, méthodes
HTTP, injection de propriétaire, dépôts REAL refusés, immutabilité et intégrité
des preuves, prérequis, absence d’exécution implicite, soumissions idempotentes,
contexte d’autorisation exact, refus viewer simulé, révocation et rendu d’un
résultat du worker. La suite inclut également les tests existants des phases
1A–1D et de l’identité.

`template-integration.json` confirme le rendu du lien d’activation proposé,
la compilation des templates et la syntaxe Python. Il ne constitue pas une
recette visuelle dans un navigateur.

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\delivery-workspace-20261017\verify.py
```

[FAIT] Les processus Git et les tests de simulation sont réels. Les réponses
de 8005 sont simulées dans les tests ; aucun résultat de modèle réel n’y est
revendiqué. Une consultation séparée, en lecture seule, confirme HTTP 200 sur
la santé de 8005 et sur la liste des modèles Ollama. Les détails figurent dans
`services-readonly.json`.

## Ce qui reste à faire

- **3.06** : adaptateur sûr pour rapports de couverture et sources épinglées.
  L’endpoint actuel attend des chemins ; le nouveau portail bloque leur
  transmission. Cette fonctionnalité n’est donc pas opérationnelle via ce
  nouvel espace.
- Rapports et historiques réels nécessaires aux autres analyseurs : ils ne
  sont pas remplacés par des fixtures cachées. Les 16 idées figurent au registre,
  mais cela ne signifie pas 16 analyses validées sur un vrai projet.
- Tests réels des rôles backend et des modèles avec le compte de l’utilisateur,
  puis recette navigateur. Aucun test scellé LogChunks n’a été ouvert.
- Collecte distante de pipelines REAL, webhooks, gestion de charge, stockage
  de secrets dédié, file durable et déploiement de production.

[INTERPRÉTATION] Le parcours proposé est utile pour une recette locale et rend
les preuves et les limites plus lisibles. Il ne justifie pas de présenter
l’application comme complète pour la production ni les modèles comme fiables.

Les instructions d’exploitation et les cas manuels sont dans
`devops_portal/delivery/README.md` et `recette-et-production.md`.

## Point de validation

Valider les trois changements d’intégration et les deux migrations permettrait
d’activer ce prototype local après sauvegarde, puis de relancer les tests sur
le code appliqué. La règle de validation des fichiers existants imposée par
l’utilisateur est conservée. Aucun redémarrage, migration applicative ou
déploiement public n’a été effectué pendant la préparation.
