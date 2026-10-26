# Démonstration locale Windows — prototype consultatif

Cible choisie : un seul PC Windows, portail lié à `127.0.0.1:8006` et backend
Ubuntu/WSL sur `127.0.0.1:8005`. Ce guide n'autorise pas une exposition publique.
Le serveur Django de développement reste réservé à cette démonstration.

## Démarrage après application validée du diff

Depuis la racine du projet :

```powershell
wsl.exe -d Ubuntu --cd /mnt/c/Users/chams/OneDrive/Bureau/projetPIDEV/Intelligent_Delivery_Platform_DevOps -- .venv-wsl/bin/python -B -m model_workflow.start_presentation_service
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py check_local_readiness --network
.\devops_portal\start_local.ps1
```

Le lanceur refuse un port 8006 déjà utilisé. Ne pas lancer un second portail
par-dessus le premier. Il ne migre plus la base automatiquement et démarre
les deux workers. Chaque worker dispose de son verrou local distinct.
Un échec de la vérification des migrations exige une décision séparée.
Aucune installation n'est nécessaire pour ce lot.

Dans le navigateur, se connecter avec son compte Django, puis associer son
jeton personnel sur la page « Connexion backend ». La connexion Django ne
donne aucun rôle 8005. Un jeton viewer ne devient pas operator. Une reconnexion
Django nécessite de réassocier l'autorisation backend.

Le diagnostic local ne lit pas les jetons. Il contrôle les migrations en
attente, les demandes anciennes et, avec `--network`, la santé du backend.
Il ne prouve ni la présence des processus workers ni la validité d'un jeton.
Les demandes de plus de 15 minutes sont signalées, jamais rejouées.

## Recette manuelle

1. Conserver un exemplaire local de la base via l'API SQLite backup et vérifier
   `PRAGMA integrity_check`. Ne pas partager cette sauvegarde : elle contient
   les sessions serveur. Ne pas écraser la base ouverte pour tester une restauration.
2. Utiliser un dépôt créé par `seed_delivery_demo --username <compte>`.
   Les commits `healthy`, `regression`, `fixed` doivent donner respectivement
   SUCCEEDED, FAILED, SUCCEEDED. Ne pas modifier leurs fichiers pour simuler
   un autre commit : le runner lit le SHA sélectionné.
3. Sur `regression`, vérifier l'assertion exacte dans JOB_LOG et OBSERVATIONS,
   et les étapes suivantes SKIPPED. Les messages « build »/« delivery » de cette
   fixture restent des opérations de démonstration, pas un build applicatif
   complet ni un déploiement.
4. Exécuter 1.01 : les indices textuels explicites et les candidats TF-IDF sont
   séparés. Le score TF-IDF n'est pas une probabilité de diagnostic.
5. Exécuter 2.02 : si aucune cause n'est proposée, l'écran doit le dire. Les
   logs supplémentaires ne garantissent pas que l'analyseur produira une cause.
6. Exécuter 4.04 : le run courant doit être inclus dans un NOUVEAU rapport.
   Les anciennes preuves/réponses restent inchangées. Les annulations sont
   séparées des échecs pour le taux d'échec.
7. Pour 4.03, produire au moins trois runs antérieurs de même statut et parcours
   de jobs avant le run à analyser. Un run interrompu n'est pas comparé aux
   runs complets. Le contexte matériel n'étant pas mesuré, cette comparaison
   reste exploratoire.
8. Vérifier 4.09 sur un run complet : pas de durées inventées pour les jobs
   SKIPPED d'un run en échec. Un seul échantillon demeure peu fiable.
9. Vérifier les badges IA à partir des réponses effectivement enregistrées,
   le modèle et la latence d'analyse distincte de la durée du pipeline.
10. Tester une session sans jeton, un jeton refusé, une indisponibilité backend
    et l'accès d'un autre compte aux ressources du premier. Vérifier les liens
    et l'absence de secrets dans les captures et logs.

## Reproduction des tests sur le code appliqué

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py test workflow console delivery --settings=delivery.review_settings -v 2
& .\devops_portal\.venv\Scripts\python.exe -B .\devops_portal\manage.py makemigrations --check --dry-run --settings=delivery.review_settings
```

Les tests réseau sont simulés explicitement. Ils ne qualifient pas Ollama,
les modèles ou les permissions réelles du backend. La recette navigateur
avec le jeton personnel reste nécessaire après application.

## Limites conservées

- Les données absentes restent absentes : couverture, reruns comparables,
  historique d'incidents, dépendances et IaC nécessitent leurs vraies preuves.
- Le connecteur 3.06 reste désactivé. Ce lot n'autorise aucun chemin client
  envoyé au backend et n'ouvre pas le test fermé de 21 exemples 1.01.
- Aucune garantie nouvelle de précision des modèles ; aucun fine-tuning.
- Une analyse interrompue ou un POST ambigu exige une inspection du job
  existant. Aucun mécanisme ne resoumet automatiquement une analyse.
- Les anciens résultats n'ont pas été recalculés et leur statut en base n'a
  pas été réécrit. Les métadonnées d'affichage peuvent être relues sans mutation.
- Production multi-utilisateur : serveur WSGI approprié, HTTPS, stockage de
  secrets, anti-bruteforce, politique de sauvegarde/restauration, supervision,
  déploiement automatisé et tests sur données réelles restent un chantier
  distinct. Ne pas exposer ce prototype directement sur Internet.
