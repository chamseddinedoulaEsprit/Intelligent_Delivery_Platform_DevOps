# Phase 1B proposée — identité Django et autorisation backend séparées

Ce fichier appartient au diff en attente de validation. Aucun compte utilisateur,
changement d'authentification ou nouveau schéma n'est appliqué par sa préparation.

## Fonctionnement prévu après application et redémarrage cohérent du serveur/worker

1. Se connecter avec un compte Django provisionné explicitement. Aucun compte
   n'est créé automatiquement depuis un jeton. Aucune inscription publique ajoutée.
2. Associer son jeton personnel 8005 dans sa session. Le portail ne lit pas le
   fichier de comptes et n'injecte aucun jeton opérateur ou administrateur commun.
3. Une reconnexion au même compte retrouve le même propriétaire. Les nouveaux
   projets utilisent exclusivement Project.owner_user ; les services d'accès
   filtrent ce propriétaire, même pour un superutilisateur Django. Les écrans
   de gestion de projets restent réservés à la phase 1C.
4. Le contrôle GET du catalogue vérifie seulement l'accès en lecture. L'API
   n'expose pas de rôle : le portail ne lui en attribue aucun. Un jeton viewer
   peut passer ce contrôle, mais son POST d'analyse reste refusé par 8005 (403).
5. Déconnexion Django ou retrait/remplacement du jeton invalident les contextes
   de cette session. Les sessions concurrentes du même utilisateur sont isolées.

La création initiale d'un compte peut être réalisée par l'opérateur avec les
outils Django existants (par exemple `manage.py createsuperuser`, interactif).
Ces droits Django ne confèrent aucun droit operator/admin sur 8005. Aucune
commande de provisionnement n'est exécutée pendant la préparation du diff.

## Contexte exact d'une demande, sans migration

WorkflowRun.owner utilise le marqueur django:<User.pk>, indépendant du jeton.
L'ancien propriétaire aléatoire n'est jamais transformé automatiquement.

Le jeton reste uniquement dans la session DB qui l'a reçu. Le run conserve une
référence non secrète : version, ID de run, ID utilisateur et nonce public.
Une clé HMAC dérivée côté serveur permet au worker de retrouver directement
un enregistrement d'autorisation dédié dans django_session. Celui-ci référence
la session émettrice ; il ne contient pas une copie du jeton et n'est pas une
session de connexion Django.

Avant les appels, le worker vérifie l'expiration, la session émettrice, le compte
actif, le hash d'authentification Django, la génération du jeton et le run lié.
Il ne parcourt jamais les sessions pour prendre la première du propriétaire.
Changer le mot de passe invalide ces contextes. Un contexte expire au plus tard
après 15 minutes ; au lancement d'un plan, une nouvelle liaison est créée pour
la session qui effectue cette demande. Après expiration, il faut relancer depuis
une session valide ; aucune autorisation de secours n'est choisie.

Les références expirées sans secret sont nettoyables par l'outil Django
clearsessions. Une session est limitée à 100 contextes actifs. Les secrets
de session restent soumis à la durée de session et au retrait explicite.

## Confidentialité et limites

- Les sessions DB sont signées, pas chiffrées au repos. Le jeton et la clé de
  session émettrice restent des secrets dans le stockage serveur autorisé ; ce
  diff ne prétend pas fournir un coffre chiffré. Protéger SQLite et ses copies.
- Les jetons connus sont refusés dans les entrées métier et masqués dans les
  résultats avant stockage/audit. Le nettoyage existant est réutilisé. Cela ne
  remplace pas une revue exhaustive de secrets arbitraires présents dans des logs.
- Les erreurs de transport exposent des codes contrôlés, sans corps de réponse
  HTTP, headers ou messages de provider. Les formulaires signalent les champs
  sensibles aux filtres Django. DEBUG doit rester désactivé en usage partagé.
- Révoquer le jeton dans le portail interdit les nouveaux appels de ce contexte ;
  cela n'annule pas une requête déjà acceptée par le backend. Le rechargement
  des comptes 8005 reste celui du serveur existant, chargé au démarrage.
- Une erreur de POST ne déclenche aucun second POST automatique. Un job dont
  l'issue est inconnue reste à examiner, sans le soumettre à nouveau.
- Les projets et résultats locaux restent lisibles selon les droits Django
  lorsque 8005 est indisponible. Une nouvelle analyse backend n'est pas lancée
  si la vérification échoue. Les résultats existants restent consultatifs.
- Les runs historiques sont conservés mais non attribués aux nouveaux comptes.
  Le nouveau worker ne traite pas les anciens propriétaires aléatoires. Leur
  reprise requiert une procédure séparée, validée avec des preuves.
- L'ancien verify_live.py utilise encore la connexion par jeton : il n'est pas
  adapté à ce parcours et n'est pas exécuté. Sa révision relève d'une validation
  ultérieure. Les tests de cette proposition simulent le backend, sans réseau.

## Périmètre et vérification

Six fichiers existants changent : console/views.py, console/services.py,
console/management/commands/portal_worker.py, console/tests.py,
templates/home.html et templates/base.html. Les modules identity.py,
authorization.py, test_identity.py et workflow/services/projects.py sont nouveaux.
Ni les modèles ni les migrations ne changent. Aucune route n'est ajoutée :
les actions de connexion/retrait backend utilisent le POST /login/ existant.

La vérification de revue se lance depuis la racine du dépôt :

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\workflow-phase1b-20261015\build_proposal.py
& .\devops_portal\.venv\Scripts\python.exe -B .\artifacts\workflow-phase1b-20261015\verify_proposal.py
```

Ces scripts préparent le diff et testent une copie temporaire avec SQLite en
mémoire et réseau interdit par les mocks. MD5 est utilisé seulement pour les
mots de passe fictifs de cette copie de tests ; les hashers de l'application
ne sont pas modifiés. Aucun paquet n'est installé.
