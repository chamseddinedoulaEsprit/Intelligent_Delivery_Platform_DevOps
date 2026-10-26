# Activation locale — 18 octobre 2026

[FAIT] L'utilisateur a validé l'activation et les migrations. Le script
apply_reviewed.py a vérifié les empreintes, sauvegardé SQLite via son API,
contrôlé integrity_check=ok et enregistré le SHA256 du backup local.

Les trois fichiers d'intégration correspondent exactement au diff validé :
portal/settings.py, portal/urls.py et templates/base.html. Les 136 autres
fichiers existants protégés sont inchangés. Les nouvelles sources delivery
correspondent également aux empreintes de la proposition.

Migrations appliquées : workflow 0002_pipeline_runs et delivery
0001_evidence_workflow. L'intégrité SQLite après application est ok, sans
violation de clé étrangère. Aucun paquet installé.

Tests sur le code appliqué : **146 tests en 160,501 s, 145 réussis et 1 ignoré**
(symlink non autorisé sous Windows). makemigrations --check --dry-run retourne
No changes detected. Les contrôles Django ne signalent aucune anomalie.

## Accès local

- Connexion Django : http://127.0.0.1:8006/
- Espace DevOps après connexion : http://127.0.0.1:8006/workspace/

Le serveur local, delivery_worker et portal_worker ont été lancés en arrière-plan.
Les processus sont actifs et leurs journaux d'erreur étaient vides au contrôle.
Les PID et fichiers de journal sont consignés dans launch.json. La requête WMI
de recherche de processus préexistants a été refusée ; aucun processus existant
n'a été arrêté. Le worker backend conserve son verrou exclusif existant.

Contrôle HTTP réel : /health/ → 200 ; / → 200 avec formulaire de connexion ;
/workspace/ sans session → 403, conformément à la protection Django. Aucun compte
ou mot de passe partagé n'a été créé. La recette authentifiée reste celle des
tests isolés ; aucun identifiant utilisateur réel n'a été emprunté.

## Limites conservées

Prototype local uniquement. 3.06 reste bloqué sur son connecteur sécurisé.
Les modèles et les rôles backend réels n'ont pas fait l'objet d'une nouvelle
évaluation de qualité. Les simulations de tests ont été exécutées dans les
bases temporaires, sans ajouter de projets fictifs aux comptes réels.
La collecte distante de pipelines REAL et le durcissement de production
restent décrits dans recette-et-production.md.

Les rapports de proposition antérieurs restent conservés comme historique ;
ce fichier et application-receipt.json constituent l'état d'activation actuel.
