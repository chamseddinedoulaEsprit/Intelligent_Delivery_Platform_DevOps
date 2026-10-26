# Recette fonctionnelle et préparation de production

## Après validation et activation

1. Sauvegarder SQLite via son API backup ; vérifier integrity_check=ok et SHA256.
2. Appliquer workflow 0002, puis delivery 0001 uniquement. Vérifier
   `makemigrations --check --dry-run` et les tests sur la configuration appliquée.
3. Démarrer le portail, delivery_worker et portal_worker dans des terminaux
   séparés, avec les commandes de delivery/README.md.
4. Générer la simulation avec seed_delivery_demo --username VOTRE_COMPTE_DJANGO.
5. Compte A : ouvrir Espace DevOps ; créer les pipelines healthy, regression,
   fixed ; lancer et actualiser. Attendu : succès, échec des tests avec jobs
   suivants non exécutés, puis succès. Les preuves doivent être consultables.
6. Compte B : ne doit voir aucun de ces projets, pipelines, événements ou preuves.
7. Jeton viewer réel : connexion backend possible selon les droits ; POST
   d'analyse refusé par 8005. Le projet doit rester consultable.
8. Jeton operator personnel : demander 1.01 sur regression, puis actualiser.
   Vérifier présence exacte de l'extrait dans le log et affichage du moteur.
9. Sur healthy/fixed : demander 4.09. Comparer les durées aux JobRun, vérifier
   l'avertissement samples=1. Ne pas présenter une hypothèse comme gain mesuré.
10. Révoquer le jeton entre demande et traitement : analyse refusée, aucun
    emprunt d'une autre session, projets toujours consultables.

Ces opérations réelles requièrent l'approbation d'activation et les comptes/
autorisations de l'utilisateur. Les tests automatisés emploient de faux tokens
et une API simulée, jamais le jeton admin partagé de auth.json.

## Données encore nécessaires pour les vrais cas

- 1.04 : trois reruns comparables, code/logs, commit, environnement, seed et ordre.
- 1.07 : historique d'incidents réellement disponible avant la décision.
- 2.03 : carte des composants/signatures pertinente pour le dépôt.
- 2.01/2.08 : proposition, contrôles d'exploitation et politique explicite.
- 3.03/3.05 : versions verrouillées et ressources IaC effectivement parsées.
- 3.04 : configurations attendue/observée avec version de référence.
- 3.06 : rapport de couverture aligné au commit **et connecteur sécurisé à construire**.
- 4.02 : graphe entre pipelines réellement observé, non un graphe inventé de jobs.
- 4.03 : historique comparable suffisant, pas trois valeurs copiées pour remplir l'écran.

## Avant une production multi-utilisateur

Cette livraison est un prototype de recette, pas un feu vert de production.
Le passage en production demande un travail séparé et mesuré :

- Collecte CI distante en lecture seule, vérification des signatures de webhooks,
  idempotence des événements et correspondance des SHAs/rapports.
- Connecteur de couverture sans chemins client ni commande Git libre côté API.
- Stockage des secrets dédié ou chiffré ; HTTPS et cookies sécurisés ; contrôle
  des paramètres Django de déploiement ; comptes/permissions et rétention.
- File durable avec gestion des workers interrompus, quotas par utilisateur,
  surveillance et sauvegarde/restauration effectivement testées.
- Stockage adapté aux journaux volumineux, antivirus si fichiers acceptés,
  confidentialité des logs et stratégie de suppression/rétention.
- Base transactionnelle multi-utilisateur et WSGI derrière proxy ; ne pas
  utiliser Django runserver comme serveur de production.
- Tests réels des rôles 8005, de chaque connecteur et des replis, recette
  navigateur, charge et mesure des latences/mémoires des modèles ciblés.

Aucune installation n'a été faite. Le code proposé utilise les dépendances
actuellement présentes dans le venv du portail. Les composants de production
ne sont pas choisis/installés implicitement dans cette recette locale.
