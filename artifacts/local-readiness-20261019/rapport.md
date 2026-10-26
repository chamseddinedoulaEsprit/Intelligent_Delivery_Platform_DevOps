# Corrections pour la démonstration locale Windows

[FAIT] La cible retenue par l'utilisateur est une démonstration locale sur
son PC Windows. Ce lot prépare un diff ; il n'active pas un déploiement public.

## Corrections proposées

- Lecture des contrats modernes et historiques pour afficher l'appel LLM
  réellement déclaré, son profil et sa latence. Aucun modèle n'est déduit
  de la seule configuration. Affichage corrigé aussi pour les résultats
  historiques, sans modifier les réponses ou leurs empreintes.
- Distinction entre traitement terminé, revue humaine requise et absence de
  cause identifiée. Pour 1.01, extraits correspondant à des marqueurs d'erreur
  explicites présentés séparément, classement et score du modèle inchangés.
- Transmission à 2.02 d'extraits bornés exacts de stdout et stderr avec leur
  provenance, sans fabriquer de taxonomie ou d'hypothèse.
- Statistiques 4.04 : inclusion du run courant dans la période semi-ouverte,
  date de décision réelle de collecte, fin d'exécution originale conservée.
  Test contre `delivery_agents.operations.compute` par import seulement.
- Historique 4.03 : même dépôt, mode, manifest, statut terminal, commandes,
  tentatives et états de jobs ; trois observations antérieures comparables.
  L'environnement matériel et sa charge restent non contrôlés.
- Refus des contrôles historiques explicitement invalides, de l'analyseur
  inattendu et d'une autorisation d'exécution imbriquée.
- Messages séparés pour session sans autorisation, 401, 403, 429 et service
  indisponible. Lien direct d'association du jeton personnel. Aucun jeton
  lu automatiquement ni aucun droit accordé localement.
- Verrou distinct pour le worker de simulation ; lanceur Windows démarrant
  les deux workers et vérifiant les migrations au lieu de les appliquer.
- Commande de diagnostic sans secret, sans migration et sans rejeu de POST.

## Périmètre

Les changements sont exclusivement dans la copie `proposed/devops_portal`.
Le diff unifié est `integration-proposee.diff`. `verification.json` indique
les commandes exécutées, leurs codes de sortie et les SHA256 avant/après.
Le script de vérification contrôle aussi que les sources actives n'ont pas
changé pendant la préparation.

Aucune modification de 8005, des analyseurs, de `delivery_agents/operations.py`,
des modèles Django ou des migrations. Aucune installation ni modification de
la base applicative. Les anciennes preuves sont conservées ; les améliorations
de collecte s'appliqueront aux nouveaux runs après validation et activation.

## Vérification reproductible de la proposition

[FAIT] Suite complète : **170 tests, 169 réussis, 1 ignoré** (privilège de
création de lien symbolique Windows indisponible), durée mesurée **168,931 s**.
Les **24 nouveaux tests** passent. `makemigrations --check --dry-run` retourne
`No changes detected` et `check` ne détecte aucun problème. La syntaxe du
lanceur PowerShell a également été vérifiée par le parseur PowerShell, sans
lancer les services. Aucune source active modifiée, vérifié par SHA256.

Le diff propose **9 fichiers existants modifiés et 4 nouveaux fichiers**.
Il reste non appliqué. Les tests ne prouvent pas la disponibilité permanente
des services ni la qualité scientifique des modèles.

```powershell
& .\devops_portal\.venv\Scripts\python.exe -B artifacts/local-readiness-20261019/verify.py
```

Ce script utilise la copie proposée, une base de test en mémoire, de vrais
dépôts Git temporaires et le runner de simulation existant. Les appels réseau
des tests sont simulés et aucun test LogChunks fermé n'est ouvert.
Les migrations mentionnées dans les logs sont celles de la base de test.

## Limites et activation

[INTERPRÉTATION] Le lot rend les résultats plus fidèles et la démonstration
plus exploitable. Il ne démontre pas une amélioration des scores du modèle
TF-IDF et ne prouve pas une aptitude à la production multi-utilisateur.

[INCONNU] L'expérience navigateur après activation et les appels Ollama avec
le jeton personnel de l'utilisateur ne sont pas validés par ces tests simulés.
La recette détaillée est dans `proposed/devops_portal/README-local-demo.md`.

La validation du diff est requise avant de copier les fichiers dans le portail
actif. Après accord : appliquer les versions vérifiées, relancer la même suite
sur le code actif, puis redémarrer le portail et les deux workers sans migration.
Les calculs historiques ne doivent pas être réécrits silencieusement.
