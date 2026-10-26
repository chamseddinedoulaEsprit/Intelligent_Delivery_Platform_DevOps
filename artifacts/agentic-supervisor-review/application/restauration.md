# Sauvegarde et restauration — phase 2

[FAIT] Une restauration a été testée vers un fichier isolé, avant application.
Le script `preflight.py` contient la procédure réellement exécutée :

1. Ouvrir la base applicative en lecture seule.
2. Utiliser `sqlite3.Connection.backup()` vers `portal-before-phase2.sqlite3`.
3. Utiliser la même API vers `restore-rehearsal.sqlite3`.
4. Vérifier `PRAGMA integrity_check` et `PRAGMA foreign_key_check`.
5. Comparer les schémas et les empreintes de toutes les lignes avec la source.

Les résultats sont dans `preflight.json` et `database-before.json`.
La sauvegarde conserve les sessions et données privées : stockage local,
aucun envoi ni publication. Son SHA256 est enregistré dans `preflight.json`
et `application-receipt.json`.

## Procédure de retour arrière éventuel

Cette procédure n'a pas été exécutée sur la base applicative et requiert
une autorisation distincte. Une restauration ferait perdre les écritures
postérieures à la sauvegarde ; les préserver avant toute intervention.

1. Arrêter le portail et ses workers pour qu'aucune connexion n'écrive.
2. Sauvegarder l'état courant avec l'API SQLite, dans un nouveau fichier.
3. Vérifier le SHA256 de `portal-before-phase2.sqlite3` contre le reçu.
4. Tester de nouveau la restauration dans un nouveau fichier isolé,
   avec l'API SQLite, contrôle d'intégrité et comparaison des lignes.
5. Restaurer les trois sources antérieures conservées sous `rollback/`.
   Retirer uniquement les 17 ajouts listés dans `application-receipt.json`,
   après vérification de leurs empreintes et de leurs chemins absolus.
   Toute modification ultérieure de ces fichiers impose une nouvelle revue.
6. Restaurer la sauvegarde validée vers la base applicative avec l'API
   SQLite, sans copie à chaud et sans suppression de tables manuelle.
7. Vérifier l'intégrité, les clés étrangères, les schémas et toutes les
   empreintes historiques ; contrôler l'absence de migration Supervisor.
8. Relancer les tests de la version restaurée puis les services.

[FAIT] Les contrôles de restauration réalisés pendant cette application
portent sur le fichier isolé, pas sur un basculement du portail en service.
Les scripts `preflight.py` et `apply_and_migrate.py` refusent un rejeu
automatique après création des reçus.
