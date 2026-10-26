# Delivery Workspace — prototype Django

Application séparée : aucun fichier de l’application précédente modifié. Les 16 analyseurs existants restent responsables des calculs et des validations. Aucun fine-tuning. Aucun accès au test fermé de 1.01.

## Démarrage local (PowerShell, depuis la racine du dépôt)

```powershell
python -m venv devops_portal/.venv
devops_portal/.venv/Scripts/python -m pip install -r devops_portal/requirements.txt
devops_portal/.venv/Scripts/python devops_portal/manage.py migrate
devops_portal/.venv/Scripts/python devops_portal/manage.py runserver 127.0.0.1:8006 --noreload
# Dans un second terminal : une seule instance du worker
devops_portal/.venv/Scripts/python devops_portal/manage.py portal_worker
```

Ouvrir http://127.0.0.1:8006. Le service existant doit répondre sur 8005. Se connecter avec son jeton opérateur ; ne jamais publier ce jeton. Les sessions sont conservées côté serveur dans runtime/, ignoré par Git. Déconnexion = invalidation de l’accès aux anciens travaux de cette session. Aucune identité d’équipe persistante n’est encore implémentée.

## Parcours

1. Choisir commit/revue, CI, livraison, exploitation ou incident.
2. Choisir démonstration ou fournir les observations JSON indexées par identifiant d’analyseur.
3. Préparer le plan. Le worker interroge Ollama, puis le code valide les identifiants et leur admissibilité à cette étape. Si le modèle échoue, un plan déterministe explicitement indiqué est utilisé.
4. Vérifier les rôles proposés et lancer les analyses consultatives. Le worker soumet les jobs au serveur existant, conserve leurs identifiants et leurs résultats.
5. Lire faits, références, avertissements et détails. Le routage LLM ne constitue pas un diagnostic et ne valide pas la qualité des modèles spécialisés.

Configuration : IDP_API, IDP_OLLAMA, IDP_ORCHESTRATOR_MODEL, IDP_ORCHESTRATOR_TIMEOUT (120 s par défaut). Le modèle demandé par défaut est idp-qwen3-code-localization-base:q4_k_m ; aucun téléchargement automatique. Les modèles spécialisés restent ceux configurés dans l’application existante. L’orchestrateur ne change pas leurs tags.

Sur la machine vérifiée, ce modèle de base est absent. L’essai local a utilisé explicitement le modèle installé `idp-qwen3-iac-305:contract-v2-q4_k_m` pour le routage, avec sortie contrôlée. Cette unique sélection ne valide pas sa qualité générale d’orchestration. Pour reproduire cette configuration dans PowerShell avant le démarrage :

```powershell
$env:IDP_ORCHESTRATOR_MODEL='idp-qwen3-iac-305:contract-v2-q4_k_m'
powershell -NoProfile -ExecutionPolicy Bypass -File devops_portal/start_local.ps1
```

`requirements-lock.txt` consigne toutes les versions effectivement installées. Pour reproduire cet environnement, utiliser ce fichier à la place de requirements.txt.

Le modèle reçoit seulement l’intention et les descriptions des outils admissibles, pas les logs complets ni les jetons. Il ne peut pas ajouter une commande. Les paramètres d’analyse restent les observations fournies, jamais une génération du modèle. Les modèles ne déclenchent aucune action de remédiation.

## Simulation Git reproductible

```powershell
devops_portal/.venv/Scripts/python devops_portal/simulate_commits.py
```

Crée un nouveau dépôt dans runtime/simulations/ avec trois commits, une régression réelle de test et sa correction. Chaque exécution unittest est mesurée ; SHA des commits et des logs conservés. Copier le contenu de ci-observations.json dans le formulaire, mode observations fournies, étape Build et tests. Le dépôt est synthétique, l’exécution est réelle. Aucun test de dépôt arbitraire n’est exécuté. Les commits différents ne sont pas des reruns comparables pour 1.04.

## Vérifications

```powershell
devops_portal/.venv/Scripts/python devops_portal/manage.py test console -v 2
devops_portal/.venv/Scripts/python devops_portal/manage.py check
```

Les tests utilisent unittest/Django TestCase et un FakeLLMClient, sans réseau. Les journaux JSON et SHA256 des analyses sont dans runtime/audit/. Ils peuvent contenir les observations métier : protéger leur accès et fixer une rétention avant tout usage réel partagé.

## Avant production

Ce livrable est un prototype local, pas un déploiement de production validé. À compléter : authentification nominative/SSO, stockage sécurisé des jetons, contrôle d’accès aux dépôts, politique de rétention/redaction des logs, sauvegarde et restauration DB, worker supervisé avec reprise contrôlée, tests de charge, intégration GitHub/GitLab/Jenkins réelle avec webhooks signés et déduplication des événements, revue sécurité et tests utilisateurs.

Ne pas utiliser runserver en production. Prévoir serveur WSGI supervisé, HTTPS, secret externe, PORTAL_PRODUCTION=1, PORTAL_SECRET_KEY, PORTAL_ALLOWED_HOSTS et exécuter `manage.py check --deploy`. L’API existante et Ollama restent sur réseau privé ; aucune URL serveur n’est acceptée dans les formulaires.

Le worker est volontairement unique. Après interruption, un job running reste visible : vérifier son job_id sur le serveur avant toute reprise. Les POST en erreur/timeout ne sont jamais réémis automatiquement. Les polls GET sur quota 429 attendent ; délai maximal 600 s par analyse. Une fin de traitement ne signifie pas que tous les résultats sont valides : les statuts et erreurs restent affichés.

Référence de déploiement : https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/
