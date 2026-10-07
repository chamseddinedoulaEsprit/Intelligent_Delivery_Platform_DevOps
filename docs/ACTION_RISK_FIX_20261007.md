# Correction de 2.01 — 7 octobre 2026

La capture montrait `high` et une action décrite comme destructive malgré `destructive=false`. Le contrôle spécialisé donnait `bounded` et détectait cette contradiction. Les sources de démonstration sont fictives.

## Modification

Le profil de 2.01 utilise désormais `profiles-v2.4-action-risk`. Les autres profils restent inchangés. Le moteur de règles possède la décision de risque ; Llama explique la décision et les observations. Le schéma de sortie annonce explicitement cette décision et exige une copie exacte d'un booléen disponible, ou de l'état de disponibilité de l'action. La description littérale des booléens et les listes de contrôles inconnus/en échec sont fournies séparément. Une valeur false est connue ; un backup inconnu ne rend pas destructive inconnu. La réponse brute reste conservée ; une réponse invalide reste bloquée et n'est pas réparée silencieusement.

Les traces portent `decision_owner=specialized_risk_policy`, `llm_role=risk_policy_explanation` et `decision_forced_to_specialist=true`. L'interface affiche ce rôle. L'accord de décision ne constitue donc pas une évaluation indépendante de Llama.

Une action destructive, non réversible ou un contrôle faux donne `high`. Sans ces facteurs, un contrôle inconnu donne `unknown`. Une action non destructive, réversible et tous les contrôles satisfaits donne `bounded`. Une action absente donne `needs_data`. La probabilité de succès reste inconnue et n'entre pas dans cette règle ; aucun niveau de risque n'autorise l'exécution.

## Essais conservés

- `lab/results/action-risk-fix-20261007/cases01/` : simple renforcement du prompt ; trois cas sur six passent. Échecs de décision conservés pour bounded, contrôle inconnu et action absente.
- `final01/` : premier contrat structuré ; Ollama refuse le schéma des booléens avec HTTP 400. Le cas d'action absente présente une affirmation invalide. Aucun succès n'est attribué à ces refus.
- `final02/` : schéma compatible ; cinq cas sur six passent les contrôles ciblés. Llama décrit encore à tort l'action non réversible comme destructive dans le sixième cas, correctement signalé `semantic_issue`.
- `final03/` : six réponses Ollama réelles après ajout d'une distinction explicite entre action non destructive et non réversible. Les six décisions suivent le contrat du moteur spécialisé ; cinq réponses passent les contrôles ciblés. Le cas `unknown_check` affirme à tort que `destructive` n'est pas fourni, alors que sa valeur est false, et reste `semantic_issue`. Le message du détecteur parle de destructivité ; sa formulation est imprécise pour cette phrase, mais celle-ci reste effectivement incorrecte. Le cas nominal de la capture donne `bounded` avec une action correctement décrite comme non destructive et réversible. Voir ses réponses et son `summary.json`.

Les 29 tests Python passent dans Ubuntu WSL après le dernier changement. Les huit contrôles DOM simulés passent également ; ils ne remplacent pas une vérification du rendu dans un navigateur réel. La correction du cas nominal ne rend pas toutes les explications libres de Llama fiables : le cas de contrôle inconnu reste une limitation vérifiée.

### Reprise du cas inconnu

Le nouveau profil 2.3 corrige la confusion entre booléen connu et contrôle inconnu. Le [test ciblé réel](../lab/results/action-risk-fix-20261007/v23-unknown/unknown_check.json) répond `unknown`, cite `destructive=false` et explique « La preuve de backup est inconnue. ». Les anciennes erreurs de `final03/` restent conservées. Les nouveaux résultats sont séparés dans `v23-all/`, et ne réécrivent aucune campagne antérieure. Les 29 tests logiciels et les huit contrôles DOM simulés ont également passé après le changement de profil.

La reprise `v23-all/` contient six réponses réelles et six décisions conformes au contrat du moteur spécialisé. Les contrôles ciblés passent sur les six réponses. La lecture humaine trouve cependant une autre limite dans le texte du cas `bounded` : Llama dit que la preuve de portée n'est pas fournie alors que scope_verified=true. Les contrôles actuels n'ont pas détecté cette affirmation. Ces résultats ne sont donc pas six explications sémantiquement validées. La correction du cas backup inconnu est vérifiée ; la fiabilité générale du texte libre reste limitée.

### Correction de la formulation bounded — profil 2.4

Pour éviter cette nouvelle contradiction, `reason` de bounded est une formulation contrôlée incluse dans le contrat avant l'appel Llama et contrainte par le schéma JSON. Elle décrit les quatre contrôles **fournis** comme satisfaits, sans certifier leurs preuves. Le modèle peut proposer `next_check`, mais ne produit pas librement ce paragraphe de risque. Les traces portent `explanation_mode=controlled_policy_statement` et l'interface affiche ce mode. Aucune substitution après génération : une réponse différente échoue à la validation et reste conservée.

Un contrôle supplémentaire détecte les affirmations de preuve manquante dans une explication bounded, dont les deux formulations observées « n'est pas disponible » et « n'est pas fournie ». Ce contrôle est ciblé et ne prétend pas comprendre toutes les phrases possibles. Les tests vérifient aussi que les réponses invalides restent intactes.

Les 31 tests logiciels passent dans Ubuntu WSL. Les huit contrôles DOM simulés passent. Les résultats v2.3 restent archivés ; cette correction ne transforme pas leurs réponses en succès rétrospectifs.

Les deux nouveaux appels HTTP authentifiés ont réellement terminé avec Ollama : [bounded](../lab/results/action-risk-fix-20261007/http-v24-bounded.json) et [backup inconnu](../lab/results/action-risk-fix-20261007/http-v24-unknown.json). Le premier rend la formulation contrôlée exacte ; le second conserve `unknown` et les contrôles ciblés passent. Les réponses originales, propositions et contrats restent enregistrés. Le serveur 8005 a été rechargé avec ce profil ; actualiser la page puis lancer un nouveau test pour le voir. Ces deux appels ne constituent pas une nouvelle campagne des 31 idées.

Le [test HTTP final](../lab/results/action-risk-fix-20261007/http-final.json) confirme le parcours de l'interface : tâche terminée, réponse Ollama réelle, `bounded`, `profiles-v2.2-action-risk`, propriétaire de décision explicite et aucune erreur ciblée. Les anciens résultats ne sont pas réécrits.

Ces cas fonctionnels sont synthétiques et ne démontrent aucune performance métier ou sécurité en production. Le texte libre et la pertinence des preuves restent à revoir humainement. Aucun entraînement, téléchargement de poids ou actuateur n'est ajouté.

## Reproduction

Dans Ubuntu WSL, depuis le dépôt :

```bash
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m model_workflow.check_action_risk --out lab/results/action-risk-NOUVEAU
PYTHONDONTWRITEBYTECODE=1 .venv-wsl/bin/python -m unittest model_workflow.test_score_review model_workflow.test_review model_workflow.test_workflow
```

Choisir un nouveau dossier conserve les anciennes traces. Pour la présentation, actualiser http://localhost:8005 avec Ctrl+F5, sélectionner 2.01 et lancer un nouveau test. Une ancienne carte affichant `profiles-v2` reste une trace historique.
