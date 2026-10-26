# Migrations proposées et retour arrière

[FAIT] Trois fichiers de migration sont proposés, aucun appliqué au portail réel :

1. `ci_integration.0001_initial` crée CIConnection et CIImport, leurs FK PROTECT,
   une liaison unique par Repository, un import unique par pipeline et la clé
   unique (connection, remote_run_id, remote_attempt).
2. `delivery.0002_alter_artifact_kind` ajoute CI_TEST_REPORT aux choix Django.
3. `workflow.0003_alter_jobrun_command_id` autorise le champ vide côté validation
   de champ. La validation métier continue d'imposer une commande allowlist pour
   les jobs locaux ; les observations CI exigent au contraire une commande vide.

[FAIT] Le SQL SQLite des deux AlterField est `no-op` : pas de reconstruction
de table historique. Le SQL CI ne crée que les deux nouvelles tables et
leurs index. Voir `migration-review.json` et les trois fichiers `*-migration.sql`.
Les migrations sont exercées par les tests en mémoire et la base isolée du
scénario réel. Aucun RunPython, aucune transformation de données historiques.

## Validation attendue pour application ultérieure

La présente proposition n'autorise pas l'application. Une validation devra
couvrir le diff complet et les trois migrations. Avant application : arrêter
les écritures, vérifier les préimages SHA256, sauvegarder SQLite par l'API
`sqlite3.Connection.backup`, contrôler intégrité et clés étrangères, restaurer
la sauvegarde dans un fichier isolé et comparer les schémas et lignes. Sauver
aussi les sources avant modification. Le plan doit contenir uniquement les
trois migrations listées ci-dessus, sans migration historique en attente.

La consultation des pages existantes ne doit jamais appliquer des migrations.

## Retour arrière éventuel, non exécuté

1. Arrêter le portail et les workers avant toute intervention.
2. Sauvegarder l'état courant et les imports créés après activation.
3. Vérifier les empreintes de la sauvegarde précédant la phase 3.
4. Tester sa restauration dans un fichier isolé ; integrity_check=ok,
   foreign_key_check vide et comparaison des lignes/schémas.
5. Restaurer ensemble la base et les sources d'avant phase 3. Un retour des
   seules sources laisserait des observations avec commande vide inconnues de
   l'ancienne validation : ce retour partiel serait incohérent.
6. Retirer uniquement les ajouts recensés dans le manifeste après vérification
   de leurs chemins et empreintes. Préserver toutes les preuves de revue.
7. Contrôler les données historiques, migrations et autorisations, puis relancer
   la suite de phase 2 avant remise en service.

Une restauration abandonnerait les écritures postérieures à la sauvegarde :
elle nécessite une décision humaine explicite. Ne pas exécuter une suppression
de tables ou un reverse migrate improvisé sur une base ayant servi.

[INCONNU] Aucune restauration d'une future activation phase 3 n'a encore été
testée : cette activation n'existe pas. Les bases de test isolées ont été
migrées avec succès ; les sauvegardes de phase 2 restent indépendantes.
